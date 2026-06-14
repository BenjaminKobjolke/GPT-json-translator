"""Tests for recursive directory mode and multiple source-file exclusions.

Covers the modular-i18n use case: <dir>/<module>/<locale>.json, where en.json
(always) and additional hand-authored sources (e.g. de.json) must be preserved
while every other locale file across all subdirectories is stripped.
"""
import json
from pathlib import Path

from src.attribute_remover.processors import remove_attributes_from_json_files


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _read(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _modular_layout(root: Path) -> None:
    """Two module dirs, each with en/de/fr locale files sharing one key."""
    payload = {"mediaPlayback": {"slideshow": "x", "repeat": "y"}}
    _write(root / "01_core" / "en.json", dict(payload))
    _write(root / "01_core" / "de.json", dict(payload))
    _write(root / "01_core" / "fr.json", dict(payload))
    _write(root / "02_browser" / "fr.json", dict(payload))
    # A non-locale manifest that also lives in the root dir.
    _write(root / "modules.json", {"unused": True})


def test_recursive_strips_subdir_locales_preserving_sources(tmp_path):
    """Recursive run strips the key from every fr.json across subdirs while
    en.json (always excluded) and de.json (--exclude-source) stay untouched."""
    _modular_layout(tmp_path)

    remove_attributes_from_json_files(
        str(tmp_path),
        {"mediaPlayback": {"slideshow": True}},
        source_patterns={"en.json", "de.json", "modules.json"},
        recursive=True,
    )

    # Stripped from both modules' generated locale.
    assert "slideshow" not in _read(tmp_path / "01_core" / "fr.json")["mediaPlayback"]
    assert "slideshow" not in _read(tmp_path / "02_browser" / "fr.json")["mediaPlayback"]
    # Sibling key untouched.
    assert "repeat" in _read(tmp_path / "01_core" / "fr.json")["mediaPlayback"]
    # Protected sources untouched.
    assert "slideshow" in _read(tmp_path / "01_core" / "en.json")["mediaPlayback"]
    assert "slideshow" in _read(tmp_path / "01_core" / "de.json")["mediaPlayback"]
    # Manifest untouched.
    assert _read(tmp_path / "modules.json") == {"unused": True}


def test_non_recursive_ignores_subdirectories(tmp_path):
    """Without recursive, files inside subdirectories are left alone (the
    pre-existing default behavior)."""
    _modular_layout(tmp_path)

    remove_attributes_from_json_files(
        str(tmp_path),
        {"mediaPlayback": {"slideshow": True}},
        source_patterns={"en.json", "de.json", "modules.json"},
        recursive=False,
    )

    assert "slideshow" in _read(tmp_path / "01_core" / "fr.json")["mediaPlayback"]
    assert "slideshow" in _read(tmp_path / "02_browser" / "fr.json")["mediaPlayback"]


def test_multiple_excluded_sources(tmp_path):
    """Several source files can be protected at once (flat directory)."""
    payload = {"mediaPlayback": {"slideshow": "x", "repeat": "y"}}
    _write(tmp_path / "en.json", dict(payload))
    _write(tmp_path / "de.json", dict(payload))
    _write(tmp_path / "fr.json", dict(payload))

    remove_attributes_from_json_files(
        str(tmp_path),
        {"mediaPlayback": {"slideshow": True}},
        source_patterns={"en.json", "de.json"},
    )

    assert "slideshow" in _read(tmp_path / "en.json")["mediaPlayback"]
    assert "slideshow" in _read(tmp_path / "de.json")["mediaPlayback"]
    assert "slideshow" not in _read(tmp_path / "fr.json")["mediaPlayback"]
    assert "repeat" in _read(tmp_path / "fr.json")["mediaPlayback"]
