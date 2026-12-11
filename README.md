# grok-x-drafts

[![CI](https://github.com/yasonok/grok-x-drafts/actions/workflows/ci.yml/badge.svg)](https://github.com/yasonok/grok-x-drafts/actions/workflows/ci.yml)

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Write short post drafts from a topic and an optional source text.

The tool is deliberately one-sided: it produces drafts and nothing else.
There is no login code, no upload code and no scheduler in this repository.
A person reads the drafts, fixes what the checker flagged and posts the
result by hand.

Traditional Chinese version: [README.zh-TW.md](README.zh-TW.md).

## Why

Drafting a short post from a longer text is a place where numbers can get lost. The
subject of a claim slips ("the navigation time" becomes "door to door"), a
number gets rounded, or the draft quietly turns one person's experience into
a general fact.

This project puts the checks in code, not in a checklist:

- every number in the draft must exist in the source;
- the subject of a claim must stay the subject the source used;
- with a source, the draft has to attribute the claim to the article;
- without a source, no statistics and no numbers at all;
- at most two hashtags, a character limit, no "see the image" phrases;
- no invented personal experience, no political topics.

## Features

- One to three drafts per run, each on a single line.
- A checker that reports every rule a draft breaks.
- A markdown output file with the drafts plus a clearly marked source
  excerpt for review.
- No publishing code, by design and by test.

## Install

The command at the top of this file is the whole install. The runtime uses
only the Python standard library (Python 3.9 or newer; CI runs 3.9, 3.11 and 3.13). `requirements.txt` lists `pytest` and
`ruff`, which are only needed to run the tests and the linter.

## Use

```bash
python -m grok_x_drafts.cli "出門旅行前省錢的小技巧"
python -m grok_x_drafts.cli "交通時間怎麼抓" --source article.txt --count 2
python -m grok_x_drafts.cli "主題" --source - --out drafts.md
python -m grok_x_drafts.cli "主題" --json
```

The source text is optional. With a source, the drafts stay inside it. Without
one, the drafts stay general and carry no numbers.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `XAI_API_KEY` | (unset) | API key. Only read from the environment. |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | OpenAI-compatible base URL. |
| `XAI_MODEL` | `grok-4` | Chat model name. |

Drafts are written by a model, so a key is required. Without one the tool
says so and exits instead of guessing. Copy `.env.example` for the variable
names; the tool never reads a file for the key.

## The rules in code

`grok_x_drafts/rules.py` holds the checks. A few worth knowing:

| Check | What it catches |
| --- | --- |
| `check_numbers` | a number that is not in the source, or any number at all without a source |
| `check_subject` | "the navigation time" rewritten as "door to door" |
| `check_attribution` | a claim taken from the article but presented as your own |
| `check_hashtags` | more than two hashtags |
| `check_length` | a draft longer than the limit |
| `check_forbidden_phrases` | "see the image", "I tested it myself" |
| `check_sensitive_topics` | political topics |

The output file ends with a source excerpt under a `---依據---` heading, marked
as material for review and not as text to post.

## Tests

```bash
python -m pytest -v
ruff check .
```

The suite mocks the model endpoint, so it never calls a real API. One test
walks the package source and fails if any publishing token appears in it.
`ruff.toml` holds the lint rules, so the linter behaves the same here and in
CI.

## License

MIT. See `LICENSE`.
