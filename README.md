# AiNiee TranslateGemma Adapter

OpenAI-compatible HTTP adapter for using [AiNiee](https://github.com/NEKOparapa/AiNiee) with [Infomaniak-AI/vllm-translategemma-4b-it](https://huggingface.co/Infomaniak-AI/vllm-translategemma-4b-it).

AiNiee sends chat completion requests. TranslateGemma expects a prompt in this format:

```text
<<<source>>>{source_language_code}<<<target>>>{target_language_code}<<<text>>>{text}
```

This adapter parses AiNiee's request, converts language names to language codes, extracts the text to translate, and forwards the rewritten request to an existing vLLM OpenAI-compatible server.

The adapter also wraps successful upstream translations before returning them to AiNiee:

```text
<textarea>
1.Translated text
</textarea>
```

## Install

```powershell
uv sync --dev
```

## Run

Start vLLM separately, then run:

```powershell
uv run ainiee-translategemma-adapter --host 127.0.0.1 --port 8080
```

On startup, the adapter pings the upstream server at `UPSTREAM_BASE_URL/models`.
If the upstream TranslateGemma server is unavailable, the adapter startup fails.

Or:

```powershell
uv run python -m ainiee_translategemma_adapter --host 127.0.0.1 --port 8080
```

Configure AiNiee to use:

```text
http://127.0.0.1:8080/v1
```

## Logs

For each translation request, the adapter logs:

- `ainiee_request_body`: original request body from AiNiee.
- `upstream_request_body`: rewritten request body sent to vLLM.
- `upstream_response_status`: status code returned by vLLM.
- `upstream_response_body`: response body returned by vLLM.
- `ainiee_response_body`: final response body returned to AiNiee.

When you run the service in the foreground, these logs print in the terminal.

## AiNiee Prompt Template

Use a system prompt containing two lines:

```text
{source_language}
{target_language}
```

AiNiee should send the text in the user message. If the user message contains one or more `<textarea>...</textarea>` blocks, the adapter translates the last one. Otherwise it translates the full user message.

## Configuration

Environment variables:

| Name | Default | Description |
| --- | --- | --- |
| `UPSTREAM_BASE_URL` | `http://127.0.0.1:8000/v1` | vLLM OpenAI-compatible base URL. |
| `UPSTREAM_MODEL` | `Infomaniak-AI/vllm-translategemma-4b-it` | Model name sent upstream. |
| `REQUEST_TIMEOUT_SECONDS` | `120` | Upstream request timeout. |
| `LANGUAGE_MAP_JSON` | `{}` | JSON object for adding or overriding language mappings. |

## Language Mapping

Common AiNiee names are built in:

- `英语`, `英文`, `English` -> `en`
- `简体中文`, `简中`, `中文简体` -> `zh-CN`
- `繁体中文`, `繁中`, `中文繁体` -> `zh-TW`
- `日语`, `日文`, `Japanese` -> `ja`
- `韩语`, `韩文`, `Korean` -> `ko`

Existing codes such as `en`, `ja`, `zh-CN`, and `pt-BR` are accepted directly.

## Test

```powershell
uv run pytest -v
```
