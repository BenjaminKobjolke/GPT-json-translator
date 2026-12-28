"""Exercise the Android XML load and FileHandler save workflow on disk."""

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from src.file_handler import FileHandler
from src.models.translation_data import TranslationResult
from src.utils.locale_resolution import LocaleMode
from src.utils.xml_handler import load_android_xml

SOURCE_XML = """<resources>
    <string name="title">Welcome</string>
    <string name="subtitle">Start here</string>
    <string-array name="colors">
        <item>Blue</item>
        <item>Green</item>
    </string-array>
    <plurals name="files">
        <item quantity="one">One file</item>
        <item quantity="other">%d files</item>
    </plurals>
    <string name="app_id" translatable="false">example</string>
</resources>"""


@pytest.mark.parametrize(
    ("locale_mode", "output_directory"),
    [(LocaleMode.BASE, "values-pt"), (LocaleMode.EXACT, "values-pt-rBR")],
    ids=["base", "exact"],
)
@pytest.mark.parametrize(
    ("use_cdata", "saved_title"),
    [(False, r"""Olá \"mundo\" e \'amigos\' & família"""), (True, """Olá "mundo" e 'amigos' & família""")],
    ids=["escaped", "cdata"],
)
def test_saves_merged_android_translation(
    tmp_path: Path, locale_mode: LocaleMode, output_directory: str, use_cdata: bool, saved_title: str
) -> None:
    resources = tmp_path / "res"
    source_path = resources / "values" / "strings.xml"
    source_path.parent.mkdir(parents=True)
    source_bytes = SOURCE_XML.encode("utf-8")
    source_path.write_bytes(source_bytes)
    source_values, source_root = load_android_xml(str(source_path))
    original_tree = ET.tostring(source_root)
    assert source_values == {
        "title": "Welcome",
        "subtitle": "Start here",
        "colors": ["Blue", "Green"],
        "files": {"one": "One file", "other": "%d files"},
    }

    result = TranslationResult(
        language_code="pt-BR",
        existing_content={"title": "Antigo", "subtitle": "Comece aqui", "files": {"one": "Um arquivo"}},
        translated_content={
            "title": "Bem-vindo",
            "colors": ["Azul", "Verde"],
            "files": {"other": "%d arquivos"},
            "app_id": "unexpected translation",
        },
        overrides={"title": """Olá "mundo" e 'amigos' & família""", "files": {"other": "%d documentos"}},
    )
    FileHandler.save_translation_result(
        result, str(source_path), "xml", xml_source_root=source_root, use_cdata=use_cdata, locale_mode=locale_mode
    )

    output_path = resources / output_directory / source_path.name
    assert output_path.is_file()
    output_values, output_root = load_android_xml(str(output_path))
    assert output_values == {
        "title": saved_title,
        "subtitle": "Comece aqui",
        "colors": ["Azul", "Verde"],
        "files": {"one": "Um arquivo", "other": "%d documentos"},
    }
    assert [element.get("name") for element in output_root] == ["title", "subtitle", "colors", "files"]
    assert source_path.read_bytes() == source_bytes
    assert ET.tostring(source_root) == original_tree
