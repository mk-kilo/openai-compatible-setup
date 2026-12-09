# Troubleshooting

These notes are general. The smoke script prints the HTTP status it received and does not show the response body, because some gateways echo request headers in error bodies. Look at the status, then check the items below.

Before you debug, you can see the target without sending a request:

```bash
python3 scripts/smoke_test.py --dry-run
```

## The script says `NO_KEY` (exit code 2)

The environment variable named by `--key-env` (default `OFOX_API_KEY`) is empty. The script sent no request. Load the key into the current shell only:

```bash
read -rs OFOX_API_KEY
export OFOX_API_KEY
```

## The script says `INVALID_KEY_FORMAT` (exit code 2)

The value cannot be used as a key, and the script sent no request. Common causes:

- The value includes a `Bearer ` prefix or an `Authorization:` / `x-api-key:` header name. Paste the raw key only.
- The value is only whitespace or invisible paste characters.
- The value contains characters that are not allowed in an HTTP header, such as smart quotes.

The jxzne smoke-test page also says to copy the raw key from the Ofox console, with no `Bearer `, quotes, or trailing newline.

## HTTP 401: the key was not accepted

A 401 response means the endpoint rejected the credentials. Check:

- The key belongs to the provider behind this base URL. A key from a different provider will not work here.
- The raw key was pasted, with no `Bearer ` prefix, quotes, or extra spaces. The script removes surrounding and internal whitespace, but a pasted header prefix is rejected before the request.
- The key is still active in the provider console.

## Wrong base URL path

The OpenAI-compatible root for Ofox is `https://api.ofox.ai/v1`. The script appends `/chat/completions`. If the base URL you give already ends in `/chat/completions`, the script uses it as is and does not append it twice.

- If a tool or library reports "Not Found", check that the base URL includes `/v1`. LiteLLM's OpenAI-compatible docs give this advice.
- Do not use a full endpoint URL as the base URL in a tool that appends `/chat/completions` itself. LibreChat's docs, for example, say that `baseURL` is the API root and that the app appends `/chat/completions`.
- Do not use the Anthropic-style path for a Chat Completions client. The dated smoke-test record lists Anthropic Messages at `https://api.ofox.ai/anthropic/v1/messages`, which is a different protocol and path.

## Model id mismatch

- Use the model id exactly as the provider's catalog lists it, including its provider prefix, for example `openai/gpt-5.4`.
- Cline's troubleshooting describes "Model Not Found" as a model id or base URL that does not match the provider. Check both.
- The jxzne smoke-test page notes that the public Ofox catalog fetched on 2026-11-12 (GET `/v1/models`) includes `openai/gpt-5.4` and does not include `openai/gpt-5.6`. The 5.6 ids in that response were `openai/gpt-5.6-sol`, `openai/gpt-5.6-luna`, and `openai/gpt-5.6-terra`. The same page says Ofox's GPT docs list `openai/gpt-5.4-pro` and the Codex ids as Responses-only.
- LiteLLM adds its own `openai/` route prefix before the provider's model id, so the LiteLLM name looks like `openai/openai/gpt-5.4`. That is expected in LiteLLM and is not a typo.

## HTTP 200, but the script says failed

The script counts a call as passed only when the response is HTTP 200 **and** contains non-empty `choices[0].message.content`. An HTTP 200 with no message content, or a body that is not JSON, is reported as failed.

## Network error before a response

The script prints only the exception type (for example a timeout or DNS error). Check the base URL host, your network, and any proxy.

## What a passing smoke test does not show

One passed Chat Completions call shows that this one request returned HTTP 200 with text. It does not show sustained uptime, streaming, or tool calls. It does not launch Codex CLI, Claude Code, or Cursor, and it does not show that any of those clients works with this endpoint. See the [dated smoke-test page](https://jxzne.com/en/case-study.html) and the [setup tutorial](https://jxzne.com/en/openai-compatible-base-url.html).
