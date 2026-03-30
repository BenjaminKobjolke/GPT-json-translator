"""Attribute remover package for removing specified attributes from JSON translation files."""
from src.attribute_remover.core import (
    SOURCE_FILE_PATTERNS,
    cleanup_empty_parents,
    remove_attributes_from_file,
    remove_attributes_recursive,
    should_process_file,
)
from src.attribute_remover.loader import load_attributes_to_remove

__all__ = [
    "remove_attributes_from_file",
    "remove_attributes_recursive",
    "cleanup_empty_parents",
    "should_process_file",
    "load_attributes_to_remove",
    "SOURCE_FILE_PATTERNS",
]
