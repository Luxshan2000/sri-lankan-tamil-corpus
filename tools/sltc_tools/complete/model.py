"""Query-time n-gram model and the ``Completer`` front end.

Word ids follow sorted (code point) order, so the words that start with a typed prefix are one
contiguous id range [lo, hi) found by two binary searches in the sorted vocabulary. That sorted
array is the prefix trie: no extra structure is needed. Bigram and trigram follower lists are
sorted by id, so the followers that match the prefix are again one slice.

Score of a candidate w after context (u, v) (backoff form of interpolated KN, natural log):
  log P(w|u,v) = tri_logp[uvw]                      if the trigram is stored
               = tri_bow[uv] + log P(w|v)           else (tri_bow = 0 if context uv is unseen)
  log P(w|v)   = bi_logp[vw] if stored, else bi_bow[v] + uni_logp[w]
"""

from __future__ import annotations

import bisect
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from sltc_tools._paths import model_dir

from .tokens import BOS, LAT, NUM, SPECIALS, UNK, split_cursor

_ARRAYS = ("uni_logp", "uni_count", "bi_off", "bi_w", "bi_logp", "bi_bow",
           "tri_ctx", "tri_off", "tri_w", "tri_logp", "tri_bow")
_TOP_END = "\U0010ffff"


@dataclass(frozen=True)
class Suggestion:
    word: str
    logp: float


class NgramModel:
    def __init__(self, path: str | Path, mmap: bool = True):
        self.path = Path(path)
        self.meta = json.loads((self.path / "meta.json").read_text(encoding="utf-8"))
        vocab = (self.path / "vocab.txt").read_text(encoding="utf-8").split("\n")[:-1]
        self.n = int(self.meta["n_words"])
        self.words: list[str] = vocab[: self.n]
        self.V = len(vocab)
        self.ids = {w: i for i, w in enumerate(vocab)}
        mode = "r" if mmap else None
        for k in _ARRAYS:
            setattr(self, k, np.load(self.path / f"{k}.npy", mmap_mode=mode))
        # small hot arrays in RAM
        self.uni_logp = np.asarray(self.uni_logp, dtype=np.float32)
        self.bi_bow = np.asarray(self.bi_bow, dtype=np.float32)
        self.bi_off = np.asarray(self.bi_off)
        self.tri_ctx = np.asarray(self.tri_ctx)
        self.sid = {t: self.n + k for k, t in enumerate(SPECIALS)}
        self._uni_order_all = np.argsort(-self.uni_logp[: self.n], kind="stable")[:256]

    # --- vocabulary interface (lexicon-like) -------------------------------------------------
    def count(self, word: str) -> int:
        i = self.ids.get(word)
        return int(self.uni_count[i]) if i is not None and i < self.n else 0

    def __contains__(self, word: str) -> bool:
        i = self.ids.get(word)
        return i is not None and i < self.n

    def token_id(self, tok: str | None) -> int:
        if tok is None:
            return self.sid[BOS]
        i = self.ids.get(tok)
        if i is not None:
            return i
        return self.sid[UNK]

    def prefix_range(self, prefix: str) -> tuple[int, int]:
        if not prefix:
            return 0, self.n
        lo = bisect.bisect_left(self.words, prefix)
        hi = bisect.bisect_left(self.words, prefix + _TOP_END, lo)
        return lo, hi

    # --- scoring --------------------------------------------------------------------------------
    def topk(self, prefix: str, u: int, v: int, k: int = 3, m_uni: int = 48) -> list[tuple[int, float]]:
        """Top-k word ids (with log-probs) that start with ``prefix`` after context ids (u, v)."""
        lo, hi = self.prefix_range(prefix)
        if lo >= hi:
            return []
        # bigram followers of v inside [lo, hi)
        s, e = int(self.bi_off[v]), int(self.bi_off[v + 1])
        f = self.bi_w[s:e]
        a, b = np.searchsorted(f, lo), np.searchsorted(f, hi)
        bf = np.asarray(f[a:b], dtype=np.int64)
        bl = np.asarray(self.bi_logp[s + a:s + b], dtype=np.float32)
        # trigram followers of (u, v)
        key = np.uint64(u * self.V + v)
        j = int(np.searchsorted(self.tri_ctx, key))
        tri_bow = 0.0
        if j < len(self.tri_ctx) and self.tri_ctx[j] == key:
            tri_bow = float(self.tri_bow[j])
            s3, e3 = int(self.tri_off[j]), int(self.tri_off[j + 1])
            f3 = self.tri_w[s3:e3]
            a3, b3 = np.searchsorted(f3, lo), np.searchsorted(f3, hi)
            tf = np.asarray(f3[a3:b3], dtype=np.int64)
            tl = np.asarray(self.tri_logp[s3 + a3:s3 + b3], dtype=np.float32)
        else:
            tf = tl = None
        score_b = bl + tri_bow
        if tf is not None and len(tf):
            pos = np.searchsorted(bf, tf)  # every stored trigram's bigram suffix is stored
            score_b[pos] = tl
        # best unigram-backoff candidates in the range
        if not prefix:
            uc = self._uni_order_all[:m_uni].astype(np.int64)
        elif hi - lo <= m_uni:
            uc = np.arange(lo, hi, dtype=np.int64)
        else:
            sl = self.uni_logp[lo:hi]
            uc = np.argpartition(-sl, m_uni)[:m_uni].astype(np.int64) + lo
        if len(bf):
            p = np.searchsorted(bf, uc)
            p[p >= len(bf)] = 0
            uc = uc[bf[p] != uc] if len(bf) else uc
        score_u = self.uni_logp[uc] + float(self.bi_bow[v]) + tri_bow
        cand = np.concatenate([bf, uc])
        score = np.concatenate([score_b, score_u])
        if len(cand) > k:
            top = np.argpartition(-score, k)[:k]
        else:
            top = np.arange(len(cand))
        top = top[np.argsort(-score[top], kind="stable")]
        return [(int(cand[i]), float(score[i])) for i in top]

    def suggest(self, prefix: str, context: list[str] | tuple[str, ...], k: int = 3) -> list[Suggestion]:
        ctx = list(context)[-2:]
        while len(ctx) < 2:
            ctx.insert(0, None)
        u, v = self.token_id(ctx[0]), self.token_id(ctx[1])
        return [Suggestion(self.words[i], lp) for i, lp in self.topk(prefix, u, v, k)]


DEFAULT_ROOT = model_dir("completer")
DEFAULT_MODEL = "lk_default"


class Completer:
    """Word completion and next-word prediction for Tamil (one model, trained on Sri Lankan Tamil).

    >>> c = Completer.load()                       # the default build
    >>> c.complete("யாழ்ப்பாணம் மாவட்ட செய")         # in-word: words starting with 'செய'
    >>> c.complete("யாழ்ப்பாணம் மாவட்ட ")           # next word after a space

    ``path`` loads another build directory (e.g. a smaller pruning level); there is no
    variety switch. Indian Tamil is an evaluation set only.
    """

    def __init__(self, model: NgramModel):
        self.model = model

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Completer":
        return cls(NgramModel(path if path is not None else DEFAULT_ROOT / DEFAULT_MODEL))

    def complete(self, text_before_cursor: str, k: int = 3) -> list[str]:
        """Suggestions for the cursor position: completions of the word being typed, or the next
        word if the cursor follows a space/punctuation."""
        ctx, prefix = split_cursor(text_before_cursor)
        return [s.word for s in self.model.suggest(prefix, ctx, k)]

    def complete_word(self, prefix: str, context: list[str] | tuple[str, ...] = (), k: int = 3) -> list[Suggestion]:
        return self.model.suggest(prefix, context, k)

    def next_word(self, context: list[str] | tuple[str, ...] = (), k: int = 3) -> list[Suggestion]:
        return self.model.suggest("", context, k)


__all__ = ["Completer", "NgramModel", "Suggestion", "DEFAULT_ROOT", "DEFAULT_MODEL", "BOS", "UNK", "NUM", "LAT"]
