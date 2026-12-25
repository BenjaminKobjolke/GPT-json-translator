"""Interactive attribute selection for removal."""
import sys
from typing import Any, Dict, List, Optional

from src.attribute_remover.constants import CONFIRM_REPLY, QUIT_REPLY
from src.attribute_remover.watcher_input import ask_line, is_watcher_run, parse_choice

try:
    import questionary
    QUESTIONARY_AVAILABLE = True
except ImportError:
    QUESTIONARY_AVAILABLE = False


def select_attribute(attributes: Dict[str, Any]) -> Optional[str]:
    """
    Let the user pick one attribute: arrow-key menu in a terminal, numbered list in a watcher run.

    Args:
        attributes: Dict mapping attribute paths to their values

    Returns:
        Selected attribute path, or None if user quits
    """
    if is_watcher_run():
        return interactive_select_attribute(sorted(attributes))
    return interactive_select_with_arrows(attributes)


def interactive_select_with_arrows(attributes: Dict[str, Any]) -> Optional[str]:
    """
    Interactive selection with arrow keys using questionary library.

    Args:
        attributes: Dict mapping attribute paths to their values

    Returns:
        Selected attribute path, or None if user quits
    """
    if not attributes:
        print("No attributes found in JSON files.")
        return None

    if not QUESTIONARY_AVAILABLE:
        print("Error: questionary module not installed. Run: uv add questionary", file=sys.stderr)
        sys.exit(1)

    items = sorted(attributes.keys())
    choices = []
    for key in items:
        value = str(attributes[key])
        if len(value) > 50:
            value = value[:47] + "..."
        choices.append(questionary.Choice(title=f'{key}: "{value}"', value=key))

    selected = questionary.select(
        "Select attribute to remove:",
        choices=choices,
    ).ask()

    return selected


def interactive_select_attribute(attributes: List[str]) -> Optional[str]:
    """
    Display numbered list of attributes and let user select one to remove.

    Args:
        attributes: List of attribute paths to display

    Returns:
        Selected attribute path, or None if user quits
    """
    if not attributes:
        print("No attributes found in JSON files.")
        return None

    print("\nAvailable attributes found in JSON files:\n")
    for i, attr in enumerate(attributes, 1):
        print(f"  {i}. {attr}")
    print()

    while True:
        reply = ask_line(f"Enter the number of the attribute to remove (or '{QUIT_REPLY}' to quit): ")
        if reply is None or reply.strip().lower() == QUIT_REPLY:
            return None
        number = parse_choice(reply, len(attributes))
        if number is not None:
            return attributes[number - 1]
        print(f"Please enter a number between 1 and {len(attributes)}, or '{QUIT_REPLY}' to quit.")


def confirm_removal(attribute: str) -> bool:
    """
    Ask user to confirm attribute removal.

    Args:
        attribute: The attribute path that will be removed

    Returns:
        True if user confirms, False otherwise
    """
    reply = ask_line(f"Are you sure you want to remove '{attribute}' from all files? (y/n): ")
    return reply is not None and reply.strip().lower() == CONFIRM_REPLY
