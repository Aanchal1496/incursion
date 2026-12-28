"""Small, pure cleaning rules. Each one either returns a safe value or says why it could not."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

BLANKS = {"", "NA", "N/A", "--", "-", "NIL", "NONE", "NULL", "NAN"}

# Every layout seen in the source files, keyed by shape (9 = digits, a = letters), so each date tries one format only.
DATE_SHAPES = {
    "9-9-9a9:9:9a": "%Y-%m-%dT%H:%M:%SZ",     # Himachal OCDS
    "9-9-9 9:9:9": "%Y-%m-%d %H:%M:%S",       # Assam registry, datePublished
    "9-9-9 9:9": "%d-%m-%Y %H:%M",            # Assam registry, bidOpening
    "9-a-9 9:9 a": "%d-%b-%Y %I:%M %p",       # Assam scraped files
    "9-a-9": "%d-%b-%Y",                      # Assam contract dates
    "9-9-9": "%Y-%m-%d",
}


def blank(value: object) -> bool:
    return value is None or str(value).strip().upper() in BLANKS


def text(value: object) -> str | None:
    return None if blank(value) else re.sub(r"\s+", " ", str(value)).strip()


@lru_cache(maxsize=100_000)
def parse_date(value: str | None) -> tuple[datetime | None, str | None]:
    """Return (date, problem). Impossible dates such as 15-13-2021 are reported, never guessed."""
    if blank(value):
        return None, "missing"
    raw = re.sub(r"\s+", " ", str(value)).strip()
    layout = DATE_SHAPES.get(re.sub(r"[A-Za-z]+", "a", re.sub(r"\d+", "9", raw)))
    if layout is None:
        return None, "not a valid date"
    try:
        found = datetime.strptime(raw, layout)
    except ValueError:
        return None, "not a valid date"
    return (found, None) if 2005 <= found.year <= 2030 else (None, "year out of range")


def parse_amount(value: object) -> tuple[float | None, str | None]:
    """Read rupee amounts, including Indian commas (7,49,99,615). Zero means 'not stated' in these files."""
    if blank(value):
        return None, "missing"
    raw = str(value).strip().replace(",", "").replace("₹", "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?([eE][+]?\d+)?", raw):
        return None, "not a number"
    amount = float(raw)
    if amount < 0:
        return None, "negative"
    return (amount, None) if amount > 0 else (None, "zero")


def parse_count(value: object) -> int | None:
    if blank(value):
        return None
    try:
        number = float(str(value))
    except ValueError:
        return None
    return int(number) if number >= 0 and number == int(number) else None


def whole_days(start: datetime | None, end: datetime | None) -> int | None:
    """Completed 24-hour days, as in Cardinal R003. None when a date is missing or the order is impossible."""
    if start is None or end is None or end < start:
        return None
    return (end - start).days


def fiscal_year(when: datetime | None) -> str | None:
    """Indian financial year, April to March."""
    if when is None:
        return None
    first = when.year if when.month >= 4 else when.year - 1
    return f"{first}-{(first + 1) % 100:02d}"


# A person's name in a tender title usually follows a title such as 'Shri' or the words 'house of'.
# In these files 'SH' and 'Sh' also mean 'Sub Head' and 'Km' means kilometre, so 'Sh' counts as a title
# only after a linking word ('of Sh. ...'), and never before a work word such as 'Providing'.
_WORK = r"(?!(?i:\w+(?:ing|ion|ment)|c/?o|a/?r|m/?o|hospital|school|temple|mandir|college|naina|durga|ganesh|hanuman|shiv|mata|sub|head)\b)"
_NAME = r"(?:[A-Z][A-Za-z']*\.?(?:\s+|(?=[,;:()/\-]|$))){1,3}"
_HONORIFIC = re.compile(r"\b(?i:(?:late\s+)?(?:shri|shree|sri|smt|mr|mrs|ms|kumari))\b[.,]?\s*" + _WORK + _NAME)
_SH = re.compile(r"\b((?i:of|to|near|from|by|late|and))\s+(?i:sh)\b[.,]?\s*" + _WORK + _NAME)
_HOUSE = re.compile(r"\b((?i:(?:house|houses|residence|shop|land|plot)\s+of|h/o|ho\s+of))\s+(?!\[)" + _WORK + _NAME)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


_SH_DOT = re.compile(r"\b(?i:sh)\.\s*" + _WORK + r"(?:[A-Z][a-z']+\s*){2,3}")
_KIN = re.compile(r"\b((?i:son|wife|daughter|s/o|w/o|d/o)(?i:\s+of)?)\s+" + _NAME)
# Titles that point at someone's home, shop or family. In these, every known personal name is removed.
_FACILITY = (r"(?:pump|power|rest|farm|guest|circuit|ware|light|control|filter|toll|court|town|super|per|each|valve|machine|boiler|"
             r"switch|tube|well|staff|type|govt|government|the|to|of|near|from|and|in|for|at|old|new|rwh|sewer|sewerage)")
_HOME = r"(?<!\w)(?i:(?!" + _FACILITY + r"\b)[a-z.]+\s+houses?)\b(?!\s+(?i:connections?|no|hold|wiring))"
_X_HOUSE = re.compile(r"\b(?:(?!(?i:" + _FACILITY + r")\b)[A-Z][A-Za-z']+\s+){1,2}(?=(?i:house)\b(?!\s+(?i:connections?|no|hold|wiring|factory)))")
_PERSONAL = re.compile(_HOME + r"|\b(?i:houses?\s+of|house\s+sh|residence|shop\s+of|s/o|w/o|son\s+of|shri|sri|smt|late)\b|\[name removed\]")
_INSTITUTION = re.compile(r"\b(?i:lal bahadur shastri|jawahar ?lal nehru|atal bihari vajpayee|rajendra prasad|indira gandhi|rajiv gandhi|"
                          r"mahatma gandhi|deen dayal upadhyaya?|(?:dr\.? )?y(?:ashwant)?\.? ?s(?:ingh)?\.? parmar)\b")
_GONE = "[name removed]"


@dataclass(frozen=True)
class People:
    """Names of individual vendors, used only to clean free text."""
    words: frozenset[str] = frozenset()                 # single words, removed only from titles that already look personal
    names: frozenset[tuple[str, ...]] = frozenset()     # full names, removed wherever they appear


def looks_personal(title: str) -> bool:
    return bool(_PERSONAL.search(title))


def drop_full_names(value: str, names: frozenset[tuple[str, ...]]) -> str:
    found = list(re.finditer(r"[A-Za-z]+", value))
    upper = [m[0].upper() for m in found]
    spans, i = [], 0
    while i < len(upper):
        size = next((n for n in (4, 3, 2) if tuple(upper[i:i + n]) in names and i + n <= len(upper)), 0)
        if size:
            spans.append((found[i].start(), found[i + size - 1].end()))
        i += size or 1
    for start, end in reversed(spans):
        value = value[:start] + _GONE + value[end:]
    return value


def redact(value: str | None, people: People = People()) -> str | None:
    """Remove likely personal details from free text such as titles.

    Single words from known names are removed only from titles that already look personal, because the same
    words also occur in place names.
    """
    if not value:
        return value
    kept: list[str] = []

    def hold(m: re.Match) -> str:
        kept.append(m[0])
        return f"\x00{len(kept) - 1}\x00"

    out = _INSTITUTION.sub(hold, value)
    out = _EMAIL.sub("[email removed]", out)
    out = _PHONE.sub("[phone removed]", out)
    out = _KIN.sub(rf"\1 {_GONE} ", out)
    out = _SH.sub(rf"\1 {_GONE} ", out)
    out = _SH_DOT.sub(f"{_GONE} ", out)
    out = _HONORIFIC.sub(f"{_GONE} ", out)
    out = _HOUSE.sub(rf"\1 {_GONE} ", out)
    out = _X_HOUSE.sub(f"{_GONE} ", out)
    if people.names:
        out = drop_full_names(out, people.names)
    if people.words and _PERSONAL.search(out):
        out = re.sub(r"[A-Za-z]{3,}", lambda m: _GONE if m[0].upper() in people.words else m[0], out)
        out = out.replace("[[name removed]", _GONE)
    out = re.sub(r"(?:\[name removed\][\s.]*(?:[A-Z]\.\s*)*){2,}", f"{_GONE} ", out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], out)
    return re.sub(r"\s+", " ", out).strip()
