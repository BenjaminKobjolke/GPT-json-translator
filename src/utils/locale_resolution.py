"""
Which target languages a run translates, and under which code each output is stored.

Two modes:

* ``LocaleMode.BASE`` (default, unchanged behaviour): outputs are named by base language
  (``pt-BR`` -> ``pt.json``); source, exclusion and second-input filters compare base
  languages. Targets that share one base (``pt-PT`` and ``pt-BR``) would write the same
  file. Requested on the command line (``--languages``) that is an error: name one, or
  use ``--exact-locales``. From the configured or built-in list (the default list has
  both) only the first is kept, with a warning naming the one left out, instead of two
  jobs racing on one file. Repeating the same tag is not a conflict.
  As before this module, only "-" is split: ``pt_BR`` writes ``pt_BR.json``.
* ``LocaleMode.EXACT`` (opt-in): outputs keep the full tag (``pt-BR.json``,
  ``app_pt_BR.arb``, ``values-pt-rBR``); the source and second input are skipped only on an
  exact match; an exclusion without a region/script excludes every variant of that
  language. Two targets for one output (also differing only by case, which collide on
  case-insensitive file systems) stop the run before anything is translated.
"""
import re
from enum import Enum
from typing import List, Optional

_TAG = re.compile(r"^([A-Za-z]{2,3})(?:[-_]([A-Za-z]{4}))?(?:[-_]([A-Za-z]{2}|[0-9]{3}))?$")


class LocaleMode(str, Enum):
    """How target language codes map to output files."""

    BASE = "base"
    EXACT = "exact"


class LocaleError(ValueError):
    """An invalid tag, or several targets that would write one output."""


def canonical_locale(tag: str) -> str:
    """Return ``tag`` as language[-Script][-REGION], e.g. ``pt_br`` -> ``pt-BR``."""
    match = _TAG.match(tag.strip()) if tag else None
    if not match:
        raise LocaleError(f"not a locale tag: {tag!r}")
    language, script, region = match.groups()
    parts = [language.lower()]
    if script:
        parts.append(script.title())
    if region:
        parts.append(region.upper())
    return "-".join(parts)


def output_code(target: str, mode: LocaleMode) -> str:
    """The code a target's files are named by in ``mode``."""
    if mode is LocaleMode.EXACT:
        return canonical_locale(target)
    return target.split("-")[0]


def android_values_qualifier(code: str) -> str:
    """Android resource qualifier: ``de``, ``pt-rBR``, or BCP 47 ``b+zh+Hant``."""
    language, script, region = _TAG.match(canonical_locale(code)).groups()  # type: ignore[union-attr]
    if script or (region and region.isdigit()):
        return "+".join(["b", language, *(part for part in (script, region) if part)])
    return f"{language}-r{region}" if region else language


def arb_locale(code: str, mode: LocaleMode) -> str:
    """ARB file/@@locale name: base language, or ``pt_BR`` / ``zh_Hant`` in exact mode."""
    if mode is LocaleMode.EXACT:
        return canonical_locale(code).replace("-", "_")
    return code.split("-")[0]


def xml_qualifier(code: str, mode: LocaleMode) -> str:
    """Android ``values-`` suffix: base language, or the full qualifier in exact mode."""
    if mode is LocaleMode.EXACT:
        return android_values_qualifier(code)
    return code.split("-")[0]


def plan_targets(
    targets: List[str],
    mode: LocaleMode,
    excluded: Optional[List[str]] = None,
    source: Optional[str] = None,
    second: Optional[str] = None,
    requested: bool = False,
) -> List[str]:
    """Filter ``targets`` for ``mode`` and make sure every output is written once.

    ``requested``: the targets were named for this run (``--languages``), so a base-mode
    conflict is refused rather than resolved by keeping the first.
    """
    planned = [
        target
        for target in targets
        if not _excluded(target, excluded or [], mode)
        and not _same_language(target, source, mode)
        and not _same_language(target, second, mode)
    ]
    # Printed like the rest of the CLI (logging is not configured for users).
    dropped = [target for target in targets if target not in planned]
    if dropped:
        print(f"Skipping {', '.join(dropped)} (source, second input or excluded)")
    if mode is LocaleMode.BASE:
        planned = _without_repeats(planned)
    return _unique_outputs(planned, mode, requested)


def _excluded(target: str, excluded: List[str], mode: LocaleMode) -> bool:
    if mode is LocaleMode.BASE:
        return output_code(target, mode) in {output_code(item, mode) for item in excluded}
    code = canonical_locale(target)
    for item in excluded:
        wanted = canonical_locale(item)
        if wanted == code or ("-" not in wanted and code.split("-")[0] == wanted):
            return True
    return False


def _same_language(target: str, other: Optional[str], mode: LocaleMode) -> bool:
    if not other:
        return False
    return output_code(target, mode).casefold() == output_code(other, mode).casefold()


def _without_repeats(targets: List[str]) -> List[str]:
    """Base mode: a tag named twice (``pt-BR`` and ``pt_br``) asks for one output.

    Exact mode keeps refusing such pairs (they differ only in spelling or case)."""
    seen: set = set()
    kept = []
    for target in targets:
        key = canonical_locale(target).casefold()
        if key not in seen:
            seen.add(key)
            kept.append(target)
    return kept


def _unique_outputs(targets: List[str], mode: LocaleMode, requested: bool) -> List[str]:
    by_output: dict[str, List[str]] = {}
    for target in targets:
        by_output.setdefault(output_code(target, mode).casefold(), []).append(target)
    collisions = {key: group for key, group in by_output.items() if len(group) > 1}
    if collisions and mode is LocaleMode.BASE and requested:
        details = "; ".join(
            f"{' and '.join(group)} would all write {output_code(group[0], mode)!r}"
            for group in collisions.values()
        )
        raise LocaleError(
            f"{details}; request one of them, or use --exact-locales to keep each"
        )
    if collisions and mode is LocaleMode.EXACT:
        details = "; ".join(" and ".join(group) for group in collisions.values())
        raise LocaleError(f"several targets would write the same output: {details}")
    for group in collisions.values():
        print(
            f"[WARNING] {', '.join(group)} share the output for {output_code(group[0], mode)!r}; "
            f"translating only {group[0]} (use --exact-locales to keep both)"
        )
    return [group[0] for group in by_output.values()]
