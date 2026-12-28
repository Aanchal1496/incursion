"""Independent checks on the finished database. Run: python -m pipeline.verify

1. Privacy: no individual vendor's name, email address or phone number appears in any stored text.
2. Links: every tender has a source record; every award and bid points to a real tender.
"""
from __future__ import annotations

import csv
import re
import sys

from sqlalchemy import Text, String, func, select

from .clean import _EMAIL, _INSTITUTION, _PHONE
from .db import ROOT, awards, bids, engine, meta, records, tenders
from .names import PERSON_TRADE, _JUNK, _plain

PRIVATE = ROOT / "data" / "build" / "private" / "vendor_names.csv"


def words(text: str) -> list[str]:
    return PERSON_TRADE.sub(" ", _JUNK.sub(" ", _plain(text))).split()


def individual_names() -> set[tuple[str, ...]]:
    with PRIVATE.open(encoding="utf-8", newline="") as f:
        names = {tuple(words(r["raw_spelling"])) for r in csv.DictReader(f) if r["label"].startswith("Individual contractor")}
    return {n for n in names if len(n) >= 2 and sum(len(w) for w in n) >= 8}


def privacy_hits(conn) -> list[tuple[str, str, str]]:
    names = individual_names()
    sizes = sorted({len(n) for n in names})
    hits = []
    for table in meta.sorted_tables:
        if table.name == "sources":
            continue
        for column in (c for c in table.columns if isinstance(c.type, (Text, String))):
            if column.name in ("id", "tender_id", "vendor_id", "winner_id", "tender_ref", "ocid", "file", "bid_number"):
                continue
            for (value,) in conn.execute(select(column).where(column.is_not(None)).distinct()):
                if "@" in value and _EMAIL.search(value):
                    hits.append((f"{table.name}.{column.name}", "email", value[:80]))
                if column.name in ("title", "label", "spelling", "buyer") and _PHONE.search(value):
                    hits.append((f"{table.name}.{column.name}", "phone", value[:80]))
                ws = words(_INSTITUTION.sub(" ", value))   # institutions named after public figures are allowed
                for n in sizes:
                    for i in range(len(ws) - n + 1):
                        if tuple(ws[i:i + n]) in names:
                            hits.append((f"{table.name}.{column.name}", " ".join(ws[i:i + n]), value[:160]))
    return hits


def main() -> int:
    with engine().connect() as conn:
        hits = privacy_hits(conn)
        orphans = conn.scalar(select(func.count()).select_from(tenders).where(~tenders.c.id.in_(select(records.c.tender_id))))
        loose = sum(conn.scalar(select(func.count()).select_from(t).where(~t.c.tender_id.in_(select(tenders.c.id)))) for t in (awards, bids))
    by_place: dict[str, int] = {}
    for place, *_ in hits:
        by_place[place] = by_place.get(place, 0) + 1
    print(f"individual names checked: {len(individual_names()):,}; possible leaks: {len(hits)} {by_place}")
    print(f"tenders without a source record: {orphans}; awards or bids without a tender: {loose}")
    if "--show" in sys.argv:
        for h in hits[:60]:
            print("  ", *h, sep=" | ")
    return 1 if hits or orphans or loose else 0


if __name__ == "__main__":
    sys.exit(main())
