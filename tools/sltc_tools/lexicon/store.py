"""On-disk format and loader of the SL-aware lexicon.

Files in ``models/spell/lexicon/``:
- ``lexicon.words.txt.gz``  one word per line (UTF-8, NFC), ordered by total count (descending)
- ``lexicon.npz``           arrays aligned with the word list:
    counts   int32 [n, 14]  SL counts per stratum (13 columns, ``columns`` order) + IN count (last column)
    nsrc_sl  uint8 [n]      number of SL training sources the type occurs in
    nsrc_in  uint8 [n]      number of IN training sources
    flags    uint8 [n]      FLAG_INVALID (impossible sign sequence left after repair), FLAG_REPAIRED (receives
                            counts from residue forms)
    columns  str  [14]
- ``lexicon.meta.json``     token totals, split, thresholds
- ``allowlist.tsv`` / ``inlist.tsv``  SL allow-list and IN-marked list (word + counts + source lists)
About 60 MB for 2-3M types; loading takes a few seconds.
"""

from __future__ import annotations

import gzip
import json
from functools import cached_property
from pathlib import Path

import numpy as np

from sltc_tools._paths import model_dir

LEX_DIR = model_dir("spell") / "lexicon"
FLAG_INVALID, FLAG_REPAIRED = 1, 2


def _read_list(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    with open(path, encoding="utf-8") as fh:
        header = None
        for line in fh:
            if line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if header is None:
                header = parts
                continue
            out[parts[0]] = dict(zip(header, parts))
    return out


class Lexicon:
    """Read-only lexicon. ``count(w)`` = SL + IN training count (0 if unknown)."""

    def __init__(self, path: Path = LEX_DIR):
        self.path = Path(path)
        self.words = gzip.open(self.path / "lexicon.words.txt.gz", "rt", encoding="utf-8").read().split("\n")[:-1]
        z = np.load(self.path / "lexicon.npz")
        self.counts = z["counts"]
        self.nsrc_sl, self.nsrc_in, self.flags = z["nsrc_sl"], z["nsrc_in"], z["flags"]
        self.columns = [str(c) for c in z["columns"]]
        self.meta = json.loads((self.path / "lexicon.meta.json").read_text())
        self.index = {w: i for i, w in enumerate(self.words)}
        self.sl = self.counts[:, :-1].sum(1).astype(np.int64)
        self.inn = self.counts[:, -1].astype(np.int64)
        self.sl_tokens = int(self.meta["sl_tokens"]); self.in_tokens = int(self.meta["in_tokens"])

    def __len__(self) -> int:
        return len(self.words)

    def __contains__(self, w: str) -> bool:
        return w in self.index

    def count(self, w: str) -> int:
        i = self.index.get(w)
        return 0 if i is None else int(self.sl[i] + self.inn[i])

    def sl_count(self, w: str) -> int:
        i = self.index.get(w)
        return 0 if i is None else int(self.sl[i])

    def in_count(self, w: str) -> int:
        i = self.index.get(w)
        return 0 if i is None else int(self.inn[i])

    def record(self, w: str) -> dict | None:
        i = self.index.get(w)
        if i is None:
            return None
        return {"word": w, "sl": int(self.sl[i]), "in": int(self.inn[i]), "nsrc_sl": int(self.nsrc_sl[i]),
                "nsrc_in": int(self.nsrc_in[i]), "flags": int(self.flags[i]),
                "strata": {c: int(v) for c, v in zip(self.columns[:-1], self.counts[i, :-1]) if v}}

    def is_valid(self, w: str, min_count: int = 3, min_sources: int = 2) -> bool:
        """Accepted spelling: frequent enough in SL or in IN text, spread over sources, no residue flag."""
        i = self.index.get(w)
        if i is None or self.flags[i] & FLAG_INVALID:
            return w in self.allowlist
        if (self.sl[i] >= min_count and self.nsrc_sl[i] >= min_sources) or \
           (self.inn[i] >= min_count and self.nsrc_in[i] >= min_sources):
            return True
        return w in self.allowlist

    @cached_property
    def allowlist(self) -> dict[str, dict]:
        return _read_list(self.path / "allowlist.tsv")

    @cached_property
    def inlist(self) -> dict[str, dict]:
        return _read_list(self.path / "inlist.tsv")

    def variety_ratio(self, w: str) -> float:
        """log10 of (SL per-million rate + 0.1) / (IN per-million rate + 0.1); > 0 = SL-leaning."""
        i = self.index.get(w)
        if i is None:
            return 0.0
        s = self.sl[i] / self.sl_tokens * 1e6; n = self.inn[i] / self.in_tokens * 1e6
        return float(np.log10((s + 0.1) / (n + 0.1)))


_CACHE: dict[str, Lexicon] = {}


def load(path: Path | str = LEX_DIR) -> Lexicon:
    """Load (and cache) the lexicon (default: the shipped SLTC v1.0 lexicon)."""
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = Lexicon(Path(path))
    return _CACHE[key]
