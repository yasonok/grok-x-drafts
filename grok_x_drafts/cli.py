"""Command line for the draft generator.

Examples:

    python -m grok_x_drafts.cli "出門旅行前省錢的小技巧"
    python -m grok_x_drafts.cli "主題" --source article.txt --count 2
    python -m grok_x_drafts.cli "主題" --source - --out drafts.md
    python -m grok_x_drafts.cli "主題" --json

This tool only writes drafts. It never posts anything.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import drafter, grok, rules


def read_source(value: str) -> str:
    """Read the source text from a file, or from standard input."""
    if not value:
        return ""
    if value == "-":
        return sys.stdin.read()
    return Path(value).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="X post draft generator")
    parser.add_argument("topic", nargs="?", default="", help="the topic")
    parser.add_argument("--source", default="",
                        help="source text file, or - for standard input")
    parser.add_argument("--count", type=int, default=3,
                        help="how many drafts to write")
    parser.add_argument("--max-chars", type=int,
                        default=rules.DEFAULT_MAX_CHARS,
                        help="character limit per draft")
    parser.add_argument("--out", default="",
                        help="write the drafts to a markdown file")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)

    if not args.topic.strip():
        parser.error("give a topic")
    if args.count < 1:
        parser.error("--count must be at least 1")

    source = None
    if args.source:
        try:
            source = read_source(args.source) or None
        except (OSError, ValueError) as exc:
            print("error: cannot read the source text: %s" % exc,
                  file=sys.stderr)
            return 2
    try:
        result = drafter.generate(args.topic, source=source, count=args.count,
                                  max_chars=args.max_chars)
    except grok.MissingApiKeyError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("drafts are written by the model, so a key is required. "
              "Set XAI_API_KEY and try again.", file=sys.stderr)
        return 2
    except grok.GrokError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    if args.out:
        Path(args.out).write_text(
            drafter.render_markdown(result, args.max_chars), encoding="utf-8")

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    for index, draft in enumerate(result["drafts"], start=1):
        print("--- 草稿 %d ---" % index)
        print(draft["text"])
        for issue in draft["issues"]:
            print("  ! %s" % issue)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
