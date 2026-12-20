"""SLTC tokenizer: one SentencePiece Unigram tokenizer for Tamil, trained on Sri Lankan Tamil.

    from sltc_tools.tokenizer import load
    tok = load()                       # the released model sltc_ta_48k
    ids = tok.encode("பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்", add_bos=True)
    tok.decode(ids)

Design (paper, Section 7 and Appendix H): Unigram with byte fallback, identity normalisation on
NFC text, digits split, newlines and space runs kept, ZWNJ not a word break. During training each
Tamil akshara was written as one private-use character, so no piece starts or ends inside an
akshara; pieces were then mapped back to normal Unicode. The shipped file is therefore a plain
SentencePiece model, and encoding = NFC + SentencePiece. ``encode`` applies NFC itself.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import Iterable

from sltc_tools._paths import model_dir

MODELS_DIR = model_dir("tokenizer")
DEFAULT_MODEL = "sltc_ta_48k"    # 48,000 pieces (paper, Appendix H)

N_RESERVED = 64
RESERVED = [f"<reserved_{i:02d}>" for i in range(N_RESERVED)]
SPECIALS = {"<pad>": 0, "<unk>": 1, "<s>": 2, "</s>": 3, "<mask>": 4}   # reserved ids follow (5-68)

__all__ = ["load", "SLTCTokenizer", "SPECIALS", "RESERVED", "DEFAULT_MODEL", "MODELS_DIR"]


class SLTCTokenizer:
    """Thin wrapper over a SentencePieceProcessor that applies NFC and handles the special ids."""

    def __init__(self, model_file: str | Path):
        import sentencepiece as spm
        self.model_file = Path(model_file)
        self.sp = spm.SentencePieceProcessor(model_file=str(model_file))
        self.special_ids = {s: self.sp.piece_to_id(s) for s in list(SPECIALS) + RESERVED}
        self.reserved_ids = [self.sp.piece_to_id(r) for r in RESERVED]
        for s, i in SPECIALS.items():
            if self.sp.id_to_piece(i) != s:
                raise ValueError(f"{model_file}: id {i} is {self.sp.id_to_piece(i)!r}, expected {s!r}")

    # --- basic properties
    @property
    def vocab_size(self) -> int:
        return self.sp.get_piece_size()

    def __len__(self) -> int:
        return self.vocab_size

    pad_id = property(lambda self: SPECIALS["<pad>"])
    unk_id = property(lambda self: SPECIALS["<unk>"])
    bos_id = property(lambda self: SPECIALS["<s>"])
    eos_id = property(lambda self: SPECIALS["</s>"])
    mask_id = property(lambda self: SPECIALS["<mask>"])

    @staticmethod
    def normalize(text: str) -> str:
        return unicodedata.normalize("NFC", text)

    # --- encode / decode
    def encode(self, text: str, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        ids = self.sp.encode(self.normalize(text))
        if add_bos:
            ids = [self.bos_id] + ids
        if add_eos:
            ids = ids + [self.eos_id]
        return ids

    def encode_batch(self, texts: Iterable[str], **kw) -> list[list[int]]:
        return [self.encode(t, **kw) for t in texts]

    def tokenize(self, text: str) -> list[str]:
        return self.sp.encode(self.normalize(text), out_type=str)

    def decode(self, ids: Iterable[int]) -> str:
        """Control ids (specials and reserved ids) are dropped."""
        return self.sp.decode([int(i) for i in ids])

    def id_to_piece(self, i: int) -> str:
        return self.sp.id_to_piece(i)

    def piece_to_id(self, p: str) -> int:
        return self.sp.piece_to_id(p)

    def spans(self, text: str) -> list[tuple[int, int, int]]:
        """(id, start, end) per token, offsets in code points of the NFC text. Byte-fallback
        tokens of one character share that character's span."""
        t = self.normalize(text)
        b2c = _byte_to_char(t)
        out = []
        pending = []
        for p in _proto(self.sp, t).pieces:
            if p.begin == p.end:
                pending.append(p.id)
                continue
            s, e = b2c[p.begin], b2c[p.end]
            for i in pending:
                out.append((i, s, e))
            pending = []
            out.append((p.id, s, e))
        for i in pending:
            out.append((i, len(t), len(t)))
        return out


def _proto(sp, t: str):
    """Pieces with byte offsets (the keyword changed between SentencePiece releases)."""
    try:
        return sp.encode(t, return_type="proto")
    except TypeError:
        return sp.encode(t, out_type="immutable_proto")


def _byte_to_char(t: str) -> dict:
    m, b = {}, 0
    for i, ch in enumerate(t):
        m[b] = i
        b += len(ch.encode("utf-8"))
    m[b] = len(t)
    return m


def load(name_or_path: str | Path | None = None) -> SLTCTokenizer:
    """Load a trained tokenizer by name (models dir) or by path to a .model file."""
    if name_or_path is None:
        name_or_path = DEFAULT_MODEL
    p = Path(name_or_path)
    if p.suffix != ".model":
        p = MODELS_DIR / f"{name_or_path}.model"
    if not p.exists():
        raise FileNotFoundError(f"{p} not found: the released model is {DEFAULT_MODEL}; "
                                "set SLTC_TOOLS_MODELS if the model files live elsewhere")
    return SLTCTokenizer(p)
