"""Precision-first Tamil spell checker built from Sri Lankan Tamil text (see ``checker``).

    from sltc_tools.spell import check
    check(text) -> list of ((start, end), word, suggestions, kind)   kind: encoding | spelling | real_word | unknown
"""

from .checker import Checker, Config, check, get_checker

__all__ = ["Checker", "Config", "check", "get_checker"]
