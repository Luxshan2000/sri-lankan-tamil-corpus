"""Turn running text into LM token sentences for the completer.

Rules (identical at build, evaluation and query time):
- NFC, then the shared mark-aware word splitter (``sltc_tools.text.words``).
- A Tamil-script word stays as it is (it is a candidate for suggestion).
- A digit run becomes ``<num>``; any other letter word (Latin, Sinhala, mixed) becomes ``<lat>``.
- ``. ! ? ।`` and line breaks end a sentence; other punctuation is dropped.
- Rare Tamil words are mapped to ``<unk>`` by the model, not here.
"""

from __future__ import annotations

import unicodedata

from sltc_tools.text import is_tamil_word, nfc, words

BOS, UNK, NUM, LAT = "<s>", "<unk>", "<num>", "<lat>"
SPECIALS = (BOS, UNK, NUM, LAT)
_SENT_END = frozenset(".!?।")


def classify(tok: str) -> str | None:
    """Map one token from ``words()`` to an LM token; None = punctuation (dropped)."""
    if is_tamil_word(tok):
        return tok
    cat = unicodedata.category(tok[0])
    if cat[0] == "N":
        return NUM
    if cat[0] in "LM":
        return LAT
    return None


def sentences(text: str) -> list[list[str]]:
    """Split text into sentences of LM tokens (Tamil words, <num>, <lat>)."""
    out: list[list[str]] = []
    for line in nfc(text).split("\n"):
        cur: list[str] = []
        for tok in words(line):
            if tok in _SENT_END:
                if cur:
                    out.append(cur)
                cur = []
                continue
            t = classify(tok)
            if t is not None:
                cur.append(t)
        if cur:
            out.append(cur)
    return out


def split_cursor(text_before_cursor: str) -> tuple[list[str], str]:
    """Return (LM tokens of the current sentence before the word, typed prefix of the current word).

    The prefix is "" when the cursor follows a space or punctuation (next-word mode) or when the
    word being typed is not Tamil script. Only the current line and sentence are used as context.
    """
    t = nfc(text_before_cursor).rsplit("\n", 1)[-1]
    toks = words(t)
    prefix = ""
    if toks and not t[-1].isspace() and t.endswith(toks[-1]) and is_tamil_word(toks[-1]):
        prefix = toks.pop()
    ctx: list[str] = []
    for tok in toks:
        if tok in _SENT_END:
            ctx = []
            continue
        c = classify(tok)
        if c is not None:
            ctx.append(c)
    return ctx, prefix
