"""The attribute remover command, run through pipes like the Tickets Watcher and through main() like a terminal."""
import builtins
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from unittest.mock import MagicMock, create_autospec

import pytest
import questionary

from src.attribute_remover import cli
from src.attribute_remover.constants import INPUT_LINE_MARKER, WATCHER_RUN_ENV

ENTRY_POINT = Path(__file__).parent.parent / "json_attribute_remover.py"
DEADLINE_SECONDS = 30

SOURCE = {
    "_hint_": "context",
    "app_name": "App",
    "settings": {"theme": "dark", "language": "en"},
    "single": {"only": "x"},
}
# The numbers the watcher list shows for SOURCE.
APP_NAME, SETTINGS, SETTINGS_LANGUAGE, SETTINGS_THEME, SINGLE, SINGLE_ONLY = "123456"


@pytest.fixture
def locales(tmp_path: Path) -> Path:
    directory = tmp_path / "locales"
    for name in ("en.json", "de.json", "fr.json", "module/fr.json"):
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(SOURCE), encoding="utf-8")
    return directory


def snapshot(directory: Path) -> dict[str, bytes]:
    return {path.relative_to(directory).as_posix(): path.read_bytes() for path in directory.rglob("*.json")}


def changed_files(directory: Path, before: dict[str, bytes]) -> set[str]:
    return {name for name, content in snapshot(directory).items() if content != before[name]}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def child_env(flag: str | None) -> dict[str, str]:
    """The environment of a run; without PYTHONUNBUFFERED, which would hide a missing flush."""
    env = {name: value for name, value in os.environ.items() if name not in (WATCHER_RUN_ENV, "PYTHONUNBUFFERED")}
    if flag is not None:
        env[WATCHER_RUN_ENV] = flag
    return env


def run_command(*args: object, replies: str = "", flag: str | None = "1") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ENTRY_POINT), *map(str, args)],
        input=replies,
        capture_output=True,
        text=True,
        env=child_env(flag),
        timeout=DEADLINE_SECONDS,
    )


def marker_count(output: str) -> int:
    return output.splitlines().count(INPUT_LINE_MARKER)


def test_watcher_run_removes_a_confirmed_key_from_sibling_files_only(locales: Path) -> None:
    before = snapshot(locales)

    result = run_command(locales / "en.json", replies=f"{SETTINGS_THEME}\ny\n")

    assert result.returncode == 0, result.stderr
    assert marker_count(result.stdout) == 2
    assert "_hint_" not in result.stdout
    assert changed_files(locales, before) == {"de.json", "fr.json"}
    assert read(locales / "de.json") == {**SOURCE, "settings": {"language": "en"}}


@pytest.mark.parametrize(
    ("choice", "removed"), [(APP_NAME, "app_name"), (SETTINGS, "settings"), (SINGLE, "single"), (SINGLE_ONLY, "single")]
)
def test_watcher_run_keeps_block_removal_and_empty_parent_pruning(locales: Path, choice: str, removed: str) -> None:
    result = run_command(locales / "en.json", replies=f"{choice}\ny\n")

    assert result.returncode == 0, result.stderr
    assert read(locales / "de.json") == {key: value for key, value in SOURCE.items() if key != removed}


@pytest.mark.parametrize(
    ("replies", "exit_code", "markers"),
    [
        ("q\n", 0, 1),
        ("nope\n99\nq\n", 0, 3),
        (f"{SETTINGS_THEME}\nn\n", 0, 2),
        (f"{SETTINGS_THEME}\nyes\n", 0, 2),
        (f"{SETTINGS_THEME}\n\n", 0, 2),
        ("", 1, 1),
        ("nope\n", 1, 2),
        (f"{SETTINGS_THEME}\n", 1, 2),
    ],
)
def test_watcher_run_without_confirmation_changes_nothing(
    locales: Path, replies: str, exit_code: int, markers: int
) -> None:
    before = snapshot(locales)

    result = run_command(locales / "en.json", replies=replies)

    assert result.returncode == exit_code
    assert marker_count(result.stdout) == markers
    assert ("Error: Input was closed" in result.stderr) == (exit_code == 1)
    assert "Processing" not in result.stdout
    assert snapshot(locales) == before


def test_watcher_run_shows_each_marker_before_it_waits_for_the_reply(locales: Path) -> None:
    before = snapshot(locales)
    process = subprocess.Popen(
        [sys.executable, str(ENTRY_POINT), str(locales / "en.json")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=child_env("1"),
    )
    assert process.stdin and process.stdout
    lines: queue.Queue[str] = queue.Queue()
    reader = threading.Thread(target=lambda: [lines.put(line) for line in process.stdout], daemon=True)
    reader.start()
    try:
        for reply in ("nope", SETTINGS_THEME, "y"):
            assert snapshot(locales) == before
            # Raises queue.Empty when the marker is still stuck in the child's buffer.
            while lines.get(timeout=DEADLINE_SECONDS) != f"{INPUT_LINE_MARKER}\n":
                pass
            process.stdin.write(f"{reply}\n")
            process.stdin.flush()
        # stdin is still open: the command must end on its own.
        assert process.wait(timeout=DEADLINE_SECONDS) == 0
    finally:
        process.kill()
        process.wait(timeout=DEADLINE_SECONDS)
        reader.join(timeout=DEADLINE_SECONDS)
        process.stdin.close()
        process.stdout.close()

    assert changed_files(locales, before) == {"de.json", "fr.json"}


@pytest.mark.parametrize("flag", [None, "0", "true"])
@pytest.mark.parametrize(
    ("selected", "reply", "changed"),
    [("settings.theme", "y", {"de.json", "fr.json"}), ("settings.theme", "n", set()), (None, None, set())],
)
def test_terminal_run_keeps_the_arrow_menu(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    locales: Path,
    flag: str | None,
    selected: str | None,
    reply: str | None,
    changed: set[str],
) -> None:
    monkeypatch.delenv(WATCHER_RUN_ENV, raising=False)
    if flag is not None:
        monkeypatch.setenv(WATCHER_RUN_ENV, flag)
    question = MagicMock(spec=questionary.Question)
    question.ask.return_value = selected
    menu = create_autospec(questionary.select, return_value=question)
    monkeypatch.setattr(questionary, "select", menu)
    prompt = create_autospec(builtins.input, return_value=reply)
    monkeypatch.setattr(builtins, "input", prompt)
    monkeypatch.setattr(sys, "argv", ["json_attribute_remover.py", str(locales / "en.json")])
    before = snapshot(locales)

    cli.main()

    menu.assert_called_once()
    assert prompt.call_count == (0 if selected is None else 1)
    assert INPUT_LINE_MARKER not in capsys.readouterr().out
    assert changed_files(locales, before) == changed


@pytest.mark.parametrize("flag", [None, "1"])
@pytest.mark.parametrize(
    ("pattern", "options", "changed"),
    [
        (["app_name"], [], {"de.json", "fr.json"}),
        ({"settings": {"theme": True}}, [], {"de.json", "fr.json"}),
        (["app_name"], ["--exclude-source", "de.json"], {"fr.json"}),
        (["app_name"], ["--recursive"], {"de.json", "fr.json", "module/fr.json"}),
    ],
)
def test_attributes_file_never_asks(
    tmp_path: Path, locales: Path, flag: str | None, pattern: object, options: list[str], changed: set[str]
) -> None:
    attributes_file = tmp_path / "attributes.json"
    attributes_file.write_text(json.dumps(pattern), encoding="utf-8")
    before = snapshot(locales)

    result = run_command(locales, attributes_file, *options, flag=flag)

    assert result.returncode == 0, result.stderr
    assert marker_count(result.stdout) == 0
    assert changed_files(locales, before) == changed


@pytest.mark.parametrize("flag", [None, "1"])
@pytest.mark.parametrize("content", [None, "{broken", '"text"'])
def test_unusable_attributes_file_fails_without_asking(
    tmp_path: Path, locales: Path, flag: str | None, content: str | None
) -> None:
    attributes_file = tmp_path / "attributes.json"
    if content is not None:
        attributes_file.write_text(content, encoding="utf-8")
    before = snapshot(locales)

    result = run_command(locales, attributes_file, flag=flag)

    assert result.returncode == 1
    assert marker_count(result.stdout) == 0
    assert snapshot(locales) == before


@pytest.mark.parametrize("flag", [None, "1"])
def test_missing_path_fails_without_asking(tmp_path: Path, flag: str | None) -> None:
    result = run_command(tmp_path / "missing.json", flag=flag)

    assert result.returncode == 1
    assert marker_count(result.stdout) == 0
