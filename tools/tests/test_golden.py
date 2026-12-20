"""The shipped models give exactly the reference outputs recorded when the tools were built."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "golden.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", GOLDEN["tokenizer"], ids=lambda c: c["text"][:20])
def test_tokenizer(case):
    from sltc_tools.tokenizer import load
    tok = load()
    assert tok.tokenize(case["text"]) == case["pieces"]
    assert tok.encode(case["text"]) == case["ids"]


@pytest.mark.parametrize("case", GOLDEN["spell"], ids=lambda c: c["text"][:20])
def test_spell(case):
    from sltc_tools.spell import check
    got = [[list(span), w, sugg, kind] for span, w, sugg, kind in check(case["text"])]
    assert got == case["flags"]


@pytest.mark.parametrize("case", GOLDEN["complete"], ids=lambda c: c["text"][:20])
def test_complete(case):
    from sltc_tools.complete import Completer
    assert Completer.load().complete(case["text"], k=3) == case["suggestions"]
