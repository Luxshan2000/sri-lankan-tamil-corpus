"""SLTC tools: a tokenizer, a spell checker and a word completer for Tamil, trained on SLTC v1.0.

    from sltc_tools.tokenizer import load          # tokenizer
    from sltc_tools.spell import check             # spell checker
    from sltc_tools.complete import Completer      # word completer

The model files ship inside the package (``sltc_tools/models``). They are derived from the
SLTC corpus and are licensed for non-commercial research and education only (MODELS_LICENSE.md).
"""

__version__ = "1.0.0"
