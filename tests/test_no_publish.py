"""The package must not contain any publishing code.

The tool writes drafts. A human posts them. There is no login, no upload and
no scheduler in this repository, and this test keeps it that way.
"""
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "grok_x_drafts"

FORBIDDEN = (
    "api.x.com",
    "api.twitter.com",
    "tweepy",
    "selenium",
    "webdriver",
    "oauth2",
    "access_token",
    "consumer_key",
    "consumer_secret",
    "post_tweet",
    "send_post",
    "schedule_post",
    "publish_post",
    "upload_media",
    "x_api_key",
)


def package_files():
    return sorted(PACKAGE.glob("*.py"))


def test_the_package_has_source_files():
    assert package_files()


def test_no_publishing_code_is_present():
    offenders = []
    for path in package_files():
        text = path.read_text(encoding="utf-8")
        for token in FORBIDDEN:
            if token in text:
                offenders.append("%s contains %s" % (path.name, token))
    assert offenders == []


def test_no_network_target_other_than_the_chat_endpoint():
    allowed = ("api.x.ai", "XAI_BASE_URL", "127.0.0.1")
    offenders = []
    for path in package_files():
        text = path.read_text(encoding="utf-8")
        for token in ("http://", "https://"):
            index = 0
            while True:
                index = text.find(token, index)
                if index == -1:
                    break
                window = text[index:index + 40]
                if not any(item in window for item in allowed):
                    offenders.append("%s contains %s" % (path.name, window))
                index += 1
    assert offenders == []
