"""The test runner batch files work both in a terminal and as Tickets Watcher commands."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).parent.parent / "tools"
PAUSE_STUB = "STUB-PAUSE"
UNIT = "run_tests.bat"
INTEGRATION = "run_integration_tests.bat"

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="batch files need cmd.exe")


@pytest.mark.parametrize(
    ("script", "pytest_exit", "terminal", "expected_exit"),
    [
        (UNIT, 0, False, 0),
        (UNIT, 1, False, 1),
        (UNIT, 5, False, 5),
        (UNIT, 1, True, 1),
        (INTEGRATION, 0, False, 0),
        (INTEGRATION, 1, False, 1),
        (INTEGRATION, 5, False, 0),
        (INTEGRATION, 5, True, 5),
    ],
)
def test_exit_code_and_pause(tmp_path: Path, script: str, pytest_exit: int, terminal: bool, expected_exit: int) -> None:
    source = (TOOLS_DIR / script).read_text(encoding="utf-8")
    # Stand in for uv, pytest and pause, so only the batch logic runs and nothing waits for a key.
    source = source.replace("where uv ", "where cmd ")
    source = re.sub(r"(?m)\bpause$", f"echo {PAUSE_STUB}", source)
    stubbed, count = re.subn(r"(?m)^uv run pytest .*$", f"cmd /c exit {pytest_exit}", source)
    assert count == 1
    batch_file = tmp_path / script
    batch_file.write_text(stubbed, encoding="utf-8")

    log = tmp_path / "output.txt"
    command = f'cmd /c call "{batch_file}" > "{log}" 2>&1'
    if terminal:
        # A hidden console of its own gives the script a real keyboard input.
        hidden = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=subprocess.SW_HIDE)
        flags = subprocess.CREATE_NEW_CONSOLE
        result = subprocess.run(command, shell=True, creationflags=flags, startupinfo=hidden, timeout=30)
    else:
        result = subprocess.run(command, shell=True, stdin=subprocess.DEVNULL, timeout=30)

    assert result.returncode == expected_exit
    assert (PAUSE_STUB in log.read_text(encoding="utf-8")) == terminal
