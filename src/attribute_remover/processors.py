"""File processing operations for attribute removal (DRY-consolidated)."""
from pathlib import Path
from typing import Any, Callable, Optional, Set, Tuple

from src.attribute_remover.core import SOURCE_FILE_PATTERNS, remove_attributes_from_file, should_process_file
from src.attribute_remover.loader import load_attributes_to_remove


def _print_processing_summary(files_processed: int, attributes_removed: int) -> None:
    """Print a summary of the processing operation."""
    print("\nSummary:")
    print(f"  Files processed: {files_processed}")
    print(f"  Total attributes removed: {attributes_removed}")


def _process_directory_files(
    directory: Path,
    attributes_to_remove: Any,
    file_filter: Callable[[Path], bool],
    recursive: bool = False,
) -> Tuple[int, int]:
    """
    Process all matching files in a directory, removing specified attributes.

    Args:
        directory: Directory containing files to process
        attributes_to_remove: Attributes to remove (list or dict)
        file_filter: Function that returns True for files to process
        recursive: If True, also process files in subdirectories

    Returns:
        Tuple of (files_processed, attributes_removed)
    """
    total_files_processed = 0
    total_attributes_removed = 0

    entries = directory.rglob("*") if recursive else directory.iterdir()
    for file_path in entries:
        if file_filter(file_path):
            print(f"Processing: {file_path.name}")
            try:
                removed = remove_attributes_from_file(file_path, attributes_to_remove)
                total_files_processed += 1
                total_attributes_removed += removed
                if removed == 0:
                    print("  No matching attributes found")
            except Exception as e:
                print(f"  Error processing {file_path.name}: {str(e)}")

    return total_files_processed, total_attributes_removed


def is_file_or_directory(path: str) -> str:
    """
    Determine if the input path is a file or directory.

    Args:
        path: Path to check

    Returns:
        'file' if path points to a file, 'directory' if it points to a directory

    Raises:
        FileNotFoundError: If the path doesn't exist
        ValueError: If path is neither a file nor a directory
    """
    path_obj = Path(path)

    if not path_obj.exists():
        raise FileNotFoundError(f"Path '{path}' does not exist")

    if path_obj.is_file():
        return "file"
    elif path_obj.is_dir():
        return "directory"
    else:
        raise ValueError(f"Path '{path}' is neither a file nor a directory")


def remove_attributes_excluding_file(
    file_to_exclude: str,
    attributes_to_remove: Any,
    attributes_file: Optional[str] = None,
) -> None:
    """
    Remove specified attributes from all JSON files in the directory EXCEPT the specified file.

    Args:
        file_to_exclude: Path to the JSON file to exclude from processing
        attributes_to_remove: Pre-loaded attributes (list or dict). Ignored if attributes_file is set.
        attributes_file: If provided, load attributes from this file instead.

    Raises:
        FileNotFoundError: If file doesn't exist or directory doesn't exist
    """
    file_path = Path(file_to_exclude)

    if not file_path.is_file():
        raise FileNotFoundError(f"File '{file_to_exclude}' does not exist")

    directory_path = file_path.parent
    excluded_filename = file_path.name

    if attributes_file:
        attributes_to_remove = load_attributes_to_remove(attributes_file)

    attr_count = len(attributes_to_remove) if isinstance(attributes_to_remove, (list, dict)) else 0
    print(f"Removing {attr_count} attribute(s)")
    print(f"Processing JSON files in: {directory_path}")
    print(f"Excluding: {excluded_filename}\n")

    def file_filter(fp: Path) -> bool:
        return fp.name.endswith(".json") and fp.name != excluded_filename

    files_processed, attrs_removed = _process_directory_files(directory_path, attributes_to_remove, file_filter)
    _print_processing_summary(files_processed, attrs_removed)


def remove_attributes_from_json_files(
    directory: str,
    attributes_to_remove: Any,
    source_patterns: Optional[Set[str]] = None,
    attributes_file: Optional[str] = None,
    recursive: bool = False,
) -> None:
    """
    Remove specified attributes from all JSON files in a directory.

    Args:
        directory: Path to the directory containing JSON files
        attributes_to_remove: Pre-loaded attributes (list or dict). Ignored if attributes_file is set.
        source_patterns: Set of source file patterns to exclude (default: SOURCE_FILE_PATTERNS)
        attributes_file: If provided, load attributes from this file instead.
        recursive: If True, also process JSON files in subdirectories.

    Raises:
        FileNotFoundError: If directory doesn't exist
    """
    if source_patterns is None:
        source_patterns = SOURCE_FILE_PATTERNS

    directory_path = Path(directory)

    if not directory_path.is_dir():
        raise FileNotFoundError(f"Directory '{directory}' does not exist")

    if attributes_file:
        attributes_to_remove = load_attributes_to_remove(attributes_file)

    attr_count = len(attributes_to_remove) if isinstance(attributes_to_remove, (list, dict)) else 0
    print(f"Removing {attr_count} attribute(s)")
    scope = "recursively in" if recursive else "in"
    print(f"Processing JSON files {scope}: {directory_path}\n")

    def file_filter(fp: Path) -> bool:
        return fp.is_file() and should_process_file(fp.name, source_patterns)

    files_processed, attrs_removed = _process_directory_files(
        directory_path, attributes_to_remove, file_filter, recursive=recursive
    )
    _print_processing_summary(files_processed, attrs_removed)
