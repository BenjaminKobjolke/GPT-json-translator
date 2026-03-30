"""Loading and converting attribute removal patterns."""
import json
from pathlib import Path
from typing import Any, Dict, List, Union


def load_attributes_to_remove(attributes_file: str) -> Union[List[str], Dict[str, Any]]:
    """
    Load the attributes to remove from a JSON file.

    Supports two formats:
    1. List format (legacy): ["key1", "key2"] - removes top-level keys only
    2. Dict format (nested): {"key1": true, "nested": {"key2": true}} - supports nested removal

    Args:
        attributes_file: Path to the JSON file containing attributes to remove

    Returns:
        List of attribute names (legacy) or dict with nested structure (new format)

    Raises:
        FileNotFoundError: If the attributes file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON
        ValueError: If the JSON is neither a list nor a dict
    """
    attributes_path = Path(attributes_file)

    if not attributes_path.is_file():
        raise FileNotFoundError(f"Attributes file '{attributes_file}' does not exist")

    try:
        with attributes_path.open("r", encoding="utf-8") as file:
            attributes_to_remove = json.load(file)

        if not isinstance(attributes_to_remove, (list, dict)):
            raise ValueError("Attributes file must contain a JSON array or object")

        return attributes_to_remove

    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Failed to parse attributes file: {str(e)}", e.doc, e.pos)


def build_attributes_dict_from_path(attribute_path: str) -> Dict[str, Any]:
    """
    Convert a dot-notation path to a nested dict structure for removal.

    Args:
        attribute_path: Dot-notation path (e.g., "settings.theme")

    Returns:
        Nested dict structure (e.g., {"settings": {"theme": True}})
    """
    parts = attribute_path.split(".")
    if len(parts) == 1:
        return {parts[0]: True}

    result: Dict[str, Any] = {parts[-1]: True}
    for part in reversed(parts[:-1]):
        result = {part: result}
    return result


def deep_merge_dicts(base: Dict[str, Any], overlay: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge two nested dicts, combining nested structures.

    Args:
        base: Base dictionary
        overlay: Dictionary to merge on top

    Returns:
        Merged dictionary with nested structures combined
    """
    result = base.copy()
    for key, value in overlay.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def convert_list_to_nested_dict(attributes: List[str]) -> Dict[str, Any]:
    """
    Convert list of dot-notation paths to nested dict structure.

    Args:
        attributes: List of attribute paths

    Returns:
        Nested dict structure for removal
    """
    result: Dict[str, Any] = {}
    for attr in attributes:
        attr_dict = build_attributes_dict_from_path(attr)
        result = deep_merge_dicts(result, attr_dict)
    return result
