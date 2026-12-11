"""Ask the model for post drafts, then check every draft against the rules.

Nothing here posts anything. The output is a list of drafts and a list of
issues; publishing stays a human decision.
"""
from __future__ import annotations

import re

from . import grok, rules

SEPARATOR = "---"

SYSTEM_PROMPT = (
    "You write short post drafts in Traditional Chinese for Taiwan readers.\n"
    "Rules:\n"
    "- Output plain text only. No headings, no bullet lists, no quotes.\n"
    "- Keep every draft on one line and under the character limit you are "
    "given. At most two hashtags.\n"
    "- Use Taiwan wording and full width punctuation for Chinese sentences.\n"
    "- Never write 見圖, 如上圖 or anything that needs an image to make sense.\n"
    "- Never claim you tested, used or bought something yourself.\n"
    "- When a source text is given, every number and condition must follow "
    "the source wording, including the subject of the statement. Attribute "
    "it to the article, for example 文章裡的抓法是⋯⋯. Do not turn the "
    "author's own numbers into general facts and do not invent numbers.\n"
    "- Without a source text, stay general. Do not invent statistics, studies "
    "or numbers.\n"
    "- Stay out of politics and out of anybody's workplace.\n"
    "- Separate the drafts with a line that contains only ---.\n"
    "- Output the drafts and nothing else."
)

_NUMBERING = re.compile(r"^\s*(?:\d+[\.\)、]|[-*])\s*")


def build_prompt(topic: str, source: str | None, count: int,
                 max_chars: int) -> str:
    """The user message for the model."""
    parts = [
        "Topic: %s" % topic,
        "Write %d draft(s), each at most %d characters."
        % (count, max_chars),
    ]
    if source:
        parts.append("Source text (use only what is written here):\n%s"
                     % source.strip())
    else:
        parts.append("There is no source text. Keep the drafts general and "
                     "do not use numbers or statistics.")
    return "\n\n".join(parts)


def parse_drafts(text: str) -> list[str]:
    """Split the model answer into individual drafts."""
    blocks = re.split(r"(?m)^\s*---+\s*$", text or "")
    drafts = []
    for block in blocks:
        cleaned = _NUMBERING.sub("", block.strip())
        cleaned = cleaned.strip()
        if cleaned:
            drafts.append(cleaned)
    return drafts


def generate(topic: str, source: str | None = None, count: int = 3,
             max_chars: int = rules.DEFAULT_MAX_CHARS, chat_fn=None) -> dict:
    """Generate drafts and check them."""
    if chat_fn is None:
        chat_fn = grok.chat
    reply = chat_fn([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",
         "content": build_prompt(topic, source, count, max_chars)},
    ])

    parsed = parse_drafts(reply)
    if not parsed:
        raise grok.ApiError("the model returned no drafts, try again")
    drafts = []
    for text in parsed[: max(1, count)]:
        issues = rules.check_draft(text, source, max_chars)
        drafts.append({"text": text, "issues": issues,
                       "clean": not issues})
    return {
        "topic": topic,
        "source": source,
        "count": len(drafts),
        "drafts": drafts,
        "mode": "api",
        "error": None,
    }


def excerpt(source: str | None, limit: int = 300) -> list[str]:
    """A few source lines for the reviewer, marked as not for posting."""
    if not source:
        return []
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    picked: list[str] = []
    used = 0
    for line in lines:
        if used >= limit:
            break
        picked.append(line)
        used += len(line)
    return picked


def render_markdown(result: dict, max_chars: int = rules.DEFAULT_MAX_CHARS
                    ) -> str:
    """Render the drafts and the source excerpt as a markdown file."""
    lines = ["# 貼文草稿", "",
             "這是草稿，不是成品。請人工確認後再自行發布。", ""]
    for index, draft in enumerate(result.get("drafts", []), start=1):
        lines.append("## 草稿 %d" % index)
        lines.append("")
        lines.append(draft["text"])
        lines.append("")
        if draft.get("issues"):
            lines.append("需要檢查：")
            for issue in draft["issues"]:
                lines.append("- %s" % issue)
            lines.append("")

    lines.append(SEPARATOR)
    lines.append("依據")
    lines.append("")
    lines.append("以下是原文摘錄，供人工核對，不是要發的正文。")
    lines.append("")
    for line in excerpt(result.get("source")):
        lines.append("> %s" % line)
    lines.append("")
    lines.append("字數上限：%d；hashtag 上限：%d。" % (max_chars,
                                                      rules.MAX_HASHTAGS))
    return "\n".join(lines).rstrip() + "\n"
