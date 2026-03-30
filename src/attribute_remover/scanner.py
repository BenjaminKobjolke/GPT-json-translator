"""Attribute scanning and collection from JSON files."""
import json
from pathlib import Path
from typing import Any, Dict, List, Set


def collect_all_attributes_recursive(data: Dict[str, Any], prefix: str = "") -> Set[str]:
    """
    Recursively collect all attribute paths from a JSON structure using dot notation.

    Args:
        data: The JSON data to scan
        prefix: Current path prefix for nested keys

    Returns:
        Set of attribute paths (e.g., {"title", "settings", "settings.theme"})
    """
    attributes: Set[str] = set()
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full_path = f"{prefix}.{key}" if prefix else key
        attributes.add(full_path)
        if isinstance(value, dict):
            attributes.update(collect_all_attributes_recursive(value, full_path))
    return attributes


def collect_all_attributes(directory: Path, exclude_patterns: Set[str]) -> List[str]:
    """
    Scan all JSON files in directory and collect unique attribute paths.

    Args:
        directory: Directory to scan
        exclude_patterns: Set of filenames to exclude

    Returns:
        Sorted list of unique attribute paths
    """
    all_attributes: Set[str] = set()
    for file_path in directory.iterdir():
        if file_path.suffix == ".json" and file_path.name not in exclude_patterns:
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    all_attributes.update(collect_all_attributes_recursive(data))
            except (json.JSONDecodeError, IOError):
                continue
    return sorted(all_attributes)


def collect_attributes_from_file(file_path: Path) -> List[str]:
    """
    Collect all attribute paths from a single JSON file.

    Args:
        file_path: Path to the JSON file to scan

    Returns:
        Sorted list of unique attribute paths

    Raises:
        ValueError: If the file cannot be read or parsed
    """
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return sorted(collect_all_attributes_recursive(data))
        return []
    except (json.JSONDecodeError, IOError) as e:
        raise ValueError(f"Error reading {file_path}: {e}")


def collect_attributes_with_values_recursive(data: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """
    Recursively collect all attribute paths with their values from a JSON structure.

    Args:
        data: The JSON data to scan
        prefix: Current path prefix for nested keys

    Returns:
        Dict mapping attribute paths to their values
    """
    attributes: Dict[str, Any] = {}
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full_path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            attributes[full_path] = "{...}"
            attributes.update(collect_attributes_with_values_recursive(value, full_path))
        else:
            attributes[full_path] = value
    return attributes


def collect_attributes_with_values_from_file(file_path: Path) -> Dict[str, Any]:
    """
    Collect all attribute paths with values from a single JSON file.

    Args:
        file_path: Path to the JSON file to scan

    Returns:
        Dict mapping attribute paths to their values

    Raises:
        ValueError: If the file cannot be read or parsed
    """
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return collect_attributes_with_values_recursive(data)
        return {}
    except (json.JSONDecodeError, IOError) as e:
        raise ValueError(f"Error reading {file_path}: {e}")
