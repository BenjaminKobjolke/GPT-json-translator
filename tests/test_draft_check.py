"""Offline en-US -> de-DE draft checks: coverage, placeholders, protected fields."""
import json
import subprocess
import sys
from pathlib import Path

from src.utils.draft_check import check_draft, placeholders

ROOT = Path(__file__).resolve().parents[1]

# Synthetic store-like texts (not any app's real, unreleased copy).
EN = {
    "name": "Example Habits",
    "subtitle": "Build better routines",
    "privacyPolicyUrl": "https://example.com/privacy",
    "description": "Track {count} habits a day. Hello %s, you finished %1$d of {{total}}.",
    "keywords": ["habits", "routine"],
    "limits": {"free": 3},
}
DE = {
    "name": "Example Habits",
    "subtitle": "Bessere Routinen aufbauen",
    "privacyPolicyUrl": "https://example.com/privacy",
    "description": "Verfolge {count} Gewohnheiten am Tag. Hallo %s, {{total}}: %1$d erledigt.",
    "keywords": ["Gewohnheiten", "Routine"],
    "limits": {"free": 3},
}


def test_a_complete_german_draft_passes():
    assert check_draft(EN, DE, protected=["name"]) == []


def test_missing_and_added_fields_are_reported():
    draft = {key: value for key, value in DE.items() if key != "subtitle"}
    draft["promo"] = "Neu"

    issues = check_draft(EN, draft)

    assert "subtitle: missing" in issues and "promo: not in the source" in issues


def test_lost_renamed_or_added_placeholders_are_reported():
    draft = dict(DE, description="Verfolge {anzahl} Gewohnheiten. Hallo %s %s, {{total}}.")

    issue = " ".join(check_draft(EN, draft))

    assert "missing ['%1$d', '{count}']" in issue and "added ['%s', '{anzahl}']" in issue


def test_urls_and_named_fields_are_protected():
    draft = dict(DE, privacyPolicyUrl="https://example.com/datenschutz", name="Beispiel")

    issues = check_draft(EN, draft, protected=["name"])

    assert "privacyPolicyUrl: protected value changed" in issues
    assert "name: protected value changed" in issues


def test_a_protected_field_that_does_not_exist_is_a_mistake():
    assert "appName: protected field is not in the source" in check_draft(EN, DE, ["appName"])


def test_empty_translations_and_changed_numbers_are_reported():
    draft = dict(DE, subtitle="  ", limits={"free": 5})

    issues = check_draft(EN, draft)

    assert "subtitle: empty or not text" in issues and "limits.free: non-text value changed" in issues


def test_placeholder_patterns():
    found = placeholders("{a} {{ b }} {} %s %1$d %.2f %@ 100% sure")
    assert sorted(found) == sorted(["{a}", "{{ b }}", "{}", "%s", "%1$d", "%.2f", "%@"])


def test_icu_branches_may_differ_but_their_placeholders_may_not():
    source = {"n": "{count, plural, one{Item} other{{count} items for {name}}}"}
    good = {"n": "{count, plural, one{Eintrag} few{x} other{{count} Einträge für {name}}}"}
    lost = {"n": "{count, plural, one{Eintrag} other{{count} Einträge}}"}

    assert check_draft(source, good) == []
    assert "missing ['{name}']" in check_draft(source, lost)[0]


def test_printf_length_modifiers_and_words_after_a_percent_sign():
    assert check_draft({"a": "%ld left"}, {"a": "noch übrig"})[0].startswith("a: placeholders")
    assert check_draft({"a": "%lld and %zu"}, {"a": "%lld und %zu"}) == []
    assert check_draft({"a": "a 5% solution"}, {"a": "eine 5%ige Lösung"}) == []
    assert sorted(placeholders("%x %e %c %ld %hhd")) == ["%c", "%e", "%hhd", "%ld", "%x"]


def test_cli_checks_several_drafts_offline(tmp_path: Path):
    (tmp_path / "en-US.json").write_text(json.dumps(EN), encoding="utf-8")
    (tmp_path / "de-DE.json").write_text(json.dumps(DE), encoding="utf-8")
    (tmp_path / "fr-FR.json").write_text(json.dumps(dict(DE, name="")), encoding="utf-8")

    run = subprocess.run(
        [sys.executable, str(ROOT / "check_draft.py"), str(tmp_path / "en-US.json"),
         str(tmp_path / "de-DE.json"), str(tmp_path / "fr-FR.json"), "--protect", "name"],
        capture_output=True, text=True, timeout=60, env={"PATH": "/usr/bin:/bin"},
    )

    assert run.returncode == 1, run.stdout + run.stderr
    assert "de-DE.json: ok" in run.stdout and "name: protected value changed" in run.stdout


def test_a_unit_right_after_a_placeholder_does_not_hide_it():
    assert check_draft({"a": "Size: %dMB"}, {"a": "Größe: MB"})[0].startswith("a: placeholders")
    assert check_draft({"a": "%dh %dm"}, {"a": "%dh %dmin"}) == []
    assert sorted(placeholders("%dMB %1$@s 5%ige")) == ["%1$@", "%d"]


def test_percent_words_are_text_in_any_spacing():
    for text in ("5 %ige", "5\u00a0%ige", "the %age of users", "in %iger Lösung", "5%ige"):
        assert placeholders(text) == {}, text


def test_an_escaped_percent_sign_is_text():
    assert placeholders("%%d of 100%%s and %d%%") == placeholders("%d")
    assert placeholders("100%% sicher") == placeholders("")


def test_icu_quoted_braces_do_not_break_the_block():
    source = "{n, plural, one {Type '{' then {name}} other {{name} items}}"
    draft = "{n, plural, one {Tippe {name}} other {{name} Einträge}}"

    assert placeholders(source) == placeholders(draft)
    assert placeholders(source)["{n, plural}"] == 1
    assert placeholders("{n, plural, other {it''s {name}}}")["{name}"] == 1
    assert placeholders("don't lose {name}") == placeholders("{name}")


def test_french_elision_before_a_placeholder_is_plain_text_in_a_branch():
    source = "{n, plural, one {the {name}} other {the {name}s}}"
    draft = "{n, plural, one {l'{name}} other {les {name}}}"

    assert placeholders(draft) == placeholders(source)
    assert placeholders("{n, plural, =0 {l'#} other {#}}")["{n, plural}"] == 1
