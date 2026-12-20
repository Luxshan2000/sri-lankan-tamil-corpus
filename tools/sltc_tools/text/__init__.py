"""Shared Tamil text utilities for SLTC tools.

- ``nfc``: Unicode NFC.
- ``words``: mark-aware word splitting. Tamil vowel signs and the pulli are combining marks
  (Unicode category M); a letters-only rule (``\\p{L}+``, as in the Llama-3 / tiktoken
  pre-tokeniser) splits every Tamil word at each sign. Here marks stay with their consonant.
- ``aksharas``: split a Tamil word into aksharas (consonant + optional vowel sign / pulli),
  keeping the conjuncts க்ஷ and ஸ்ரீ (both encodings) together.
- ``is_tamil_word`` / ``tamil_share``: script tests.
"""

from __future__ import annotations

import unicodedata

import regex

__all__ = ["nfc", "words", "aksharas", "is_tamil_word", "tamil_share", "TAMIL_WORD"]

# A word = letters/marks (any script) or digits; punctuation and spaces are separate tokens.
_WORD = regex.compile(r"[\p{L}\p{M}]+|\p{N}+|[^\s\p{L}\p{M}\p{N}]")
TAMIL_WORD = regex.compile(r"^[஀-௿]+$")

_PULLI = "்"
_VOWEL_SIGNS = set(chr(c) for c in range(0x0BBE, 0x0BCD)) | {"ௗ"}  # ா … ௌ, au length mark
_CONSONANTS = set(chr(c) for c in range(0x0B95, 0x0BBA))
# conjuncts kept as one akshara: க்ஷ (+ optional sign), ஸ்ரீ / ஶ்ரீ
_KSSA = "க்ஷ"
_SRI = ("ஸ்ரீ", "ஶ்ரீ")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def words(text: str) -> list[str]:
    """Mark-aware tokens: words (letters + combining marks), digit runs, single punctuation."""
    return _WORD.findall(text)


def aksharas(word: str) -> list[str]:
    """Split a (Tamil) word into aksharas. Non-Tamil characters become single units."""
    out: list[str] = []
    i, n = 0, len(word)
    while i < n:
        if word.startswith(_SRI[0], i) or word.startswith(_SRI[1], i):
            out.append(word[i:i + 4]); i += 4
            continue
        if word.startswith(_KSSA, i):
            j = i + 3
            if j < n and (word[j] in _VOWEL_SIGNS or word[j] == _PULLI):
                j += 1
            out.append(word[i:j]); i = j
            continue
        ch = word[i]
        j = i + 1
        if ch in _CONSONANTS:
            if j < n and word[j] in _VOWEL_SIGNS:
                j += 1
                if j < n and word[j] == "ௗ":  # ௌ written as ெ + ௗ
                    j += 1
            elif j < n and word[j] == _PULLI:
                j += 1
        out.append(word[i:j]); i = j
    return out


def is_tamil_word(token: str) -> bool:
    return bool(TAMIL_WORD.match(token))


def tamil_share(text: str) -> float:
    """Share of letters/marks that are Tamil."""
    lm = [c for c in text if unicodedata.category(c)[0] in "LM"]
    if not lm:
        return 0.0
    return sum(1 for c in lm if "஀" <= c <= "௿") / len(lm)


# ---------------------------------------------------------------------------------------------
# Akshara inventory and boundaries (added for the tokenizer; used by tokenizer/ and its eval)

_INDEPENDENT = "அஆஇஈஉஊஎஏஐஒஓஔஃௐ"
_SIGNS_ORDERED = "ாிீுூெேைொோௌ"


def akshara_inventory() -> list[str]:
    """Every well-formed Tamil akshara of modern NFC text, in a fixed order.

    23 consonants (incl. Grantha ஜ ஶ ஷ ஸ ஹ) and the conjunct க்ஷ, each bare, with each of the
    11 vowel signs and with the pulli (24 x 13 = 312); ஸ்ரீ and ஶ்ரீ; 13 independent vowels
    incl. ஃ, and ௐ. 328 units. The order never changes (tokenizer artefacts depend on it).
    """
    cons = [c for c in sorted(_CONSONANTS) if unicodedata.category(c) == "Lo"] + [_KSSA]
    out: list[str] = []
    for c in cons:
        out.append(c)
        out.extend(c + s for s in _SIGNS_ORDERED)
        out.append(c + _PULLI)
    out.extend(_SRI)
    out.extend(_INDEPENDENT)
    return out


def akshara_starts(text: str) -> set[int]:
    """Code-point offsets at which an akshara (or any other single unit) starts, plus len(text).

    A token boundary at an offset outside this set falls inside an akshara."""
    pos, out = 0, {0}
    for a in aksharas(text):
        pos += len(a)
        out.add(pos)
    return out


__all__ += ["akshara_inventory", "akshara_starts"]
