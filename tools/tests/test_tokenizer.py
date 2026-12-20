"""Tests for the SLTC tokenizer on the shipped model (sltc_ta_48k)."""

import random
import unicodedata

import pytest

from sltc_tools.text import akshara_inventory, akshara_starts
from sltc_tools.tokenizer import DEFAULT_MODEL, RESERVED, SPECIALS, load

EXAMPLE = "பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்"
MIXED = [
    EXAMPLE,
    "இலங்கை Sri Lanka 2026-11-30 அன்று ௧௨௩ ரூபா.",
    "Hello, world! 3.14159 and 1,000,000",
    "முதல் வரி\nஇரண்டாம் வரி\n\n  உள்தள்ளல்\tதாவல்",
    "எமோஜி 😀👍🏽 சோதனை",
    "ஸ்ரீலங்கா க்ஷேத்திரம் ஜனாதிபதி ஹோட்டல் ஷரீஆ",
    "a\u200cb இ\u200cஅ",
    "  முன் இடைவெளி மற்றும் பின் இடைவெளி  ",
    "سلام عليكم ශ්‍රී ලංකාව",
]


@pytest.fixture(scope="module")
def tok():
    return load()


def test_default_model(tok):
    assert DEFAULT_MODEL == "sltc_ta_48k"
    assert tok.vocab_size == len(tok) == 48000


def test_specials_and_reserved_ids(tok):
    assert SPECIALS == {"<pad>": 0, "<unk>": 1, "<s>": 2, "</s>": 3, "<mask>": 4}
    for piece, i in SPECIALS.items():
        assert tok.id_to_piece(i) == piece
    reserved = [tok.piece_to_id(r) for r in RESERVED]
    assert reserved == list(range(5, 5 + len(RESERVED)))
    assert all(tok.sp.is_control(i) for i in reserved + [SPECIALS["<mask>"]])
    for tag in ("<ta-LK>", "<ta-IN>"):  # no variety tags
        assert tok.piece_to_id(tag) == tok.unk_id
    assert not set(tok.encode("<mask> <reserved_00> பொலிஸ்")) & set(reserved + [SPECIALS["<mask>"]])
    ids = tok.encode("பொலிஸ்", add_bos=True, add_eos=True)
    assert ids[0] == SPECIALS["<s>"] and ids[-1] == SPECIALS["</s>"]
    assert tok.decode(ids) == "பொலிஸ்"


@pytest.mark.parametrize("text", MIXED)
def test_round_trip(tok, text):
    assert tok.decode(tok.encode(text)) == unicodedata.normalize("NFC", text)


def test_no_akshara_split_example(tok):
    starts = akshara_starts(EXAMPLE)
    spans = tok.spans(EXAMPLE)
    assert spans and all(s in starts for _, s, _ in spans)
    for piece in tok.tokenize(EXAMPLE):
        core = piece.lstrip("▁")
        assert not core or not unicodedata.category(core[0]).startswith("M"), piece


def test_no_akshara_split_random_words(tok):
    rng = random.Random(1)
    inv = akshara_inventory()
    text = " ".join("".join(rng.choice(inv) for _ in range(rng.randint(2, 8))) for _ in range(300))
    starts = akshara_starts(text)
    bad = [(s, text[s - 2:s + 2]) for _, s, e in tok.spans(text) if e > s and s not in starts]
    # only the conjuncts க்ஷ / ஸ்ரீ may be split
    assert all(any(c in t for c in ("ஷ", "ஸ்ர", "ஶ்ர")) for _, t in bad), bad[:5]


def test_nfc_applied(tok):
    decomposed = "த\u0bc6\u0bbeழி"  # த + ெ + ா + ழி  (NFC: தொழி)
    assert unicodedata.normalize("NFC", decomposed) != decomposed
    assert tok.encode(decomposed) == tok.encode(unicodedata.normalize("NFC", decomposed))


def test_digits_split_and_newline_piece(tok):
    pieces = tok.tokenize("ஆண்டு 2026 ௨௦௨௬\nமுடிவு")
    digits = [p.lstrip("▁") for p in pieces if any(c.isdigit() for c in p)]
    assert all(len(p) == 1 for p in digits if not p.startswith("<0x")), pieces
    assert "\n" in pieces


def test_byte_fallback_no_unk(tok):
    ids = tok.encode("𝔘𝔫𝔦𝔠𝔬𝔡𝔢 ꯀꯥꯡ")
    assert tok.unk_id not in ids
    assert any(tok.sp.is_byte(i) for i in ids)


def test_common_sri_lankan_words_are_single_pieces(tok):
    for w in ("பொலிஸார்", "பாடசாலை", "வைத்தியசாலை", "ஜனாதிபதி", "அமைச்சர்"):
        assert tok.tokenize(w) == ["▁" + w]
