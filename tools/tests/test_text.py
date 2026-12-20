from sltc_tools.text import aksharas, is_tamil_word, nfc, tamil_share, words


def test_words_keep_marks_with_consonants():
    s = "பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்."
    assert words(s) == ["பொலிஸார்", "வைத்தியசாலைக்குச்", "சென்றனர்", "."]


def test_words_digits_and_latin():
    assert words("2026 SLTC-v1") == ["2026", "SLTC", "-", "v1"] or words("2026 SLTC-v1") == ["2026", "SLTC", "-", "v", "1"]


def test_aksharas_basic():
    assert aksharas("பொலிஸார்") == ["பொ", "லி", "ஸா", "ர்"]
    assert aksharas("வைத்தியசாலை") == ["வை", "த்", "தி", "ய", "சா", "லை"]
    assert "".join(aksharas("தேர்தல்")) == "தேர்தல்"


def test_aksharas_conjuncts():
    assert aksharas("ஸ்ரீலங்கா")[0] == "ஸ்ரீ"
    assert aksharas("க்ஷேத்திரம்")[0] == "க்ஷே"


def test_aksharas_roundtrip_and_independent_vowels():
    w = "அம்மாவுக்கு"
    assert "".join(aksharas(w)) == w and aksharas(w)[0] == "அ"


def test_script_helpers():
    assert is_tamil_word("பாடசாலை") and not is_tamil_word("school")
    assert tamil_share("பாடசாலை school") > 0.5
    assert nfc("தொ") == "தொ"
