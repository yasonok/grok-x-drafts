"""Edge cases: wrong input, a dead or slow API, empty data, a missing key.

Nothing here touches the real API or any external host. The network is either
monkeypatched away or pointed at a throwaway server on 127.0.0.1 with a port
the operating system picks.
"""
import socket
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from grok_x_drafts import cli, drafter, grok

SOURCE = "導航上顯示的時間乘以 1.6，再加上 5 分鐘，這是抓交通時間的算法。"
GOOD = "文章裡的抓法是導航上顯示的時間乘以 1.6，再加上 5 分鐘。"

KEY = "test-key"


def no_network(monkeypatch):
    """Make any real request fail loudly instead of leaving the machine."""
    def boom(*args, **kwargs):
        raise AssertionError("the tool must not reach the network")

    monkeypatch.setattr("urllib.request.urlopen", boom)


@contextmanager
def drop_server():
    """A server that accepts one connection and hangs up without answering."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]

    def run():
        try:
            connection, _ = listener.accept()
            connection.close()
        except OSError:
            pass
        finally:
            listener.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:%d/v1" % port
    finally:
        thread.join(timeout=5)


@contextmanager
def silent_server():
    """A server that accepts the connection and never sends anything back."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    port = listener.getsockname()[1]
    stop = threading.Event()

    def run():
        try:
            connection, _ = listener.accept()
        except OSError:
            return
        try:
            stop.wait(timeout=15)
        finally:
            connection.close()
            listener.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:%d/v1" % port
    finally:
        stop.set()
        thread.join(timeout=5)


class _Garbage(BaseHTTPRequestHandler):
    """Answers 200 with a body that is not JSON."""

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        body = b"<html>not json</html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return


@contextmanager
def garbage_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Garbage)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:%d/v1" % port
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class _Stdin:
    def __init__(self, text):
        self._text = text

    def read(self):
        return self._text


class _BrokenStdin:
    def read(self):
        raise OSError("standard input is closed")


# --- wrong input -----------------------------------------------------------


def test_an_empty_topic_is_rejected(monkeypatch):
    no_network(monkeypatch)
    with pytest.raises(SystemExit) as excinfo:
        cli.main([])
    assert excinfo.value.code == 2


def test_a_whitespace_only_topic_is_rejected(monkeypatch):
    no_network(monkeypatch)
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["   \t  "])
    assert excinfo.value.code == 2


def test_a_missing_source_file_is_reported(capsys, monkeypatch):
    no_network(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", KEY)
    code = cli.main(["主題", "--source", "no-such-file.txt"])
    captured = capsys.readouterr()
    assert code == 2
    assert "cannot read the source text" in captured.err
    assert "Traceback" not in captured.err


def test_a_source_path_that_does_not_exist_is_reported(tmp_path, capsys,
                                                       monkeypatch):
    no_network(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", KEY)
    missing = tmp_path / "deep" / "missing.txt"
    code = cli.main(["主題", "--source", str(missing)])
    assert code == 2
    assert "cannot read the source text" in capsys.readouterr().err


def test_a_source_path_that_is_a_directory_is_reported(tmp_path, capsys,
                                                       monkeypatch):
    no_network(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", KEY)
    code = cli.main(["主題", "--source", str(tmp_path)])
    assert code == 2
    assert "cannot read the source text" in capsys.readouterr().err


def test_a_source_file_that_is_not_text_is_reported(tmp_path, capsys,
                                                    monkeypatch):
    no_network(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", KEY)
    binary = tmp_path / "source.bin"
    binary.write_bytes(b"\xff\xfe\x00\x01 not text")
    code = cli.main(["主題", "--source", str(binary)])
    assert code == 2
    assert "cannot read the source text" in capsys.readouterr().err


def test_unreadable_standard_input_is_reported(capsys, monkeypatch):
    no_network(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", KEY)
    monkeypatch.setattr(sys, "stdin", _BrokenStdin())
    code = cli.main(["主題", "--source", "-"])
    assert code == 2
    assert "cannot read the source text" in capsys.readouterr().err


def test_a_count_below_one_is_rejected(monkeypatch):
    no_network(monkeypatch)
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["主題", "--count", "0"])
    assert excinfo.value.code == 2


def test_a_count_that_is_not_a_number_is_rejected(monkeypatch):
    no_network(monkeypatch)
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["主題", "--count", "many"])
    assert excinfo.value.code == 2


def test_unknown_arguments_are_rejected(monkeypatch):
    no_network(monkeypatch)
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["主題", "--publish-now"])
    assert excinfo.value.code == 2


# --- API timeout and dropped connection ------------------------------------


def test_a_timeout_becomes_a_clear_error(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", KEY)

    def slow(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr("urllib.request.urlopen", slow)
    with pytest.raises(grok.ApiError) as excinfo:
        grok.chat([{"role": "user", "content": "主題"}], timeout=1)
    assert "did not answer" in str(excinfo.value)


def test_a_dropped_connection_becomes_a_clear_error(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", KEY)
    with drop_server() as base:
        monkeypatch.setenv("XAI_BASE_URL", base)
        with pytest.raises(grok.ApiError):
            grok.chat([{"role": "user", "content": "主題"}], timeout=5)


def test_a_server_that_never_answers_does_not_hang(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", KEY)
    with silent_server() as base:
        monkeypatch.setenv("XAI_BASE_URL", base)
        with pytest.raises(grok.ApiError):
            grok.chat([{"role": "user", "content": "主題"}], timeout=1)


def test_an_answer_that_is_not_json_becomes_a_clear_error(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", KEY)
    with garbage_server() as base:
        monkeypatch.setenv("XAI_BASE_URL", base)
        with pytest.raises(grok.ApiError) as excinfo:
            grok.chat([{"role": "user", "content": "主題"}], timeout=5)
    assert "JSON" in str(excinfo.value)


def test_the_command_line_reports_an_api_failure(capsys, monkeypatch):
    def dead(*args, **kwargs):
        raise grok.ApiError("the connection to the API dropped")

    monkeypatch.setenv("XAI_API_KEY", KEY)
    monkeypatch.setattr("grok_x_drafts.grok.chat", dead)
    code = cli.main(["主題"])
    captured = capsys.readouterr()
    assert code == 2
    assert "dropped" in captured.err


# --- empty data ------------------------------------------------------------


def test_an_empty_source_file_means_no_source(tmp_path, monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["messages"] = messages
        return GOOD

    monkeypatch.setenv("XAI_API_KEY", KEY)
    monkeypatch.setattr("grok_x_drafts.grok.chat", fake_chat)
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    code = cli.main(["主題", "--source", str(empty)])
    assert code == 0
    assert "no source text" in seen["messages"][-1]["content"]


def test_empty_standard_input_means_no_source(capsys, monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["messages"] = messages
        return GOOD

    monkeypatch.setenv("XAI_API_KEY", KEY)
    monkeypatch.setattr("grok_x_drafts.grok.chat", fake_chat)
    monkeypatch.setattr(sys, "stdin", _Stdin(""))
    code = cli.main(["主題", "--source", "-"])
    assert code == 0
    assert "no source text" in seen["messages"][-1]["content"]
    capsys.readouterr()


def test_an_empty_topic_still_builds_a_prompt():
    prompt = drafter.build_prompt("", None, 1, 200)
    assert "no source text" in prompt


def test_an_empty_model_answer_is_reported(monkeypatch):
    def empty(messages, **kwargs):
        return ""

    with pytest.raises(grok.ApiError) as excinfo:
        drafter.generate("主題", source=SOURCE, count=1, chat_fn=empty)
    assert "no drafts" in str(excinfo.value)


def test_a_whitespace_only_model_answer_is_reported(monkeypatch):
    def blank(messages, **kwargs):
        return "  \n---\n   \n"

    with pytest.raises(grok.ApiError):
        drafter.generate("主題", source=None, count=1, chat_fn=blank)


def test_the_command_line_reports_an_empty_model_answer(capsys, monkeypatch):
    def empty(messages, **kwargs):
        return ""

    monkeypatch.setenv("XAI_API_KEY", KEY)
    monkeypatch.setattr("grok_x_drafts.grok.chat", empty)
    code = cli.main(["主題"])
    assert code == 2
    assert "no drafts" in capsys.readouterr().err


def test_a_source_with_no_lines_gives_an_empty_excerpt():
    assert drafter.excerpt("") == []
    assert drafter.excerpt("   \n\n  ") == []


# --- missing key -----------------------------------------------------------


def test_the_client_refuses_to_call_without_a_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    no_network(monkeypatch)
    with pytest.raises(grok.MissingApiKeyError) as excinfo:
        grok.chat([{"role": "user", "content": "主題"}])
    assert "XAI_API_KEY" in str(excinfo.value)


def test_a_blank_key_is_treated_as_missing(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "   ")
    no_network(monkeypatch)
    with pytest.raises(grok.MissingApiKeyError):
        grok.chat([{"role": "user", "content": "主題"}])


def test_the_command_line_never_calls_the_network_without_a_key(capsys,
                                                                monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    no_network(monkeypatch)
    code = cli.main(["主題"])
    captured = capsys.readouterr()
    assert code == 2
    assert "XAI_API_KEY" in captured.err
