"""Encoding-repair rules. See the package docstring; ``RULES`` lists every rule that was measured,
with a note on rules that were dropped.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Callable, Iterable

import regex

# --------------------------------------------------------------------------- rule table


@dataclass(frozen=True)
class Rule:
    id: str
    description: str
    example: str            # residue -> repaired
    kept: bool              # False = measured and dropped (precision below the bar); never applied
    note: str = ""


@dataclass(frozen=True)
class Edit:
    start: int              # span in the INPUT text
    end: int
    before: str
    after: str
    rules: tuple[str, ...]  # rule ids that fired (in order)


S = "ா-்"  # dependent vowel signs ா … ௌ and the pulli
RULES: list[Rule] = [
    Rule("R00_invisible", "remove ZWSP / ZWNJ / ZWJ / soft hyphen / BOM inside a Tamil word",
         "தமி‍ழ் -> தமிழ்", True, "also applied by the SLTC corpus normaliser"),
    Rule("R01_aa_pulli", "ா் -> ர் (applied BEFORE NFC so that ே+ா+் gives ேர்)", "ஆசிரியா் -> ஆசிரியர்", True,
         "also applied by the SLTC corpus normaliser"),
    Rule("R02_o_pulli", "composed ோ் -> ேர், ொ் -> ெர் (text that arrived already composed)", "தோ்தல் -> தேர்தல்", True,
         "also applied by the SLTC corpus normaliser"),
    Rule("R03_aa_i", "ா + ி/ீ -> ர + ி/ீ (old-style ர stem read as the ா sign)", "உயிாிழந்த -> உயிரிழந்த", True),
    Rule("R04_o_i", "ொ + ி/ீ -> ெ + ர + ி/ீ, ோ + ி/ீ -> ே + ர + ி/ீ (prefix sign + old ர composed by NFC)",
         "தொிவித்தார் -> தெரிவித்தார்", True),
    Rule("R05_au_sign", "ௌ + sign/pulli -> ெ + ள + sign (ள read as the ௗ length mark)", "வௌியிட்ட -> வெளியிட்ட", True),
    Rule("R06_u_aa", "த/ந/ல/ன/ள/ண/ற + ு + ா -> ூ (ூ of these letters drawn as ு + tail)", "நல்லுார் -> நல்லூர்", True,
         "restricted to the letters whose ூ is a split glyph; after other letters (இதன்புாது) the hits were not ூ"),
    Rule("R07_aa_e", "ா + ே -> ோ, ா + ெ -> ொ (two-part vowel stored in visual order)", "ஆலாேசனை -> ஆலோசனை", True),
    Rule("R08_o_aa", "ொ/ோ + ா -> ொ/ோ (the ா part stored twice); GATED", "தொாடர்பில் -> தொடர்பில்", False,
         "DROPPED: 39/40 sampled types right but 95% token-weighted (போாரட்டம் -> போரட்டம், a frequent misspelling "
         "passes the gate); 0.9 hits per million SL tokens"),
    Rule("R09_double_sign", "the same vowel sign or pulli twice -> once (ி ீ ு ூ ை ்); GATED", "மற்றும்் -> மற்றும்", True,
         "lexicon-gated"),
    Rule("R10_i_pulli", "ி/ீ + ் -> ி/ீ (stray pulli after an i-sign); GATED", "குறி்த்த -> குறித்த", True,
         "lexicon-gated"),
    Rule("R11_letterspaced", "letter-spaced word (>= 3 single aksharas separated by single spaces, >= 1 pulli letter) "
         "-> joined, only when the joined word and both Tamil neighbours are frequent known words", "ச ண் டை -> சண்டை", False,
         "DROPPED: about 31/40 sampled joins right. Most runs are randomly broken text (one outlet) where only part of a "
         "word is spaced (இ ச் ச ம்பவம்), and spaced abbreviations (ஜே வி பி) in the first version. Off by default; "
         "callable with rules={'R11_letterspaced'} for experiments."),
]
RULE_BY_ID = {r.id: r for r in RULES}
GATED = frozenset({"R08_o_aa", "R09_double_sign", "R10_i_pulli"})
GATE_MIN_COUNT = 200  # a gated rule fires only if the fully repaired word occurs >= this often in the lexicon

_INVISIBLE = regex.compile("[​‌‍­﻿⁠]")
_R03 = regex.compile("ா([ிீ])")
_R06 = regex.compile("([தநலனளணற])ுா")
_R04 = regex.compile("([ொோ])([ிீ])")
_R05 = regex.compile(f"ௌ([{S}])")
_R07 = regex.compile("ா([ேெ])")
_R08 = regex.compile("([ொோ])ா")
_R09 = regex.compile("([ிீுூை்])\\1+")
_R10 = regex.compile("([ிீ])்")
_O_SPLIT = {"ொ": "ெ", "ோ": "ே"}
_AE = {"ே": "ோ", "ெ": "ொ"}


def _apply(word: str, fired: list[str]) -> str:
    """Word-level rules in their fixed order. ``fired`` collects rule ids."""
    w = word
    if _INVISIBLE.search(w):
        w = _INVISIBLE.sub("", w); fired.append("R00_invisible")
    if "ா்" in w:
        w = w.replace("ா்", "ர்"); fired.append("R01_aa_pulli")
    n = unicodedata.normalize("NFC", w)
    if n != w:
        w = n
        if "nfc" not in fired:
            fired.append("nfc")
    if "ோ்" in w or "ொ்" in w:
        w = w.replace("ோ்", "ேர்").replace("ொ்", "ெர்"); fired.append("R02_o_pulli")
    # R09 first: a doubled sign is a single slip and must not trigger the other rules twice
    if _R09.search(w):
        w = _R09.sub(r"\1", w); fired.append("R09_double_sign")
    if _R03.search(w):
        w = _R03.sub(r"ர\1", w); fired.append("R03_aa_i")
    if _R04.search(w):
        w = _R04.sub(lambda m: _O_SPLIT[m.group(1)] + "ர" + m.group(2), w); fired.append("R04_o_i")
    if _R05.search(w):
        w = _R05.sub(r"ெள\1", w); fired.append("R05_au_sign")
    if _R06.search(w):
        w = _R06.sub(r"\1ூ", w); fired.append("R06_u_aa")
    if _R07.search(w):
        w = _R07.sub(lambda m: _AE[m.group(1)], w); fired.append("R07_aa_e")
    if _R08.search(w):
        w = _R08.sub(r"\1", w); fired.append("R08_o_aa")
    if _R10.search(w):
        w = _R10.sub(r"\1", w); fired.append("R10_i_pulli")
    return w


ALL_IDS = frozenset(r.id for r in RULES if r.kept) | {"nfc"}


def repair_word(word: str, rules: Iterable[str] | None = None,
                known: Callable[[str], int] | None = None) -> tuple[str, list[str]]:
    """Repair one word token. Returns (repaired word, ids of the rules that fired).

    rules: optional subset of rule ids (default: all kept rules). A plain NFC change is reported as "nfc".
    known: word -> corpus count. Gated rules (``GATED``) fire only if ``known`` is given and the fully
    repaired word occurs >= GATE_MIN_COUNT times; otherwise the word is repaired by the ungated rules only.
    """
    allowed = (set(rules) | {"nfc"}) if rules is not None else set(ALL_IDS)
    fired: list[str] = []
    out = _apply(word, fired)
    if not set(fired) <= allowed:
        out, fired = _apply_subset(word, allowed)
    if GATED & set(fired):
        if known is None or known(out) < GATE_MIN_COUNT:
            out, fired = _apply_subset(word, allowed - GATED)
    return out, fired


def _apply_subset(word: str, allowed: set[str]) -> tuple[str, list[str]]:
    w = word
    fired: list[str] = []
    steps: list[tuple[str, Callable[[str], str]]] = [
        ("R00_invisible", lambda x: _INVISIBLE.sub("", x)),
        ("R01_aa_pulli", lambda x: x.replace("ா்", "ர்")),
        ("nfc", lambda x: unicodedata.normalize("NFC", x)),
        ("R02_o_pulli", lambda x: x.replace("ோ்", "ேர்").replace("ொ்", "ெர்")),
        ("R09_double_sign", lambda x: _R09.sub(r"\1", x)),
        ("R03_aa_i", lambda x: _R03.sub(r"ர\1", x)),
        ("R04_o_i", lambda x: _R04.sub(lambda m: _O_SPLIT[m.group(1)] + "ர" + m.group(2), x)),
        ("R05_au_sign", lambda x: _R05.sub(r"ெள\1", x)),
        ("R06_u_aa", lambda x: _R06.sub(r"\1ூ", x)),
        ("R07_aa_e", lambda x: _R07.sub(lambda m: _AE[m.group(1)], x)),
        ("R08_o_aa", lambda x: _R08.sub(r"\1", x)),
        ("R10_i_pulli", lambda x: _R10.sub(r"\1", x)),
    ]
    for rid, f in steps:
        if rid in allowed:
            y = f(w)
            if y != w:
                w = y; fired.append(rid)
    return w, fired


# --------------------------------------------------------------------------- text level

# a word token: letters + marks, with invisible joiners allowed inside (removed by R00)
_TOKEN = regex.compile(r"[\p{L}\p{M}​-‍­﻿⁠]+")
_TAMIL = regex.compile(r"[஀-௿]")
# one akshara written alone: consonant (+ sign / pulli) or an independent vowel
_AK = r"(?:[க-ஹ][ா-்]?|[அ-ஔ])"
_SPACED = regex.compile(rf"(?<![\p{{L}}\p{{M}}])({_AK}(?: {_AK}){{2,}})(?![\p{{L}}\p{{M}}])")
LETTERSPACE_MIN_COUNT = 50  # joined word must occur >= this often in the lexicon
_PREV_TOK = regex.compile(r"([\p{L}\p{M}]+)\s*$")
_NEXT_TOK = regex.compile(r"^\s*([\p{L}\p{M}]+)")


def letterspaced_join(text: str, m, known, allowed=None) -> str | None:
    """R11 decision for one letter-spaced run ``m`` (a match of ``_SPACED``): the joined word, or None.

    Conditions: the run holds at least one pulli letter (spaced abbreviations such as ஜே வி பி never do);
    the joined word occurs >= LETTERSPACE_MIN_COUNT times; and each Tamil neighbour word is itself a known
    word (a run inside randomly broken text, ``ஏ ற் ப டு த்தியுள்ளது``, would otherwise be joined only in part).
    """
    run = m.group(1)
    if "்" not in run:
        return None
    joined, _ = repair_word(run.replace(" ", ""), allowed, known)
    if known(joined) < LETTERSPACE_MIN_COUNT:
        return None
    for rx, piece in ((_PREV_TOK, text[max(0, m.start(1) - 40): m.start(1)]), (_NEXT_TOK, text[m.end(1): m.end(1) + 40])):
        t = rx.search(piece)
        if t and _TAMIL.search(t.group(1)) and known(t.group(1)) < LETTERSPACE_MIN_COUNT:
            return None
    return joined


def repair(text: str, known: Callable[[str], int] | None = None, rules: Iterable[str] | None = None,
           report_nfc: bool = False) -> tuple[str, list[Edit]]:
    """Repair encoding residue in ``text``.

    known: optional function word -> corpus count (e.g. ``Lexicon.count``); enables R11 (letter-spaced words).
    rules: optional subset of rule ids. report_nfc: also report words changed only by NFC.
    Returns the repaired text and the list of edits (spans refer to the input text).
    """
    edits: list[Edit] = []
    out: list[str] = []
    pos = 0
    allowed = set(rules) if rules is not None else None
    spaced_spans: list[tuple[int, int, str]] = []
    if known is not None and "R11_letterspaced" in (allowed if allowed is not None else ALL_IDS):
        for m in _SPACED.finditer(text):
            joined = letterspaced_join(text, m, known, allowed)
            if joined:
                spaced_spans.append((m.start(1), m.end(1), joined))
    si = 0
    for m in _TOKEN.finditer(text):
        s, e = m.span()
        if e <= pos:
            continue
        while si < len(spaced_spans) and spaced_spans[si][1] <= s:
            si += 1
        if si < len(spaced_spans) and spaced_spans[si][0] <= s:
            a, b, joined = spaced_spans[si]
            out.append(text[pos:a]); out.append(joined)
            edits.append(Edit(a, b, text[a:b], joined, ("R11_letterspaced",)))
            pos = b
            si += 1
            continue
        w = m.group()
        if not _TAMIL.search(w):
            continue
        r, fired = repair_word(w, allowed, known)
        if r != w:
            if fired == ["nfc"] and not report_nfc:
                out.append(text[pos:s]); out.append(r); pos = e
                continue
            out.append(text[pos:s]); out.append(r); pos = e
            edits.append(Edit(s, e, w, r, tuple(fired)))
    out.append(text[pos:])
    return "".join(out), edits
