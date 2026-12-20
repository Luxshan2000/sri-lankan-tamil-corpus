"""Tests for sltc_tools.repair (deterministic encoding-repair rules)."""

from __future__ import annotations

import pytest

from sltc_tools.repair import RULES, repair, repair_word
from sltc_tools.repair.rules import GATE_MIN_COUNT, GATED

KNOWN = {"மற்றும்": 80000, "குறித்த": 9000, "சண்டை": 4000, "தொடர்பில்": 9000, "அவர்": 90000, "நடந்தது": 500}


def known(w: str) -> int:
    return KNOWN.get(w, 0)


@pytest.mark.parametrize("residue, fixed, rule", [
    ("தமி‍ழ்", "தமிழ்", "R00_invisible"),
    ("ஆசிரியா்", "ஆசிரியர்", "R01_aa_pulli"),
    ("தோ்தல்", "தேர்தல்", "R01_aa_pulli"),          # ே + ா + ் before NFC
    ("தோ்தல்", "தேர்தல்", "R02_o_pulli"),
    ("ஜொ்மனியில்", "ஜெர்மனியில்", "R02_o_pulli"),
    ("உயிாிழந்த", "உயிரிழந்த", "R03_aa_i"),
    ("தொிவித்தார்", "தெரிவித்தார்", "R04_o_i"),
    ("வௌியிட்ட", "வெளியிட்ட", "R05_au_sign"),
    ("நல்லுார்", "நல்லூர்", "R06_u_aa"),
    ("ஆலாேசனை", "ஆலோசனை", "R07_aa_e"),
])
def test_ungated_rules(residue, fixed, rule):
    out, fired = repair_word(residue)
    assert out == fixed
    assert rule in fired


def test_gated_rules_need_a_frequent_result():
    assert GATED >= {"R09_double_sign", "R10_i_pulli"} and GATE_MIN_COUNT == 200
    assert repair_word("மற்றும்்")[0] == "மற்றும்்"                      # no lexicon: gated rule does not fire
    assert repair_word("மற்றும்்", known=known) == ("மற்றும்", ["R09_double_sign"])
    assert repair_word("குறி்த்த", known=known) == ("குறித்த", ["R10_i_pulli"])
    assert repair_word("குறி்த்தது", known=known)[0] == "குறி்த்தது"      # result is not a frequent word


def test_dropped_rules_are_off_by_default():
    dropped = {r.id for r in RULES if not r.kept}
    assert dropped == {"R08_o_aa", "R11_letterspaced"}
    assert repair_word("தொாடர்பில்", known=known)[0] == "தொாடர்பில்"     # R08 measured and dropped
    text = "அவர் ச ண் டை நடந்தது"
    assert repair(text, known=known) == (text, [])                       # R11 measured and dropped
    out, edits = repair(text, known=known, rules={"R11_letterspaced"})
    assert out == "அவர் சண்டை நடந்தது" and edits[0].rules == ("R11_letterspaced",)


def test_u_aa_only_after_split_glyph_letters():
    assert repair_word("இதன்புாது")[0] == "இதன்புாது"


@pytest.mark.parametrize("text", [
    "பொலிஸார் வைத்தியசாலைக்கு சென்றனர்.", "அவர் 2024 ஆம் ஆண்டு COVID-19 பற்றி கூறினார்", "கௌரவ அமைச்சர் வெளியிட்டார்",
    "தொடர்பில் தெரிவித்தார்; நூல் வெளியீடு", "",
])
def test_correct_text_is_untouched(text):
    assert repair(text, known=known) == (text, [])


def test_edit_spans_refer_to_input_and_repair_is_idempotent():
    text = "அவா் தோ்தல் பற்றி தொிவித்தார்."
    out, edits = repair(text)
    assert out == "அவர் தேர்தல் பற்றி தெரிவித்தார்."
    assert [text[e.start:e.end] for e in edits] == [e.before for e in edits] == ["அவா்", "தோ்தல்", "தொிவித்தார்"]
    assert [e.after for e in edits] == ["அவர்", "தேர்தல்", "தெரிவித்தார்"]
    assert repair(out) == (out, [])


def test_non_tamil_words_and_plain_nfc():
    assert repair("café naïve") == ("café naïve", [])
    decomposed = "க\u0bc6\u0bbe"  # ெ + ா, which NFC composes to ொ
    out, edits = repair(decomposed + "ழும்பு")
    assert out == "கொழும்பு" and edits == []                              # NFC alone is not reported
    assert repair(decomposed + "ழும்பு", report_nfc=True)[1][0].rules == ("nfc",)


def test_every_kept_rule_has_an_example_that_it_repairs():
    for r in RULES:
        if not r.kept or r.id in GATED:
            continue
        before, after = [x.strip() for x in r.example.split("->")]
        assert repair_word(before)[0] == after, r.id
