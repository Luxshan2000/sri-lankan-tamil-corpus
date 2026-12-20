"""Command line for the three SLTC tools.

    sltc-tools tokenize "பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்."
    sltc-tools spell "பாடசாளையில் மாணவர்கள் கல்வி கற்கின்றனர்."
    sltc-tools complete "யாழ்ப்பாணம் மாவட்ட செய"

Without a text argument, each command reads lines from standard input.
``python -m sltc_tools`` works the same way.
"""

from __future__ import annotations

import argparse
import json
import sys


def _lines(text: str | None):
    if text is not None:
        yield text
    else:
        for line in sys.stdin:
            yield line.rstrip("\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sltc-tools", description="SLTC Tamil tokenizer, spell checker and word completer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("tokenize", help="print the tokenizer pieces (or ids with --ids)")
    p.add_argument("text", nargs="?")
    p.add_argument("--ids", action="store_true", help="print token ids instead of pieces")
    p = sub.add_parser("spell", help="print flagged words as JSON lines")
    p.add_argument("text", nargs="?")
    p = sub.add_parser("complete", help="print suggestions for the text before the cursor")
    p.add_argument("text", nargs="?")
    p.add_argument("-k", type=int, default=3, help="number of suggestions (default 3)")
    a = ap.parse_args(argv)

    if a.cmd == "tokenize":
        from sltc_tools.tokenizer import load
        tok = load()
        for line in _lines(a.text):
            out = tok.encode(line) if a.ids else tok.tokenize(line)
            print(" ".join(map(str, out)))
    elif a.cmd == "spell":
        from sltc_tools.spell import check
        for line in _lines(a.text):
            for (s, e), word, sugg, kind in check(line):
                print(json.dumps({"start": s, "end": e, "word": word, "suggestions": sugg, "kind": kind},
                                 ensure_ascii=False))
    elif a.cmd == "complete":
        from sltc_tools.complete import Completer
        c = Completer.load()
        for line in _lines(a.text):
            print(" | ".join(c.complete(line, k=a.k)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
