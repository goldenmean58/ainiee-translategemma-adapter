import pytest

from ainiee_translategemma_adapter.languages import UnknownLanguageError, normalize_language


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("英语", "en"),
        ("英文", "en"),
        ("English", "en"),
        ("简体中文", "zh-CN"),
        ("简中", "zh-CN"),
        ("繁体中文", "zh-TW"),
        ("日语", "ja"),
        ("韩语", "ko"),
        ("法语", "fr"),
        ("德语", "de"),
        ("西班牙语", "es"),
    ],
)
def test_normalize_language_maps_common_ainiee_names(value: str, expected: str) -> None:
    assert normalize_language(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("en", "en"),
        ("EN", "en"),
        ("zh-cn", "zh-CN"),
        ("ZH_TW", "zh-TW"),
        ("pt-br", "pt-BR"),
    ],
)
def test_normalize_language_passes_through_language_codes(value: str, expected: str) -> None:
    assert normalize_language(value) == expected


def test_normalize_language_uses_custom_overrides() -> None:
    assert normalize_language("中文", {"中文": "zh-CN"}) == "zh-CN"


def test_normalize_language_rejects_unknown_values() -> None:
    with pytest.raises(UnknownLanguageError, match="火星语"):
        normalize_language("火星语")
