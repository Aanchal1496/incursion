import pytest
from fastapi.testclient import TestClient
from api import app
from pipeline import db

client = TestClient(app)


def test_benchmark():
    quotes = [dict(ref=str(i), buyer=str(i), item="paper", spec="75gsm", unit="ream",
                   region="X", year=2022, tax="included", quantity=10, l1=total,
                   url=f"https://example.org/{i}") for i, total in enumerate([90,95,100,105,110,200])]
    def compare():
        return client.post("/api/benchmark", json=quotes)
    last = compare().json()[-1]
    assert last["median"] == 10 and last["status"] == "triggered"
    quotes[0]["unit"] = "box"
    assert compare().json()[-1]["status"] == "not_enough_data"
    quotes[0]["unit"] = "ream"
    for q in quotes:
        q["buyer"] = "same"
    assert "median" not in compare().json()[-1]
    quotes[0]["ref"] = "1"
    assert compare().status_code == 422
    quotes[0].update(ref="0", url="javascript:bad")
    assert compare().status_code == 422


@pytest.mark.skipif(not db.DEFAULT.exists(), reason="Import public data first")
def test_investigation():
    results = client.get("/api/tenders?above=50000000&state=Assam&flag=1").json()
    assert results["items"] and all(x["inr"] > 50000000 and 1 in x["flags"] for x in results["items"])
    for edge in client.get("/api/network").json()["links"]:
        ids = [r["id"] for b in edge["buyers"] for r in b["records"]]
        assert sorted(ids) == sorted(edge["ids"])
