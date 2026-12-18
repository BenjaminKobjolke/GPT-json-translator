"""Android XML output is written atomically and keeps its content."""
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from src.utils import xml_handler


def _root() -> ET.Element:
    root = ET.Element("resources")
    item = ET.SubElement(root, "string", name="title")
    item.text = "Gewohnheiten"
    return root


def test_xml_is_written_and_no_partial_file_remains(tmp_path: Path):
    target = tmp_path / "res folder" / "values-pt-rBR" / "strings.xml"
    xml_handler.save_android_xml(_root(), str(target))
    assert '<string name="title">Gewohnheiten</string>' in target.read_text(encoding="utf-8")
    assert [p.name for p in target.parent.iterdir()] == ["strings.xml"]


def test_failed_write_keeps_the_previous_file(tmp_path: Path, monkeypatch):
    target = tmp_path / "strings.xml"
    target.write_text("previous", encoding="utf-8")

    def broken_replace(_src, _dst):
        raise OSError("disk full")

    monkeypatch.setattr(xml_handler.os, "replace", broken_replace)
    with pytest.raises(OSError):
        xml_handler.save_android_xml(_root(), str(target))
    assert target.read_text(encoding="utf-8") == "previous"
    assert [p.name for p in tmp_path.iterdir()] == ["strings.xml"]
