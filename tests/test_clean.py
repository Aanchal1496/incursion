from datetime import datetime

import pytest

from pipeline.buyers import pwd_office
from pipeline.clean import People, fiscal_year, parse_amount, parse_count, parse_date, redact, whole_days
from pipeline.names import Resolver, is_organisation, key


@pytest.mark.parametrize("raw", ["2022-04-06T18:00:00Z", "2022-04-06 18:00:00", "06-04-2022 18:00", "06-Apr-2022 06:00 PM", "06-Apr-2022 6:00 PM "])
def test_every_source_date_layout_reads_the_same(raw):
    assert parse_date(raw) == (datetime(2022, 4, 6, 18), None)


@pytest.mark.parametrize("raw,problem", [("15-13-2021 10:00", "not a valid date"), ("31-Feb-2021", "not a valid date"), ("NA", "missing"), (None, "missing"), ("06-Apr-0202", "year out of range")])
def test_bad_dates_are_reported_not_guessed(raw, problem):
    assert parse_date(raw) == (None, problem)


@pytest.mark.parametrize("raw,want", [("7,49,99,615", 74999615.0), ("67499654.39", 67499654.39), (773315, 773315.0), ("0", None), ("", None), ("NA", None), ("abc", None), ("-5", None)])
def test_indian_amounts(raw, want):
    assert parse_amount(raw)[0] == want


@pytest.mark.parametrize("raw,want", [("3.0", 3), (0, 0), ("NA", None), ("", None), ("2.5", None)])
def test_counts_keep_zero_apart_from_unknown(raw, want):
    assert parse_count(raw) == want


def test_window_boundaries_are_completed_days():
    start = datetime(2022, 4, 1, 18)
    assert whole_days(start, datetime(2022, 4, 16, 17, 59)) == 14
    assert whole_days(start, datetime(2022, 4, 16, 18)) == 15
    assert whole_days(start, datetime(2022, 4, 17, 18)) == 16
    assert whole_days(start, datetime(2022, 3, 1)) is None
    assert whole_days(None, start) is None


def test_financial_year_starts_in_april():
    assert fiscal_year(datetime(2022, 3, 31)) == "2021-22"
    assert fiscal_year(datetime(2022, 4, 1)) == "2022-23"
    assert fiscal_year(datetime(1999, 12, 1)) == "1999-00"


def test_personal_details_leave_free_text():
    out = redact("Path to house of Ram Lal, contact Sh. Mohan Lal 9876543210 a.b@c.in")
    for leak in ("Ram", "Mohan", "98765", "a.b@c.in"):
        assert leak not in out
    assert redact("Widening of road from Shimla to Mandi km 0/0 to 3/625") == "Widening of road from Shimla to Mandi km 0/0 to 3/625"


@pytest.mark.parametrize("title", [
    "Sewerage Scheme Kullu Town SH Providing laying and jointing D I Pipe", "Sh. Construction of retaining wall",
    "Temple Trust Shree Naina Devi Ji Distt Bilaspur", "15.140 Km Sewer net work of Zone I",
    "House Connection beyond 6 mtr and Man Hole Cover Deep Square", "CO Pump House and Rest House at Mandi"])
def test_ordinary_title_words_are_kept(title):
    assert redact(title) == title


def test_names_after_sh_are_removed_in_any_case():
    assert "RAM" not in redact("PIPELINE FROM HOUSE OF SH. RAM DASS TO SCHOOL")
    assert "Mohan" not in redact("Path near house of Sh Mohan Lal")
    assert "Kohli" not in redact("Repair of Tank road from Kohli house to Complex ward No.9")


def test_known_names_are_removed_only_from_personal_titles():
    known = People(frozenset({"GUPTA", "PARDEEP", "CHAMBA"}))
    assert "Gupta" not in redact("Railing near the house of Example Kumar and Gupta Pardeep.", known)
    assert redact("Road from Chamba to Tissa", known) == "Road from Chamba to Tissa"


def test_full_names_are_removed_from_any_title():
    known = People(names=frozenset({("EXAMPLE", "KUMAR")}))
    assert redact("Nallah from Example Kumar near Ward No.4", known) == "Nallah from [name removed] near Ward No.4"


def test_firm_named_after_a_known_person_is_hidden():
    r = Resolver("HP")
    for name in ("Exampla Kumarr", "Exampla Kumarr & Co", "Himalaya Construction Co"):
        r.add(name, "Una")
    assert r.hide_owner_names() == 1
    labels = [v.label for v in r.vendors.values()]
    assert not any("Exampla" in x for x in labels) and "Himalaya Construction Co" in labels


def test_institutions_named_after_public_figures_are_kept():
    title = "Lift at Shri Lal Bahadur Shastri Govt. Medical College and Hospital, Nerchowk"
    assert redact(title) == title


@pytest.mark.parametrize("raw,office", [
    ("Shimla Rural Division HPPWD Dhami", "Dhami Division"), ("EE KAROSG", "Karsog Division"),
    ("Executive Engineer Division No-I HPPWD Shimla-3", "Shimla Division No. 1"), ("EE CHOPAL DISTT SHIMLA", "Chopal Division"),
    ("Executive Engineer NH Divn. HPPWD Pandoh", "Pandoh National Highway Division"), ("EE Una Division, HPPWD, Una", "Una Division"),
    ("HPPWD Nirman Bhawan Nigam Vihar Shimla-2", "Head Office (Nirman Bhawan, Shimla)")])
def test_office_spellings(raw, office):
    assert pwd_office(raw)[0] == "HP Public Works Department, " + office


def test_unknown_office_is_not_guessed():
    assert pwd_office("XEN Elect.Divn No.II") is None


@pytest.mark.parametrize("name,want", [("M/S SHARMA TRADERS", True), ("Alpha Infra Pvt. Ltd.", True), ("M/s Example Singh", False), ("EXAMPLE KUMAR GOVT CONTRACTOR", False), ("Example Kumar Govt. Supplier", False), ("Traders", False)])
def test_uncertain_names_are_treated_as_people(name, want):
    assert is_organisation(name) is want


def test_spellings_of_one_firm_share_a_key():
    assert key("M/s Sharma Traders") == key("SHARMA TRADERS.") == key("Sharma Trader")


def resolved(names, area="A"):
    r = Resolver("AS")
    for n in names:
        r.add(n, area)
    r.fuzzy_merge()
    return r


def test_typo_in_a_long_firm_name_is_merged():
    assert len(resolved(["Brahmaputra Construction Company", "Brahmaputra Constructon Company"]).vendors) == 1


@pytest.mark.parametrize("a,b", [("ABC Infra Projects Pvt Ltd", "ABD Infra Projects Pvt Ltd"), ("Unit 1 Engineering Works Limited", "Unit 2 Engineering Works Limited"), ("Alpha Construction Company Guwahati", "Alpha Construction Company Guwahati JV"),
    ("Rashi Enterprise", "Rashmi Enterprise"), ("Gogi Enterprises", "Gogoi Enterprise")])
def test_similar_but_different_firms_are_not_merged(a, b):
    r = resolved([a, b])
    assert len(r.vendors) == 2 and len(r.review) == 1


def test_same_personal_name_in_two_areas_stays_two_people():
    r = Resolver("HP")
    r.add("Example Kumar", "Una"); r.add("EXAMPLE KUMAR", "Una"); r.add("Example Kumar", "Solan")
    assert len(r.vendors) == 2
    assert all("Example" not in v.label for v in r.vendors.values())
