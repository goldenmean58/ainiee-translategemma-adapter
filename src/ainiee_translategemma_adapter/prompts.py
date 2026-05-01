from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence
from typing import Any

from .languages import normalize_language


class PromptBuildError(ValueError):
    """Raised when an AiNiee request cannot be converted."""


_TEXTAREA_RE = re.compile(r"<textarea\b[^>]*>(.*?)</textarea>", re.IGNORECASE | re.DOTALL)


def extract_language_names(messages: Sequence[Mapping[str, Any]]) -> tuple[str, str]:
    for message in messages:
        if message.get("role") != "system":
            continue

        content = message.get("content")
        if not isinstance(content, str):
            raise PromptBuildError("System message content must be a string")

        lines = [line.strip() for line in content.splitlines() if line.strip()]
        if len(lines) < 2:
            raise PromptBuildError("System message must include source and target language")

        return lines[0], lines[1]

    raise PromptBuildError("Request must include a system message with source and target language")


def extract_text_to_translate(user_content: str) -> str:
    matches = _TEXTAREA_RE.findall(user_content)
    if matches:
        return html.unescape(matches[-1]).strip()
    return user_content.strip()


def build_translategemma_prompt(
    messages: Sequence[Mapping[str, Any]],
    language_map: Mapping[str, str] | None = None,
) -> str:
    source_name, target_name = extract_language_names(messages)
    source_code = normalize_language(source_name, language_map)
    target_code = normalize_language(target_name, language_map)
    text = extract_text_to_translate(_last_user_content(messages))
    return f"<<<source>>>{source_code}<<<target>>>{target_code}<<<text>>>{text}"


def _last_user_content(messages: Sequence[Mapping[str, Any]]) -> str:
    for message in reversed(messages):
        if message.get("role") != "user":
            continue

        content = message.get("content")
        if isinstance(content, str):
            return content
        raise PromptBuildError("User message content must be a string")

    raise PromptBuildError("Request must include a user message with text to translate")
