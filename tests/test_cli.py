"""Tests for the command line."""
import json

from grok_x_drafts import cli

SOURCE = "導航上顯示的時間乘以 1.6，再加上 5 分鐘，這是抓交通時間的算法。"
GOOD = "文章裡的抓法是導航上顯示的時間乘以 1.6，再加上 5 分鐘。"


def test_without_a_key_the_command_line_explains_itself(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    code = cli.main(["旅行省錢"])
    captured = capsys.readouterr()
    assert code == 2
    assert "XAI_API_KEY" in captured.err


def test_the_command_line_prints_the_drafts(capsys, monkeypatch):
    def fake_chat(messages, **kwargs):
        return GOOD

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("grok_x_drafts.grok.chat", fake_chat)
    code = cli.main(["交通時間怎麼抓"])
    captured = capsys.readouterr()
    assert code == 0
    assert GOOD in captured.out


def test_the_command_line_writes_a_markdown_file(tmp_path, monkeypatch):
    def fake_chat(messages, **kwargs):
        return GOOD

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("grok_x_drafts.grok.chat", fake_chat)
    source = tmp_path / "article.txt"
    source.write_text(SOURCE, encoding="utf-8")
    out = tmp_path / "drafts.md"
    code = cli.main(["交通時間怎麼抓", "--source", str(source),
                     "--out", str(out)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert "依據" in text
    assert "不是要發的正文" in text
    assert "1.6" in text


def test_the_command_line_can_emit_json(capsys, monkeypatch):
    def fake_chat(messages, **kwargs):
        return GOOD

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("grok_x_drafts.grok.chat", fake_chat)
    code = cli.main(["交通時間怎麼抓", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["count"] == 1
    assert payload["drafts"][0]["text"] == GOOD
