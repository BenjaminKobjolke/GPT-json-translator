"""
Offline checks of a translated draft against its source, before anyone reviews the wording.

Nothing here calls a translator or the network. A draft passes when:

* every source field is present, and no field was added (coverage);
* every placeholder survives exactly (``{name}``, ``{{count}}``, ``%s``, ``%1$d``, ``%ld``,
  ``%@``). ICU ``plural``/``select`` blocks count as their argument plus the placeholders
  used in their branches; branch wording and branch sets may differ between languages;
  ``%%`` is a percent sign; a space flag (``% d``) is not counted, since it reads as
  ordinary text far more often than as a placeholder;
* protected fields are byte-identical to the source: every value that is a URL, plus any
  field named with ``protected`` (dotted paths such as ``app.name``);
* translated values are not empty.

Wording, tone and permission texts stay a human review: passing these checks says nothing
about whether a translation is right.
"""
import re
from collections import Counter
from typing import Any, Dict, Iterable, List

# printf: flags, width, precision, length (``%ld``, ``%lld``, ``%zu``) and conversion. A
# conversion right before a letter is usually a word (German ``5%ige``, ``the %age``), so
# there only the common argument kinds count: ``%dMB``, ``%dh``, ``%1$@s`` stay placeholders.
_MODIFIERS = r"%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?(?:hh|h|ll|l|q|z|t|j|L)?"
# ``%%`` is a literal percent sign: matched first so it is never read as ``%d`` or ``%s``.
_PLACEHOLDER = re.compile(
    rf"%%|\{{\{{\s*\w+\s*\}}\}}|\{{\w*\}}"
    rf"|{_MODIFIERS}[sdiuxXoeEfFgGcCp@aA](?![A-Za-z])|{_MODIFIERS}[dsu@](?=[A-Za-z])"
)
_ICU = re.compile(r"\s*(\w+)\s*,\s*(plural|select|selectordinal)\s*,", re.IGNORECASE)
_BRANCH = re.compile(r"\s*(?:offset:\d+\s*)?(=?[\w-]+)\s*\{")
_URL = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)


def flatten(data: Any, prefix: str = "") -> Dict[str, Any]:
    """Leaf values of nested objects and lists, keyed by dotted path (``a.b``, ``a.0``)."""
    if isinstance(data, dict):
        items: Iterable = data.items()
    elif isinstance(data, list):
        items = enumerate(data)
    else:
        return {prefix: data}
    leaves: Dict[str, Any] = {}
    for key, value in items:
        leaves.update(flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    return leaves


def placeholders(text: str) -> Counter:
    """The placeholders in ``text``, counted (order may change between languages)."""
    plain, blocks = _without_icu(text)
    found = Counter(m for m in _PLACEHOLDER.findall(plain) if m != "%%")
    for header, inner in blocks:
        found[header] += 1
        found.update(set(inner))  # once each: languages have different branch sets
    return found


def _without_icu(text: str) -> tuple:
    """``text`` with ICU blocks cut out, and per block its header and branch placeholders."""
    blocks = []
    out, i = [], 0
    while i < len(text):
        end = _closing(text, i) if text[i] == "{" else -1
        header = _ICU.match(text, i + 1) if end > 0 else None
        if header is None:
            out.append(text[i])
            i += 1
            continue
        inner: list = []
        position = header.end()
        while True:
            branch = _BRANCH.match(text, position, end)
            if branch is None:
                break
            close = _closing(text, branch.end() - 1)
            if close < 0 or close > end:
                break
            inner += list(placeholders(text[branch.end() : close]).elements())
            position = close + 1
        blocks.append((f"{{{header.group(1)}, {header.group(2).lower()}}}", inner))
        out.append(" ")
        i = end + 1
    return "".join(out), blocks


def _closing(text: str, start: int) -> int:
    """Index of the brace closing the one at ``start``, or -1.

    ICU apostrophe quoting is honoured: ``''`` is an apostrophe, and an apostrophe right
    before ``{``, ``}``, ``#`` or ``|`` quotes text up to the next single one, so a quoted
    brace is no brace. Any other apostrophe (``don't``) is plain text.
    """
    depth = 0
    index = start
    while index < len(text):
        char = text[index]
        if char == "'" and index + 1 < len(text) and text[index + 1] in "'{}#|":
            if text[index + 1] == "'":
                index += 2
                continue
            index = _quote_end(text, index + 1)
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def _quote_end(text: str, index: int) -> int:
    """Index after the apostrophe closing a quote that started before ``index``."""
    while index < len(text):
        if text[index] == "'":
            if index + 1 < len(text) and text[index + 1] == "'":
                index += 2  # an apostrophe inside the quote
                continue
            return index + 1
        index += 1
    return index


def check_draft(source: Any, draft: Any, protected: Iterable[str] = ()) -> List[str]:
    """Every way ``draft`` misses the checks above; empty when it passes."""
    wanted = flatten(source)
    found = flatten(draft)
    keep = set(protected)
    issues = [f"{path}: missing" for path in wanted if path not in found]
    issues += [f"{path}: not in the source" for path in found if path not in wanted]
    issues += [f"{path}: protected field is not in the source" for path in keep - set(wanted)]
    for path, original in wanted.items():
        if path not in found:
            continue
        value = found[path]
        if path in keep or (isinstance(original, str) and _URL.match(original)):
            if value != original:
                issues.append(f"{path}: protected value changed")
            continue
        if not isinstance(original, str):
            if value != original:
                issues.append(f"{path}: non-text value changed")
            continue
        if not isinstance(value, str) or not value.strip():
            issues.append(f"{path}: empty or not text")
            continue
        if placeholders(original) != placeholders(value):
            lost = placeholders(original) - placeholders(value)
            added = placeholders(value) - placeholders(original)
            issues.append(
                f"{path}: placeholders differ (missing {sorted(lost.elements())}, "
                f"added {sorted(added.elements())})"
            )
    return issues
