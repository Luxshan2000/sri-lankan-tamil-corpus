"""Tamil letter algebra for the spell checker: akshara <-> (consonant, vowel) and confusion classes.

An akshara from ``sltc_tools.text.aksharas`` is decomposed into ``(consonant, vowel)``:
- a consonant letter with an inherent a, a vowel sign, or the pulli: (C, V) with V in VOWELS or PULLI;
- an independent vowel: (None, V);
- anything else (ஃ, digits, Latin, conjunct க்ஷ / ஸ்ரீ): (None, None) and the unit is kept verbatim.
"""

from __future__ import annotations

from functools import lru_cache

from sltc_tools.text import aksharas

CONS = "கஙசஞடணதநபமயரலவழளறனஜஷஸஹ"
GRANTHA = "ஜஷஸஹ"
VOWELS = ("அ", "ஆ", "இ", "ஈ", "உ", "ஊ", "எ", "ஏ", "ஐ", "ஒ", "ஓ", "ஔ")
SIGNS = ("", "ா", "ி", "ீ", "ு", "ூ", "ெ", "ே", "ை", "ொ", "ோ", "ௌ")
PULLI = "்"
V_PULLI = "pulli"
_SIGN_TO_V = {s: VOWELS[i] for i, s in enumerate(SIGNS) if s}
_V_TO_SIGN = {VOWELS[i]: s for i, s in enumerate(SIGNS)}

# vowel length pairs (short, long)
LENGTH_PAIRS = [("அ", "ஆ"), ("இ", "ஈ"), ("உ", "ஊ"), ("எ", "ஏ"), ("ஒ", "ஓ")]
# writer confusions of merged sounds (mayangoli)
MAYANGOLI = [("ல", "ள"), ("ல", "ழ"), ("ள", "ழ"), ("ன", "ண"), ("ன", "ந"), ("ண", "ந"), ("ர", "ற")]
# print-OCR look-alikes among consonants (confusion pairs observed in OCR text of the corpus, consonant part)
OCR_CONS = [("ந", "க"), ("ச", "க"), ("ன", "ள"), ("ப", "ய"), ("வ", "ல"), ("ந", "ர"), ("ழ", "ம"), ("த", "க"),
            ("ஞ", "ஜ"), ("ட", "ம"), ("ற", "ர")]
# grantha vs Tamil-letter spellings (variety-sensitive: never used to move SL forms, see spell.checker)
GRANTHA_PAIRS = [("ஜ", "ச"), ("ஷ", "ட"), ("ஷ", "ச"), ("ஸ", "ச"), ("ஹ", "க")]


@lru_cache(maxsize=4096)
def decompose(ak: str) -> tuple[str | None, str | None]:
    if len(ak) == 1:
        if ak in CONS:
            return ak, "அ"
        if ak in VOWELS:
            return None, ak
        return None, None
    if len(ak) == 2 and ak[0] in CONS:
        if ak[1] == PULLI:
            return ak[0], V_PULLI
        v = _SIGN_TO_V.get(ak[1])
        if v:
            return ak[0], v
    return None, None


def compose(c: str | None, v: str | None) -> str:
    if c is None:
        return v or ""
    if v == V_PULLI:
        return c + PULLI
    return c + _V_TO_SIGN[v]


def split(word: str) -> list[str]:
    return aksharas(word)


def _pairs_map(pairs):
    m: dict[str, set[str]] = {}
    for a, b in pairs:
        m.setdefault(a, set()).add(b)
        m.setdefault(b, set()).add(a)
    return m


LENGTH_MAP = _pairs_map(LENGTH_PAIRS)
MAYANGOLI_MAP = _pairs_map(MAYANGOLI)
OCR_MAP = _pairs_map(OCR_CONS)
GRANTHA_MAP = _pairs_map(GRANTHA_PAIRS)
