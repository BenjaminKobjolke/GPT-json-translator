"""The CLI plan runs without an API key or network and writes nothing."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _plan(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if "OPENAI" not in key}
    return subprocess.run(
        [sys.executable, str(ROOT / "json_translator.py"), *args, "--plan"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _source(tmp_path: Path) -> Path:
    folder = tmp_path / "store copy"
    folder.mkdir()
    (folder / "en-US.json").write_text(json.dumps({"title": "Track habits", "body": "Daily"}))
    (folder / "pt-BR.json").write_text(json.dumps({"title": "Acompanhe hábitos"}))
    return folder / "en-US.json"


def test_exact_plan_lists_full_tag_outputs_and_missing_keys(tmp_path: Path):
    source = _source(tmp_path)
    before = sorted(p.name for p in source.parent.iterdir())

    result = _plan(tmp_path, str(source), "--exact-locales", "--languages", "pt-BR,pt-PT,en-GB")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "pt-BR -> pt-BR.json: 1 to translate" in result.stdout
    assert "pt-PT -> pt-PT.json: 2 to translate" in result.stdout
    assert "en-GB -> en-GB.json: 2 to translate" in result.stdout
    assert sorted(p.name for p in source.parent.iterdir()) == before


def test_default_plan_keeps_base_language_outputs(tmp_path: Path):
    """The built-in list has pt-PT and pt-BR: still one pt.json, and it says so."""
    source = _source(tmp_path)

    result = _plan(tmp_path, str(source))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "pt-PT -> pt.json: 2 to translate" in result.stdout
    assert "pt-BR ->" not in result.stdout
    assert "[WARNING] pt-PT, pt-BR share the output for 'pt'; translating only pt-PT" in result.stdout


def test_base_plan_refuses_variants_requested_for_one_output(tmp_path: Path):
    source = _source(tmp_path)

    result = _plan(tmp_path, str(source), "--languages", "pt-PT,pt-BR")

    assert result.returncode == 2
    assert "pt-PT and pt-BR would all write 'pt'" in result.stdout
    assert "->" not in result.stdout


def test_exact_plan_refuses_colliding_targets(tmp_path: Path):
    source = _source(tmp_path)

    result = _plan(tmp_path, str(source), "--exact-locales", "--languages", "pt-BR,pt_br")

    assert result.returncode == 2
    assert "several targets would write the same output" in result.stdout
    assert "->" not in result.stdout


def test_plan_is_refused_with_apply_overrides(tmp_path: Path):
    source = _source(tmp_path)

    result = _plan(tmp_path, str(source), "--apply-overrides")

    assert result.returncode == 2
    assert "cannot be combined" in result.stdout


def test_default_plan_says_which_targets_it_skips(tmp_path: Path):
    source = _source(tmp_path)

    result = _plan(tmp_path, str(source), "--languages", "en,pt-BR,de")

    assert "Skipping en (source" in result.stdout
    assert "pt-BR -> pt.json" in result.stdout and "de -> de.json" in result.stdout
