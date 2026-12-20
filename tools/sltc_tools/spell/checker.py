"""Precision-first spell checker for (Sri Lankan) Tamil.

For each Tamil word token:
1. Encoding repair (``sltc_tools.repair``). A changed word is reported with kind="encoding" and the repaired form
   as the first suggestion; the repaired form is then checked as below.
2. Allow-list: verified Sri Lankan forms are never flagged.
3. Valid-word test: lexicon count >= ``min_count`` in >= 2 sources of one variety (SL or IN) [+ ThamizhiMorph
   analyses, optional, if ``flookup`` and the FSTs are available].
4. Candidates: akshara-aware weighted edits (``candidates``) with writer-side costs from mined real errors
   (``errmodel.json``), restricted to valid words with count >= ``min_cand_count``.
   One checker, no variety modes: the lexicon and the LM come from Sri Lankan text;
   Indian text only makes Indian spellings valid (they are never flagged) and serves as a second test set.
   A valid word with at least ``in_protect_count`` Indian occurrences (in >= 2 Indian sources) and every word
   of the IN-marked list are never flagged, so an Indian form is not "corrected" into a Sri Lankan one, and
   allow-listed SL forms are never flagged or changed. For a word that
   is attested in Sri Lankan text, an Indian-marked word (IN-marked list, or >= 5 times more frequent per
   million in Indian text) is never offered as a replacement.
5. Noisy-channel decision with a word-bigram LM (stupid backoff) on SL text:
       gain(c) = [LM(c | prev) + LM(next | c)] - K * cost(word -> c) - [LM(word | prev) + LM(next | word)]
   A word is flagged (kind="spelling") when the best gain > margin: ``margin_nonword`` for words not in the
   lexicon, the larger ``margin_rare`` for rare attested words (a large web corpus repeats common misspellings,
   e.g. அரசங்கம் more than 100 times, so attestation alone does not make a word right). Words with count >=
   ``trusted_count`` are never flagged. Unknown words without a confident candidate are not flagged (precision
   first); ``report_unknown=True`` reports them as kind="unknown" without suggestions.

    from sltc_tools.spell import check
    check("பொலிஸார் வைத்தியசாலைக்கு சென்றனா்")  # -> [((start, end), word, [suggestions], kind), ...]
"""

from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import regex

from sltc_tools.lexicon import FLAG_INVALID, Lexicon, load
from sltc_tools.repair import repair_word

from .candidates import candidates, load_costs
from .lm import ALPHA, LAT, NUM, BigramLM, SPELL_DIR
from .tamil import split

IN_SKEW = 5.0  # a candidate this many times more frequent (per million) in IN text than in SL text is Indian-marked
_TOKEN = regex.compile("[\\p{L}\\p{M}\u0be6-\u0bef\u200b-\u200d\u00ad\ufeff\u2060]+")  # Tamil digits glued to letters = OCR
_TAMIL_ONLY = regex.compile("^(?=.*[\u0b85-\u0bb9])[\u0b80-\u0bff\u200b-\u200d\u00ad\ufeff\u2060]+$")


@dataclass
class Config:
    """Defaults; the values tuned on the SL development outlets are in models/spell/tuned_config.json and
    are loaded by ``get_checker()``."""
    min_count: int = 3            # valid word: count >= min_count in >= 2 sources of one variety
    min_cand_count: int = 20      # candidate must be at least this frequent
    max_cost: float = 1.8         # total edit cost of a candidate
    K: float = 1.0                # weight of the edit cost (log10 units per cost unit)
    margin_nonword: float = 4.0   # gain needed to flag a word that is not in the lexicon (or below min_count)
    margin_rare: float = 8.0      # gain needed to flag a rare attested word (min_count <= count < trusted_count)
    trusted_count: int = 200      # words at least this frequent (SL + IN) are never flagged
    in_protect_count: int = 3     # a valid word with this many Indian occurrences (in >= 2 IN sources) is never flagged
    accept_sandhi: bool = False   # accept an unknown word = valid vowel-final word + doubled க்/ச்/த்/ப் (sandhi)
    len_bonus: float = 0.0        # gain added per akshara beyond 4 for words not in the lexicon (long words have few neighbours)
    report_unknown: bool = False
    n_suggestions: int = 5
    use_morph: bool = False       # ThamizhiMorph acceptor (needs flookup + FSTs)
    morph_dir: str | None = None


@dataclass
class Checker:
    lex: Lexicon
    lm: BigramLM
    cfg: Config = field(default_factory=Config)
    costs: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.costs:
            self.costs = load_costs(SPELL_DIR / "errmodel.json")
        self._valid_cache: dict[str, bool] = {}
        self._morph_ok: set[str] = set()
        self._morph = None
        if self.cfg.use_morph:
            self._morph = ThamizhiMorph(self.cfg.morph_dir)

    # --- word tests -------------------------------------------------------------------------------
    def is_valid(self, w: str) -> bool:
        v = self._valid_cache.get(w)
        if v is None:
            v = self.lex.is_valid(w, self.cfg.min_count) or w in self._morph_ok
            self._valid_cache[w] = v
        return v

    def is_candidate(self, w: str) -> bool:
        i = self.lex.index.get(w)
        if i is None:
            return False
        if self.lex.sl[i] + self.lex.inn[i] < self.cfg.min_cand_count or self.lex.flags[i] & FLAG_INVALID:
            return False
        return self.is_valid(w)

    def is_in_marked(self, w: str) -> bool:
        """Indian-marked word: on the IN-marked list, or >= IN_SKEW times more frequent per million in IN text."""
        if w in self.lex.inlist:
            return True
        return w not in self.lex.allowlist and self.lex.variety_ratio(w) <= -math.log10(IN_SKEW)

    def is_sl_attested(self, w: str) -> bool:
        i = self.lex.index.get(w)
        return i is not None and self.lex.sl[i] >= self.cfg.min_count and self.lex.nsrc_sl[i] >= 2

    def is_sandhi_form(self, w: str) -> bool:
        """An accepted word that ends in a vowel, followed by the sandhi consonant க் / ச் / த் / ப்."""
        return (len(w) > 4 and w[-1] == "்" and w[-2] in "கசதப" and w[-3] != "்"
                and self.lex.is_valid(w[:-2], self.cfg.min_count))

    def _uni(self, w: str, observed: bool = False) -> float:
        i = self.lex.index.get(w)
        if i is None:
            return 0.5
        if observed:  # the written word is judged by all the text that attests it, Indian text included
            return max(float(self.lex.sl[i] + self.lex.inn[i]), 0.5)
        return max(float(self.lex.sl[i]), 0.5)  # ranking of suggestions is SL-based

    def _lp(self, w: str, v: str | None, observed: bool = False) -> float:
        lm = self.lm
        wi = lm.id.get(w)
        vi = lm.id.get(v) if v is not None else lm.id["<s>"]
        if wi is not None and vi is not None:
            c = lm.bigram(vi, wi)
            if c > 0 and lm.ctx[vi] > 0:
                return math.log10(c / lm.ctx[vi])
        return math.log10(ALPHA * self._uni(w, observed) / lm.N)

    def ctx_score(self, prev: str | None, w: str, nxt: str | None, observed: bool = False) -> float:
        s = self._lp(w, prev, observed)
        if nxt is not None:
            s += self._lp(nxt, w)
        return s

    # --- main -------------------------------------------------------------------------------------
    def check(self, text: str) -> list[tuple[tuple[int, int], str, list[str], str]]:
        toks = [(m.start(), m.end(), m.group()) for m in _TOKEN.finditer(text)]
        # repaired forms (context for the LM uses repaired words)
        rep = []
        for s, e, w in toks:
            if _TAMIL_ONLY.match(w):
                r, fired = repair_word(w, known=self.lex.count)
                rep.append((r, [f for f in fired if f != "nfc"]))
            else:
                rep.append((w, []))
        if self._morph is not None:
            unknown = {r for r, _ in rep if _TAMIL_ONLY.match(r) and not self.lex.is_valid(r, self.cfg.min_count)}
            self._morph_ok |= self._morph.accepts(unknown - self._morph_ok)
        out = []
        for k, (s, e, w) in enumerate(toks):
            if not _TAMIL_ONLY.match(w):
                continue
            r, fired = rep[k]
            prev, nxt = neighbours(text, toks, rep, k)
            sugg, kind = self._check_word(r, prev, nxt)
            if fired:
                # repaired form first, unless it is itself not a word and a spelling suggestion exists
                first = [r] if self.is_valid(r) or not sugg else [sugg[0], r]
                out.append(((s, e), w, first + [x for x in sugg if x not in first], "encoding"))
            elif kind is not None:
                out.append(((s, e), w, sugg, kind))
        return out

    def analyze_word(self, w: str, prev: str | None, nxt: str | None, max_cost: float | None = None,
                     trusted_floor: int | None = None) -> dict:
        """Everything the decision needs, independent of the tuned parameters when ``trusted_floor`` is given
        (the evaluation grid); otherwise candidates are not generated for words the configuration protects."""
        a = {"w": w, "protected": False, "valid": False, "cands": [], "base": 0.0, "count": 0, "in_count": 0,
             "sandhi": False, "n_ak": 0}
        if w in self.lex.allowlist or w in self.lex.inlist:
            a["protected"] = True  # verified Sri Lankan form, or listed Indian form: never flagged, never changed
            return a
        valid = self.is_valid(w)
        a["valid"] = valid
        i = self.lex.index.get(w)
        if i is not None:
            a["count"] = int(self.lex.sl[i] + self.lex.inn[i])
            a["in_count"] = int(self.lex.inn[i]) if self.lex.nsrc_in[i] >= 2 else 0
        a["sandhi"] = not valid and self.is_sandhi_form(w)
        if trusted_floor is None and self._kept(a, self.cfg):
            a["protected"] = True
            return a
        cands = candidates(w, self.is_candidate, self.costs, max_cost or self.cfg.max_cost)
        if cands and self.is_sl_attested(w):
            # a Sri Lankan form is never replaced by an Indian-marked one
            cands = {c: v for c, v in cands.items() if not self.is_in_marked(c)}
        if cands:
            a["n_ak"] = len(split(w))
            a["base"] = self.ctx_score(prev, w, nxt, observed=True)
            a["cands"] = [(c, cost, self.ctx_score(prev, c, nxt), self.lex.count(c)) for c, (cost, _) in cands.items()]
        return a

    @staticmethod
    def _kept(a: dict, cfg: Config) -> bool:
        """Words the configuration never flags: frequent words, attested Indian spellings, sandhi forms."""
        if a["valid"] and (a["count"] >= cfg.trusted_count or a["in_count"] >= cfg.in_protect_count):
            return True
        return bool(a["sandhi"] and cfg.accept_sandhi)

    def decide(self, a: dict, cfg: Config | None = None) -> tuple[list[str], str | None]:
        cfg = cfg or self.cfg
        if a["protected"] or self._kept(a, cfg):
            return [], None
        cands = [x for x in a["cands"] if x[1] <= cfg.max_cost]
        if not cands:
            return [], (None if a["valid"] or not cfg.report_unknown else "unknown")
        bonus = 0.0 if a["valid"] else cfg.len_bonus * max(0, a["n_ak"] - 4)
        scored = sorted(((ctx - cfg.K * cost - a["base"] + bonus, c, n) for c, cost, ctx, n in cands), reverse=True)
        margin = cfg.margin_rare if a["valid"] else cfg.margin_nonword
        if scored[0][0] > margin:
            top = scored[0][2]
            sugg = [c for g, c, n in scored if n >= 0.01 * top and g > margin - 2.0]
            return sugg[: cfg.n_suggestions], "spelling"
        if not a["valid"] and cfg.report_unknown:
            return [], "unknown"
        return [], None

    def _check_word(self, w: str, prev: str | None, nxt: str | None) -> tuple[list[str], str | None]:
        return self.decide(self.analyze_word(w, prev, nxt))


def _gap_kind(text: str, a, b) -> str | None:
    """What stands between two tokens: "break" (sentence punctuation / line break), "num" (digits) or None."""
    gap = text[a[1]: b[0]]
    if any(ch in gap for ch in ".!?।\n"):
        return "break"
    return "num" if any(ch.isdigit() for ch in gap) else None


def neighbours(text: str, toks, rep, k: int) -> tuple[str | None, str | None]:
    """LM context of token k, as the LM saw it in training: the repaired neighbouring word, ``<lat>`` for a
    non-Tamil word, ``<num>`` when a number stands in between, None at a sentence boundary."""
    out = []
    for j, a, b in ((k - 1, k - 1, k), (k + 1, k, k + 1)):
        if j < 0 or j >= len(toks):
            out.append(None)
            continue
        g = _gap_kind(text, toks[a], toks[b])
        if g == "break":
            out.append(None)
        elif g == "num":
            out.append(NUM)
        else:
            out.append(rep[j][0] if _TAMIL_ONLY.match(toks[j][2]) else LAT)
    return out[0], out[1]


class ThamizhiMorph:
    """Optional acceptor: a word is accepted if any of the ThamizhiMorph FSTs (Apache-2.0,
    github.com/sarves/thamizhi-morph, FST-Models) analyses it. Needs the foma ``flookup`` binary."""

    FSTS = ["noun", "verb-c-rest", "verb-c11", "verb-c12", "verb-c3", "verb-c4", "verb-c62", "pronoun", "adj", "adv", "part"]

    def __init__(self, fst_dir: str | None):
        self.dir = Path(fst_dir) if fst_dir else None
        self.bin = shutil.which("flookup")
        if self.dir is None or self.bin is None:
            raise RuntimeError("ThamizhiMorph needs flookup on PATH and morph_dir with the .fst files")

    def accepts(self, words: set[str]) -> set[str]:
        if not words:
            return set()
        data = "\n".join(sorted(words)) + "\n"
        ok: set[str] = set()
        for f in self.FSTS:
            p = self.dir / f"{f}.fst"
            if not p.exists():
                continue
            res = subprocess.run([self.bin, str(p)], input=data, capture_output=True, text=True)
            for line in res.stdout.splitlines():
                if "\t" in line:
                    w, a = line.split("\t", 1)
                    if a.strip() != "+?":
                        ok.add(w)
        return ok


_DEFAULT: Checker | None = None


def tuned_config() -> Config:
    """The configuration tuned on the dev outlets (falls back to the defaults if it has not been written)."""
    p = SPELL_DIR / "tuned_config.json"
    if p.exists():
        import json
        return Config(**json.loads(p.read_text())["config"])
    return Config()


def get_checker(cfg: Config | None = None) -> Checker:
    global _DEFAULT
    if cfg is not None:
        return Checker(load(), BigramLM(), cfg)
    if _DEFAULT is None:
        _DEFAULT = Checker(load(), BigramLM(), tuned_config())
    return _DEFAULT


def check(text: str, cfg: Config | None = None) -> list[tuple[tuple[int, int], str, list[str], str]]:
    """Check ``text``; returns a list of ((start, end), word, suggestions, kind) with kind in
    {"encoding", "spelling", "unknown"}. Spans refer to ``text``."""
    return get_checker(cfg).check(text)
