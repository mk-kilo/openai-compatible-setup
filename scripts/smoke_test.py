#!/usr/bin/env python3
"""Minimal smoke test for an OpenAI-compatible Chat Completions endpoint.

Adapted from scripts/ofox-smoke.py in github.com/mk-kilo/Hugomain.

Reads the API key from the environment variable named by --key-env
(default OFOX_API_KEY). Reads the base URL from OPENAI_COMPATIBLE_BASE_URL
(default https://api.ofox.ai/v1) and the model id from
OPENAI_COMPATIBLE_MODEL (default openai/gpt-5.4).

It sends one non-streaming POST to <base URL>/chat/completions with a short
prompt and a 16-token output cap, then prints one summary line: check name,
result, model, HTTP status, latency, UTC timestamp.

It never prints the key, request headers, or response bodies, and it writes
no files. A pass means HTTP 200 with non-empty choices[0].message.content.
It does not test streaming or tool calls, and it does not launch Codex CLI,
Claude Code, or Cursor. A pass here is not a compatibility result for any
client.

Exit codes:
  0  the call passed
  1  the call failed (HTTP error, no text, or network error)
  2  no request was sent (key missing or not usable in an HTTP header)
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.ofox.ai/v1"
DEFAULT_MODEL = "openai/gpt-5.4"
DEFAULT_KEY_ENV = "OFOX_API_KEY"
MAX_OUTPUT_TOKENS = 16
TIMEOUT_SECONDS = 45
PROMPT = "Reply with OK only."

# Invisible characters that editors, browsers, and chat apps sometimes add
# when a key is copied. They are not Unicode whitespace.
_INVISIBLE_PASTE = frozenset({
    "\ufeff",  # BOM / zero width no-break space
    "\u200b",  # zero width space
    "\u200c",  # zero width non-joiner
    "\u200d",  # zero width joiner
    "\u2060",  # word joiner
})

# A pasted "Bearer <key>" or "Authorization: <key>" header is rejected, not sent.
_HEADER_PREFIX = re.compile(r"^[\s\"']*(?:bearer\s+|authorization\s*:|x-api-key\s*:)", re.IGNORECASE)


class KeyFormatError(Exception):
    """The environment value is not usable as a key. The key is never stored here."""


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def normalize_key(raw):
    """Remove whitespace and invisible paste characters; reject pasted headers
    and characters that are not safe in an HTTP header."""
    scan = "".join(" " if ch in _INVISIBLE_PASTE else ch for ch in raw)
    if _HEADER_PREFIX.match(scan):
        raise KeyFormatError("a 'Bearer' or header prefix was included; supply the raw key")
    token = "".join(ch for ch in raw if ch not in _INVISIBLE_PASTE and not ch.isspace())
    if not token:
        raise KeyFormatError("empty after removing whitespace and paste characters")
    if any(ord(ch) < 33 or ord(ch) > 126 for ch in token):
        raise KeyFormatError("contains a character that is not safe in an HTTP header")
    return token


def has_message_content(parsed):
    if not isinstance(parsed, dict):
        return False
    choices = parsed.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return False
    message = choices[0].get("message")
    if not isinstance(message, dict):
        return False
    content = message.get("content")
    return isinstance(content, str) and bool(content.strip())


def build_url(base_url):
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return base + "/chat/completions"


def call(url, key, model):
    """One POST. Returns (passed, http_status, latency_ms, detail)."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": MAX_OUTPUT_TOKENS,
    }
    headers = {
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "openai-compatible-setup-smoke/0.1",
    }
    started = time.perf_counter()
    try:
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read(65536)
            http_status = response.status
        latency_ms = int((time.perf_counter() - started) * 1000)
        try:
            parsed = json.loads(raw.decode("utf-8", "replace"))
        except json.JSONDecodeError:
            return False, http_status, latency_ms, "HTTP %s body was not JSON. Body not shown." % http_status
        if http_status == 200 and has_message_content(parsed):
            return True, http_status, latency_ms, "One Chat Completions call returned message content."
        return False, http_status, latency_ms, "No choices[0].message.content in the response. Body not shown."
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        # The error body is not read: some gateways echo request headers in it.
        return False, exc.code, latency_ms, "The endpoint returned HTTP %s. Body not shown. See troubleshooting.md." % exc.code
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        # Only the exception type. str(exc) can quote the request.
        return False, None, latency_ms, "Network error before a response: %s." % type(exc).__name__


def main(argv=None):
    parser = argparse.ArgumentParser(description="One Chat Completions smoke call to an OpenAI-compatible endpoint.")
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_COMPATIBLE_BASE_URL", "").strip() or DEFAULT_BASE_URL)
    parser.add_argument("--model", default=os.environ.get("OPENAI_COMPATIBLE_MODEL", "").strip() or DEFAULT_MODEL)
    parser.add_argument("--key-env", default=DEFAULT_KEY_ENV, help="Name of the environment variable that holds the key.")
    parser.add_argument("--dry-run", action="store_true", help="Show the target URL and model without sending a request.")
    args = parser.parse_args(argv)

    url = build_url(args.base_url)
    if args.dry_run:
        key_state = "set" if os.environ.get(args.key_env, "") else "not set"
        print("DRY_RUN url=POST %s model=%s key_env=%s (%s)" % (url, args.model, args.key_env, key_state))
        return 0

    raw_key = os.environ.get(args.key_env, "")
    if raw_key == "":
        print("NO_KEY: %s is not set. No request sent." % args.key_env)
        return 2
    try:
        key = normalize_key(raw_key)
    except KeyFormatError as exc:
        print("INVALID_KEY_FORMAT: no request sent (%s)." % exc)
        return 2

    passed, http_status, latency_ms, detail = call(url, key, args.model)
    line = " ".join([
        "check=chat_completions",
        "result=" + ("passed" if passed else "failed"),
        "model=" + args.model,
        "http=" + str(http_status),
        "latencyMs=" + str(latency_ms),
        "timestamp=" + utc_now(),
    ])
    # Last guard: never print a line that contains the key.
    if any(secret and secret in line + detail for secret in (raw_key, key)):
        print("REFUSING: output would have contained the key. Nothing printed.")
        return 1
    print(line)
    print(detail)
    print("A pass is one protocol call. It does not show client compatibility (Codex CLI, Claude Code, Cursor).")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
