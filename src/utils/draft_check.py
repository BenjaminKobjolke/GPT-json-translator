"""
Offline checks of a translated draft against its source, before anyone reviews the wording.

Nothing here calls a translator or the network. A draft passes when:

* every source field is present, and no field was added (coverage);
* every placeholder survives exactly (``{name}``, ``{{count}}``, ``%s``, ``%1$d``, ``%@``);
* protected fields are byte-identical to the source: every value that is a URL, plus any
  field named with ``protected`` (dotted paths such as ``app.name``);
* translated values are not empty.

Wording, tone and permission texts stay a human review: passing these checks says nothing
about whether a translation is right.
"""
import re
from collections import Counter
from typing import Any, Dict, Iterable, List

_PLACEHOLDER = re.compile(r"\{\{\s*\w+\s*\}\}|\{\w*\}|%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?[sdifu@]")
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
    return Counter(_PLACEHOLDER.findall(text))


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
