"""Tests for the SLTC word completer: token rules and the shipped model (lk_default)."""

from __future__ import annotations

import inspect

import pytest

from sltc_tools.complete import Completer, sentences, split_cursor
from sltc_tools.complete.tokens import LAT, NUM, SPECIALS


def test_sentences_and_classes():
    out = sentences("யாழ்ப்பாணம் 2024 COVID செய்தி. புதிய வரி\nஅடுத்த")
    assert out == [["யாழ்ப்பாணம்", NUM, LAT, "செய்தி"], ["புதிய", "வரி"], ["அடுத்த"]]


def test_split_cursor():
    assert split_cursor("யாழ்ப்பாணம் மாவட்ட செய") == (["யாழ்ப்பாணம்", "மாவட்ட"], "செய")
    assert split_cursor("யாழ்ப்பாணம் மாவட்ட ") == (["யாழ்ப்பாணம்", "மாவட்ட"], "")
    assert split_cursor("முதல் வரி. அடுத்த ") == (["அடுத்த"], "")
    assert split_cursor("") == ([], "")


@pytest.fixture(scope="module")
def comp():
    return Completer.load()


def test_model_is_the_released_one(comp):
    meta = comp.model.meta
    assert meta["name"] == "lk_default" and meta["release"] == "SLTC v1.0"
    assert set(meta["corpora"]) == {"sl"} and meta["bytes"] <= 30_000_000
    assert comp.model.n == meta["n_words"] == 300_000


def test_in_word_completion_keeps_the_prefix(comp):
    for prefix in ("பாடசா", "வைத்", "செய", "அமை"):
        out = comp.complete(f"அவர் {prefix}", k=3)
        assert len(out) == 3 and all(w.startswith(prefix) for w in out), (prefix, out)


def test_next_word_prediction(comp):
    out = comp.complete("யாழ்ப்பாணம் மாவட்ட ", k=5)
    assert len(out) == 5 and len(set(out)) == 5


def test_specials_never_suggested(comp):
    for text in ("", "2024 ", "COVID ", "அவர் "):
        assert not set(comp.complete(text, k=10)) & set(SPECIALS)


def test_scores_are_sorted(comp):
    sugg = comp.complete_word("பாட", ["அவர்"], k=5)
    lps = [s.logp for s in sugg]
    assert lps == sorted(lps, reverse=True)


def test_no_variety_switch_in_public_api():
    assert list(inspect.signature(Completer.load).parameters) == ["path"]
    assert list(inspect.signature(Completer.complete).parameters) == ["self", "text_before_cursor", "k"]
    assert not any(t in ("<ta-LK>", "<ta-IN>") for t in SPECIALS)
