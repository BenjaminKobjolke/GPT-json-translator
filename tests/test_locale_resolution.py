"""Target-language planning in the default (base) and the exact-locale mode."""
import pytest

from src.utils.locale_resolution import (
    LocaleError,
    LocaleMode,
    android_values_qualifier,
    canonical_locale,
    output_code,
    plan_targets,
)


@pytest.mark.parametrize(
    ("tag", "canonical"),
    [
        ("en-US", "en-US"),
        ("pt_br", "pt-BR"),
        ("ZH-hant", "zh-Hant"),
        ("zh-Hans-CN", "zh-Hans-CN"),
        ("es-419", "es-419"),
        ("de", "de"),
    ],
)
def test_canonical_locale(tag, canonical):
    assert canonical_locale(tag) == canonical


@pytest.mark.parametrize("tag", ["", "english", "en-", "en-USA1", "../de", "de DE"])
def test_invalid_locales_are_refused(tag):
    with pytest.raises(LocaleError):
        canonical_locale(tag)


def test_output_code_keeps_the_full_tag_only_in_exact_mode():
    assert output_code("pt-BR", LocaleMode.BASE) == "pt"
    assert output_code("pt-BR", LocaleMode.EXACT) == "pt-BR"


@pytest.mark.parametrize(
    "pair",
    [("en-US", "en-GB"), ("pt-BR", "pt-PT"), ("fr-FR", "fr-CA"), ("zh-Hans", "zh-Hant")],
)
def test_exact_mode_keeps_regional_pairs_apart(pair):
    assert plan_targets(list(pair), LocaleMode.EXACT) == list(pair)


def test_exact_mode_skips_only_the_exact_source_locale():
    targets = ["en-US", "en-GB", "de-DE"]
    assert plan_targets(targets, LocaleMode.EXACT, source="en-US") == ["en-GB", "de-DE"]


def test_base_mode_keeps_skipping_every_variant_of_the_source_language():
    targets = ["en-US", "en-GB", "de-DE"]
    assert plan_targets(targets, LocaleMode.BASE, source="en-US") == ["de-DE"]


def test_exact_exclusion_by_language_or_by_full_tag():
    targets = ["pt-BR", "pt-PT", "fr-FR", "fr-CA"]
    assert plan_targets(targets, LocaleMode.EXACT, excluded=["pt", "fr-CA"]) == ["fr-FR"]


def test_exact_mode_refuses_two_targets_for_one_output():
    with pytest.raises(LocaleError, match="pt-BR"):
        plan_targets(["pt-BR", "pt_br"], LocaleMode.EXACT)


def test_base_mode_keeps_the_first_of_colliding_variants_instead_of_racing():
    # Both used to write pt.json concurrently; the result depended on timing.
    assert plan_targets(["pt-PT", "pt-BR", "de-DE"], LocaleMode.BASE) == ["pt-PT", "de-DE"]


def test_exact_mode_skips_the_second_input_locale_exactly():
    targets = ["de-DE", "de-AT", "fr-FR"]
    assert plan_targets(targets, LocaleMode.EXACT, second="de-DE") == ["de-AT", "fr-FR"]


@pytest.mark.parametrize(
    ("code", "qualifier"),
    [("de", "de"), ("pt-BR", "pt-rBR"), ("zh-Hant", "b+zh+Hant"), ("es-419", "b+es+419")],
)
def test_android_values_qualifier(code, qualifier):
    assert android_values_qualifier(code) == qualifier
