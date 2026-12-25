"""End to end through process_single_file with a deterministic fake translator."""
import json
from pathlib import Path

import pytest

from src.services import translation_orchestrator
from src.translator import TranslationService
from src.utils.locale_resolution import LocaleError, LocaleMode

PAIRS = ["en-GB", "pt-BR", "pt-PT", "fr-FR", "fr-CA", "zh-Hans", "zh-Hant"]


class FakeTranslator(TranslationService):
    """Never touches the network; marks each value with the requested target tag."""

    calls: list[str] = []

    def __init__(self, api_key: str, model: str = "fake") -> None:  # noqa: D107
        self.model = model

    def translate(self, target_language, content, *args, **kwargs):  # type: ignore[override]
        FakeTranslator.calls.append(target_language)
        return {key: f"[{target_language}] {value}" for key, value in content.items()}


@pytest.fixture
def fake(monkeypatch):
    FakeTranslator.calls = []
    monkeypatch.setattr(translation_orchestrator, "TranslationService", FakeTranslator)
    return FakeTranslator


def _run(source: Path, mode: LocaleMode, languages: list[str]) -> None:
    translation_orchestrator.TranslationOrchestrator.process_single_file(
        str(source),
        {"api_key": "unused", "model": "fake", "languages": languages},
        locale_mode=mode,
    )


def _source(tmp_path: Path, name: str = "en-US.json") -> Path:
    folder = tmp_path / "with space"
    folder.mkdir()
    source = folder / name
    source.write_text(json.dumps({"title": "Track habits", "cta": "Start {count} habits"}))
    return source


def test_exact_mode_writes_one_file_per_regional_locale(tmp_path: Path, fake):
    source = _source(tmp_path)

    _run(source, LocaleMode.EXACT, ["en-US", *PAIRS])

    for tag in PAIRS:
        data = json.loads((source.parent / f"{tag}.json").read_text(encoding="utf-8"))
        assert data["title"] == f"[{tag}] Track habits"
    assert sorted(fake.calls) == sorted(PAIRS)  # en-US is the source: not sent
    assert not (source.parent / "pt.json").exists()


def test_repeat_run_translates_nothing_new(tmp_path: Path, fake):
    source = _source(tmp_path)
    _run(source, LocaleMode.EXACT, PAIRS)
    fake.calls = []

    _run(source, LocaleMode.EXACT, PAIRS)

    assert fake.calls == []


def test_per_locale_override_wins_only_for_its_locale(tmp_path: Path, fake):
    source = _source(tmp_path)
    overrides = source.parent / "_overrides"
    overrides.mkdir()
    (overrides / "pt-BR.json").write_text(json.dumps({"title": "Acompanhe hábitos"}))

    _run(source, LocaleMode.EXACT, ["pt-BR", "pt-PT"])

    assert json.loads((source.parent / "pt-BR.json").read_text(encoding="utf-8"))["title"] == "Acompanhe hábitos"
    assert json.loads((source.parent / "pt-PT.json").read_text(encoding="utf-8"))["title"] == "[pt-PT] Track habits"


def test_default_mode_still_writes_base_language_files(tmp_path: Path, fake):
    source = _source(tmp_path, "en.json")

    _run(source, LocaleMode.BASE, ["de-DE", "pt-PT", "pt-BR"])

    assert (source.parent / "de.json").is_file()
    assert json.loads((source.parent / "pt.json").read_text())["title"] == "[pt-PT] Track habits"
    assert not (source.parent / "pt-BR.json").exists()
    assert sorted(fake.calls) == ["de-DE", "pt-PT"]


def test_exact_mode_arb_files_use_flutter_locale_names(tmp_path: Path, fake):
    folder = tmp_path / "l10n"
    folder.mkdir()
    source = folder / "app_en.arb"
    source.write_text(json.dumps({"@@locale": "en", "title": "Track habits"}))

    _run(source, LocaleMode.EXACT, ["pt-BR", "zh-Hant"])

    assert json.loads((folder / "app_pt_BR.arb").read_text())["@@locale"] == "pt_BR"
    assert json.loads((folder / "app_zh_Hant.arb").read_text())["@@locale"] == "zh_Hant"


def test_exact_mode_refuses_colliding_targets_before_translating(tmp_path: Path, fake):
    source = _source(tmp_path)

    with pytest.raises(LocaleError, match="same output"):
        _run(source, LocaleMode.EXACT, ["pt-BR", "PT_br"])

    assert fake.calls == []
    assert not list(source.parent.glob("pt*.json"))
