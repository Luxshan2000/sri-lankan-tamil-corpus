"""Tests for the SLTC spell checker: edit classes, and behaviour of the shipped checker."""

from __future__ import annotations

import pytest

from sltc_tools.spell import check, get_checker
from sltc_tools.spell.candidates import DEFAULT_COSTS, classify_pair, edits1
from sltc_tools.spell.tamil import compose, decompose, split

WORDS = ["பள்ளி", "அரசாங்கம்", "வைத்தியசாலை", "பொலிஸார்", "ஸ்ரீலங்கா", "க்ஷேத்திரம்", "அம்மாவுக்கு"]


# ------------------------------------------------------------------------------------ letters and edits
def test_akshara_algebra_round_trip():
    for w in WORDS:
        aks = split(w)
        assert "".join(aks) == w
        for a in aks:
            c, v = decompose(a)
            if v is not None:
                assert compose(c, v) == a
    assert decompose("க்") == ("க", "pulli") and decompose("கா") == ("க", "ஆ") and decompose("அ") == (None, "அ")


@pytest.mark.parametrize("wrong, right, cls", [
    ("பல்லி", "பள்ளி", None),            # two edits
    ("பள்லி", "பள்ளி", "mayangoli"),     # ல/ள
    ("மனம்", "மணம்", "mayangoli"),       # ன/ண
    ("மரம்", "மறம்", "mayangoli"),       # ர/ற
    ("அவார்", "அவர்", "length"),         # vowel length
    ("அவர", "அவர்", "pulli"),            # missing pulli
    ("கடசி", "கட்சி", "pulli"),
    ("பளி", "பள்ளி", "gem_del"),         # missing doubled consonant
    ("அவ்வர்", "அவர்", "gem_ins"),       # extra doubled consonant
    ("அரசங்கம்", "அரசாங்கம்", "length"),
])
def test_edit_classes(wrong, right, cls):
    assert classify_pair(wrong, right) == cls


def test_cheap_tamil_confusions_cost_less():
    costs = {cls: k for _, cls, k in edits1("பள்ளி", DEFAULT_COSTS)}
    assert costs["mayangoli"] < costs["cons"] and costs["length"] < costs["vowel"]


# ------------------------------------------------------------------------------------ shipped checker
@pytest.fixture(scope="module")
def checker():
    return get_checker()


def test_tuned_configuration_is_loaded(checker):
    cfg = checker.cfg
    assert (cfg.K, cfg.margin_nonword, cfg.margin_rare, cfg.in_protect_count) == (3.0, 2.0, 4.0, 10)
    assert cfg.accept_sandhi and not cfg.use_morph


@pytest.mark.parametrize("text", [
    "பொலிஸார் விசாரணை நடத்தினர்.",
    "அவர் வைத்தியசாலைக்கு சென்றனர்",
    "ஜனாதிபதி இன்று பாராளுமன்றத்தில் உரையாற்றினார்.",
    "இந்த திட்டம் தொடர்பில் அமைச்சர் கருத்து தெரிவித்தார்.",
    "",
    "Colombo 2024, COVID-19.",
])
def test_correct_text_is_not_flagged(checker, text):
    assert checker.check(text) == []


def test_spelling_error_is_corrected(checker):
    text = "பாடசாளையில் மாணவர்கள் கல்வி கற்கின்றனர்."
    (s, e), word, sugg, kind = checker.check(text)[0]
    assert text[s:e] == word == "பாடசாளையில்" and sugg[0] == "பாடசாலையில்" and kind == "spelling"


def test_encoding_residue_is_repaired():
    text = "பொலிஸார் வைத்தியசாலைக்கு சென்றனா்."
    assert check(text) == [((25, 33), "சென்றனா்", ["சென்றனர்"], "encoding")]


def test_sri_lankan_forms_are_never_flagged(checker):
    for w in ["பொலிஸ்", "வைத்தியசாலை", "பாடசாலை", "திகதி", "ஊடகவியலாளர்", "சட்டத்தரணி", "டொலர்", "ஒக்டோபர்"]:
        assert checker.lex.is_valid(w), w
        assert checker.check(f"அவர் {w} பற்றி கூறினார்") == [], w


def test_indian_spellings_are_accepted(checker):
    for w in ("மருத்துவமனை", "பள்ளி", "தேதி", "வழக்கறிஞர்", "டாலர்"):
        assert checker.check(f"அவர் {w} பற்றி கூறினார்") == [], w


def test_spans_refer_to_the_input(checker):
    text = "அவர் வைத்தியசாளைக்கு அனுமதிக்கப்பட்டார்."
    out = checker.check(text)
    assert out
    for (s, e), word, _, _ in out:
        assert text[s:e] == word
