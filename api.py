"""Read-only API over one imported snapshot. Restart after a new import."""
import json
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import func, select
from pipeline import checks as ck, db

DEFAULT_DAYS = ck.LIMITS["short_window"]["days_below"]
DEFAULT_SHARE = round(100 * ck.LIMITS["concentration"]["share_above"])
MIN_AWARDS = ck.LIMITS["concentration"]["min_awards"]
NAMES = ["Short bidding window", "Single bid", "Vendor concentration"]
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
    indexed = {}
    for r in items:
        tid = r["id"]
        r.update(vendor=vendors.get(r["winner_id"]), sources=links[tid], inr=amounts.get(tid))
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


@lru_cache(maxsize=6)
def evaluate(days, share, mapped):
    items, _, awards, _, _ = snapshot()
    limits = {**ck.LIMITS, "short_window": {"days_below": days},
              "concentration": {"share_above": share / 100, "min_awards": MIN_AWARDS}}
    groups = ck.concentration(awards, limits)
    counts = defaultdict(lambda: [Counter(), Counter(), Counter()])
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
        answers[tid] = (one, two, three)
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


@lru_cache(maxsize=5)
def ranked(options):
    answers = evaluate(*options)[0]
    return sorted([summary(r, answers[k]) for k, r in snapshot()[0].items()],
                  key=lambda r: (len(r["flags"]), str(r["published_at"] or "")), reverse=True)


@app.get("/api/tenders")
def search(q: str = Query("", max_length=200), state: str = "", source: str = "", category: str = "",
           fiscal_year: str = "", buyer: str = "", vendor: str = "",
           flag: Literal["","0","1","2","any","none","missing"] = "",
           sort: Literal["flags","latest","value","bids"] = "flags",
           page: int = Query(1, ge=1), size: int = Query(12, ge=1, le=100), options=Depends(settings)):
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
                  r["tested"] < 3 if flag=="missing" else r["tested"] and not r["flags"] if flag=="none"
                  else int(flag) in r["flags"])]
    if sort != "flags":
        key = {"latest":"published_at","value":"inr","bids":"bidders"}[sort]
        result = sorted(result, key=lambda r:(r[key] is not None, r[key]), reverse=True)
    return {"total": len(result), "items": result[(page-1)*size:page*size]}


@app.get("/api/overview")
def overview(options=Depends(settings)):
    result = ranked(options)
    return dict(total=len(result), flagged=sum(bool(r["flags"]) for r in result),
                amount=sum(r["inr"] or 0 for r in result), recorded=sum(bool(r["inr"]) for r in result),
                vendors=len(snapshot()[1]), buyers=len(buyers()), states=Counter(r["state"] for r in result),
                years=Counter(r["fiscal_year"] for r in result if r["fiscal_year"]),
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
    return [short,single,concentration]


@app.get("/api/tenders/{tid}")
def tender(tid: str, options=Depends(settings)):
    r = lookup(tid)
    return {**r, **summary(r, evaluate(*options)[0][tid]), "receipts": flags(tid,options),
            "timeline": timeline(tid), "evidence": evidence(tid),
            "assumption": METHOD if tid.startswith("HP-") else None}

