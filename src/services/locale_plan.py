"""
Offline translation plan: which outputs a run would write and which keys each still needs.

Sends nothing and writes nothing, so it runs without an API key.
"""
import os

from src.file_handler import FileHandler
from src.models.translation_data import TranslationData
from src.translator import TranslationService
from src.utils.locale_resolution import LocaleMode, output_code


def print_plan(translation_data: TranslationData, locale_mode: LocaleMode) -> None:
    """Print one line per target: output file, keys to translate and overrides found."""
    source = translation_data.get_filtered_source()
    print(f"Plan ({locale_mode.value} locales), {len(source)} source key(s):")
    for target in translation_data.target_languages:
        code = output_code(target, locale_mode)
        existing = FileHandler.load_existing_translations(
            translation_data.input_path,
            code,
            translation_data.file_type,
            translation_data.filename_pattern,
            locale_mode=locale_mode,
        )
        overrides = FileHandler.load_overrides(
            translation_data.input_path,
            code,
            translation_data.file_type,
            translation_data.filename_pattern,
            locale_mode=locale_mode,
        )
        pending = TranslationService.filter_keys_for_translation(
            source, existing, overrides, translation_data.file_type
        )
        print(
            f"  {target} -> {_output_name(translation_data, code, locale_mode)}: "
            f"{len(pending)} to translate, {len(overrides)} override(s)"
        )


def _output_name(translation_data: TranslationData, code: str, locale_mode: LocaleMode) -> str:
    if translation_data.file_type == "xml":
        from src.utils.xml_handler import get_xml_output_path

        path = get_xml_output_path(translation_data.input_path, code, locale_mode)
        return os.path.relpath(path, os.path.dirname(os.path.dirname(translation_data.input_path)))
    return FileHandler._get_language_filename(
        code, translation_data.file_type, translation_data.filename_pattern, locale_mode
    )
