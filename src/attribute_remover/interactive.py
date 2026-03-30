"""Interactive attribute selection for removal."""
import sys
from typing import Any, Dict, List, Optional

try:
    import questionary
    QUESTIONARY_AVAILABLE = True
except ImportError:
    QUESTIONARY_AVAILABLE = False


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
        choice = input("Enter the number of the attribute to remove (or 'q' to quit): ").strip()
        if choice.lower() == "q":
            return None
        try:
            index = int(choice) - 1
            if 0 <= index < len(attributes):
                return attributes[index]
            print(f"Please enter a number between 1 and {len(attributes)}")
        except ValueError:
            print("Invalid input. Enter a number or 'q' to quit.")


def confirm_removal(attribute: str) -> bool:
    """
    Ask user to confirm attribute removal.

    Args:
        attribute: The attribute path that will be removed

    Returns:
        True if user confirms, False otherwise
    """
    response = input(f"Are you sure you want to remove '{attribute}' from all files? (y/n): ").strip().lower()
    return response == "y"
