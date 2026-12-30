"""Verify the project's Ruff complexity policy with synthetic Python code."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("branch_count", "expected_exit_code", "expected_diagnostics"),
    [
        pytest.param(9, 0, [], id="at-limit"),
        pytest.param(
            10,
            1,
            [("C901", "`sample` is too complex (11 > 10)")],
            id="above-limit",
        ),
    ],
)
def test_ruff_complexity_threshold(
    branch_count: int,
    expected_exit_code: int,
    expected_diagnostics: list[tuple[str, str]],
) -> None:
    source = "def sample(flag):\n" + "    if flag:\n        pass\n" * branch_count
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--config",
            str(PROJECT_ROOT / "pyproject.toml"),
            "--stdin-filename",
            "src/utils/xml_handler.py",
            "--output-format",
            "json",
            "--no-cache",
            "-",
        ],
        cwd=PROJECT_ROOT,
        input=source,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == expected_exit_code, result.stdout + result.stderr
    diagnostics = [(item["code"], item["message"]) for item in json.loads(result.stdout)]
    assert diagnostics == expected_diagnostics
