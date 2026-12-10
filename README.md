# OpenAI-compatible API setup: config templates and a smoke test

Companion files for the [jxzne.com base URL tutorial](https://jxzne.com/en/openai-compatible-base-url.html): a config template, a small smoke-test script, and troubleshooting notes for tools that let you set an OpenAI-compatible base URL.

## What is here

| Path | What it is |
| --- | --- |
| [`examples/.env.example`](examples/.env.example) | Environment variables for the smoke script, with a placeholder key |
| [`examples/openai-compatible.config.json`](examples/openai-compatible.config.json) | Base URL, model id, and the shape of a minimal Chat Completions request |
| [`scripts/smoke_test.py`](scripts/smoke_test.py) | Sends one Chat Completions request and prints the HTTP status and latency. It reads the key from the environment and never prints it or writes it to a file |
| [`troubleshooting.md`](troubleshooting.md) | Rejected keys, wrong base URL paths, and model id mismatches |

## Set an OpenAI-compatible base URL

An OpenAI-compatible provider publishes a base URL (API root) that a tool uses instead of `https://api.openai.com/v1`. For Ofox, that root is:

```
https://api.ofox.ai/v1
```

The Chat Completions endpoint is `POST https://api.ofox.ai/v1/chat/completions`. Send `Authorization: Bearer <raw key>` with it.

You also need a model id from the provider's catalog, for example `openai/gpt-5.4`. Tools use different names for the same two fields:

| Tool | Base URL field | Model field |
| --- | --- | --- |
| Open WebUI | URL (Settings → Connections) | Model id in the allowlist, if discovery fails |
| Continue | `apiBase` | `model`. Continue uses `/responses` by default for o-series and gpt-5 models. Its docs show `useResponsesApi: false` to use Chat Completions |
| LibreChat | `baseURL` | `models.default` |
| Cline | Base URL | Model ID |
| LiteLLM | `api_base` | `model` (add LiteLLM's own `openai/` route prefix before the provider's model id) |

The [English tutorial](https://jxzne.com/en/openai-compatible-base-url.html) and the [中文教程](https://jxzne.com/openai-compatible-base-url.html) show the field-by-field setup for these five tools. Those pages say every one of those tool sections is **unverified**: they only record what each tool's own docs allow. None of them has been run against Ofox.

## Run the smoke test

Python 3 standard library only. No packages to install.

```bash
# Check the target URL and model without sending anything
python3 scripts/smoke_test.py --dry-run

# Load your raw key into the current shell only. Do not commit it.
read -rs OFOX_API_KEY
export OFOX_API_KEY

python3 scripts/smoke_test.py
```

The script sends one non-streaming `POST <base URL>/chat/completions` with the prompt `Reply with OK only.` and a 16-token output cap. It counts the call as passed only when the response is HTTP 200 and contains non-empty `choices[0].message.content`. It prints one summary line and does not print or store the key, the request headers, or the response body.

| Setting | Environment variable | Default |
| --- | --- | --- |
| API key | `OFOX_API_KEY` (change the name with `--key-env`) | none. With no key, no request is sent and the exit code is 2 |
| Base URL | `OPENAI_COMPATIBLE_BASE_URL` or `--base-url` | `https://api.ofox.ai/v1` |
| Model id | `OPENAI_COMPATIBLE_MODEL` or `--model` | `openai/gpt-5.4` |

Exit codes: `0` passed, `1` failed, `2` no request was sent because the key is missing or cannot be used in an HTTP header.

## Estimate cost

Once the smoke test passes, [TokenHubs](https://tokenhubs.dev/?model=anthropic/claude-sonnet-5.5&in=8000&out=1500&vol=3000&unit=month&cache=35&utm_source=github) estimates the monthly API cost for a chosen model. Enter tokens per request, request volume, and cache hit rate. A share link saves those inputs and recalculates them at the prices listed when you open the link.

## Dated smoke-test record

The [Ofox API Smoke Test Results](https://jxzne.com/en/case-study.html) page records one run on **2026-11-26 (UTC)**. Three protocol calls each returned HTTP 200:

| Protocol | Model | HTTP | Latency |
| --- | --- | --- | --- |
| Chat Completions | openai/gpt-5.4 | 200 | 1823 ms |
| OpenAI Responses | qwen/qwen-flash | 200 | 1339 ms |
| Anthropic Messages | qwen/qwen-flash | 200 | 1063 ms |

The script in this repo covers **Chat Completions only**. The source script that recorded the table, `scripts/ofox-smoke.py` in [mk-kilo/Hugomain](https://github.com/mk-kilo/Hugomain), also calls Responses and Anthropic Messages.

## Limitations

- The dated record shows three single protocol calls on 2026-11-26 (UTC). It **does not prove sustained uptime, streaming, tool calls, or end-to-end Codex CLI / Claude Code compatibility.**
- The smoke script here does not launch Codex CLI, Claude Code, or Cursor. **Nothing in this repo shows that any of those clients works with this endpoint.**
- Ofox marks direct Cursor integration as unsuitable. Codex and Claude Code do not necessarily use Chat Completions, and the jxzne tutorials say those clients have not been verified.
- The config files are templates. Filling in a base URL in a tool is not a test that the tool works with the provider.

## Disclosure

jxzne.com and tokenhubs.dev are Ofox affiliate sites and may earn a commission if you sign up for Ofox through them. This README links to the tutorial and the smoke-test page, not to a referral link.

## 中文说明

这是 OpenAI 兼容 API 配置的配套文件，包含配置模板、一个最小 smoke 测试脚本和排错说明。Ofox 的 OpenAI 兼容 base URL 是 `https://api.ofox.ai/v1`。配置步骤见 [中文教程](https://jxzne.com/openai-compatible-base-url.html)。[实测记录页](https://jxzne.com/en/case-study.html) 记录了 2026-11-26（UTC）三次协议调用都返回 HTTP 200。这不能证明长期可用、流式输出、工具调用，也不能证明 Codex CLI 或 Claude Code 端到端兼容。本仓库不声称 Codex CLI、Claude Code 或 Cursor 已经验证兼容。请求通过后，可以用 [TokenHubs](https://tokenhubs.dev/?utm_source=github) 估算这种调用的月费用。jxzne.com 和 tokenhubs.dev 是 Ofox 联盟推广站，可能获得佣金。
