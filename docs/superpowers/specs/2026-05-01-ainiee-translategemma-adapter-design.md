# AiNiee TranslateGemma Adapter Design

## Goal

Build a small Python HTTP adapter between AiNiee and `Infomaniak-AI/vllm-translategemma-4b-it`.

AiNiee sends OpenAI-compatible chat completion requests. TranslateGemma expects a structured user prompt:

```text
<<<source>>>{source_language_code}<<<target>>>{target_language_code}<<<text>>>{text}
```

The adapter rewrites the AiNiee request into that format and forwards it to an already-running vLLM OpenAI-compatible endpoint.

## Scope

In scope:

- Expose `POST /v1/chat/completions`.
- Parse source and target language names from `messages[].role == "system"`.
- Convert AiNiee language names such as `英语` and `简体中文` to TranslateGemma language codes such as `en` and `zh-CN`.
- Extract text from the last `<textarea>...</textarea>` block in the user message, falling back to the whole user message when no textarea exists.
- Forward non-streaming requests to an upstream vLLM `/v1/chat/completions` endpoint.
- Return upstream OpenAI-compatible responses to AiNiee.
- Provide tests and open source project documentation.

Out of scope:

- Starting vLLM.
- Downloading or managing the TranslateGemma model.
- Implementing streaming responses.
- Supporting non-OpenAI protocols.

## Request Mapping

Example AiNiee request:

```json
{
  "messages": [
    {
      "role": "system",
      "content": "英语\n简体中文"
    },
    {
      "role": "user",
      "content": "###上文内容\n<previous>...\n</previous>\n<textarea>Hello</textarea>"
    }
  ],
  "model": "qwen3.5-4b",
  "stream": false,
  "temperature": 0.1
}
```

Forwarded upstream request:

```json
{
  "messages": [
    {
      "role": "user",
      "content": "<<<source>>>en<<<target>>>zh-CN<<<text>>>Hello"
    }
  ],
  "model": "Infomaniak-AI/vllm-translategemma-4b-it",
  "stream": false,
  "temperature": 0.1
}
```

The upstream model can be changed with configuration.

## Language Mapping

The adapter uses a built-in language map for common AiNiee names:

- `英语`, `英文`, `English` -> `en`
- `简体中文`, `简中`, `中文简体` -> `zh-CN`
- `繁体中文`, `繁中`, `中文繁体` -> `zh-TW`
- `日语`, `日文`, `Japanese` -> `ja`
- `韩语`, `韩文`, `Korean` -> `ko`
- Common European languages use ISO 639-1 codes where possible.

If a value already looks like a supported code, such as `en`, `ja`, `zh-CN`, or `pt-BR`, it is passed through after normalization.

Unknown language names cause a `400` response naming the unrecognized value.

## Configuration

Configuration comes from environment variables or a `.env` file:

- `UPSTREAM_BASE_URL`: vLLM OpenAI-compatible base URL, default `http://127.0.0.1:8000/v1`.
- `UPSTREAM_MODEL`: upstream model name, default `Infomaniak-AI/vllm-translategemma-4b-it`.
- `REQUEST_TIMEOUT_SECONDS`: upstream request timeout, default `120`.
- `LANGUAGE_MAP_JSON`: optional JSON object for overriding or adding language mappings.

## Error Handling

- Missing messages: `400`.
- Missing system language lines: `400`.
- Unknown language name: `400`.
- `stream=true`: `400` in the first version.
- Upstream timeout or network error: `502`.
- Upstream non-2xx response: preserve upstream status and body.

## Tests

Tests cover:

- Language code normalization and Chinese language aliases.
- Optional custom language mappings.
- Extracting the last textarea block.
- Falling back to whole user content.
- Building the TranslateGemma prompt.
- API request rewrite and upstream forwarding.
- API errors for streaming, missing language data, and upstream failures.
