"""Shared test fixtures."""
import json
import tempfile
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture
def tmp_json_file():
    """Create a temporary JSON file from data, auto-cleanup after test."""
    created_files: list[Path] = []

    def _create(data: Any, indent: int | None = None) -> Path:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f, indent=indent)
            path = Path(f.name)
        created_files.append(path)
        return path

    yield _create

    for path in created_files:
        if path.exists():
            path.unlink()
