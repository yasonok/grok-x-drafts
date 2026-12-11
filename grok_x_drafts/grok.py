"""Minimal client for an OpenAI-compatible chat endpoint."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"
DEFAULT_TIMEOUT = 60


class GrokError(RuntimeError):
    """Base class for every error raised by this module."""


class MissingApiKeyError(GrokError):
    """Raised when no API key is configured."""


class ApiError(GrokError):
    """Raised when the remote endpoint refuses the request."""


def api_key() -> str:
    return (os.environ.get("XAI_API_KEY") or "").strip()


def base_url() -> str:
    return (os.environ.get("XAI_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")


def model() -> str:
    return (os.environ.get("XAI_MODEL") or DEFAULT_MODEL).strip()


def chat(messages: list[dict], temperature: float = 0.5,
         max_tokens: int | None = None, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Send a chat completion request and return the answer text."""
    key = api_key()
    if not key:
        raise MissingApiKeyError(
            "XAI_API_KEY is not set. Export a key to generate drafts."
        )
    payload: dict = {
        "model": model(),
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens:
        payload["max_tokens"] = int(max_tokens)

    request = urllib.request.Request(
        base_url() + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:400]
        except Exception:
            detail = ""
        raise ApiError("API returned HTTP %s %s" % (exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise ApiError("cannot reach the API: %s" % exc.reason) from exc
    except TimeoutError as exc:
        raise ApiError("the API did not answer within %s seconds" % timeout) from exc
    except OSError as exc:
        raise ApiError("the connection to the API dropped: %s" % exc) from exc
    except ValueError as exc:
        raise ApiError("the API answer was not valid JSON: %s" % exc) from exc

    try:
        return str(body["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ApiError("unexpected API response shape") from exc
