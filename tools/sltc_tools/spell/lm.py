"""Compact word-bigram language model with stupid backoff (Brants et al. 2007), trained on SL text.

Vocabulary: lexicon types with SL count >= 3 in >= 2 SL sources, plus <s> (sentence boundary), <unk>, <num>, <lat>.
Bigrams: counted on the hash-sampled stream of SL training text (stratum-weighted: 20% of the documents
of the six news-dominated strata, 40% of official text, 100% of the small strata; after encoding repair), pruned
to count >= 2. Unigrams: unweighted SL counts of the whole lexicon (more data than the stream).

    S(w | v) = c(v, w) / c(v)            if c(v, w) > 0
             = ALPHA * c(w) / N          otherwise          (ALPHA = 0.4)

Stored as ``models/spell/lm.npz`` (sorted int64 bigram keys v * V + w, int32 counts, int64 context totals,
unigram counts) + ``lm.vocab.txt.gz``. KenLM was not used (no pip wheel builds cleanly here without a C++ tool
chain; the bigram model needs nothing beyond NumPy).
"""

from __future__ import annotations

import gzip
import math
from pathlib import Path

import numpy as np

from sltc_tools._paths import model_dir

SPELL_DIR = model_dir("spell")
BOS, UNK, NUM, LAT = "<s>", "<unk>", "<num>", "<lat>"
SPECIALS = [BOS, UNK, NUM, LAT]
ALPHA = 0.4
MIN_BIGRAM = 2


class BigramLM:
    def __init__(self, path: Path = SPELL_DIR):
        z = np.load(path / "lm.npz")
        self.keys, self.bc = z["keys"], z["counts"]
        self.ctx, self.uni = z["ctx"], z["uni"]
        self.N = float(self.uni.sum())
        self.vocab = gzip.open(path / "lm.vocab.txt.gz", "rt", encoding="utf-8").read().split("\n")[:-1]
        self.V = len(self.vocab)
        self.id = {w: i for i, w in enumerate(self.vocab)}
        self.unk = self.id[UNK]

    def wid(self, w: str) -> int:
        return self.id.get(w, self.unk)

    def bigram(self, v: int, w: int) -> int:
        k = v * self.V + w
        j = int(np.searchsorted(self.keys, k))
        return int(self.bc[j]) if j < len(self.keys) and self.keys[j] == k else 0

    def logp(self, w: str | int, v: str | int) -> float:
        """log10 S(w | v) with stupid backoff (not a normalised probability)."""
        wi = w if isinstance(w, int) else self.wid(w)
        vi = v if isinstance(v, int) else self.wid(v)
        c = self.bigram(vi, wi)
        if c > 0 and self.ctx[vi] > 0:
            return math.log10(c / self.ctx[vi])
        return math.log10(ALPHA * max(self.uni[wi], 0.5) / self.N)

    def context_score(self, prev: str | None, w: str, nxt: str | None) -> float:
        s = self.logp(w, prev if prev is not None else BOS)
        if nxt is not None:
            s += self.logp(nxt, w)
        return s
