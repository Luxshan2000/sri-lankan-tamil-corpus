"""Where the model files are.

By default the models are read from the ``models`` folder inside the installed package. Set the
environment variable ``SLTC_TOOLS_MODELS`` to a folder with the same layout to use other copies.
"""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_MODELS = Path(__file__).resolve().parent / "models"


def models_root() -> Path:
    env = os.environ.get("SLTC_TOOLS_MODELS")
    return Path(env).expanduser() if env else PACKAGE_MODELS


def model_dir(name: str) -> Path:
    """Folder of one tool's model files: ``tokenizer``, ``spell`` or ``completer``."""
    return models_root() / name
