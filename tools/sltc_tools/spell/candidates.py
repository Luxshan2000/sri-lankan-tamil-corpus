"""Akshara-aware weighted edits: candidate generation for the spell checker and the error classes used by the
error miner and the synthetic-error generator.

An edit works on the akshara sequence of a word (``tamil.split``). Each edit has a CLASS; the cost of a class
comes from ``COSTS`` (defaults below; the shipped ``errmodel.json`` replaces them with
costs estimated from probable misspellings mined from the training text: cost = -log10(P(class) / P(most frequent class)) + 0.3).

Classes
  length        vowel length (இ/ஈ, உ/ஊ, எ/ஏ, ஒ/ஓ, அ/ஆ) on one akshara
  mayangoli     ல/ள/ழ, ன/ண/ந, ர/ற on one akshara (vowel kept)
  ocr_cons      print look-alike consonants (OCR confusion pairs) on one akshara
  grantha       ஜ/ச, ஷ/ட, ஷ/ச, ஸ/ச, ஹ/க (variety-sensitive)
  pulli         consonant with pulli <-> with inherent a (க் / க)
  vowel         any other vowel change on one akshara
  cons          any other consonant change (vowel kept)
  gem_ins / gem_del   insert / delete a pulli consonant equal to the next consonant (missing / extra ஒற்று)
  ins / del     insert / delete any other akshara
  swap          swap two adjacent aksharas
  aa_ra         code-point ா <-> ர் / ர (OCR ர/ா look-alike; old ர)
"""

from __future__ import annotations

import json
from pathlib import Path

from .tamil import (CONS, GRANTHA_MAP, LENGTH_MAP, MAYANGOLI_MAP, OCR_MAP, PULLI, V_PULLI, VOWELS, compose,
                    decompose, split)

DIGIT_LETTER = {"௮": "அ", "௪": "ச", "௧": "க", "௨": "உ", "௭": "எ", "௬": "சு", "௫": "ரு"}  # OCR: digit read for letter
DEFAULT_COSTS = {"ocr_digit": 0.3, "length": 0.5, "mayangoli": 0.6, "ocr_cons": 0.9, "grantha": 0.9, "pulli": 0.7, "vowel": 1.1,
                 "cons": 1.3, "gem_ins": 0.6, "gem_del": 0.7, "ins": 1.5, "del": 1.4, "swap": 1.3, "aa_ra": 0.9}
CHEAP = 0.95  # classes at or below this cost may be combined into two-edit candidates
_ALL_V = list(VOWELS) + [V_PULLI]
_TAMIL_CONS = [c for c in CONS]


def load_costs(path: Path | None) -> dict[str, float]:
    costs = dict(DEFAULT_COSTS)
    if path is not None and Path(path).exists():
        costs.update(json.loads(Path(path).read_text()).get("costs", {}))
    return costs


def _sub_classes(c, v):
    """Yield (new_c, new_v, class) for one-akshara substitutions of (c, v)."""
    if v is None:
        return
    if c is None:  # independent vowel
        for v2 in LENGTH_MAP.get(v, ()):
            yield None, v2, "length"
        for v2 in VOWELS:
            if v2 != v and v2 not in LENGTH_MAP.get(v, ()):
                yield None, v2, "vowel"
        return
    for v2 in LENGTH_MAP.get(v, ()):
        yield c, v2, "length"
    if v == V_PULLI:
        yield c, "அ", "pulli"
    elif v == "அ":
        yield c, V_PULLI, "pulli"
    seen = set(LENGTH_MAP.get(v, ())) | {v, V_PULLI if v == "அ" else None, "அ" if v == V_PULLI else None}
    for v2 in _ALL_V:
        if v2 not in seen:
            yield c, v2, "vowel"
    done = {c}
    for cls, m in (("mayangoli", MAYANGOLI_MAP), ("ocr_cons", OCR_MAP), ("grantha", GRANTHA_MAP)):
        for c2 in m.get(c, ()):
            if c2 not in done:
                done.add(c2)
                yield c2, v, cls
    for c2 in _TAMIL_CONS:
        if c2 not in done:
            yield c2, v, "cons"


def edits1(word: str, costs: dict[str, float], max_cost: float = 9.0, aks: list[str] | None = None):
    """All one-edit variants of ``word`` as (variant, class, cost); classes above ``max_cost`` are skipped."""
    a = aks if aks is not None else split(word)
    n = len(a)
    out = []
    dec = [decompose(x) for x in a]
    for i in range(n):
        c, v = dec[i]
        pre, post = "".join(a[:i]), "".join(a[i + 1:])
        # substitutions
        for c2, v2, cls in _sub_classes(c, v):
            k = costs[cls]
            if k <= max_cost:
                out.append((pre + compose(c2, v2) + post, cls, k))
        # deletion
        if c is not None and v == V_PULLI and i + 1 < n and dec[i + 1][0] == c:
            k = costs["gem_del"]
            if k <= max_cost:
                out.append((pre + post, "gem_del", k))
        elif costs["del"] <= max_cost and n > 2:
            out.append((pre + post, "del", costs["del"]))
        # gemination insert before a consonant akshara
        if c is not None and v != V_PULLI and (i == 0 or dec[i - 1] != (c, V_PULLI)) and costs["gem_ins"] <= max_cost and i > 0:
            out.append((pre + c + PULLI + a[i] + post, "gem_ins", costs["gem_ins"]))
        # swap
        if i + 1 < n and a[i] != a[i + 1] and costs["swap"] <= max_cost:
            out.append((pre + a[i + 1] + a[i] + "".join(a[i + 2:]), "swap", costs["swap"]))
    # generic insertion (expensive; only when allowed)
    if costs["ins"] <= max_cost:
        for i in range(n + 1):
            pre, post = "".join(a[:i]), "".join(a[i:])
            for c2 in _TAMIL_CONS:
                for v2 in (V_PULLI, "அ", "ஆ", "இ", "உ", "ஐ"):
                    out.append((pre + compose(c2, v2) + post, "ins", costs["ins"]))
    # Tamil digit glued to letters -> the look-alike letter (OCR)
    if costs.get("ocr_digit", 9) <= max_cost:
        for i, ch in enumerate(word):
            if ch in DIGIT_LETTER:
                out.append((word[:i] + DIGIT_LETTER[ch] + word[i + 1:], "ocr_digit", costs["ocr_digit"]))
    # code-point ா <-> ர் / ர
    if costs["aa_ra"] <= max_cost:
        for i, ch in enumerate(word):
            if ch == "ா":
                out.append((word[:i] + "ர்" + word[i + 1:], "aa_ra", costs["aa_ra"]))
                out.append((word[:i] + "ர" + word[i + 1:], "aa_ra", costs["aa_ra"]))
        j = word.find("ர்")
        while j >= 0:
            out.append((word[:j] + "ா" + word[j + 2:], "aa_ra", costs["aa_ra"]))
            j = word.find("ர்", j + 1)
    return out


INVERSE = {"ins": "del", "del": "ins", "gem_ins": "gem_del", "gem_del": "gem_ins"}
# classes with a small fan-out; only these are combined into two-edit candidates
NARROW = {"ocr_digit", "length", "pulli", "mayangoli", "ocr_cons", "grantha", "gem_ins", "gem_del", "del", "aa_ra", "swap"}


def op_costs(costs: dict[str, float]) -> dict[str, float]:
    """Costs of operations applied to the OBSERVED word: undoing a writer's deletion is an insertion, etc."""
    return {k: costs[INVERSE.get(k, k)] for k in costs}


def candidates(word: str, is_word, costs: dict[str, float], max_cost: float = 1.6, two_edits: bool = True):
    """Valid words reachable from the observed ``word`` with total cost <= max_cost.

    ``costs`` are writer-side class costs. Returns dict candidate -> (cost, writer-side classes).
    """
    oc = op_costs(costs)
    best: dict[str, tuple[float, tuple[str, ...]]] = {}
    e1 = edits1(word, oc, max_cost)
    for w1, cls, k in e1:
        if w1 != word and is_word(w1):
            if w1 not in best or k < best[w1][0]:
                best[w1] = (k, (INVERSE.get(cls, cls),))
    if two_edits:
        narrow = {k: (v if k in NARROW else 99.0) for k, v in oc.items()}
        for w1, cls, k in e1:
            if cls not in NARROW or k + min(narrow.values()) > max_cost:
                continue
            for w2, cls2, k2 in edits1(w1, narrow, max_cost - k):
                if w2 != word and is_word(w2):
                    if w2 not in best or k + k2 < best[w2][0]:
                        best[w2] = (k + k2, (INVERSE.get(cls, cls), INVERSE.get(cls2, cls2)))
    return best


def classify_pair(wrong: str, right: str, costs: dict[str, float] | None = None) -> str | None:
    """Edit class if ``wrong`` is one edit away from ``right`` (as generated from ``right``), else None."""
    for w1, cls, _ in edits1(right, costs or DEFAULT_COSTS, 9.0):
        if w1 == wrong:
            return cls
    return None
