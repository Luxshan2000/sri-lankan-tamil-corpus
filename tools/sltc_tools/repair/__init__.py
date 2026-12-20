"""Deterministic encoding-repair layer for Tamil text (conversion / legacy-font residue).

``repair(text) -> (text, edits)`` fixes byte-level residue that software, not writers, left in Tamil text.
Every rule is exact (a pattern of Unicode code points that cannot occur in correctly encoded Tamil, or a
letter-spaced run that rejoins into a known word), and each was checked on corpus hits before inclusion
(rules measured below the precision bar are kept in ``RULES`` with ``kept=False`` and never applied).
Writer spelling is never touched.

``ா்`` is repaired to ``ர்`` BEFORE NFC, so ``ே + ா + ்`` becomes ``ேர்``; text that arrives already
composed (``ோ்``, ``ொ்``) is repaired after NFC to ``ேர்`` / ``ெர்``. The SLTC corpus normaliser
applies R00-R02 in the same order.
"""

from .rules import RULES, Edit, Rule, repair, repair_word

__all__ = ["RULES", "Edit", "Rule", "repair", "repair_word"]
