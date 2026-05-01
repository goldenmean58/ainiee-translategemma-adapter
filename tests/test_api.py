import json
import logging

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from ainiee_translategemma_adapter.app import create_app
from ainiee_translategemma_adapter.config import Settings


def make_client(upstream_base_url: str = "http://upstream.test/v1") -> TestClient:
    settings = Settings(
        upstream_base_url=upstream_base_url,
        upstream_model="translategemma-test",
        request_timeout_seconds=5,
        language_map_json="{}",
    )
    return TestClient(create_app(settings))


def valid_body() -> dict:
    return {
        "messages": [
            {"role": "system", "content": "英语\n简体中文"},
            {"role": "user", "content": "<textarea>Hello</textarea>"},
        ],
        "model": "qwen3.5-4b",
        "stream": False,
        "temperature": 0.1,
    }


def test_module_exports_asgi_app_for_uvicorn() -> None:
    from ainiee_translategemma_adapter.app import app

    assert app.title == "AiNiee TranslateGemma Adapter"


@respx.mock
def test_app_startup_pings_upstream_models_endpoint() -> None:
    settings = Settings(
        upstream_base_url="http://upstream.test/v1",
        upstream_model="translategemma-test",
        request_timeout_seconds=5,
        language_map_json="{}",
    )
    route = respx.get("http://upstream.test/v1/models").mock(
        return_value=httpx.Response(200, json={"data": []})
    )

    with TestClient(create_app(settings)):
        pass

    assert route.called


@respx.mock
def test_app_startup_fails_when_upstream_ping_fails() -> None:
    settings = Settings(
        upstream_base_url="http://upstream.test/v1",
        upstream_model="translategemma-test",
        request_timeout_seconds=5,
        language_map_json="{}",
    )
    respx.get("http://upstream.test/v1/models").mock(
        return_value=httpx.Response(503, json={"error": "unavailable"})
    )

    with pytest.raises(RuntimeError, match="Upstream TranslateGemma server unavailable"):
        with TestClient(create_app(settings)):
            pass


@respx.mock
def test_chat_completions_rewrites_prompt_and_forwards_request() -> None:
    client = make_client()
    route = respx.post("http://upstream.test/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "cmpl-1",
                "object": "chat.completion",
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "你好"}}
                ],
            },
        )
    )

    response = client.post("/v1/chat/completions", json=valid_body())

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "<textarea>\n1.你好\n</textarea>"
    sent = json.loads(route.calls.last.request.content)
    assert sent["model"] == "translategemma-test"
    assert sent["temperature"] == 0.1
    assert sent["stream"] is False
    assert sent["messages"] == [
        {
            "role": "user",
            "content": "<<<source>>>en<<<target>>>zh-CN<<<text>>>Hello",
        }
    ]


@respx.mock
def test_chat_completions_logs_input_rewritten_request_and_output(caplog: pytest.LogCaptureFixture) -> None:
    client = make_client()
    respx.post("http://upstream.test/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "cmpl-1",
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "你好"}}
                ],
            },
        )
    )

    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        response = client.post("/v1/chat/completions", json=valid_body())

    assert response.status_code == 200
    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert "ainiee_request_body" in messages
    assert '"model":"qwen3.5-4b"' in messages
    assert "upstream_request_body" in messages
    assert "<<<source>>>en<<<target>>>zh-CN<<<text>>>Hello" in messages
    assert "upstream_response_body" in messages
    assert "你好" in messages
    assert "ainiee_response_body" in messages


@respx.mock
def test_chat_completions_wraps_upstream_translation_for_ainiee_textarea() -> None:
    client = make_client()
    respx.post("http://upstream.test/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "cmpl-1",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "你好，世界"},
                        "finish_reason": "stop",
                    }
                ],
            },
        )
    )

    response = client.post("/v1/chat/completions", json=valid_body())

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == (
        "<textarea>\n1.你好，世界\n</textarea>"
    )


def test_chat_completions_rejects_streaming() -> None:
    client = make_client()
    body = valid_body()
    body["stream"] = True

    response = client.post("/v1/chat/completions", json=body)

    assert response.status_code == 400
    assert "streaming" in response.json()["detail"]


def test_chat_completions_rejects_unknown_language() -> None:
    client = make_client()
    body = valid_body()
    body["messages"][0]["content"] = "火星语\n简体中文"

    response = client.post("/v1/chat/completions", json=body)

    assert response.status_code == 400
    assert "火星语" in response.json()["detail"]


@respx.mock
def test_chat_completions_preserves_upstream_error_status_and_body() -> None:
    client = make_client()
    respx.post("http://upstream.test/v1/chat/completions").mock(
        return_value=httpx.Response(503, json={"error": "model unavailable"})
    )

    response = client.post("/v1/chat/completions", json=valid_body())

    assert response.status_code == 503
    assert response.json() == {"error": "model unavailable"}
