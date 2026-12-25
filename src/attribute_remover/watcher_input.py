"""Line input that works in a terminal and when run by the Tickets Watcher app."""
import os
from typing import Annotated, Optional

from pydantic import StringConstraints, TypeAdapter

from src.attribute_remover.constants import INPUT_LINE_MARKER, WATCHER_RUN_ACTIVE, WATCHER_RUN_ENV

# Digits only: a plain int field would also accept "1.0", "+1" and "1_0".
_CHOICE_REPLY: TypeAdapter[str] = TypeAdapter(
    Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]+$")]
)


class InputClosedError(ValueError):
    """The input stream ended before a question was answered."""


def is_watcher_run() -> bool:
    """Return True when the Tickets Watcher started this process."""
    return os.environ.get(WATCHER_RUN_ENV) == WATCHER_RUN_ACTIVE


def ask_line(question: str) -> Optional[str]:
    """
    Ask a question and read one line.

    Args:
        question: The prompt to show

    Returns:
        The reply, or None if a watcher run was interrupted

    Raises:
        InputClosedError: If the input of a watcher run ends before a reply
    """
    if not is_watcher_run():
        return input(question)

    try:
        print(question.rstrip(), flush=True)
        print(INPUT_LINE_MARKER, flush=True)
        return input()
    except EOFError as e:
        raise InputClosedError("Input was closed before the question was answered. Nothing was removed.") from e
    except KeyboardInterrupt:
        return None


def parse_choice(reply: str, count: int) -> Optional[int]:
    """
    Validate a reply to a numbered list.

    Args:
        reply: The typed reply
        count: How many choices were offered

    Returns:
        The chosen number (1-based), or None if the reply is not one of the choices
    """
    try:
        number = int(_CHOICE_REPLY.validate_python(reply))
    except ValueError:
        return None
    return number if 1 <= number <= count else None
