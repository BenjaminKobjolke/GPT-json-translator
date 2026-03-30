"""Tests for nested attribute removal."""
import json

from src.attribute_remover.core import remove_attributes_from_file


def test_legacy_list_format(tmp_json_file):
    """Test that legacy list format still works (backward compatibility)."""
    data = {"key1": "value1", "key2": "value2", "key3": "value3"}
    temp_file = tmp_json_file(data)

    removed = remove_attributes_from_file(temp_file, ["key1", "key3"])

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed == 2
    assert "key1" not in result
    assert "key2" in result
    assert "key3" not in result


def test_nested_dict_format(tmp_json_file):
    """Test nested object removal with dict format."""
    data = {
        "topLevel": "value",
        "viewSettings": {"title": "View settings", "imageViewer": "Image Viewer", "keepThis": "Keep this"},
        "otherSettings": {"theme": "dark"},
    }
    temp_file = tmp_json_file(data, indent=2)

    removed = remove_attributes_from_file(temp_file, {"viewSettings": {"imageViewer": True}})

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed == 1
    assert "topLevel" in result
    assert "viewSettings" in result
    assert "imageViewer" not in result["viewSettings"]
    assert "keepThis" in result["viewSettings"]


def test_wildcard_removal(tmp_json_file):
    """Test wildcard removal of all nested keys."""
    data = {
        "keepThis": "value",
        "removeAll": {"nested1": "value1", "nested2": "value2", "deepNested": {"key": "value"}},
    }
    temp_file = tmp_json_file(data, indent=2)

    removed = remove_attributes_from_file(temp_file, {"removeAll": "*"})

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed >= 3
    assert "keepThis" in result
    assert "removeAll" not in result


def test_empty_parent_cleanup(tmp_json_file):
    """Test that empty parent objects are removed."""
    data = {"keepThis": "value", "parent": {"onlyChild": "value"}}
    temp_file = tmp_json_file(data, indent=2)

    removed = remove_attributes_from_file(temp_file, {"parent": {"onlyChild": True}})

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed >= 1
    assert "keepThis" in result
    assert "parent" not in result


def test_multiple_nested_levels(tmp_json_file):
    """Test removal at multiple nesting levels."""
    data = {"level1": {"level2": {"level3": {"removeMe": "value", "keepMe": "value"}, "keepLevel2": "value"}}}
    temp_file = tmp_json_file(data, indent=2)

    removed = remove_attributes_from_file(
        temp_file,
        {"level1": {"level2": {"level3": {"removeMe": True}}}},
    )

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed == 1
    assert "level1" in result
    assert "level2" in result["level1"]
    assert "level3" in result["level1"]["level2"]
    assert "removeMe" not in result["level1"]["level2"]["level3"]
    assert "keepMe" in result["level1"]["level2"]["level3"]


def test_mixed_format(tmp_json_file):
    """Test combination of top-level and nested removal."""
    data = {
        "topLevelRemove": "value",
        "topLevelKeep": "value",
        "nested": {"removeThis": "value", "keepThis": "value"},
    }
    temp_file = tmp_json_file(data, indent=2)

    removed = remove_attributes_from_file(temp_file, {"topLevelRemove": True, "nested": {"removeThis": True}})

    with temp_file.open("r", encoding="utf-8") as f:
        result = json.load(f)

    assert removed == 2
    assert "topLevelRemove" not in result
    assert "topLevelKeep" in result
    assert "nested" in result
    assert "removeThis" not in result["nested"]
    assert "keepThis" in result["nested"]
