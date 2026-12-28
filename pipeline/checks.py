"""Red-flag checks. Each returns one of three answers with the reason, using stored measurements and current thresholds."""
from __future__ import annotations

import json
from collections import defaultdict
from statistics import quantiles

from .db import ROOT

TRIGGERED, CLEAR, NO_DATA = "triggered", "not_triggered", "not_enough_data"
LIMITS = json.loads((ROOT / "config" / "thresholds.json").read_text(encoding="utf-8"))
COMPETITIVE = set(json.loads((ROOT / "config" / "methods.json").read_text(encoding="utf-8"))["competitive"])
Answer = tuple[str, str]


def _state(hit: bool, reason: str) -> Answer:
    return (TRIGGERED if hit else CLEAR), reason


def short_window(t: dict, limits: dict = LIMITS) -> Answer:
    """Cardinal R003: bid submission period shorter than the threshold, in completed days."""
    if t["window_days"] is None:
        return NO_DATA, "no usable bid submission start and end dates"
    return _state(t["window_days"] < limits["short_window"]["days_below"], f"{t['window_days']} days")


def single_bid(t: dict, limits: dict = LIMITS) -> Answer:
    """Cardinal R018: one bidder in an open or selective procedure that was not cancelled."""
    if t["cancelled"]:
        return NO_DATA, "tender was cancelled or re-tendered"
    if t["method"] not in COMPETITIVE:
        return NO_DATA, f"method '{t['method_raw'] or 'not stated'}' is not an open or selective procedure"
    if t["bidders_basis"] == "not_final":
        return NO_DATA, f"bidder count is not final at stage '{t['stage'] or 'not stated'}'"
    if t["bidders_basis"] == "zero_stated":
        return NO_DATA, "source states 0 bidders, which can mean none yet or not recorded"
    if t["bidders"] is None:
        return NO_DATA, "no bidder count in the source"
    return _state(t["bidders"] == limits["single_bid"]["bidders_equal"], f"{t['bidders']} bidder(s)")


def others_disqualified(t: dict, limits: dict = LIMITS) -> Answer:
    """Based on Cardinal R035: every bid except the winner's was disqualified (here: rejected or not admitted before prices were compared)."""
    if t["bids_rejected"] is None:
        return NO_DATA, "no bidder list in the source"
    if t["award_basis"] not in ("single", "several_awards"):
        return NO_DATA, "no award recorded"
    if t["bidders"] < limits["others_disqualified"]["min_bidders"]:
        return NO_DATA, "only one bid was received"
    return _state(t["bids_rejected"] == t["bidders"] - 1 and t["award_basis"] == "single", f"{t['bids_rejected']} of {t['bidders'] - 1} other bids knocked out before prices were compared")


def corrigendum_churn(t: dict, limits: dict = LIMITS) -> Answer:
    if t["corrigenda"] is None:
        return NO_DATA, "no corrigendum list in the source"
    return _state(t["corrigenda"] >= limits["corrigenda"]["at_least"], f"{t['corrigenda']} corrigenda")


def upper_fence(values: list[float], limits: dict = LIMITS) -> float | None:
    if len(values) < limits["award_over_estimate"]["min_peers"]:
        return None
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return q3 + limits["award_over_estimate"]["iqr_multiplier"] * (q3 - q1)


def award_ratio(t: dict) -> float | None:
    return t["award_amount"] / t["estimate"] if t["award_amount"] and t["estimate"] else None


def award_over_estimate(t: dict, fence: float | None, limits: dict = LIMITS) -> Answer:
    """Our rule: award divided by estimate is above Q3 + 1.5 x IQR for that state."""
    ratio = award_ratio(t)
    if ratio is None:
        return NO_DATA, "award amount not identifiable" if not t["award_amount"] else "no estimate in the source"
    if ratio > limits["award_over_estimate"]["placeholder_above"]:
        return NO_DATA, "estimate looks like a placeholder, far below the award"
    if fence is None:
        return NO_DATA, "too few comparable tenders"
    return _state(ratio > fence, f"award is {ratio:.2f} times the estimate; cutoff {fence:.2f}")


def concentration(award_rows: list[dict], limits: dict = LIMITS) -> dict[tuple, dict]:
    """Share of a buyer's awarded value going to each vendor in one financial year. Keys: (state, buyer, year)."""
    groups: dict[tuple, dict] = defaultdict(lambda: {"awards": 0, "total": 0.0, "vendors": defaultdict(float)})
    for a in award_rows:
        if a["is_winner"] and a["amount"] and a["vendor_id"] and a["buyer"] and a["fiscal_year"] and (a["currency"] or "INR") == "INR":
            g = groups[(a["state"], a["buyer"], a["fiscal_year"])]
            g["awards"] += 1
            g["total"] += a["amount"]
            g["vendors"][a["vendor_id"]] += a["amount"]
    for g in groups.values():
        g["vendor_id"], top = max(g["vendors"].items(), key=lambda kv: (kv[1], kv[0]))
        g["share"] = top / g["total"]
        g["answer"] = _state(g["share"] > limits["concentration"]["share_above"], f"{g['share']:.0%} of awarded value") if g["awards"] >= limits["concentration"]["min_awards"] \
            else (NO_DATA, f"only {g['awards']} award(s) by this buyer in the year")
    return dict(groups)
