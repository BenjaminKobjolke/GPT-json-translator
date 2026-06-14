"""CLI entry point for the JSON Attribute Remover."""
import argparse
import json
import sys
from pathlib import Path

from src.attribute_remover.core import SOURCE_FILE_PATTERNS
from src.attribute_remover.interactive import confirm_removal, interactive_select_with_arrows
from src.attribute_remover.loader import build_attributes_dict_from_path, load_attributes_to_remove
from src.attribute_remover.processors import (
    is_file_or_directory,
    remove_attributes_excluding_file,
    remove_attributes_from_json_files,
)
from src.attribute_remover.scanner import collect_attributes_with_values_from_file


def create_argument_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the attribute remover CLI."""
    parser = argparse.ArgumentParser(
        description="Remove specified attributes from JSON translation files. "
        "Supports two modes: directory mode (excludes en.json by default) "
        "and file mode (excludes only the specified file)."
    )
    parser.add_argument(
        "path",
        help="Directory or file path. If directory: processes all JSON files except source files. "
        "If file: processes all JSON files in the directory except the specified file.",
    )
    parser.add_argument(
        "attributes_file",
        nargs="?",
        default=None,
        help="JSON file with attributes to remove. If not provided, interactive mode is used. "
        "Supports two formats: "
        '1) Simple list: ["key1", "key2"] for top-level keys. '
        '2) Nested object: {"parent": {"child": true}} for nested keys. '
        'Use "*" for wildcards: {"parent": "*"} removes all nested keys.',
    )
    parser.add_argument(
        "--exclude-source",
        action="append",
        default=None,
        help="Additional source file pattern to exclude in directory mode (e.g., app_en.arb). "
        "en.json is always excluded in directory mode. May be given multiple times "
        "to protect several source files (e.g. --exclude-source de.json --exclude-source modules.json).",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="In directory mode, also process JSON files in subdirectories "
        "(e.g. a modular i18n layout: <dir>/<module>/<locale>.json).",
    )
    return parser


def main() -> None:
    """Main entry point for the script."""
    parser = create_argument_parser()
    args = parser.parse_args()

    try:
        path = Path(args.path)
        path_type = is_file_or_directory(args.path)

        if path_type == "file":
            directory = path.parent
            exclude_patterns = {path.name}
        else:
            directory = path
            exclude_patterns = SOURCE_FILE_PATTERNS.copy()
            if args.exclude_source:
                exclude_patterns.update(args.exclude_source)

        if args.attributes_file:
            attributes_to_remove = load_attributes_to_remove(args.attributes_file)
        else:
            if path_type == "file":
                source_file = path
            else:
                source_file = directory / "en.json"
                if not source_file.exists():
                    print(f"Error: Source file '{source_file}' not found.", file=sys.stderr)
                    sys.exit(1)

            all_attributes = collect_attributes_with_values_from_file(source_file)
            selected = interactive_select_with_arrows(all_attributes)

            if selected is None:
                print("No attribute selected. Exiting.")
                return

            if not confirm_removal(selected):
                print("Removal cancelled.")
                return

            attributes_to_remove = build_attributes_dict_from_path(selected)

        if path_type == "file":
            remove_attributes_excluding_file(args.path, attributes_to_remove)
        else:
            remove_attributes_from_json_files(
                args.path,
                attributes_to_remove,
                exclude_patterns,
                recursive=args.recursive,
            )

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
