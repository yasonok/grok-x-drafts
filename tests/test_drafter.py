"""Tests for the draft generator."""
import pytest

from grok_x_drafts import drafter, grok

SOURCE = "導航上顯示的時間乘以 1.6，再加上 5 分鐘，這是抓交通時間的算法。"
GOOD = "文章裡的抓法是導航上顯示的時間乘以 1.6，再加上 5 分鐘。"
BAD = "門到門要乘 1.6，再加上 5 分鐘。"


def test_drafts_are_split_and_checked(monkeypatch):
    reply = "\n---\n".join([GOOD, BAD])

    def fake_chat(messages, **kwargs):
        return reply

    result = drafter.generate("交通時間怎麼抓", source=SOURCE, count=2,
                              chat_fn=fake_chat)
    assert result["count"] == 2
    assert result["drafts"][0]["clean"] is True
    assert result["drafts"][1]["clean"] is False
    assert any("subject changed" in issue
               for issue in result["drafts"][1]["issues"])


def test_the_number_of_drafts_is_capped(monkeypatch):
    def fake_chat(messages, **kwargs):
        return "\n---\n".join([GOOD, GOOD, GOOD, GOOD])

    result = drafter.generate("主題", source=SOURCE, count=2,
                              chat_fn=fake_chat)
    assert result["count"] == 2


def test_the_prompt_carries_the_topic_and_the_source(monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["messages"] = messages
        return GOOD

    drafter.generate("交通時間怎麼抓", source=SOURCE, count=1,
                     chat_fn=fake_chat)
    prompt = seen["messages"][-1]["content"]
    assert "交通時間怎麼抓" in prompt
    assert SOURCE in prompt
    assert "1 draft" in prompt


def test_the_prompt_says_when_there_is_no_source(monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["messages"] = messages
        return GOOD

    drafter.generate("主題", source=None, count=1, chat_fn=fake_chat)
    assert "no source text" in seen["messages"][-1]["content"]


def test_without_a_key_the_tool_fails_clearly(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)

    def boom(*args, **kwargs):
        raise AssertionError("the tool must not reach the network")

    monkeypatch.setattr("urllib.request.urlopen", boom)
    with pytest.raises(grok.MissingApiKeyError) as excinfo:
        drafter.generate("主題")
    assert "XAI_API_KEY" in str(excinfo.value)


def test_the_markdown_output_carries_the_source_excerpt():
    result = {"drafts": [{"text": GOOD, "issues": [], "clean": True}],
              "source": SOURCE}
    text = drafter.render_markdown(result)
    assert "依據" in text
    assert "不是要發的正文" in text
    assert "1.6" in text


def test_the_markdown_output_lists_the_issues():
    result = {"drafts": [{"text": BAD, "issues": ["subject changed"],
                          "clean": False}], "source": SOURCE}
    text = drafter.render_markdown(result)
    assert "需要檢查" in text
    assert "subject changed" in text


def test_draft_parsing_strips_numbering():
    assert drafter.parse_drafts("1. 第一則\n---\n2) 第二則") == \
        ["第一則", "第二則"]
