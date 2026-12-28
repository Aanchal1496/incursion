"""Build the database from the raw files. Run: python -m pipeline.build"""
from __future__ import annotations

import csv
import json
import time
from collections import Counter
from pathlib import Path

from .clean import drop_full_names
from .db import ROOT, awards, bids, changes, engine, meta, records, sources, tenders, vendor_matches, vendor_spellings, vendors
from .load_assam import load as load_assam
from .load_himachal import load as load_himachal
from .names import Resolver, full_names

RAW = ROOT / "data" / "raw"
BUILD = ROOT / "data" / "build"
CODES = {"Himachal Pradesh": "HP", "Assam": "AS"}


def insert(conn, table, rows: list[dict], size: int = 5000) -> None:
    for i in range(0, len(rows), size):
        conn.execute(table.insert(), rows[i:i + size])


def resolve(state: str, items: list[dict], known: frozenset = frozenset()) -> tuple[Resolver, dict]:
    """Give every award and bid a vendor slot, then follow merges to the kept vendor."""
    resolver = Resolver(CODES[state])
    for t in items:
        for row in t["awards"] + t["bids"]:
            row["slot"] = resolver.add(row["vendor_raw"], t["area"]) if row.get("vendor_raw") else None
    resolver.hide_owner_names(known)
    moved = resolver.fuzzy_merge()
    for t in items:
        for row in t["awards"] + t["bids"]:
            slot = row["slot"]
            while slot in moved:
                slot = moved[slot]
            row["vendor_id"] = f"{CODES[state]}-V{resolver.vendors[slot].number:05d}" if slot else None
    return resolver, moved


def source_rows() -> list[dict]:
    info = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))
    manifest = json.loads((BUILD / "manifest.json").read_text(encoding="utf-8"))
    return [{"key": k, "title": s["title"], "page": s["page"], "url": s["url"], "file": s["path"], "licence": s["licence"], "origin": s["origin"],
             "bytes": manifest[k]["bytes"], "sha256": manifest[k]["sha256"], "downloaded_at": manifest[k]["downloaded_at"]} for k, s in info.items() if k in manifest]


def main() -> dict:
    t0 = time.time()
    methods = json.loads((ROOT / "config" / "methods.json").read_text(encoding="utf-8"))
    loaded, all_changes, stats = {}, [], {}
    loaded["Himachal Pradesh"], more, stats["himachal"] = load_himachal(RAW / "himachal_ocds" / "full.jsonl.gz", methods["himachal_ocds"]["map"])
    all_changes += more
    if (RAW / "assam_raw" / "raw_data_fy_2016_2022.zip").exists():
        loaded["Assam"], more, stats["assam"] = load_assam(RAW, methods["assam"]["map"])
        all_changes += more

    # A person may be a vendor in one state and be mentioned in the other, so names are pooled before the last pass.
    known = full_names([r["vendor_raw"] for items in loaded.values() for t in items for r in t["awards"] + t["bids"]])
    for items in loaded.values():
        for t in items:
            t["title"] = t["title"] and drop_full_names(t["title"], known)
    stats["seconds_reading"] = round(time.time() - t0, 1)
    db = engine()
    meta.drop_all(db)
    meta.create_all(db)
    private = BUILD / "private"
    private.mkdir(parents=True, exist_ok=True)
    with db.begin() as conn, (private / "vendor_names.csv").open("w", encoding="utf-8", newline="") as f:
        secret = csv.writer(f)
        secret.writerow(["vendor_id", "label", "raw_spelling", "uses"])
        insert(conn, sources, source_rows())
        for state, items in loaded.items():
            resolver, _ = resolve(state, items, known)
            vrows, srows = [], []
            for v in resolver.vendors.values():
                vid = f"{CODES[state]}-V{v.number:05d}"
                vrows.append({"id": vid, "state": state, "label": v.label, "is_organisation": v.organisation and not v.owner_named})
                for spelling, uses in sorted(v.spellings.items()):
                    secret.writerow([vid, v.label, spelling, uses])
                    if v.organisation and not v.owner_named:
                        srows.append({"vendor_id": vid, "spelling": spelling, "uses": uses})
            insert(conn, vendors, vrows)
            insert(conn, vendor_spellings, srows)
            insert(conn, vendor_matches, [{"state": state, "merged": True, **m} for m in resolver.merges] + [{"state": state, "merged": False, **m} for m in resolver.review])
            columns = {c.name for c in tenders.columns}
            trows, arows, brows, rrows = [], [], [], []
            for t in items:
                won = [a for a in t["awards"] if a["is_winner"]]
                winner = won[0] if len({a["vendor_id"] for a in won}) == 1 else None
                row = {k: v for k, v in t.items() if k in columns}
                row |= {"evidence": json.dumps(t["evidence"], ensure_ascii=False), "winner_id": winner and winner["vendor_id"],
                        "award_amount": sum(a["amount"] for a in won) or None, "bids_rejected": t.get("bids_rejected")}
                trows.append(row)
                arows += [{"tender_id": t["id"], **{k: a.get(k) for k in ("position", "vendor_id", "amount", "currency", "is_winner", "path")}} for a in t["awards"]]
                brows += [{"tender_id": t["id"], **{k: b.get(k) for k in ("bid_number", "vendor_id", "status", "is_winner")}} for b in t["bids"]]
                rrows += [{"tender_id": t["id"], **r} for r in t["records"]]
            for table, rows in ((tenders, trows), (awards, arows), (bids, brows), (records, rrows)):
                insert(conn, table, rows)
            stats[state] = {"tenders": len(trows), "awards": len(arows), "bids": len(brows), "vendors": len(vrows), "organisations": sum(v["is_organisation"] for v in vrows), "owner_named_firms": sum(v.owner_named for v in resolver.vendors.values()),
                            "raw_spellings": sum(len(v.spellings) for v in resolver.vendors.values()), "near_merges": len(resolver.merges), "for_review": len(resolver.review)}
        insert(conn, changes, all_changes)
    stats["changes"] = dict(Counter(c["rule"] for c in all_changes))
    stats["seconds"] = round(time.time() - t0, 1)
    (BUILD / "stats.json").write_text(json.dumps(stats, indent=2, default=str), encoding="utf-8")
    from .amendments import build as build_amendment_index
    build_amendment_index()
    return stats


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str))
