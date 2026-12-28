"""Benchmark only reviewed, single-item GeM L1 totals. Never infer award prices."""
from datetime import datetime
import json
from statistics import quantiles
from .checks import LIMITS, NO_DATA, CLEAR, TRIGGERED
from .db import ROOT

GROUP = ("item","spec","unit","region","year","tax")
LIMIT = LIMITS["unit_price"]


def assess(records):
    output = []
    for r in records:
        row = {k:r.get(k) for k in ("ref","url","captured","quantity","start","end","bidders","l1",*GROUP)}
        row.update(status=NO_DATA, peers=[])
        output.append(row)
        if not r.get("single_item"):
            row["reason"] = "Mixed or unverified equipment basket. No single comparable unit."
        elif not all(r.get(k) for k in GROUP) or r.get("currency") != "INR":
            row["reason"] = "Missing comparison fields or non-INR quote"
        elif not r.get("l1") or not r.get("quantity") or min(r["l1"],r["quantity"]) <= 0:
            row["reason"] = "Missing positive quantity or L1 total"
        else:
            row["price"] = r["l1"] / r["quantity"]
    if len({r["ref"] for r in output}) != len(output):
        raise ValueError("Each GeM bid must have a unique reference")
    for row in output:
        if "price" not in row:
            continue
        factor = LIMIT["quantity_factor"]
        peers = [p for p in output if "price" in p and p["ref"]!=row["ref"]
                 and all(row[k]==p[k] for k in GROUP)
                 and 1/factor <= p["quantity"]/row["quantity"] <= factor]
        row["peers"] = [p["ref"] for p in peers]
        if len(peers) < LIMIT["min_peers"]:
            row["reason"] = "Too few independent comparable bids"
            continue
        lo, mid, hi = quantiles([p["price"] for p in peers],n=4,method="inclusive")
        fence = hi + LIMIT["iqr_multiplier"]*(hi-lo)
        row.update(q1=lo,median=mid,q3=hi,fence=fence,status=TRIGGERED if row["price"]>fence else CLEAR,
                   reason="L1 total ÷ quantity compared with peer upper fence")
    return output


def report():
    rows = assess(json.loads((ROOT/"config/gem.json").read_text(encoding="utf8")))
    for r in rows:
        if r["start"] and r["end"]:
            r["days"] = (datetime.fromisoformat(r["end"])-datetime.fromisoformat(r["start"])).days
    return rows
