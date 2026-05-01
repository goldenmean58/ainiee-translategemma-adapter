from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response

from .config import Settings
from .languages import UnknownLanguageError
from .prompts import PromptBuildError, build_translategemma_prompt

logger = logging.getLogger("uvicorn.error")


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await _ping_upstream_server(resolved_settings)
        yield

    app = FastAPI(
        title="AiNiee TranslateGemma Adapter",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = resolved_settings

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request) -> Response:
        body = await request.json()
        logger.info("ainiee_request_body=%s", _to_log_json(body))
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Request body must be a JSON object")

        if body.get("stream") is True:
            raise HTTPException(status_code=400, detail="streaming responses are not supported")

        upstream_body = _build_upstream_body(body, resolved_settings)
        logger.info("upstream_request_body=%s", _to_log_json(upstream_body))

        try:
            async with httpx.AsyncClient(timeout=resolved_settings.request_timeout_seconds) as client:
                upstream_response = await client.post(
                    resolved_settings.upstream_chat_completions_url,
                    json=upstream_body,
                )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Upstream request failed: {exc}") from exc

        logger.info("upstream_response_status=%s", upstream_response.status_code)
        logger.info("upstream_response_body=%s", _response_body_for_log(upstream_response))
        ainiee_content = upstream_response.content
        media_type = upstream_response.headers.get("content-type", "application/json")
        if 200 <= upstream_response.status_code < 300:
            ainiee_content = _build_ainiee_response_content(upstream_response)
            media_type = "application/json"

        logger.info("ainiee_response_body=%s", ainiee_content.decode("utf-8", errors="replace"))
        return Response(
            content=ainiee_content,
            status_code=upstream_response.status_code,
            media_type=media_type,
        )

    return app


async def _ping_upstream_server(settings: Settings) -> None:
    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.get(settings.upstream_models_url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        message = f"Upstream TranslateGemma server unavailable: {exc}"
        logger.error(message)
        raise RuntimeError(message) from exc

    logger.info("upstream_ping_ok url=%s", settings.upstream_models_url)


def _build_upstream_body(body: dict[str, Any], settings: Settings) -> dict[str, Any]:
    messages = body.get("messages")
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail="Request must include messages")

    try:
        prompt = build_translategemma_prompt(messages, settings.language_map)
    except (PromptBuildError, UnknownLanguageError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    upstream_body = dict(body)
    upstream_body["model"] = settings.upstream_model
    upstream_body["stream"] = False
    upstream_body["messages"] = [{"role": "user", "content": prompt}]
    return upstream_body


def _to_log_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _response_body_for_log(response: httpx.Response) -> str:
    try:
        return _to_log_json(response.json())
    except ValueError:
        return response.text


def _build_ainiee_response_content(response: httpx.Response) -> bytes:
    try:
        body = response.json()
    except ValueError:
        return response.content

    if not isinstance(body, dict):
        return response.content

    for choice in body.get("choices", []):
        if not isinstance(choice, dict):
            continue

        message = choice.get("message")
        if not isinstance(message, dict):
            continue

        content = message.get("content")
        if isinstance(content, str):
            message["content"] = _wrap_translation_for_ainiee(content)

    return _to_log_json(body).encode("utf-8")


def _wrap_translation_for_ainiee(content: str) -> str:
    return f"<textarea>\n1.{content.strip()}\n</textarea>"


app = create_app()
