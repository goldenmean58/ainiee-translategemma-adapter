import pytest

from ainiee_translategemma_adapter.prompts import (
    PromptBuildError,
    build_translategemma_prompt,
    extract_language_names,
    extract_text_to_translate,
)


def test_extract_language_names_reads_first_two_system_lines() -> None:
    messages = [
        {"role": "system", "content": "英语\n简体中文\nunused"},
        {"role": "user", "content": "Hello"},
    ]

    assert extract_language_names(messages) == ("英语", "简体中文")


def test_extract_language_names_rejects_missing_target_line() -> None:
    messages = [{"role": "system", "content": "英语"}]

    with pytest.raises(PromptBuildError, match="target language"):
        extract_language_names(messages)


def test_extract_text_to_translate_uses_last_textarea_and_unescapes_html() -> None:
    content = (
        "###上文内容\n"
        "<textarea>old text</textarea>\n"
        "<textarea>Tom &amp; Jerry</textarea>"
    )

    assert extract_text_to_translate(content) == "Tom & Jerry"


def test_extract_text_to_translate_falls_back_to_whole_user_content() -> None:
    assert extract_text_to_translate("  Hello world  ") == "Hello world"


def test_build_translategemma_prompt_maps_languages_and_extracts_text() -> None:
    messages = [
        {"role": "system", "content": "英语\n简体中文"},
        {"role": "user", "content": "<textarea>Hello</textarea>"},
    ]

    assert (
        build_translategemma_prompt(messages)
        == "<<<source>>>en<<<target>>>zh-CN<<<text>>>Hello"
    )
