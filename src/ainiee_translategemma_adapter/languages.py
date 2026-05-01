from __future__ import annotations

import re
from collections.abc import Mapping


class UnknownLanguageError(ValueError):
    """Raised when an AiNiee language name cannot be mapped."""


_CODE_RE = re.compile(r"^[a-zA-Z]{2}(?:[-_][a-zA-Z]{2})?$")

_BUILTIN_LANGUAGE_MAP: dict[str, str] = {
    "english": "en",
    "en-us": "en",
    "en-gb": "en",
    "英语": "en",
    "英文": "en",
    "中文": "zh-CN",
    "简体中文": "zh-CN",
    "简中": "zh-CN",
    "中文简体": "zh-CN",
    "繁体中文": "zh-TW",
    "繁中": "zh-TW",
    "中文繁体": "zh-TW",
    "日语": "ja",
    "日文": "ja",
    "japanese": "ja",
    "韩语": "ko",
    "韩文": "ko",
    "korean": "ko",
    "法语": "fr",
    "法文": "fr",
    "french": "fr",
    "德语": "de",
    "德文": "de",
    "german": "de",
    "西班牙语": "es",
    "西语": "es",
    "spanish": "es",
    "葡萄牙语": "pt",
    "葡语": "pt",
    "portuguese": "pt",
    "俄语": "ru",
    "俄文": "ru",
    "russian": "ru",
    "意大利语": "it",
    "意语": "it",
    "italian": "it",
    "泰语": "th",
    "thai": "th",
    "越南语": "vi",
    "vietnamese": "vi",
    "印尼语": "id",
    "indonesian": "id",
    "阿拉伯语": "ar",
    "arabic": "ar",
}


def normalize_language(value: str, extra_map: Mapping[str, str] | None = None) -> str:
    raw = value.strip()
    if not raw:
        raise UnknownLanguageError("Empty language value")

    custom_map = _normalize_map(extra_map or {})
    lookup_key = _lookup_key(raw)
    if lookup_key in custom_map:
        return _normalize_code(custom_map[lookup_key])

    if _CODE_RE.fullmatch(raw):
        return _normalize_code(raw)

    if lookup_key in _BUILTIN_LANGUAGE_MAP:
        return _BUILTIN_LANGUAGE_MAP[lookup_key]

    raise UnknownLanguageError(f"Unknown language: {value}")


def _normalize_map(language_map: Mapping[str, str]) -> dict[str, str]:
    return {_lookup_key(key): value for key, value in language_map.items()}


def _lookup_key(value: str) -> str:
    return value.strip().replace("_", "-").casefold()


def _normalize_code(value: str) -> str:
    code = value.strip().replace("_", "-")
    if not _CODE_RE.fullmatch(code):
        raise UnknownLanguageError(f"Invalid language code: {value}")

    parts = code.split("-")
    if len(parts) == 1:
        return parts[0].lower()
    return f"{parts[0].lower()}-{parts[1].upper()}"
