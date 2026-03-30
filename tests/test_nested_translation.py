"""Tests for nested object translation."""

from src.models.translation_data import TranslationResult
from src.translator import TranslationService
from src.utils.dict_utils import deep_diff, deep_merge


def test_deep_diff_new_nested_key():
    source = {
        "viewSettings": {
            "title": "View settings",
            "generalSettings": "GENERAL SETTINGS",
            "mediaViewer": "MEDIA VIEWER",
        }
    }
    existing = {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
        }
    }
    result = deep_diff(source, existing)
    assert result == {"viewSettings": {"mediaViewer": "MEDIA VIEWER"}}


def test_deep_diff_new_top_level_key():
    source = {"newKey": "value", "existingKey": "value"}
    existing = {"existingKey": "wert"}
    result = deep_diff(source, existing)
    assert result == {"newKey": "value"}


def test_deep_diff_no_differences():
    source = {"key": "value"}
    existing = {"key": "wert"}
    result = deep_diff(source, existing)
    assert result == {}


def test_deep_diff_multiple_nested_levels():
    source = {"level1": {"level2": {"level3": "value", "level3_new": "new_value"}}}
    existing = {"level1": {"level2": {"level3": "wert"}}}
    result = deep_diff(source, existing)
    assert result == {"level1": {"level2": {"level3_new": "new_value"}}}


def test_deep_merge_nested_objects():
    base = {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
        }
    }
    updates = {"viewSettings": {"mediaViewer": "MEDIENANZEIGE"}}
    result = deep_merge(base, updates)
    assert result == {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
            "mediaViewer": "MEDIENANZEIGE",
        }
    }


def test_deep_merge_override_existing():
    base = {"settings": {"theme": "dark", "lang": "en"}}
    updates = {"settings": {"theme": "light"}}
    result = deep_merge(base, updates)
    assert result == {"settings": {"theme": "light", "lang": "en"}}


def test_deep_merge_multiple_levels():
    base = {"a": {"b": {"c": 1, "d": 2}}}
    updates = {"a": {"b": {"e": 3}}}
    result = deep_merge(base, updates)
    assert result == {"a": {"b": {"c": 1, "d": 2, "e": 3}}}


def test_filter_keys_for_translation():
    source_json = {
        "viewSettings": {
            "title": "View settings",
            "generalSettings": "GENERAL SETTINGS",
            "mediaViewer": "MEDIA VIEWER",
        }
    }
    existing_json = {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
        }
    }
    result = TranslationService.filter_keys_for_translation(source_json, existing_json, {}, "json")
    assert result == {"viewSettings": {"mediaViewer": "MEDIA VIEWER"}}


def test_translation_result_merge():
    existing_content = {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
        }
    }
    translated_content = {"viewSettings": {"mediaViewer": "MEDIENANZEIGE"}}
    result = TranslationResult(
        language_code="de",
        translated_content=translated_content,
        existing_content=existing_content,
        overrides={},
    )
    merged = result.get_merged_content()
    assert merged == {
        "viewSettings": {
            "title": "Ansichtseinstellungen",
            "generalSettings": "ALLGEMEINE EINSTELLUNGEN",
            "mediaViewer": "MEDIENANZEIGE",
        }
    }
