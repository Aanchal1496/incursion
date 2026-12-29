"""Integration tests for the documented public snapshot."""
import json
import pytest
from fastapi.testclient import TestClient
from api import app, engine
from pipeline import db, verify, trace

pytestmark = pytest.mark.skipif(not db.DEFAULT.exists(), reason="Import snapshots first")
client = TestClient(app)
DEMO = "AS-2022_DoWR_24682_3"
HP = "HP-2018_HIMUD_25303_1"


def get(path, **params):
    res = client.get("/api/" + path, params=params)
    assert res.status_code == 200, res.text[:200]
    return res.json()


def test_counts():
    overview = get("overview")
    assert overview["total"] == get("health")["tenders"] == 46608
    assert overview["rates"]["Himachal Pradesh"][1]["hit"] == 128
    assert overview["rates"]["Assam"][0]["hit"] == 24518
    assert len(get("vendors")) == 11506
    assert len(get("buyers")) == overview["buyers"]
    assert sum(get("data-quality")["records"].values()) == 116936


def test_overview_series_follow_screening_and_explorer():
    for filters in ({}, {"days": 5, "share": 95, "mapped": False}):
        data = get("overview", **filters)
        assert sum(data["years"].values()) == data["total"]
        assert sum(data["flagged_years"].values()) == data["flagged"]
        year = max(data["years"], key=data["years"].get)
        assert data["flagged_years"].get(year, 0) == get(
            "tenders", flag="any", fiscal_year=year, size=1, **filters
        )["total"]


def test_search_and_boundaries():
    assert get("tenders",q="2022_DoWR_24682_3", flag=0)["total"] == 1
    assert get("tenders",q="2022_DoWR_24682_3", days=5, flag=0)["total"] == 0
    assert get("tenders",q="2022_DoWR_24682_3", state="Himachal Pradesh")["total"] == 0
    assert get("tenders",size=1)["items"] != get("tenders",page=2,size=1)["items"]
    assert client.get("/api/tenders?page=0").status_code == 422
    assert client.get("/api/tenders/no-such-record").status_code == 404


def test_receipts_and_mapping():
    path = "tenders/" + HP
    d = get(path)
    assert d["receipts"][1]["status"] == "triggered"
    assert get(path+"/flags",mapped=False)[1]["status"] == "not_enough_data"
    assert get(path+"/timeline") == d["timeline"]
    assert get(path+"/evidence")["files"][0]["line"]
    top = get("tenders",flag=2,size=1)["items"][0]
    receipt = get("tenders/"+top["id"]+"/flags",share=100)[2]
    assert receipt["status"] == "not_triggered"
    assert len(receipt["members"]) >= 5


@pytest.mark.parametrize("tid",[DEMO, HP, "HP-2018_PWD_22672_1"])
def test_source_trace(tid):
    ok, result = trace.compare(tid)
    assert ok
    detail = get("tenders/"+tid)
    assert detail["window_days"] == result["raw"]["window_days"]
    assert detail["bidders"] == result["raw"]["bidders"]


def test_public_data():
    with engine.connect() as conn:
        assert not verify.privacy_hits(conn)
    names = verify.individual_names()
    sizes = {len(n) for n in names}
    def scan(obj):
        if isinstance(obj,dict):
            for v in obj.values():
                scan(v)
        elif isinstance(obj,list):
            for v in obj:
                scan(v)
        elif isinstance(obj,str):
            assert not verify._EMAIL.search(obj)
            words = verify.words(verify._INSTITUTION.sub(" ",obj))
            for n in sizes:
                assert not any(tuple(words[i:i+n]) in names for i in range(len(words)-n+1))
    for path in ("vendors","buyers","data-quality","tenders/"+DEMO,"tenders/"+HP):
        scan(get(path))
