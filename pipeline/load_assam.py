"""Assam: three public files describing the same tenders.

1. Raw scraped files (one CSV per tender, inside a zip). Main source: exact dates, bidders, awards.
2. OCDS registry file 131 (nested JSON). Adds the OCID, stage and stated bidder count for 2016-2022.
3. Processed CSV v2. Used only to fill gaps and to show what its corrupted batch looks like after repair.

The raw files also hold officials' names and contact details. Only the columns named here are ever read.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import re
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from .clean import People, blank, fiscal_year, parse_amount, parse_count, parse_date, redact, text, whole_days
from .names import people

RAW_SRC, REG_SRC, CSV_SRC = "assam_raw", "assam_ocds", "assam_processed"
SINGLE = {
    "ref": "Tender ID", "title": "Title", "work": "Work Description", "estimate": "Tender Value in ₹", "product_category": "Product Category",
    "contract_type": "Form of contract", "method": "Tender Type", "category": "Tender Category", "buyer": "Organisation Chain",
    "published": "Publish Date", "bid_start": "Bid Submission Start Date", "bid_end": "Bid Submission End Date", "bid_opening": "Bid Opening Date",
    "contract_date": "Contract Date :", "contract_value": "Contract Value :",
}
# Bids are opened before evaluation starts, so counts are final only from these stages on.
FINAL_STAGES = {"AOC", "Technical Evaluation", "Financial Bid Opening", "Financial Evaluation", "Evaluation"}
CLOSED = {"Cancelled", "Retender"}
# Knocked out before prices were compared. 'Rejected-Finance' and 'Rejected-AOC' usually just mean another bid won.
DISQUALIFIED = ("Rejected-Technical", "Not Admitted")


def _before(header: list[str], marker: str, wanted: str) -> int | None:
    """Tables were glued side by side, so names repeat. Find the wanted column just before a table's own marker column."""
    if marker not in header:
        return None
    for i in range(header.index(marker) - 1, -1, -1):
        if re.fullmatch(re.escape(wanted) + r"(\.\d+)?", header[i]):
            return i
    return None


def _id(value: str) -> str:
    return re.sub(r"\.0$", "", value.strip())


def parse_file(name: str, data: bytes) -> dict | None:
    """Read one tender file into plain values. Cells keep their raw text; nothing outside the allowed columns is read."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig", "replace"))))
    if len(rows) < 2:
        return None
    header, body = rows[0], rows[1:]
    cell = lambda r, i: r[i] if i is not None and i < len(r) else ""
    out: dict = {"file": name}
    for key, column in SINGLE.items():
        i = header.index(column) if column in header else None
        out[key] = next((cell(r, i) for r in body if cell(r, i).strip()), None) if i is not None else None

    number, bidder = _before(header, "Submitted Date", "Bid Number"), _before(header, "Submitted Date", "Bidder Name")
    status = next((i for i in range(header.index("Submitted Date"), len(header)) if re.fullmatch(r"Status(\.\d+)?", header[i])), None) if "Submitted Date" in header else None
    seen: dict[str, dict] = {}
    for r in body:
        if number is not None and not blank(cell(r, number)):
            seen.setdefault(_id(cell(r, number)), {"bid_number": _id(cell(r, number)), "vendor_raw": text(cell(r, bidder)), "status": text(cell(r, status))})
    out["bids"] = list(seen.values())
    out["bid_column"] = header[number] if number is not None else None

    value, a_number, a_bidder = header.index("Awarded Value") if "Awarded Value" in header else None, _before(header, "Awarded Value", "Bid Number"), _before(header, "Awarded Value", "Bidder Name")
    currency = header.index("Awarded Currency") if "Awarded Currency" in header else None
    out["awards"] = [{"bid_number": _id(cell(r, a_number)), "vendor_raw": text(cell(r, a_bidder)), "currency": text(cell(r, currency)), "raw": cell(r, value).strip()}
                     for r in body if value is not None and not (blank(cell(r, value)) and blank(cell(r, a_bidder)))]

    c = header.index("Corrigendum Title") if "Corrigendum Title" in header else None
    out["corrigenda"] = sum(not blank(cell(r, c)) for r in body) if c is not None else 0
    out["closed"] = next((w for w in ("Cancelled", "Retender") if any(f"has been {w}" in h for h in header)), None)
    return out


_ZIP: zipfile.ZipFile | None = None


def _open(path: str) -> None:
    global _ZIP   # each worker opens the archive once: listing its 97,000 entries is the slow part
    _ZIP = zipfile.ZipFile(path)


def _worker(names: list[str]) -> list[dict]:
    return [p for p in (parse_file(n, _ZIP.read(n)) for n in names) if p]


def read_zip(path: Path) -> tuple[dict[str, dict], dict]:
    """Parse every tender file once. The archive holds a second, nested copy of some files, which is skipped."""
    unique: dict[str, str] = {}
    listed = 0
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            base = n.rsplit("/", 1)[-1]
            if not base.endswith(".csv") or base.startswith("._") or "__MACOSX" in n:
                continue
            listed += 1
            if base not in unique or len(n) < len(unique[base]):
                unique[base] = n
    names = sorted(unique.values())
    workers = max(1, min(8, (os.cpu_count() or 2) - 2))
    jobs = [names[i::workers * 4] for i in range(workers * 4)]
    parsed: list[dict] = []
    with ProcessPoolExecutor(workers, initializer=_open, initargs=(str(path),)) as pool:
        for part in pool.map(_worker, jobs):
            parsed += part
    by_ref: dict[str, dict] = {}
    repeated = 0
    for p in sorted(parsed, key=lambda p: ("final_" not in p["file"], p["file"])):   # newer 'final_' files win
        ref = text(p["ref"])
        if not ref:
            continue
        if ref in by_ref:
            repeated += 1
        else:
            by_ref[ref] = p
    return by_ref, {"csv_entries": listed, "unique_files": len(names), "nested_copies_skipped": listed - len(names), "unreadable": len(names) - len(parsed), "same_tender_twice": repeated}


def clean_titles(titles: dict[str, str | None], known: People) -> dict[str, str | None]:
    """Removing personal details is the slowest step, so it runs on several cores."""
    refs = list(titles)
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 2))) as pool:
        done = pool.map(partial(redact, people=known), [text(titles[r]) for r in refs], chunksize=1500)
        return dict(zip(refs, done))


def award_view(p: dict) -> tuple[list[dict], str]:
    rows = []
    for i, a in enumerate(p["awards"]):
        amount, _ = parse_amount(a["raw"])
        rows.append({"position": i, "vendor_raw": a["vendor_raw"], "currency": a["currency"], "amount": amount, "path": f"Awarded Value, row {i + 1}", "is_winner": bool(amount), "bid_number": a["bid_number"]})
    paid = [r for r in rows if r["amount"]]
    if not rows:
        return rows, "none"
    if not paid:
        return rows, "no_amount"
    return rows, "single" if len(paid) == 1 else "several_awards"


def load(raw: Path, method_map: dict[str, str]) -> tuple[list[dict], list[dict], dict]:
    files, stats = read_zip(raw / "assam_raw" / "raw_data_fy_2016_2022.zip")
    zip_name = "raw_data_fy_2016_2022.zip"
    registry: dict[str, tuple[int, dict]] = {}
    with gzip.open(raw / "assam_ocds" / "full.jsonl.gz", "rt", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            r = json.loads(line)
            registry[r["tender"]["id"]] = (n, r)
    processed: dict[str, list[tuple[int, list[str]]]] = defaultdict(list)
    csv_name = "ocds_mapped_data_fiscal_year_2016_2022_v2.csv"
    with (raw / "assam_processed" / csv_name).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            processed[row[5]].append((reader.line_num, row))
    known = people([b["vendor_raw"] for p in files.values() for b in p["bids"] + p["awards"]], [p["title"] for p in files.values()])

    tenders, changes = [], []
    counts: dict[str, int] = defaultdict(int)
    for ref in sorted(files.keys() | registry.keys() | processed.keys()):
        tid, p = "AS-" + ref, files.get(ref)
        line, reg = registry.get(ref, (None, None))
        rows = processed.get(ref) or []
        ev: dict[str, list] = {}
        recs = []

        def note(field: str, before: object, after: object, rule: str, reason: str, source: str = CSV_SRC) -> None:
            changes.append({"tender_id": tid, "source": source, "field": field, "raw": None if before is None else str(before), "clean": None if after is None else str(after), "rule": rule, "reason": reason})

        if p:
            recs.append({"source": RAW_SRC, "file": f"{zip_name}/{p['file']}", "line": None})
            get = lambda k: p.get(k)
            for k in ("published", "bid_start", "bid_end", "bid_opening", "estimate", "method"):
                ev[k] = [SINGLE[k], p[k], RAW_SRC]
            title, buyer_raw, category, product, contract = text(p["title"]) or text(p["work"]), p["buyer"], p["category"], p["product_category"], p["contract_type"]
            method_raw, estimate_raw = p["method"], p["estimate"]
            published, start, end, opening = (parse_date(p[k])[0] for k in ("published", "bid_start", "bid_end", "bid_opening"))
            for k in ("published", "bid_start", "bid_end"):
                problem = parse_date(p[k])[1]
                if problem and problem != "missing":
                    note(k, p[k], None, "bad_date", problem, RAW_SRC)
            if start and end and end < start:
                note("window_days", f"{p['bid_start']} to {p['bid_end']}", None, "reversed_dates", "submission ends before it starts", RAW_SRC)
        elif reg:
            t = reg["tender"]
            title, buyer_raw, category, product, contract = t.get("title"), reg["buyer"]["name"], t.get("mainProcurementCategory"), (reg.get("tenderclassification") or {}).get("description"), t.get("contractType")
            method_raw, estimate_raw = t.get("procurementMethod"), (t.get("value") or {}).get("amount")
            published, opening, start, end = parse_date(t.get("datePublished"))[0], parse_date((t.get("bidOpening") or {}).get("date"))[0], None, None
            ev = {"published": ["/tender/datePublished", t.get("datePublished"), REG_SRC], "bid_opening": ["/tender/bidOpening/date", (t.get("bidOpening") or {}).get("date"), REG_SRC],
                  "estimate": ["/tender/value/amount", estimate_raw, REG_SRC], "method": ["/tender/procurementMethod", method_raw, REG_SRC]}
        else:
            x = rows[0][1]
            title, buyer_raw, category, product, contract, method_raw, estimate_raw = x[7], x[32], x[8], x[11], x[10], x[9], x[15]
            good = bool(x[24].strip())
            published, opening, start, end = parse_date(x[16])[0] if good else None, parse_date(x[27])[0], None, None
            ev = {"estimate": ["tender/value/amount", x[15], CSV_SRC], "method": ["tender/procurementMethod", x[9], CSV_SRC]}
        if reg:
            recs.append({"source": REG_SRC, "file": "full.jsonl.gz", "line": line})
        recs += [{"source": CSV_SRC, "file": csv_name, "line": n} for n, _ in rows]

        stage = text(reg["tender"].get("stage")) if reg else None
        good_row = next((x for _, x in rows if x[24].strip()), None)
        stage = stage or (text(good_row[25]) if good_row else None)
        awards, basis = award_view(p) if p else ([], "none")
        bids = p["bids"] if p else []
        closed = (p or {}).get("closed") or (stage if stage in CLOSED else None)
        if awards and any(a["is_winner"] for a in awards):
            stage = "AOC"
        winners = {a["bid_number"] for a in awards if a["is_winner"]}
        for b in bids:
            b["is_winner"] = b["bid_number"] in winners

        # Bidder count: the bidder list if there is one, otherwise the count stated in the registry or in clean CSV rows.
        stated, where = None, None
        if reg:
            stated, where = parse_count(reg["tender"].get("numberOfTenderers")), ["/tender/numberOfTenderers", reg["tender"].get("numberOfTenderers"), REG_SRC]
        if stated is None and good_row:
            stated, where = parse_count(good_row[26]), ["tender/numberOfTenderers", good_row[26], CSV_SRC]
        if bids:
            bidders, count_basis = len(bids), "bidder_list"
            ev["bidders"] = [f"{p['bid_column']} (distinct values)", ", ".join(b["bid_number"] for b in bids), RAW_SRC]
        elif stated:
            bidders, count_basis = stated, "stated_count" if stage in FINAL_STAGES else "not_final"
            ev["bidders"] = where
        else:
            bidders, count_basis = None, "zero_stated" if stated == 0 else None
            if where:
                ev["bidders"] = where

        # Show what the corrupted batch of the processed CSV said, next to the rebuilt value.
        if rows and good_row is None:
            x = rows[0][1]
            counts["corrupted_rows_seen"] += 1
            csv_count = parse_count(x[26])
            if csv_count is not None and csv_count != bidders:
                note("bidders", csv_count, bidders, "bid_count_rebuilt" if bidders else "bid_count_rejected", "the processed CSV pasted this count from another tender" if bidders else "count in the processed CSV is unreliable and the raw file has no bidder list")
            elif csv_count is None and bidders:
                note("bidders", None, bidders, "bid_count_recovered", "blank in the processed CSV, counted from the raw bidder list")
            csv_published = parse_date(x[16])[0]
            if published and csv_published != published:
                note("published_at", x[16] or None, p["published"] if p else None, "publish_date_rebuilt", "the processed CSV held another date, usually a corrigendum's" if csv_published else "blank in the processed CSV")

        ocid = reg["ocid"] if reg else rows[0][1][0] if rows else None
        if ocid and not ocid.startswith("ocds-"):
            note("ocid", ocid, f"ocds-kjhdrl-{ref}", "ocid_reordered", "prefix and tender ID were in the wrong order")
            ocid = f"ocds-kjhdrl-{ref}"
        ev["buyer"] = ["Organisation Chain", buyer_raw, RAW_SRC] if p else ["/buyer/name", buyer_raw, REG_SRC] if reg else ["buyer/name", buyer_raw, CSV_SRC]
        chain = [c for c in (text(c) for c in (buyer_raw or "").split("||")) if c]
        awarded_on = parse_date(p["contract_date"])[0] if p else None
        if p and p["contract_date"]:
            ev["award_date"] = [SINGLE["contract_date"], p["contract_date"], RAW_SRC]
        paid = [a for a in awards if a["is_winner"]]
        if paid:
            ev["award_amount"] = ["Awarded Value", ", ".join(p["awards"][a["position"]]["raw"] for a in paid), RAW_SRC]
        tenders.append({
            "id": tid, "state": "Assam", "tender_ref": ref, "ocid": ocid, "title": title, "category": (text(category) or "").lower() or None,
            "product_category": text(product), "contract_type": text(contract), "method_raw": text(method_raw), "method": method_map.get((text(method_raw) or "").lower()),
            "department": chain[0] if chain else None, "buyer": chain[-1] if chain else None, "published_at": published, "bid_start": start, "bid_end": end, "bid_opening": opening,
            "awarded_at": awarded_on, "estimate": parse_amount(estimate_raw)[0], "bidders": bidders, "bidders_basis": count_basis,
            "bids_rejected": sum((b["status"] or "").startswith(DISQUALIFIED) for b in bids) if bids else None,
            "stage": closed or stage, "cancelled": bool(closed), "window_days": whole_days(start, end), "award_basis": basis,
            "fiscal_year": fiscal_year(awarded_on or published), "corrigenda": p["corrigenda"] if p else None, "evidence": ev, "awards": awards, "bids": bids, "records": recs,
            "area": chain[0] if chain else ""})
    cleaned = clean_titles({t["id"]: t["title"] for t in tenders}, known)
    for t in tenders:
        t["title"] = cleaned[t["id"]]
    stats |= {"tenders_in_raw_files": len(files), "tenders_in_registry": len(registry), "tenders_in_processed_csv": len(processed), **counts}
    return tenders, changes, stats
