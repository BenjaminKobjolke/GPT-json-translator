"""Core attribute removal logic."""
import json
from pathlib import Path
from typing import Any, Dict, Set

from src.attribute_remover.loader import convert_list_to_nested_dict

# Source file patterns to always exclude from processing in directory mode
SOURCE_FILE_PATTERNS: Set[str] = {"en.json", "app_en.arb"}


def should_process_file(filename: str, source_patterns: Set[str]) -> bool:
    """
    Determine if a JSON file should be processed.

    Args:
        filename: Name of the file
        source_patterns: Set of source file patterns to exclude

    Returns:
        True if the file should be processed, False otherwise
    """
    return filename.endswith(".json") and filename not in source_patterns


def remove_attributes_recursive(
    data: Dict[str, Any],
    attributes_pattern: Any,
    current_path: str = "",
    file_name: str = "",
) -> int:
    """
    Recursively remove attributes from nested JSON structure.

    Args:
        data: The JSON data to modify (dict)
        attributes_pattern: Removal pattern (dict with nested structure, True, or "*")
        current_path: Current path for logging
        file_name: Name of file being processed (for logging)

    Returns:
        Number of attributes removed
    """
    removed_count = 0

    if attributes_pattern == "*":
        keys_to_remove = list(data.keys())
        for key in keys_to_remove:
            path = f"{current_path}.{key}" if current_path else key
            print(f"  Removing '{path}' from {file_name}")
            del data[key]
            removed_count += 1
        return removed_count

    if not isinstance(attributes_pattern, dict):
        return 0

    keys_to_remove = []
    for key, pattern_value in attributes_pattern.items():
        if key not in data:
            continue

        path = f"{current_path}.{key}" if current_path else key

        if pattern_value is True:
            print(f"  Removing '{path}' from {file_name}")
            keys_to_remove.append(key)
            removed_count += 1
        elif pattern_value == "*":
            if isinstance(data[key], dict):
                nested_removed = remove_attributes_recursive(data[key], "*", path, file_name)
                removed_count += nested_removed
                if not data[key]:
                    keys_to_remove.append(key)
            else:
                print(f"  Removing '{path}' from {file_name}")
                keys_to_remove.append(key)
                removed_count += 1
        elif isinstance(pattern_value, dict) and isinstance(data[key], dict):
            nested_removed = remove_attributes_recursive(data[key], pattern_value, path, file_name)
            removed_count += nested_removed
            if not data[key]:
                keys_to_remove.append(key)

    for key in keys_to_remove:
        del data[key]

    return removed_count


def cleanup_empty_parents(data: Dict[str, Any], file_name: str = "", current_path: str = "") -> int:
    """
    Recursively remove empty dict values from nested JSON structure.

    Args:
        data: The JSON data to clean
        file_name: Name of file being processed (for logging)
        current_path: Current path for logging

    Returns:
        Number of empty parents removed
    """
    removed_count = 0
    keys_to_remove = []

    for key, value in list(data.items()):
        path = f"{current_path}.{key}" if current_path else key

        if isinstance(value, dict):
            nested_removed = cleanup_empty_parents(value, file_name, path)
            removed_count += nested_removed

            if not value:
                print(f"  Cleaned up empty parent '{path}' from {file_name}")
                keys_to_remove.append(key)
                removed_count += 1

    for key in keys_to_remove:
        del data[key]

    return removed_count


def remove_attributes_from_file(file_path: Path, attributes_to_remove: Any) -> int:
    """
    Remove specified attributes from a single JSON file.

    Args:
        file_path: Path to the JSON file
        attributes_to_remove: List of attributes (with dot-notation) or dict with nested structure

    Returns:
        Number of attributes removed

    Raises:
        json.JSONDecodeError: If the file contains invalid JSON
        IOError: If there's an error reading or writing the file
    """
    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Error parsing {file_path}: {str(e)}", e.doc, e.pos)

    removed_count = 0

    if isinstance(attributes_to_remove, list):
        attributes_to_remove = convert_list_to_nested_dict(attributes_to_remove)

    if isinstance(attributes_to_remove, dict):
        removed_count = remove_attributes_recursive(data, attributes_to_remove, "", file_path.name)
        cleanup_count = cleanup_empty_parents(data, file_path.name)
        removed_count += cleanup_count

    if removed_count > 0:
        with file_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)

    return removed_count
