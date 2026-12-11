"""The hard rules for a post draft.

These are checks, not style advice. A draft that breaks one of them is
reported as an issue, so the writer can fix it before anything is posted.
"""
from __future__ import annotations

import re

MAX_HASHTAGS = 2
DEFAULT_MAX_CHARS = 200

# Phrases that only make sense next to an image, or that claim a personal
# experience nobody authorised.
FORBIDDEN_PHRASES = (
    "見圖", "如上圖", "如圖所示", "圖中可以看到", "我實測", "我用了", "我測試",
    "我試用", "我推薦", "我買了",
)

# Topics the drafts must stay away from.
SENSITIVE_TOPICS = (
    "選舉", "政黨", "投票", "立委", "總統", "市長", "罷免", "藍營", "綠營",
)

# Words that betray a fabricated statistic or study.
STATISTIC_MARKERS = (
    "研究顯示", "統計顯示", "根據調查", "調查結果", "數據顯示", "報告指出",
    "百分之", "平均每",
)

# Ways to attribute a statement to the source text.
ATTRIBUTION_MARKERS = ("文章裡", "原文", "文中", "作者的說法")

# Subject rules. When the source says something with a specific subject, the
# draft must keep that subject instead of swapping in a generic one.
SUBJECT_RULES = (
    {
        "keys": ("導航上顯示的時間", "導航顯示", "導航上顯示", "地圖上顯示"),
        "keep": ("導航", "顯示的時間", "地圖上顯示", "顯示"),
        "generic": ("門到門", "車程", "通車時間", "實際時間"),
    },
    {
        "keys": ("文章裡",),
        "keep": ("文章裡", "原文", "文中"),
        "generic": ("一般來說", "通常", "大家都"),
    },
)

_HASHTAG = re.compile(r"#\S+")
_NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
_PERCENT = re.compile(r"\d+\s*%")


def hashtags(text: str) -> list[str]:
    """Every hashtag in the draft."""
    return _HASHTAG.findall(text or "")


def numbers(text: str) -> list[str]:
    """Every number in the draft."""
    return _NUMBER.findall(text or "")


def check_length(draft: str, max_chars: int = DEFAULT_MAX_CHARS) -> list[str]:
    """A draft should stay short enough to read without expanding."""
    if len(draft or "") > max_chars:
        return ["too long: %d characters, limit is %d"
                % (len(draft), max_chars)]
    return []


def check_hashtags(draft: str, limit: int = MAX_HASHTAGS) -> list[str]:
    """At most a couple of hashtags."""
    tags = hashtags(draft)
    if len(tags) > limit:
        return ["too many hashtags: %d (limit is %d)" % (len(tags), limit)]
    return []


def check_forbidden_phrases(draft: str) -> list[str]:
    """No image references, no invented personal experience."""
    issues = []
    for phrase in FORBIDDEN_PHRASES:
        if phrase in (draft or ""):
            issues.append("forbidden phrase: %s" % phrase)
    return issues


def check_sensitive_topics(draft: str) -> list[str]:
    """Stay out of political topics."""
    issues = []
    for topic in SENSITIVE_TOPICS:
        if topic in (draft or ""):
            issues.append("sensitive topic: %s" % topic)
    return issues


def check_numbers(draft: str, source: str | None) -> list[str]:
    """Every number in the draft must exist in the source.

    With a source, a number that is not in the source is invented. Without a
    source, any statistic shaped claim is invented too.
    """
    draft = draft or ""
    issues: list[str] = []
    if source:
        for value in numbers(draft):
            if value not in source:
                issues.append("number not in source: %s" % value)
        return issues

    for value in numbers(draft):
        issues.append("no source given, number needs an author: %s" % value)
    for marker in STATISTIC_MARKERS:
        if marker in draft:
            issues.append("statistic shaped claim without a source: %s" % marker)
    if _PERCENT.search(draft):
        issues.append("percentage without a source")
    return issues


def check_subject(draft: str, source: str | None) -> list[str]:
    """Keep the subject of the source instead of swapping in a generic one."""
    draft = draft or ""
    source = source or ""
    issues: list[str] = []
    for rule in SUBJECT_RULES:
        if not any(key in source for key in rule["keys"]):
            continue
        keeps = any(word in draft for word in rule["keep"])
        generics = [word for word in rule["generic"] if word in draft]
        if generics and not keeps:
            issues.append(
                "subject changed: the source says %s, the draft says %s"
                % (" / ".join(rule["keys"]), " / ".join(generics))
            )
        elif not keeps and not generics:
            issues.append(
                "subject missing: the source says %s, keep that subject"
                % " / ".join(rule["keys"])
            )
    return issues


def check_attribution(draft: str, source: str | None) -> list[str]:
    """With a source, the draft should say where the claim comes from."""
    if not source:
        return []
    if any(marker in (draft or "") for marker in ATTRIBUTION_MARKERS):
        return []
    return ["no attribution: say it comes from the article, not from you"]


def check_draft(draft: str, source: str | None = None,
                max_chars: int = DEFAULT_MAX_CHARS) -> list[str]:
    """Run every rule and return the list of issues."""
    issues: list[str] = []
    issues += check_length(draft, max_chars)
    issues += check_hashtags(draft)
    issues += check_forbidden_phrases(draft)
    issues += check_sensitive_topics(draft)
    issues += check_numbers(draft, source)
    issues += check_subject(draft, source)
    issues += check_attribution(draft, source)
    return issues


def is_clean(draft: str, source: str | None = None,
             max_chars: int = DEFAULT_MAX_CHARS) -> bool:
    """True when the draft breaks no rule."""
    return not check_draft(draft, source, max_chars)
