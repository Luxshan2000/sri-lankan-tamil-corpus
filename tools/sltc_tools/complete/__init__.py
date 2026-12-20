"""SLTC word completer.

``Completer`` gives in-word completion (typed prefix of the current word, code-point exact at the
cursor) and next-word prediction from a word trigram LM (interpolated Kneser-Ney in backoff form)
over a sorted vocabulary that doubles as the prefix trie.

    from sltc_tools.complete import Completer
    c = Completer.load()                      # the released model lk_default (about 28 MB)
    c.complete("யாழ்ப்பாணம் மாவட்ட செய")      # three suggestions for the word being typed
"""

from .model import Completer, NgramModel, Suggestion
from .tokens import sentences, split_cursor

__all__ = ["Completer", "NgramModel", "Suggestion", "sentences", "split_cursor"]
