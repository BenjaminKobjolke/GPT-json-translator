"""
Check translated JSON drafts against their source, offline (no translator, no network).

usage: python check_draft.py SOURCE.json DRAFT.json [DRAFT.json ...] [--protect a,b.c]

Exit 0 when every draft passes, 1 when any has problems, 2 on unreadable input.
Wording still needs a human review; see src/utils/draft_check.py.
"""
import argparse
import json
import sys

from src.utils.draft_check import check_draft


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("drafts", nargs="+")
    parser.add_argument("--protect", default="", help="comma-separated dotted fields kept verbatim")
    args = parser.parse_args(argv)
    protected = [item.strip() for item in args.protect.split(",") if item.strip()]
    try:
        with open(args.source, encoding="utf-8") as handle:
            source = json.load(handle)
        drafts = {}
        for path in args.drafts:
            with open(path, encoding="utf-8") as handle:
                drafts[path] = json.load(handle)
    except (OSError, json.JSONDecodeError) as error:
        print(f"[ERROR] {error}")
        return 2
    failed = False
    for path, draft in drafts.items():
        issues = check_draft(source, draft, protected)
        failed = failed or bool(issues)
        print(f"{path}: {'ok' if not issues else f'{len(issues)} problem(s)'}")
        for issue in issues:
            print(f"  {issue}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
