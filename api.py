"""Read-only API over one imported snapshot. Restart after a new import."""
import json
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from sqlalchemy import func, select
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from pipeline import checks as ck, db, amendments
from statistics import quantiles, median

DEFAULT_DAYS = ck.LIMITS["short_window"]["days_below"]
DEFAULT_SHARE = round(100 * ck.LIMITS["concentration"]["share_above"])
MIN_AWARDS = ck.LIMITS["concentration"]["min_awards"]
NAMES = ["Short bidding window", "Single bid", "Vendor concentration", "Award above estimate fence", "Other bids rejected", "Corrigendum churn"]
METHOD = json.loads((db.ROOT / "config/methods.json").read_text())["himachal_ocds"]["assumption"]
engine = db.engine()


def rows(conn, query):
    return [dict(r) for r in conn.execute(query).mappings()]


@lru_cache(maxsize=1)
def snapshot():
    t, a = db.tenders.c, db.awards.c
    with engine.connect() as conn:
        vendors = dict(conn.execute(select(db.vendors.c.id, db.vendors.c.label)).all())
        awards = rows(conn, select(db.awards, t.state, t.buyer, t.fiscal_year)
                      .join(db.tenders, t.id == a.tender_id).where(a.is_winner))
        sources = {s["key"]: s for s in rows(conn, select(db.sources))}
        links = defaultdict(list)
        for tid, source in conn.execute(select(db.records.c.tender_id, db.records.c.source)):
            links[tid].append(source)
        items = rows(conn, select(*(c for c in db.tenders.c if c.name != "evidence")).order_by(t.id))
    members = defaultdict(list)
    amounts = Counter()
    for r in awards:
        if r["amount"] and r["vendor_id"] and (r["currency"] or "INR") == "INR":
            members[group(r)].append(r)
            amounts[r["tender_id"]] += r["amount"]
    index = json.loads(amendments.PATH.read_text()) if amendments.PATH.exists() else {}
    foreign = {a["tender_id"] for a in awards if a["currency"] not in ("INR", None, "")}
    indexed = {}
    for r in items:
        tid = r["id"]
        r.update(vendor=vendors.get(r["winner_id"]), sources=links[tid], inr=amounts.get(tid))
        r["amendment_rows"] = index.get(tid)
        r["corrigenda"] = len(index[tid]) if index.get(tid) is not None else None
        r["foreign"] = tid in foreign
        indexed[tid] = r
    return indexed, vendors, awards, members, sources


def group(r):
    return r["state"], r["buyer"], r["fiscal_year"]


@asynccontextmanager
async def lifespan(app):
    snapshot()
    yield


app = FastAPI(title="Paardarshi", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"tenders": len(snapshot()[0]), "status": "ready"}


@app.get("/api/vendors")
def vendors():
    return snapshot()[1]


@app.get("/api/buyers")
def buyers():
    return sorted({r["buyer"] for r in snapshot()[0].values() if r["buyer"]})


@app.get("/api/filters")
def filters():
    items, _, _, _, sources = snapshot()
    return {**{k: sorted({r[k] for r in items.values() if r[k]}) for k in ("state", "category", "fiscal_year")},
            "source": list(sources), "rules": NAMES, "days": DEFAULT_DAYS, "share": DEFAULT_SHARE}


@lru_cache(maxsize=1)
def benchmarks():
    by_state = defaultdict(list)
    for r in snapshot()[0].values():
        ratio = ck.award_ratio(r)
        if ratio and ratio <= ck.LIMITS["award_over_estimate"]["placeholder_above"] and not r["foreign"]:
            by_state[r["state"]].append(ratio)
    result = {}
    for state, values in by_state.items():
        fence = ck.upper_fence(values)
        if fence is not None:
            q1, middle, q3 = quantiles(values,n=4,method="inclusive")
            result[state] = dict(q1=q1, median=middle, q3=q3, fence=fence, n=len(values))
    return result


def ratio_answer(r):
    if r["foreign"]:
        return ck.NO_DATA, "Non-INR award excluded"
    return ck.award_over_estimate(r, benchmarks().get(r["state"],{}).get("fence"))


@lru_cache(maxsize=3)
def evaluate(days, share, mapped):
    items, _, awards, _, _ = snapshot()
    limits = {**ck.LIMITS, "short_window": {"days_below": days},
              "concentration": {"share_above": share / 100, "min_awards": MIN_AWARDS}}
    groups = ck.concentration(awards, limits)
    counts = defaultdict(lambda: [Counter() for _ in NAMES])
    answers = {}
    for key, g in groups.items():
        counts[key[0]][2][g["answer"][0]] += 1
    for tid, r in items.items():
        method = r
        if not mapped and r["state"] == "Himachal Pradesh":
            method = {**r, "method": (r["method_raw"] or "").lower()}
        one, two = ck.short_window(r, limits), ck.single_bid(method, limits)
        counts[r["state"]][0][one[0]] += 1
        counts[r["state"]][1][two[0]] += 1
        three = groups.get(group(r), {}).get("answer", (ck.NO_DATA, "No eligible buyer-year awards"))
        rejected = ck.others_disqualified(r) if r["award_basis"]!="several_awards" else (ck.NO_DATA, "Multiple winning bids")
        extras = (ratio_answer(r), rejected, ck.corrigendum_churn(r))
        for i, answer in enumerate(extras,3):
            counts[r["state"]][i][answer[0]] += 1
        answers[tid] = (one, two, three, *extras)
    rates = {s: [dict(hit=c[ck.TRIGGERED], tested=c[ck.TRIGGERED]+c[ck.CLEAR], missing=c[ck.NO_DATA])
                 for c in cs] for s, cs in counts.items()}
    return answers, groups, rates


def settings(days: int = Query(DEFAULT_DAYS, ge=1, le=90),
             share: int = Query(DEFAULT_SHARE, ge=1, le=100), mapped: bool = True):
    return days, share, mapped


def summary(r, answers):
    flags = [i for i, (status, _) in enumerate(answers) if status == ck.TRIGGERED]
    return {**{k: r[k] for k in ("id","title","state","buyer","tender_ref","vendor","bidders","window_days",
                                  "inr","fiscal_year","category","published_at")},
            "flags": flags, "tested": sum(s != ck.NO_DATA for s, _ in answers)}


@lru_cache(maxsize=3)
def ranked(options):
    answers = evaluate(*options)[0]
    return sorted([summary(r, answers[k]) for k, r in snapshot()[0].items()],
                  key=lambda r: (len(r["flags"]), str(r["published_at"] or "")), reverse=True)


def filter_tenders(q, state, source, category, fiscal_year, buyer, vendor, flag, above, sort, options):
    items = snapshot()[0]
    result = ranked(options)
    for key, val in (("state",state),("category",category),("fiscal_year",fiscal_year)):
        if val:
            result = [r for r in result if r[key] == val]
    if source:
        result = [r for r in result if source in items[r["id"]]["sources"]]
    for key, val in (("buyer",buyer),("vendor",vendor)):
        if val:
            result = [r for r in result if val.casefold() in (r[key] or "").casefold()]
    if q.strip():
        term = q.strip().casefold()
        result = [r for r in result if any(term in (items[r["id"]][k] or "").casefold()
                  for k in ("tender_ref","title","buyer","vendor","department","ocid","product_category","category"))]
    if flag:
        result = [r for r in result if (bool(r["flags"]) if flag=="any" else
                  r["tested"] < len(NAMES) if flag=="missing" else r["tested"] and not r["flags"] if flag=="none"
                  else int(flag) in r["flags"])]
    if above:
        result = [r for r in result if (r["inr"] or 0) > above]
    if sort != "flags":
        key = {"latest":"published_at","value":"inr","bids":"bidders"}[sort]
        result = sorted(result, key=lambda r:(r[key] is not None, r[key]), reverse=True)
    return result


@app.get("/api/tenders")
def search(q: str = Query("", max_length=200), state: str = "", source: str = "", category: str = "",
           fiscal_year: str = "", buyer: str = "", vendor: str = "",
           flag: Literal["","0","1","2","3","4","5","any","none","missing"] = "",
           above: int = Query(0, ge=0, le=10**15),
           sort: Literal["flags","latest","value","bids"] = "flags",
           page: int = Query(1, ge=1), size: int = Query(12, ge=1, le=100), options=Depends(settings)):
    result = filter_tenders(q, state, source, category, fiscal_year, buyer, vendor, flag, above, sort, options)
    return {"total": len(result), "items": result[(page-1)*size:page*size]}


def csv_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@app.get("/api/tenders/export")
def export_tenders(q: str = Query("", max_length=200), state: str = "", source: str = "", category: str = "",
                   fiscal_year: str = "", buyer: str = "", vendor: str = "",
                   flag: Literal["","0","1","2","3","4","5","any","none","missing"] = "",
                   above: int = Query(0, ge=0, le=10**15),
                   sort: Literal["flags","latest","value","bids"] = "flags", options=Depends(settings)):
    import csv, io
    result = filter_tenders(q, state, source, category, fiscal_year, buyer, vendor, flag, above, sort, options)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["Tender ID", "Reference", "Title", "State", "Financial year", "Buyer", "Vendor",
                     "Category", "Published", "Bidders", "Bidding window days", "Award (INR)", "Flags",
                     "Checks evaluated"])
    for r in result:
        writer.writerow([
            csv_cell(r["id"]), csv_cell(r["tender_ref"]), csv_cell(r["title"]), csv_cell(r["state"]),
            csv_cell(r["fiscal_year"]), csv_cell(r["buyer"]), csv_cell(r["vendor"]), csv_cell(r["category"]),
            csv_cell(r["published_at"]), r["bidders"], r["window_days"], r["inr"],
            csv_cell("; ".join(NAMES[i] for i in r["flags"])), r["tested"]])
    headers = {"Content-Disposition": 'attachment; filename="Paardarshi-tenders.csv"',
               "Cache-Control": "no-store"}
    return Response(out.getvalue(), media_type="text/csv; charset=utf-8", headers=headers)


@app.get("/api/overview")
def overview(options=Depends(settings)):
    result = ranked(options)
    flagged_years = Counter(r["fiscal_year"] for r in result if r["fiscal_year"] and r["flags"])
    return dict(total=len(result), flagged=sum(bool(r["flags"]) for r in result),
                amount=sum(r["inr"] or 0 for r in result), recorded=sum(bool(r["inr"]) for r in result),
                vendors=len(snapshot()[1]), buyers=len(buyers()), states=Counter(r["state"] for r in result),
                years=Counter(r["fiscal_year"] for r in result if r["fiscal_year"]),
                flagged_years=flagged_years,
                rates=evaluate(*options)[2], recent=result[:5])


@app.get("/api/data-quality")
def quality(options=Depends(settings)):
    c, m, rec = db.changes.c, db.vendor_matches.c, db.records.c
    with engine.connect() as con:
        rules = dict(con.execute(select(c.rule, func.count()).group_by(c.rule)).all())
        matches = dict(con.execute(select(m.merged, func.count()).group_by(m.merged)).all())
        records = dict(con.execute(select(rec.source, func.count()).group_by(rec.source)).all())
        example = con.execute(select(c.tender_id,c.raw,c.clean).where(c.rule=="bid_count_rebuilt",
                              c.raw != c.clean).order_by(c.id)).first()
        alias = con.execute(select(m.kept,m.other,m.score).where(m.merged)).first()
    return dict(sources=list(snapshot()[4].values()), records=records, rules=rules,
                merged=matches.get(True,0), review=matches.get(False,0), example=example and list(example),
                alias=alias and list(alias), rates=evaluate(*options)[2], assumption=METHOD)

def lookup(tid):
    r = snapshot()[0].get(tid)
    if not r:
        raise HTTPException(404, "Unknown tender")
    return r


@app.get("/api/tenders/{tid}/evidence")
def evidence(tid: str):
    r = lookup(tid)
    rec, change = db.records.c, db.changes.c
    with engine.connect() as con:
        raw = json.loads(con.scalar(select(db.tenders.c.evidence).where(db.tenders.c.id == tid)) or "{}")
        files = rows(con, select(rec.source,rec.file,rec.line,db.sources.c.page,db.sources.c.origin)
                     .join(db.sources, db.sources.c.key == rec.source).where(rec.tender_id == tid))
        edits = rows(con, select(change.source,change.field,change.raw,change.clean,change.reason)
                     .where(change.tender_id == tid, change.field != "buyer"))
    fields = []
    for key in ("published","bid_start","bid_end","bid_opening","estimate","bidders","method","award_date","award_amount"):
        if key in raw:
            path, value, source = raw[key]
            clean = r.get({"published":"published_at","award_date":"awarded_at"}.get(key,key))
            fields.append(dict(key=key,path=path,raw=value,source=source,clean=clean))
    return dict(files=files, fields=fields, edits=edits)


@app.get("/api/tenders/{tid}/timeline")
def timeline(tid: str):
    r = lookup(tid)
    return [["Planning",None],["Tender",r["published_at"]],["Award",r["awarded_at"]],["Contract",None]]


@app.get("/api/tenders/{tid}/flags")
def flags(tid: str, options=Depends(settings)):
    days, share, mapped = options
    items, vendors, _, members, _ = snapshot()
    r = lookup(tid)
    answers, groups, rates = evaluate(*options)
    g = groups.get(group(r))
    method = r["method"] if mapped or not tid.startswith("HP-") else r["method_raw"]
    def receipt(i, formula, threshold, calculation, explanation, fields):
        status, reason = answers[tid][i]
        return dict(name=NAMES[i], status=status, reason=reason, formula=formula, threshold=threshold,
                    calculation=calculation, explanation=explanation, fields=fields, rate=rates[r["state"]][i])
    very_short = ck.LIMITS["short_window"]["very_short_below"]
    short = receipt(0, "Completed days between submission start and end", f"Under {days} days",
                    f"{r['bid_end']} − {r['bid_start']} = {r['window_days']} days" if r["window_days"] is not None else None,
                    "Short windows may limit participation. Urgency can justify a shorter period.",
                    ["bid_start","bid_end"])
    short["tier"] = f"Very short · under {very_short} days" if r["window_days"] is not None and r["window_days"] < very_short else ""
    single = receipt(1, "Count bidders in competitive, non-cancelled tenders",
                     f"Exactly {ck.LIMITS['single_bid']['bidders_equal']} bidder",
                     f"{r['bidders'] if r['bidders'] is not None else 'Unknown'} · {r['bidders_basis'] or 'unknown basis'} · method {method or 'unknown'} · cancelled: {bool(r['cancelled'])}",
                     "One bidder can mean limited competition. Check the method and tender stage.",
                     ["bidders","method"])
    concentration = receipt(2, "Largest supplier total ÷ eligible buyer-year award value × 100",
                            f"Above {share}% · minimum {MIN_AWARDS} awards",
                            (f"{vendors[g['vendor_id']]} · ₹{g['vendors'][g['vendor_id']]:,.2f} ÷ ₹{g['total']:,.2f} = {g['share']:.3%} across {g['awards']} awards" if g else None),
                            "Buyer-year context only. The leading supplier may differ from this tender’s winner. Includes identified winners with value and supplier, INR assumed when currency is missing.",
                            ["award_amount","published"])
    concentration["members"] = [dict(id=a["tender_id"],ref=items[a["tender_id"]]["tender_ref"],
                                      vendor=vendors[a["vendor_id"]],amount=a["amount"],path=a["path"])
                                for a in members[group(r)] if g]
    bench = benchmarks().get(r["state"])
    limit = ck.LIMITS["award_over_estimate"]
    ratio = ck.award_ratio(r)
    estimate = receipt(3,"Award ÷ estimate compared with state Q3 + " + str(limit["iqr_multiplier"]) + " × (Q3 − Q1)",
        (f"Above {bench['fence']:.5f}× · Q1 {bench['q1']:.5f}, median {bench['median']:.5f}, Q3 {bench['q3']:.5f} · n={bench['n']}" if bench else "Insufficient peers"),
        f"₹{r['award_amount']} ÷ ₹{r['estimate']} = {ratio:.5f}×" if ratio and not r["foreign"] else None,
        f"State-wide reference includes this record if eligible. Requires {limit['min_peers']} records. Excludes non-INR awards and ratios over {limit['placeholder_above']}× as possible placeholders. Missing estimate currency assumed INR. This compares total amounts, not unit prices or final payments.",["estimate","award_amount"])
    rejected = receipt(4,"Rejected-Technical or Not Admitted count = bidders − 1",
        "One winner and at least two bidders",
        f"{r['bids_rejected']} rejected · {r['bidders']} − 1 = {r['bidders']-1}" if r["bidders"] and r["bids_rejected"] is not None else None,
        "Excludes price-stage and award-stage rejections. Review the reasons for disqualification.",["bidders","award_amount"])
    b = db.bids.c
    with engine.connect() as con:
        rejected["statuses"] = rows(con, select(b.bid_number,b.status,b.is_winner,b.vendor_id).where(b.tender_id==tid))
    for bid in rejected["statuses"]:
        bid["vendor"] = vendors.get(bid["vendor_id"])
    churn = receipt(5,"Count distinct Corrigendum Title + Corrigendum Type pairs",
        f"At least {ck.LIMITS['corrigenda']['at_least']} changes",
        f"{r['corrigenda']} distinct entries · CSV records {r['amendment_rows']}" if r["corrigenda"] is not None else None,
        "Repeated changes may affect suppliers. Groups show matching rows, header counted as row 1. Titles are withheld. Identical titles and types can conceal separate changes.",[])
    return [short,single,concentration,estimate,rejected,churn]


@app.get("/api/tenders/{tid}")
def tender(tid: str, options=Depends(settings)):
    r = lookup(tid)
    return {**r, **summary(r, evaluate(*options)[0][tid]), "receipts": flags(tid,options),
            "timeline": timeline(tid), "evidence": evidence(tid),
            "assumption": METHOD if tid.startswith("HP-") else None}


@app.get("/api/entities")
def entities(kind: Literal["buyer","vendor"]="vendor", q: str = Query("",max_length=150),
             state: str="", fiscal_year: str="", key: str="", page: int=Query(1,ge=1)):
    items, labels, awards, _, _ = snapshot()
    totals, buyers_total = Counter(), Counter()
    entries = defaultdict(list)
    for a in awards:
        if (not a["buyer"] or not a["vendor_id"] or not a["amount"] or a["currency"] != "INR"
                or state and a["state"]!=state or fiscal_year and a["fiscal_year"]!=fiscal_year):
            continue
        identity = a["vendor_id"] if kind=="vendor" else a["buyer"]
        totals[identity] += a["amount"]
        buyers_total[a["state"],a["buyer"],a["fiscal_year"]] += a["amount"]
        entries[identity].append(a)
    def label(k):
        return labels[k] if kind=="vendor" else k
    matches = [k for k in totals if q.casefold() in label(k).casefold() or q.casefold() in k.casefold()]
    matches.sort(key=totals.get,reverse=True)
    subset = matches[(page-1)*15:page*15]
    if key not in matches:
        key = subset[0] if subset else ""
    directory = [dict(key=k,label=label(k),amount=totals[k],count=len(entries[k])) for k in subset]
    aliases = []
    if key and kind=="vendor":
        v = db.vendor_spellings.c
        with engine.connect() as con:
            aliases = list(con.scalars(select(v.spelling).join(db.vendors, db.vendors.c.id==v.vendor_id)
                                       .where(v.vendor_id==key,db.vendors.c.is_organisation)))
    links = defaultdict(list)
    for a in entries[key]:
        links[group(a)+(a["vendor_id"],)].append(a)
    breakdown = []
    for (s,b,y,v), rows_ in links.items():
        value = sum(r["amount"] for r in rows_)
        breakdown.append(dict(state=s,buyer=b,year=y,vendor=labels[v],vid=v,amount=value,
                              total=buyers_total[s,b,y],ids=[r["tender_id"] for r in rows_]))
    return dict(total=len(matches),directory=directory,key=key,label=label(key) if key else "",
                aliases=aliases,breakdown=sorted(breakdown,key=lambda x:-x["amount"]))


@app.get("/api/review")
def review(q: str="", page: int=Query(1,ge=1)):
    m=db.vendor_matches.c
    with engine.connect() as con:
        pairs=rows(con,select(m.kept,m.other,m.score,m.reason,m.state,m.merged).order_by(m.score.desc(),m.id))
    matches=[x for x in pairs if q.casefold() in (x["kept"]+" "+x["other"]).casefold()]
    return dict(total=len(matches),items=matches[(page-1)*20:page*20])


class Quote(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1, str_max_length=300, extra="forbid")
    ref: str
    buyer: str
    item: str
    spec: str
    unit: str
    region: str
    year: int = Field(ge=1900, le=2100)
    tax: str
    quantity: float = Field(ge=0.000001, le=1e12)
    l1: float = Field(ge=0.01, le=1e15)
    url: HttpUrl


@app.post("/api/benchmark")
def compare_quotes(quotes: list[Quote]):
    from pipeline.prices import assess
    if not 1 <= len(quotes) <= 250 or len({q.ref.casefold() for q in quotes}) != len(quotes):
        raise HTTPException(422, "Supply 1–250 unique references")
    buyers = {q.ref: q.buyer for q in quotes}
    results = assess([dict(q.model_dump(mode="json"), currency="INR", single_item=True) for q in quotes])
    for row in results:
        row["buyer"] = buyers[row["ref"]]
        if "median" in row and all(buyers[p].casefold() == row["buyer"].casefold() for p in row["peers"]):
            for field in ("median", "q1", "q3", "fence"):
                row.pop(field)
            row.update(status=ck.NO_DATA, reason="No comparable quote from another buyer")
    return results


@app.get("/api/prices")
def prices(state: Literal["Assam","Himachal Pradesh"]="Assam", q: str="", category: str="", fiscal_year: str="",
           page: int=Query(1,ge=1), excluded: bool=False):
    from pipeline.prices import report
    included, rejected = [], []
    for r in snapshot()[0].values():
        if (r["state"]!=state or category and category!=r["category"] or fiscal_year and fiscal_year!=r["fiscal_year"]
                or q.casefold() not in " ".join(r[k] or "" for k in ("title","tender_ref","buyer")).casefold()):
            continue
        status, reason = ratio_answer(r)
        if (status==ck.NO_DATA) != excluded:
            continue
        row = {k:r[k] for k in ("id","title","buyer","tender_ref","fiscal_year","bidders","estimate","inr")}
        row.update(ratio=None if excluded else ck.award_ratio(r),reason=reason, status=status)
        (rejected if excluded else included).append(row)
    included.sort(key=lambda r:-r["ratio"])
    data = rejected if excluded else included
    goods = [x for x in snapshot()[0].values() if x["state"]=="Assam" and (x["category"] or "").lower()=="goods"]
    gem = report()
    def stats(values):
        return dict(n=len(values),median=median(values) if values else None)
    comparison = [
        stats([r["window_days"] for r in goods if r["window_days"] is not None]),
        stats([r["bidders"] for r in goods if ck.single_bid(r)[0]!=ck.NO_DATA]),
        stats([r["days"] for r in gem if r.get("days", -1)>=0]),
        stats([r["bidders"] for r in gem if r.get("bidders")])]
    return dict(comparison=comparison,benchmark=benchmarks().get(state),total=len(data),items=data[(page-1)*15:page*15],
                gem=gem,state=state)


@app.get("/api/tenders/{tid}/brief")
def export_brief(tid: str, download: bool=False, options=Depends(settings)):
    from fastapi.responses import HTMLResponse
    from pipeline.brief import brief
    record = tender(tid,options)
    headers = {"Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'",
               "Cache-Control":"no-store"}
    if download:
        import re
        name = re.sub(r"[^a-zA-Z0-9_-]", "_", record["id"])
        headers["Content-Disposition"] = f'attachment; filename="Paardarshi-{name}.html"'
    return HTMLResponse(brief(record,options[2]),headers=headers)


@app.get("/api/tenders/{tid}/draft")
def export_draft(tid: str, options=Depends(settings)):
    from pipeline.brief import draft
    return {"text": draft(tender(tid,options),options[2])}


@lru_cache(maxsize=1)
def shared_tenders():
    from itertools import combinations
    b = db.bids.c
    participants = defaultdict(set)
    items = snapshot()[0]
    with engine.connect() as con:
        for tid,vid in con.execute(select(b.tender_id,b.vendor_id).where(b.vendor_id.is_not(None))):
            if items[tid]["state"]=="Assam":
                participants[tid].add(vid)
    pairs = defaultdict(list)
    for tid,ids in participants.items():
        for pair in combinations(sorted(ids),2):
            pairs[pair].append(tid)
    return sorted(((pair,sorted(ids)) for pair,ids in pairs.items() if len(ids)>=2),
                  key=lambda row:(-len(row[1]),row[0]))


@app.get("/api/network")
def network(q: str=Query("",max_length=120), minimum: int=Query(2,ge=2,le=10000),
            page: int=Query(1,ge=1), fiscal_year: str=""):
    items,labels,*_ = snapshot()
    links = []
    query = q.strip().casefold()
    for (a,b),ids in shared_tenders():
        if query and not any(query in labels[v].casefold() or query in v.casefold() for v in (a,b)):
            continue
        if fiscal_year:
            ids = [tid for tid in ids if items[tid]["fiscal_year"]==fiscal_year]
        if len(ids)>=minimum:
            links.append(dict(a=a,b=b,left=labels[a],right=labels[b],ids=ids))
    links.sort(key=lambda link:-len(link["ids"]))
    visible = links[(page-1)*8:page*8]
    for edge in visible:
        groups = defaultdict(list)
        for tid in edge["ids"]:
            r = items[tid]
            groups[r["buyer"]].append(dict(id=tid, date=r["awarded_at"], winner=r["winner_id"],
                                           category=r["product_category"] or r["category"]))
        edge["buyers"] = [
            dict(name=name, records=sorted(records, key=lambda x: (str(x["date"] or "9999"), x["id"])))
            for name, records in sorted(groups.items(), key=lambda g: -len(g[1]))
        ]
    return dict(total=len(links),links=visible)

