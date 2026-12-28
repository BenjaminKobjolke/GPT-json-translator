"""Render and write Android XML string resources."""

import os
import xml.etree.ElementTree as ET


def save_android_xml(root: ET.Element, file_path: str, use_cdata: bool = False) -> None:
    """
    Save XML element tree to file with proper formatting.

    Args:
        root: XML root element to save
        file_path: Destination path
        use_cdata: If True, wrap string values in CDATA sections.
                   If False (default), escape quotes with backslashes.
    """
    # Ensure the directory exists
    dir_path = os.path.dirname(file_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    # Write XML manually
    lines = ['<?xml version="1.0" encoding="utf-8"?>']
    lines.append('<resources>')

    for elem in root:
        name = elem.get('name')
        if not name:
            continue

        if elem.tag == 'string':
            text = elem.text or ''
            formatted_text = _format_text(text, use_cdata)
            lines.append(f'    <string name="{_escape_attr(name)}">{formatted_text}</string>')

        elif elem.tag == 'string-array':
            lines.append(f'    <string-array name="{_escape_attr(name)}">')
            for item in elem.findall('item'):
                text = item.text or ''
                formatted_text = _format_text(text, use_cdata)
                lines.append(f'        <item>{formatted_text}</item>')
            lines.append('    </string-array>')

        elif elem.tag == 'plurals':
            lines.append(f'    <plurals name="{_escape_attr(name)}">')
            for item in elem.findall('item'):
                quantity = item.get('quantity', '')
                text = item.text or ''
                formatted_text = _format_text(text, use_cdata)
                lines.append(f'        <item quantity="{_escape_attr(quantity)}">{formatted_text}</item>')
            lines.append('    </plurals>')

    lines.append('</resources>')

    # Write a sibling first: an interrupted run never leaves a truncated resource file.
    partial = f"{file_path}.{os.getpid()}.partial"
    try:
        with open(partial, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        os.replace(partial, file_path)
    finally:
        if os.path.exists(partial):
            os.remove(partial)


def _format_text(text: str, use_cdata: bool) -> str:
    """
    Format text for XML output.

    Args:
        text: The text content to format
        use_cdata: If True, wrap in CDATA. If False, escape quotes.

    Returns:
        Formatted text suitable for XML element content
    """
    if use_cdata:
        return f'<![CDATA[{text}]]>'
    else:
        return _escape_text(text)


def _escape_text(text: str) -> str:
    """
    Escape special characters in XML text content.

    Escapes quotes with backslashes for Android string resources.

    Args:
        text: Text to escape

    Returns:
        Escaped string safe for XML text content
    """
    # Escape quotes with backslashes (Android convention)
    text = text.replace("'", "\\'")
    text = text.replace('"', '\\"')
    # Also escape standard XML entities
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    return text


def _escape_attr(value: str) -> str:
    """
    Escape special characters in XML attribute values.

    Args:
        value: Attribute value to escape

    Returns:
        Escaped string safe for XML attributes
    """
    return (value
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;'))


def _indent_xml(elem: ET.Element, level: int = 0) -> None:
    """
    Add indentation to XML elements for pretty printing.

    Args:
        elem: XML element to indent
        level: Current indentation level
    """
    indent = "\n" + "    " * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = indent + "    "
        if not elem.tail or not elem.tail.strip():
            elem.tail = indent
        for child in elem:
            _indent_xml(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = indent
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = indent
