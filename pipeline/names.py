"""Decide whether a vendor name is an organisation, and which spellings are the same vendor.

Organisers' rule: no real personal data. Many vendors here are individual contractors, so a name is
shown only when it clearly belongs to an organisation. Anything uncertain is treated as a person.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache

from rapidfuzz import fuzz

from .clean import People, looks_personal

ORG_WORDS = set("""
AGENCY AGENCIES AYURVEDIC CARE CLUB COLLEGE DEPARTMENT DEPTT DIVISION FACTORY PUMP SABHA SAMABAY SAMITI SAMITY SANGHA SCHOOL UNION MILL MILLS PHARMACY ASSOCIATE ASSOCIATES ASSOCIATION AUTOMATION BIOTECH BOARD BROS BROTHERS BUILDCON BUILDER BUILDERS
BUILDTECH CEMENT CENTRE CENTER CHEMICALS CO COMMUNICATION COMMUNICATIONS COMPANY CONCERN CONSORTIUM CONSTN CONST CONSTRUCTION
CONSTRUCTIONS CONSULTANCY CONSULTANT CONSULTANTS CONSULTING COOPERATIVE CORP CORPORATION COUNCIL DEVELOPERS DISTRIBUTORS
DRILLERS ELECTRIC ELECTRICAL ELECTRICALS ELECTRONICS ENERGY ENGG ENGINEERING ENGINEERS ENTERPRISE ENTERPRISES EQUIPMENTS
EXPORTS FABRICATORS FEDERATION FOUNDATION FURNITURE GROUP HARDWARE HEALTHCARE HOSPITAL IMPEX INC INDIA INDUSTRIAL INDUSTRIES
INDUSTRY INFOTECH INFRA INFRACON INFRASTRUCTURE INFRASTRUCTURES INFRATECH INSTITUTE INSTRUMENTS INTERNATIONAL JV LABORATORIES
LABS LIMITED LLP LTD MACHINERY MEDICAL MEDICALS MOTORS NIGAM NIRMAN ORGANISATION ORGANIZATION PHARMA PHARMACEUTICALS POWER
PRINTERS PRESS PRIVATE PRODUCTS PROJECT PROJECTS PUBLICATIONS PVT SCIENTIFIC SECURITY SERVICE SERVICES SOCIETY SOFTWARE
SOLUTION SOLUTIONS SONS STEEL STORE STORES SUPPLIER SUPPLIERS SUPPLY SURGICAL SURGICALS SYNDICATE SYSTEM SYSTEMS TECH
TECHNOLOGIES TECHNOLOGY TRADE TRADERS TRADING TRANSPORT TRUST UDYOG UNIVERSITY VENTURE VENTURES WORKS WORKSHOP
""".split())
# Generic words that describe a person's trade, not an organisation.
PERSON_TRADE = re.compile(r"\b(GOVT|GOVERNMENT|REGD|REGISTERED|CLASS|CONTRACTORS?|CONT|CONTR|SUPPLIER|PROP|PROPRIETOR)\b")
_JUNK = re.compile(r"\b(M S|MS|MESSRS|SHRI|SHREE|SRI|SMT|SH|MR|MRS|ER|DR|THE)\b")
_SAME = {
    "PVT": "PRIVATE", "LTD": "LIMITED", "CONST": "CONSTRUCTION", "CONSTN": "CONSTRUCTION", "CONSTRUCTIONS": "CONSTRUCTION",
    "ENTERPRISE": "ENTERPRISES", "ENGG": "ENGINEERING", "ENGINEERS": "ENGINEERING", "CORP": "CORPORATION", "CO": "COMPANY",
    "BROS": "BROTHERS", "TRADER": "TRADERS", "BUILDER": "BUILDERS", "ASSOCIATE": "ASSOCIATES", "SUPPLIER": "SUPPLIERS",
    "ELECTRICAL": "ELECTRICALS", "INFRASTRUCTURES": "INFRASTRUCTURE", "SOLUTION": "SOLUTIONS", "SERVICE": "SERVICES",
}


def _plain(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", name.upper())).strip()


def trading_name(name: str) -> str:
    """'Person Name PROP Firm Traders' -> 'Firm Traders', so an owner's name is not shown beside the firm."""
    parts = re.split(r"\b(?:PROP(?:RIETOR|RIETER)?|C/O|THROUGH|OWNER)\b[\s.:\-]*(?:OF\b)?", name, flags=re.I)
    firms = [p.strip(" ,.-()") for p in parts if is_organisation(p)]
    return firms[-1] if len(parts) > 1 and firms else name


def is_organisation(name: str) -> bool:
    words = PERSON_TRADE.sub(" ", _plain(name)).split()
    return len(words) >= 2 and any(w in ORG_WORDS for w in words)


# Words that occur in individuals' names but also mean something else in a tender title.
_NOT_NAMES = {"THE", "AND", "SONS", "NAGAR", "CLASS", "CIVIL", "WORK", "ROAD", "VILLAGE", "WARD", "HOUSE", "HILL", "NAME", "REMOVED",
              "MAN", "DEEP", "WELL", "TANK", "BASTI", "MANDIR", "MATA", "LIGHT", "MAIN", "TOWN", "BLOCK", "GOVT", "CONTRACTOR", "CONT", "CONTR", "SHRI", "SMT", "SUPPLIER", "PROP", "POST", "OFFICE", "DISTT", "TEHSIL", "VPO"}


def person_words(name: str) -> tuple[str, ...]:
    return tuple(PERSON_TRADE.sub(" ", _JUNK.sub(" ", _plain(name))).split())


def full_names(names: list[str]) -> frozenset[tuple[str, ...]]:
    """Complete names of individuals: two or more words and long enough not to be initials."""
    found = {person_words(n) for n in names if n and not is_organisation(trading_name(n))}
    return frozenset(n for n in found if 2 <= len(n) <= 4 and sum(map(len, n)) >= 8)


def people(names: list[str], titles: list[str]) -> People:
    """Learn which words are names from the vendor list, leaving out words that titles use in their ordinary sense."""
    distinct = list({n for n in names if n})
    in_names = Counter(w for n in distinct if not is_organisation(trading_name(n)) for w in set(person_words(n)))
    in_titles = Counter(w for t in titles if t and not looks_personal(t) for w in set(re.findall(r"[A-Z]{3,}", t.upper())))
    words = {w for w, n in in_names.items() if len(w) > 2 and w.isalpha() and not (in_titles[w] >= 10 and in_titles[w] > 3 * n)}
    return People(frozenset(words) - _NOT_NAMES - ORG_WORDS, full_names(distinct))


def key(name: str) -> str:
    """A comparison form: upper case, no punctuation, no titles, one spelling for legal forms."""
    out = _JUNK.sub(" ", _plain(name))
    if not is_organisation(name):
        out = PERSON_TRADE.sub(" ", out)
    return " ".join(_SAME.get(w, w) for w in out.split()) or _plain(name)


@dataclass
class Vendor:
    number: int
    prefix: str
    organisation: bool
    key: str
    context: str                                   # state, or state plus buyer area for individuals
    spellings: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    owner_named: bool = False                      # a firm whose name contains an individual vendor's full name

    @property
    def label(self) -> str:
        if self.owner_named:
            return f"Firm named after a person {self.prefix}-{self.number:04d}"
        if not self.organisation:
            return f"Individual contractor {self.prefix}-{self.number:04d}"
        best = max(self.spellings, key=lambda s: (self.spellings[s], sum(c.islower() for c in s) > 0, -len(s)))
        return re.sub(r"\s+", " ", best).strip(" .,")


AUTO, REVIEW = 95, 88        # whole-name similarity needed to merge, and to be listed for review
CORE_AUTO, CORE_LENGTH = 92, 10   # the distinctive part (without words such as 'Enterprises') must also be long and alike


@lru_cache(maxsize=None)
def _generic(word: str) -> bool:
    """Ordinary firm words, including long ones with a typo ('CONSTRUCTON')."""
    return word in ORG_WORDS or word in {"AND", "OF"} or (len(word) >= 7 and any(fuzz.ratio(word, w) >= 90 for w in ORG_WORDS if len(w) >= 7))


def core(k: str) -> str:
    return "".join(w for w in k.split() if not _generic(w))


class Resolver:
    """Merges spellings in two steps: identical comparison forms, then near-identical organisation names.

    Individuals are only merged when the comparison form is identical AND the buyer area is the same,
    because common names in different districts may be different people.
    """

    def __init__(self, state: str) -> None:
        self.state = state
        self.vendors: dict[tuple[str, str], Vendor] = {}
        self.review: list[dict] = []
        self.merges: list[dict] = []

    def add(self, raw: str, area: str) -> tuple[str, str]:
        raw = trading_name(raw)
        org = is_organisation(raw)
        context = self.state if org else f"{self.state}|{area}"
        slot = (context, key(raw))
        if slot not in self.vendors:
            self.vendors[slot] = Vendor(len(self.vendors) + 1, self.state, org, slot[1], context)
        self.vendors[slot].spellings[raw.strip()] += 1
        return slot

    def hide_owner_names(self, known: frozenset[tuple[str, ...]] = frozenset()) -> int:
        """Firms such as '<full personal name> & Co' would reveal a person, so their names are hidden too."""
        known |= full_names([s for v in self.vendors.values() if not v.organisation for s in v.spellings])
        for v in self.vendors.values():
            if v.organisation:
                for spelling in v.spellings:
                    ws = person_words(spelling)
                    if any(ws[i:i + n] in known for n in (2, 3, 4) for i in range(len(ws) - n + 1)):
                        v.owner_named = True
        return sum(v.owner_named for v in self.vendors.values())

    def fuzzy_merge(self) -> dict[tuple[str, str], tuple[str, str]]:
        """Compare organisation names that share a first letter. Returns {merged slot: kept slot}."""
        moved: dict[tuple[str, str], tuple[str, str]] = {}
        blocks: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for slot, v in self.vendors.items():
            if v.organisation and v.key and not v.owner_named:
                blocks[v.key[0]].append(slot)
        for slots in blocks.values():
            slots.sort(key=lambda s: (-sum(self.vendors[s].spellings.values()), s[1]))
            for i, keep in enumerate(slots):
                if keep in moved:
                    continue
                for other in slots[i + 1:]:
                    if other in moved:
                        continue
                    a, b = keep[1], other[1]
                    score = fuzz.ratio(a, b)
                    if score < REVIEW:
                        continue
                    reason = self._veto(a, b)
                    row = {"kept": self.vendors[keep].label, "other": self.vendors[other].label, "score": round(score, 1)}
                    if score >= AUTO and reason is None:
                        moved[other] = keep
                        self.merges.append({**row, "reason": f"names {score:.0f}% alike, same state"})
                    else:
                        self.review.append({**row, "reason": reason or f"{score:.0f}% alike, below the {AUTO}% limit"})
        for other, keep in moved.items():
            for spelling, n in self.vendors.pop(other).spellings.items():
                self.vendors[keep].spellings[spelling] += n
        return moved

    @staticmethod
    def _veto(a: str, b: str) -> str | None:
        """Reasons two similar names must not be merged automatically."""
        if re.findall(r"\d+", a) != re.findall(r"\d+", b):
            return "different numbers in the name"
        wa, wb = a.split(), b.split()
        if ("JV" in wa) != ("JV" in wb):
            return "one is a joint venture"
        ca, cb = core(a), core(b)
        if ca != cb and min(len(ca), len(cb)) < CORE_LENGTH:
            return "the distinctive part of the name is too short to be sure"
        if fuzz.ratio(ca, cb) < CORE_AUTO:
            return "the distinctive part of the name differs"
        if len(wa) == len(wb):
            for x, y in zip(wa, wb):
                if x != y and (len(x) <= 3 or len(y) <= 3):
                    return "short word or initials differ"
        elif {*wa} ^ {*wb} - {"PRIVATE", "LIMITED", "AND", "INDIA"}:
            return "one name has an extra word"
        return None
