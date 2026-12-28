import pytest
from api import app
from fastapi.testclient import TestClient
from pipeline import db, amendments, prices

client = TestClient(app)


def test_distinct_rows():
    assert amendments.references(b"Title\nNothing\n") is None
    assert amendments.references(b"Corrigendum Title,Corrigendum Type\nA,x\n a ,x\nA,y\n") == [[2,3],[4]]


def test_price_peers():
    rows = [dict(ref=str(i), single_item=True, item="fixture", spec="A", unit="box",
                 region="test", year=2020, tax="included", currency="INR", quantity=2, l1=amount)
            for i,amount in enumerate([100,100,100,100,100,300])]
    assert prices.assess(rows[1:])[-1]["status"] == "not_enough_data"
    last = prices.assess(rows)[-1]
    assert last["status"] == "triggered" and last["fence"] == 50
    assert last["ref"] not in last["peers"]
    for changes in (dict(single_item=False),dict(quantity=20),dict(unit="each"),dict(l1=0),dict(year=2021)):
        assert prices.assess([{**rows[0],**changes},*rows[1:]])[-1]["status"] == "not_enough_data"
    with pytest.raises(ValueError):
        prices.assess(rows + rows)


@pytest.mark.skipif(not db.DEFAULT.exists(),reason="Import snapshot first")
def test_phase3_routes():
    for path in ("entities","entities?kind=buyer","review","prices","prices?excluded=true"):
        data=client.get("/api/"+path).json()
        assert data["total"] > 0
    prices_data=client.get("/api/prices").json()
    assert prices_data["comparison"][0]["n"]>0
    for i in range(3,6):
        item=client.get(f"/api/tenders?flag={i}&size=1").json()["items"][0]
        receipt=client.get("/api/tenders/"+item["id"]+"/flags").json()[i]
        assert receipt["status"]=="triggered"
    assert client.get("/api/tenders/AS-2020_APGC_17025_1").json()["corrigenda"]==5
