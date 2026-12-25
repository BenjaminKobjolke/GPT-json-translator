"""Attribute selection and confirmation, in a terminal and as a Tickets Watcher command."""
import builtins
import functools
import io
from collections.abc import Iterator
from unittest.mock import MagicMock, create_autospec

import pytest
import questionary

from src.attribute_remover import interactive
from src.attribute_remover.constants import INPUT_LINE_MARKER, WATCHER_RUN_ENV
from src.attribute_remover.watcher_input import InputClosedError, ask_line, is_watcher_run, parse_choice

ATTRIBUTES = {"zeta": "last", "app": "{...}", "app.name": "n" * 60}
SORTED_PATHS = ["app", "app.name", "zeta"]


class FlushTrackingOutput(io.StringIO):
    """Remembers what a reader on the other end of a pipe would have received."""

    flushed = ""

    def flush(self) -> None:
        super().flush()
        self.flushed = self.getvalue()


class ScriptedInput:
    """Stands in for input(): returns replies in order and records what was visible at each read."""

    def __init__(self, output: FlushTrackingOutput, replies: list[str | type[BaseException]]) -> None:
        self._output = output
        self._replies: Iterator[str | type[BaseException]] = iter(replies)
        self.prompts: list[str] = []
        self.flushed_before_read: list[str] = []

    def __call__(self, prompt: str = "") -> str:
        self.prompts.append(prompt)
        self.flushed_before_read.append(self._output.flushed)
        reply = next(self._replies)
        if isinstance(reply, str):
            return reply
        raise reply


@pytest.fixture
def output(monkeypatch: pytest.MonkeyPatch) -> FlushTrackingOutput:
    stream = FlushTrackingOutput()
    # pytest replaces sys.stdout again after fixture setup, so redirect print itself.
    monkeypatch.setattr(builtins, "print", functools.partial(print, file=stream))
    return stream


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch, output: FlushTrackingOutput):
    def _script(*replies: str | type[BaseException]) -> ScriptedInput:
        scripted = ScriptedInput(output, list(replies))
        monkeypatch.setattr(builtins, "input", scripted)
        return scripted

    return _script


@pytest.fixture
def watcher(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(WATCHER_RUN_ENV, "1")


@pytest.fixture
def terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WATCHER_RUN_ENV, raising=False)


def assert_marked_reads(scripted: ScriptedInput, output: FlushTrackingOutput, reads: int) -> None:
    """Every read happened without a prompt, right after a flushed marker on its own line."""
    assert scripted.prompts == [""] * reads
    assert all(seen.endswith(f"\n{INPUT_LINE_MARKER}\n") for seen in scripted.flushed_before_read)
    assert output.getvalue().splitlines().count(INPUT_LINE_MARKER) == reads


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, False), ("", False), ("0", False), ("true", False), ("01", False), ("1 ", False), ("1", True)],
)
def test_only_the_exact_flag_activates_watcher_mode(
    monkeypatch: pytest.MonkeyPatch, value: str | None, expected: bool
) -> None:
    monkeypatch.delenv(WATCHER_RUN_ENV, raising=False)
    if value is not None:
        monkeypatch.setenv(WATCHER_RUN_ENV, value)

    assert is_watcher_run() is expected


def test_marker_is_the_documented_protocol_line() -> None:
    assert (WATCHER_RUN_ENV, INPUT_LINE_MARKER) == ("TICKETS_WATCHER_COMMAND_RUN", "::tw-input-line::")


def test_watcher_question_and_marker_are_separate_lines(watcher, script, output) -> None:
    scripted = script("answer")

    assert ask_line("Question? ") == "answer"
    assert output.getvalue() == f"Question?\n{INPUT_LINE_MARKER}\n"
    assert_marked_reads(scripted, output, 1)


def test_terminal_question_stays_an_ordinary_prompt(terminal, script, output) -> None:
    scripted = script("answer")

    assert ask_line("Question? ") == "answer"
    assert scripted.prompts == ["Question? "]
    assert output.getvalue() == ""


def test_closed_input_is_a_clear_error_only_for_the_watcher(monkeypatch, watcher, script) -> None:
    script(EOFError, EOFError)

    with pytest.raises(InputClosedError, match="Input was closed"):
        ask_line("Question? ")

    monkeypatch.delenv(WATCHER_RUN_ENV)
    with pytest.raises(EOFError):
        ask_line("Question? ")


@pytest.mark.parametrize(("reply", "expected"), [("1", 1), (" 3 ", 3), ("03", 3)])
def test_valid_choices(reply: str, expected: int) -> None:
    assert parse_choice(reply, 3) == expected


@pytest.mark.parametrize("reply", ["", " ", "abc", "1.0", "1.5", "0", "-1", "+1", "4", "1_0", "²", "9" * 5000])
def test_invalid_choices(reply: str) -> None:
    assert parse_choice(reply, 3) is None


@pytest.mark.parametrize(("reply", "expected"), [("1", "app"), ("2", "app.name"), ("3", "zeta")])
def test_watcher_selection_returns_the_displayed_path(watcher, script, output, reply: str, expected: str) -> None:
    scripted = script(reply)

    assert interactive.select_attribute(ATTRIBUTES) == expected
    lines = [line.strip() for line in output.getvalue().splitlines()]
    assert [line for line in lines if line[:1].isdigit()] == [f"{i}. {p}" for i, p in enumerate(SORTED_PATHS, 1)]
    assert_marked_reads(scripted, output, 1)


def test_watcher_selection_marks_every_retry(watcher, script, output) -> None:
    scripted = script("", "abc", "1.0", "0", "-1", "4", "zeta", "2")

    assert interactive.select_attribute(ATTRIBUTES) == "app.name"
    assert_marked_reads(scripted, output, 8)
    assert output.getvalue().count("Please enter a number between 1 and 3") == 7


@pytest.mark.parametrize("reply", ["q", "Q", " q ", KeyboardInterrupt])
def test_watcher_selection_can_be_cancelled(watcher, script, output, reply) -> None:
    scripted = script(reply)

    assert interactive.select_attribute(ATTRIBUTES) is None
    assert_marked_reads(scripted, output, 1)


def test_watcher_selection_without_choices_does_not_read(watcher, script, output) -> None:
    scripted = script()

    assert interactive.select_attribute({}) is None
    assert_marked_reads(scripted, output, 0)


def test_watcher_selection_with_closed_input_does_not_retry(watcher, script, output) -> None:
    scripted = script(EOFError)

    with pytest.raises(InputClosedError):
        interactive.select_attribute(ATTRIBUTES)
    assert_marked_reads(scripted, output, 1)


def test_watcher_selection_never_opens_the_arrow_menu(monkeypatch, watcher, script) -> None:
    script("1")
    menu = create_autospec(questionary.select)
    monkeypatch.setattr(questionary, "select", menu)

    interactive.select_attribute(ATTRIBUTES)

    menu.assert_not_called()


@pytest.mark.parametrize("flag", [None, "0", "true", "1 "])
@pytest.mark.parametrize("answer", ["app.name", None])
def test_terminal_selection_keeps_the_arrow_menu(monkeypatch, script, output, flag, answer) -> None:
    monkeypatch.delenv(WATCHER_RUN_ENV, raising=False)
    if flag is not None:
        monkeypatch.setenv(WATCHER_RUN_ENV, flag)
    scripted = script()
    question = MagicMock(spec=questionary.Question)
    question.ask.return_value = answer
    menu = create_autospec(questionary.select, return_value=question)
    monkeypatch.setattr(questionary, "select", menu)

    assert interactive.select_attribute(ATTRIBUTES) == answer

    menu.assert_called_once()
    assert menu.call_args.args == ("Select attribute to remove:",)
    choices = menu.call_args.kwargs["choices"]
    assert [choice.value for choice in choices] == SORTED_PATHS
    assert [choice.title for choice in choices] == [
        'app: "{...}"',
        f'app.name: "{"n" * 47}..."',
        'zeta: "last"',
    ]
    assert scripted.prompts == []
    assert output.getvalue() == ""


CONFIRMATIONS = [("y", True), ("Y", True), (" y ", True)] + [
    (reply, False) for reply in ("n", "", "q", "yes", "1", "something")
]


@pytest.mark.parametrize(("reply", "expected"), CONFIRMATIONS)
def test_watcher_confirmation(watcher, script, output, reply: str, expected: bool) -> None:
    scripted = script(reply)

    assert interactive.confirm_removal("app.name") is expected
    assert "'app.name'" in output.getvalue()
    assert_marked_reads(scripted, output, 1)


def test_watcher_interruption_declines_the_removal(watcher, script) -> None:
    script(KeyboardInterrupt)

    assert interactive.confirm_removal("app.name") is False


@pytest.mark.parametrize(("reply", "expected"), CONFIRMATIONS)
def test_terminal_confirmation_is_unchanged(terminal, script, output, reply: str, expected: bool) -> None:
    scripted = script(reply)

    assert interactive.confirm_removal("app.name") is expected
    assert scripted.prompts == ["Are you sure you want to remove 'app.name' from all files? (y/n): "]
    assert output.getvalue() == ""


def test_terminal_interruption_still_propagates(terminal, script) -> None:
    script(KeyboardInterrupt)

    with pytest.raises(KeyboardInterrupt):
        interactive.confirm_removal("app.name")
