from pipeline.load_assam import award_view, parse_file

HEAD = "Tender ID,Publish Date,Bid Submission Start Date,Bid Submission End Date,Updated By :,S.No,Bid Number,Bidder Name,Awarded Currency,Awarded Value,S.No.1,Bid Number.1,Bidder Name.1,Submitted Date,Status"
ROWS = ['T_1,06-Apr-2022 06:00 PM,06-Apr-2022 06:00 PM,12-Apr-2022 02:00 PM,Officer Name,1.0,150.0,Example Works Ltd,INR,"7,49,999.50",1,150,Example Works Ltd,x,Accepted-AOC',
        ",,,,,,,,,,2,151,Second Works Ltd,x,Rejected-Technical", ",,,,,,,,,,3,152.0,Third Works Ltd,x,Rejected-AOC", ",,,,,,,,,,3,152,Third Works Ltd,x,Rejected-AOC"]


def test_bidders_come_from_the_bid_table_not_the_award_table():
    p = parse_file("final_T_1.csv", "\n".join([HEAD, *ROWS]).encode())
    assert [b["bid_number"] for b in p["bids"]] == ["150", "151", "152"]
    assert p["bid_column"] == "Bid Number.1"
    assert len(p["awards"]) == 1 and award_view(p)[0][0]["amount"] == 749999.5


def test_order_of_glued_tables_does_not_matter():
    head = "Tender ID,Bid Number,Bidder Name,Submitted Date,Status,Bid Number.1,Bidder Name.1,Awarded Currency,Awarded Value"
    p = parse_file("a.csv", "\n".join([head, "T_2,1,A Works,x,Accepted-AOC,1,A Works,INR,100", ",2,B Works,x,Rejected-Finance,,,,"]).encode())
    assert len(p["bids"]) == 2 and p["awards"][0]["bid_number"] == "1"


def test_officials_names_are_never_read():
    assert "Officer Name" not in str(parse_file("final_T_1.csv", "\n".join([HEAD, *ROWS]).encode()))


def test_cancelled_marker_and_missing_tables():
    p = parse_file("b.csv", b"Tender ID,This tender has been Cancelled before technical bid opening summary\nT_3,x")
    assert p["closed"] == "Cancelled" and p["bids"] == [] and p["awards"] == [] and award_view(p)[1] == "none"
