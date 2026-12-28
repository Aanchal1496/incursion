"""Turn the many ways a Himachal PWD office is written into one buying office."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

PLACES = json.loads((Path(__file__).resolve().parents[1] / "config" / "hp_pwd_places.json").read_text(encoding="utf-8"))
NEAR = 82  # lowest similarity accepted for a misspelt place
_ROMAN = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5"}
_KIND = [("National Highway", re.compile(r"\b(NH|HIGHWAY)\b")), ("Electrical", re.compile(r"\bEL\w*CT\w*\b")), ("Mechanical", re.compile(r"\bMECH\w*\b"))]


def _tokens(raw: str) -> list[str]:
    return re.sub(r"[^A-Z0-9 ]", " ", raw.upper()).split()


def _score(words: list[str], place: str) -> float:
    target = place.upper().split()
    joined = "".join(target)
    best = 0.0
    for size in {len(target), 1}:
        for i in range(len(words) - size + 1):
            got = "".join(words[i:i + size])
            if got == joined:
                return 100.0
            # Short names must match exactly: UNA must not match an unrelated three-letter word.
            if len(joined) >= 5 and len(got) >= 5 and got[0] == joined[0]:
                best = max(best, fuzz.ratio(got, joined))
    return best if best >= NEAR else 0.0


@lru_cache(maxsize=None)
def find_place(raw: str) -> tuple[str, float] | None:
    words = _tokens(raw)
    scored = {}
    for group in ("specific", "district"):
        options = [(p, p) for p in PLACES[group]] + [(a, p) for a, p in PLACES["aliases"].items() if p in PLACES[group]]
        scored[group] = min(((-_score(words, spelling), place) for spelling, place in options))
    # An exact match beats a near one; between equals, the more specific place wins.
    for wanted in (lambda s: s == 100, lambda s: s > 0):
        for group in ("specific", "district"):
            score, place = -scored[group][0], scored[group][1]
            if wanted(score):
                return place, score
    return None


def pwd_office(*candidates: str | None) -> tuple[str, float] | None:
    """Return (office name, place match score) from the first text that names a known place."""
    for raw in candidates:
        if raw and "NIRMAN BHAWAN" in " ".join(_tokens(raw)):
            return "HP Public Works Department, Head Office (Nirman Bhawan, Shimla)", 100.0
        found = find_place(raw) if raw else None
        if not found:
            continue
        place, score = found
        words = " ".join(_tokens(raw))
        kind = next((label + " " for label, rx in _KIND if rx.search(words)), "")
        # 'Shimla-3' is a postal zone, so a number counts only directly after NO or DIVISION.
        number = re.search(r"\b(?:NO|DIVISION|DIVN|DIV)\s*(I{1,3}|IV|V|[1-5])\b", words)
        unit = "Circle" if re.search(r"\bCIRCLE\b", words) else "Division"
        suffix = f" No. {_ROMAN.get(number[1], number[1])}" if number else ""
        return f"HP Public Works Department, {place} {kind}{unit}{suffix}", score
    return None
