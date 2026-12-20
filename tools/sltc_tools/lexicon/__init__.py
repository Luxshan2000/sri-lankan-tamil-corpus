"""SL-aware Tamil lexicon used by the spell checker: word types (after encoding repair) with
frequencies per variety (SL / IN) and per SL stratum, source spread, residue flags, a Sri Lankan
allow-list and an Indian-marked list.

    from sltc_tools.lexicon import load
    lex = load()
    lex.count("பாடசாலை"), lex.record("திகதி"), lex.is_valid("வைத்தியசாலையில்"), "டொலர்" in lex.allowlist
"""

from .store import FLAG_INVALID, FLAG_REPAIRED, LEX_DIR, Lexicon, load

__all__ = ["FLAG_INVALID", "FLAG_REPAIRED", "LEX_DIR", "Lexicon", "load"]
