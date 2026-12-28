import pytest

from pipeline.checks import CLEAR, NO_DATA, TRIGGERED, award_over_estimate, concentration, corrigendum_churn, others_disqualified, short_window, single_bid, upper_fence

BASE = {"window_days": 20, "cancelled": False, "method": "open", "method_raw": "Open", "bidders": 3, "bidders_basis": "bidder_list", "stage": "AOC",
        "bids_rejected": 0, "award_basis": "single", "corrigenda": 0, "award_amount": 100.0, "estimate": 100.0}
t = lambda **k: {**BASE, **k}


@pytest.mark.parametrize("days,want", [(14, TRIGGERED), (15, CLEAR), (16, CLEAR), (0, TRIGGERED), (None, NO_DATA)])
def test_short_window(days, want):
    assert short_window(t(window_days=days))[0] == want


@pytest.mark.parametrize("change,want", [({"bidders": 1}, TRIGGERED), ({"bidders": 2}, CLEAR), ({"bidders": 1, "cancelled": True}, NO_DATA), ({"bidders": 1, "method": "direct"}, NO_DATA),
    ({"bidders": 1, "bidders_basis": "not_final"}, NO_DATA), ({"bidders": None, "bidders_basis": "zero_stated"}, NO_DATA), ({"bidders": None, "bidders_basis": None}, NO_DATA)])
def test_single_bid(change, want):
    assert single_bid(t(**change))[0] == want


@pytest.mark.parametrize("change,want", [({"bids_rejected": 2}, TRIGGERED), ({"bids_rejected": 1}, CLEAR), ({"bidders": 1}, NO_DATA), ({"bids_rejected": None}, NO_DATA), ({"award_basis": "none", "bids_rejected": 2}, NO_DATA)])
def test_others_disqualified(change, want):
    assert others_disqualified(t(**change))[0] == want


@pytest.mark.parametrize("n,want", [(2, CLEAR), (3, TRIGGERED), (None, NO_DATA)])
def test_corrigenda(n, want):
    assert corrigendum_churn(t(corrigenda=n))[0] == want


def test_price_fence_needs_enough_peers():
    assert upper_fence([1.0] * 19) is None
    fence = upper_fence([0.9, 1.0, 1.1, 1.2] * 10)
    assert award_over_estimate(t(award_amount=300.0), fence)[0] == TRIGGERED
    assert award_over_estimate(t(), fence)[0] == CLEAR
    assert award_over_estimate(t(estimate=None), fence)[0] == NO_DATA
    assert award_over_estimate(t(estimate=1.0), fence)[0] == NO_DATA      # placeholder estimate


def award(vendor, amount, buyer="B", year="2021-22"):
    return {"state": "S", "buyer": buyer, "fiscal_year": year, "vendor_id": vendor, "amount": amount, "is_winner": True, "currency": "INR"}


def test_concentration_needs_five_awards_and_more_than_half():
    key = ("S", "B", "2021-22")
    assert concentration([award("a", 90)] * 4)[key]["answer"][0] == NO_DATA
    assert concentration([award("a", 100), award("b", 25), award("c", 25), award("d", 25), award("e", 25)])[key]["answer"][0] == CLEAR      # exactly 50%
    assert concentration([award("a", 101), award("b", 25), award("c", 25), award("d", 25), award("e", 25)])[key]["answer"][0] == TRIGGERED
