"""Trace one tender back to its raw files. Run: python -m pipeline.trace AS-2022_DoWR_24682_3

Re-reads the raw files directly, without using the loaders, and compares each stored measurement with the source.
Only the cells behind a measurement are printed.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import sys
import random
import zipfile
from datetime import datetime
from functools import lru_cache

from sqlalchemy import select

from .db import ROOT, engine, records, tenders

RAW = ROOT / "data" / "raw"


@lru_cache(maxsize=1)
def himachal_lines() -> list[str]:
    with gzip.open(RAW / "himachal_ocds" / "full.jsonl.gz", "rt", encoding="utf-8") as f:
        return f.readlines()


@lru_cache(maxsize=1)
def assam_zip() -> zipfile.ZipFile:
    return zipfile.ZipFile(RAW / "assam_raw" / "raw_data_fy_2016_2022.zip")


def raw_himachal(line: int) -> dict:
    r = json.loads(himachal_lines()[line - 1])
    p = r["tender"]["tenderPeriod"]
    when = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    return {"window_days": (when(p["endDate"]) - when(p["startDate"])).days, "bidders": r["tender"].get("numberOfTenderers"),
            "estimate": r["tender"]["value"].get("amount") or None, "award_amounts": [a["value"]["amount"] for a in r["awards"]]}


def raw_assam(member: str) -> dict:
    rows = list(csv.reader(io.StringIO(assam_zip().read(member).decode("utf-8-sig", "replace"))))
    h, body = rows[0], rows[1:]
    first = lambda c: next((r[h.index(c)] for r in body if c in h and r[h.index(c)].strip()), None)
    when = lambda s: datetime.strptime(s.strip(), "%d-%b-%Y %I:%M %p")
    money = lambda s: float(s.replace(",", "")) if s and s.strip() not in ("NA", "") else None
    out = {"window_days": (when(first("Bid Submission End Date")) - when(first("Bid Submission Start Date"))).days, "estimate": money(first("Tender Value in ₹"))}
    # Count bids a second way: every bid number in any 'Bid Number' column.
    ids = {r[i].replace(".0", "") for i, c in enumerate(h) if c.startswith("Bid Number") for r in body if i < len(r) and r[i].strip()}
    out["bidders"] = len(ids) or None
    out["award_amounts"] = [float(r[h.index("Awarded Value")].replace(",", "")) for r in body if "Awarded Value" in h and r[h.index("Awarded Value")].strip()]
    return out


def compare(tid: str) -> tuple[bool, dict]:
    with engine().connect() as conn:
        t = conn.execute(select(tenders).where(tenders.c.id == tid)).mappings().one()
        recs = conn.execute(select(records).where(records.c.tender_id == tid)).mappings().all()
    own = next(r for r in recs if r["source"] in ("himachal_ocds", "assam_raw"))
    raw = raw_himachal(own["line"]) if own["source"] == "himachal_ocds" else raw_assam(own["file"].split("/", 1)[1])
    stored = {"window_days": t["window_days"], "bidders": t["bidders"], "estimate": t["estimate"], "award_amount": t["award_amount"]}
    same = stored["window_days"] == raw["window_days"] and (raw["bidders"] is None or stored["bidders"] == raw["bidders"]) and (stored["estimate"] or None) == (raw["estimate"] or None)
    if stored["award_amount"]:
        same = same and (stored["award_amount"] in raw["award_amounts"] or abs(sum(raw["award_amounts"]) - stored["award_amount"]) < 0.01)
    return same, {"tender": tid, "source": f"{own['file']}" + (f", line {own['line']}" if own["line"] else ""), "raw": raw, "stored": stored, "match": same}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--sample"]:      # python -m pipeline.trace --sample 1000
        with engine().connect() as conn:
            ids = sorted(conn.scalars(select(records.c.tender_id).where(records.c.source.in_(("himachal_ocds", "assam_raw")))))
        picked = random.Random(7).sample(ids, int(sys.argv[2]))
        bad = [d for ok, d in map(compare, picked) if not ok]
        print(f"{len(picked) - len(bad)} of {len(picked)} random tenders match their raw file")
        for d in bad[:10]:
            print(json.dumps(d, ensure_ascii=False))
        sys.exit(1 if bad else 0)
    results = [compare(t) for t in sys.argv[1:]]
    for _, detail in results:
        print(json.dumps(detail, indent=2, ensure_ascii=False))
    sys.exit(0 if all(ok for ok, _ in results) else 1)
