"""Characterize the exact bytes written for Android string resources."""

import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from src.utils.xml_handler import save_android_xml

ESCAPED_XML = r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="title&amp;&lt;&gt;&quot;">Café &amp; &lt;tags&gt; \"double\" \'single\'</string>
    <string-array name="colors">
        <item>Blå</item>
        <item></item>
        <item>Green &amp; gold</item>
    </string-array>
    <plurals name="files">
        <item quantity="other">%d files &gt; 1</item>
        <item quantity="one&amp;&lt;&gt;&quot;">One \'file\'</item>
        <item quantity=""></item>
    </plurals>
    <string name="empty"></string>
</resources>"""

CDATA_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="title&amp;&lt;&gt;&quot;"><![CDATA[Café & <tags> "double" 'single']]></string>
    <string-array name="colors">
        <item><![CDATA[Blå]]></item>
        <item><![CDATA[]]></item>
        <item><![CDATA[Green & gold]]></item>
    </string-array>
    <plurals name="files">
        <item quantity="other"><![CDATA[%d files > 1]]></item>
        <item quantity="one&amp;&lt;&gt;&quot;"><![CDATA[One 'file']]></item>
        <item quantity=""><![CDATA[]]></item>
    </plurals>
    <string name="empty"><![CDATA[]]></string>
</resources>"""


@pytest.mark.parametrize(
    ("use_cdata", "expected_xml"),
    [(False, ESCAPED_XML), (True, CDATA_XML)],
    ids=["escaped", "cdata"],
)
def test_serializes_android_resources(tmp_path: Path, use_cdata: bool, expected_xml: str) -> None:
    root = ET.fromstring(
        """<resources>
            <string name="title&amp;&lt;&gt;&quot;">Café &amp; &lt;tags&gt; "double" 'single'</string>
            <string>Ignored unnamed string</string>
            <string-array name="colors">
                <item>Blå</item>
                <item />
                <item>Green &amp; gold</item>
            </string-array>
            <integer name="limit">5</integer>
            <plurals name="files">
                <item quantity="other">%d files &gt; 1</item>
                <item quantity="one&amp;&lt;&gt;&quot;">One 'file'</item>
                <item />
            </plurals>
            <string name="empty" />
        </resources>"""
    )
    target = tmp_path / "strings.xml"

    save_android_xml(root, str(target), use_cdata=use_cdata)

    assert target.read_bytes() == expected_xml.replace("\n", os.linesep).encode("utf-8")
