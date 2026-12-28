import re
from html import unescape

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from api import app, engine
from pipeline import db, verify, brief

client = TestClient(app)
pytestmark = pytest.mark.skipif(not db.DEFAULT.exists(),reason="Import public data first")
BASE = "/api/tenders/AS-2022_DoWR_24682_3"


def test_brief():
    page = client.get(BASE+"/brief?download=true")
    assert page.status_code == 200
    assert "attachment" in page.headers["content-disposition"]
    assert "default-src 'none'" in page.headers["content-security-policy"]
    for part in ("2 triggered", "2022_DoWR_24682_3", "ocds-kjhdrl-", "Bid Submission Start Date",
                 "final_2022_DoWR_24682_3.csv", "30297", "5 days", "Under 15 days",brief.DISCLAIMER):
        assert part in page.text
    changed = client.get(BASE+"/brief?days=5")
    assert "Under 5 days" in changed.text and "1 triggered" in changed.text
    assert client.get("/api/tenders/unknown/brief").status_code == 404
    data = client.get(BASE).json()
    data["title"] = "<script>alert(1)</script>"
    assert "<script" not in brief.brief(data,True)


def test_draft():
    original = client.get(BASE+"/draft").json()["text"]
    assert "submission schedule" in original and "bid receipt register" in original
    assert "submission schedule" not in client.get(BASE+"/draft?days=5").json()["text"]
    assert client.post(BASE+"/draft",json={}).status_code == 405
    missing = client.get("/api/tenders/AS-2020_DCA_18748_75/brief").text
    assert "Not enough data to check" in missing


def test_network():
    edge = client.get("/api/network").json()["links"][0]
    assert len(edge["ids"]) == len(set(edge["ids"])) >= 2
    assert edge["a"] != edge["b"]
    with engine.connect() as conn:
        b = db.bids.c
        for v in (edge["a"],edge["b"]):
            assert set(edge["ids"]) <= set(conn.scalars(select(b.tender_id).where(b.vendor_id==v)))
    assert client.get("/api/network?minimum=1").status_code == 422
    assert client.get("/api/network?q=nonexistentfixture").json()["total"] == 0


def privacy_values(value):
    if isinstance(value, dict):
        for key, child in value.items():
            # Ten-digit award totals can resemble phone numbers. Never skip text fields.
            if key in {"amount","total"} and isinstance(child, (int,float)):
                continue
            yield from privacy_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from privacy_values(child)
    else:
        yield str(value)


def test_export_privacy():
    names=verify.individual_names()
    for path in (BASE+"/brief", BASE+"/draft", "/api/tenders/HP-2018_PWD_22672_1/brief",
                 "/api/network", "/api/entities", "/api/review"):
        response=client.get(path)
        assert response.status_code==200
        if "application/json" in response.headers["content-type"]:
            text=" | ".join(privacy_values(response.json()))
        else:
            text=unescape(re.sub("<[^>]*>"," ",response.text))
        assert not verify._EMAIL.search(text)
        assert not verify._PHONE.search(text)
        tokens=verify.words(verify._INSTITUTION.sub(" ",text))
        for n in {len(name) for name in names}:
            assert not any(tuple(tokens[i:i+n]) in names for i in range(len(tokens)-n+1))
