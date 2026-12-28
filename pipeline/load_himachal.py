"""Himachal Pradesh: nested OCDS compiled releases, one JSON object per line."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from .buyers import pwd_office
from .names import people
from .clean import blank, fiscal_year, parse_amount, parse_count, parse_date, redact, text, whole_days

SOURCE = "himachal_ocds"


def award_view(awards: list[dict]) -> tuple[list[dict], str]:
    """Decide which listed awards can be trusted as the winner. Returns (rows, basis)."""
    rows = []
    for i, a in enumerate(awards):
        supplier = (a.get("suppliers") or [{}])[0]
        rows.append({"position": i, "vendor_raw": supplier.get("name"), "currency": (a.get("value") or {}).get("currency"),
                     "amount": parse_amount((a.get("value") or {}).get("amount"))[0], "path": f"/awards/{i}/value/amount", "is_winner": False})
    paid = [r for r in rows if r["amount"]]
    if not paid:
        return rows, "no_amount"
    if len(paid) == 1:
        paid[0]["is_winner"] = True
        return rows, "single" if len(rows) == 1 else "one_amount"
    same_vendor = len({(r["vendor_raw"] or "").strip().upper() for r in paid}) == 1
    if same_vendor and len({r["amount"] for r in paid}) == 1:
        paid[0]["is_winner"] = True
        return rows, "repeated_row"
    return rows, "several_quotes"


def load(path: Path, method_map: dict[str, str]) -> tuple[list[dict], list[dict], dict]:
    tenders, changes = [], []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        releases = [(n, json.loads(line)) for n, line in enumerate(f, 1)]

    known = people([s.get("name") for _, r in releases for a in r.get("awards") or [] for s in a.get("suppliers") or []],
                   [r["tender"].get("title") for _, r in releases])
    offices = {}
    for n, r in releases:
        if r["buyer"]["name"].strip() == "PWD":
            p = r["parties"][0]
            opening = ((r["tender"].get("bidOpening") or {}).get("address") or {}).get("streetAddress")
            offices[n] = pwd_office(p["address"].get("streetAddress"), p["contactPoint"].get("name"), opening)
    stats = {"office_spellings": len({r["parties"][0]["address"].get("streetAddress") for n, r in releases if n in offices}), "offices": 0}

    for n, r in releases:
        t, tid = r["tender"], "HP-" + r["tender"]["id"]
        period = t.get("tenderPeriod") or {}
        start, bad_start = parse_date(period.get("startDate"))
        end, bad_end = parse_date(period.get("endDate"))
        published, _ = parse_date(t.get("datePublished"))
        awarded_on, bad_award = parse_date((r.get("award") or {}).get("date"))
        estimate, _ = parse_amount((t.get("value") or {}).get("amount"))
        awards, basis = award_view(r.get("awards") or [])
        if r["buyer"]["name"].strip() == "PWD":
            o = offices[n]
            department = "HP Public Works Department"
            buyer = o[0] if o else "HP Public Works Department, office not stated"
            buyer_raw = r["parties"][0]["address"].get("streetAddress")
            if o is None or o[1] < 100:
                changes.append({"tender_id": tid, "source": SOURCE, "field": "buyer", "raw": buyer_raw, "clean": buyer,
                                "rule": "office_near_match" if o else "office_not_found",
                                "reason": f"place name {o[1]:.0f}% alike" if o else "no known office place in the text"})
        else:
            chain = [text(c) for c in r["buyer"]["name"].split("||") if text(c)]
            department, buyer, buyer_raw = chain[0], chain[-1] if len(chain) > 1 else chain[0], r["buyer"]["name"]
        method_raw = t.get("procurementMethod")
        if any(p for p in (bad_start, bad_end, bad_award) if p and p != "missing"):
            changes.append({"tender_id": tid, "source": SOURCE, "field": "dates", "raw": str(period), "clean": None, "rule": "bad_date", "reason": "date could not be read"})
        if basis in ("several_quotes", "repeated_row", "one_amount"):
            changes.append({"tender_id": tid, "source": SOURCE, "field": "awards", "raw": json.dumps([a["amount"] for a in awards]), "clean": None if basis == "several_quotes" else str(next(a["amount"] for a in awards if a["is_winner"])),
                            "rule": f"awards_{basis}", "reason": {"several_quotes": "several different amounts listed, so the winner cannot be identified", "repeated_row": "the same award was listed more than once", "one_amount": "only one listed award has an amount"}[basis]})
        ev = {"published": ["/tender/datePublished", t.get("datePublished")], "bid_start": ["/tender/tenderPeriod/startDate", period.get("startDate")],
              "bid_end": ["/tender/tenderPeriod/endDate", period.get("endDate")], "bidders": ["/tender/numberOfTenderers", t.get("numberOfTenderers")],
              "estimate": ["/tender/value/amount", (t.get("value") or {}).get("amount")], "method": ["/tender/procurementMethod", method_raw],
              "award_date": ["/award/date", (r.get("award") or {}).get("date")]}
        ev["buyer"] = ["/parties/0/address/streetAddress" if n in offices else "/buyer/name", buyer_raw]
        ev = {k: [*v, SOURCE] for k, v in ev.items()}
        winner = next((a for a in awards if a["is_winner"]), None)
        if winner:
            ev["award_amount"] = [winner["path"], str(winner["amount"]), SOURCE]
        tenders.append({
            "id": tid, "state": "Himachal Pradesh", "tender_ref": t["id"], "ocid": r["ocid"], "title": redact(text(t.get("title")), known),
            "category": (t.get("mainProcurementCategory") or "").lower() or None, "product_category": text(((t.get("items") or [{}])[0]).get("id")),
            "contract_type": text(t.get("contractType")), "method_raw": method_raw, "method": method_map.get(str(method_raw).lower()),
            "department": department, "buyer": buyer, "buyer_raw": buyer_raw, "published_at": published, "bid_start": start, "bid_end": end,
            "bid_opening": parse_date((t.get("awardPeriod") or {}).get("startDate"))[0], "awarded_at": awarded_on, "estimate": estimate,
            "bidders": parse_count(t.get("numberOfTenderers")), "bidders_basis": "stated_count" if not blank(t.get("numberOfTenderers")) else None,
            "stage": "Awarded", "cancelled": False, "window_days": whole_days(start, end), "award_basis": basis,
            "fiscal_year": fiscal_year(awarded_on or published), "corrigenda": None, "evidence": ev, "awards": awards, "bids": [],
            "records": [{"source": SOURCE, "file": path.name, "line": n}], "area": buyer})
    stats["offices"] = len({t["buyer"] for t in tenders if t["department"] == "HP Public Works Department"})
    return tenders, changes, stats
