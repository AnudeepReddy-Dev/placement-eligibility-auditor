"""Run: python cli.py check Orchid CSE 2026 7.2 0"""
import argparse
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json

from auditor import Profile, evaluate, load_bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("drives")
    check = commands.add_parser("check")
    check.add_argument("drive")
    check.add_argument("branch")
    check.add_argument("year", type=int)
    check.add_argument("cgpa", type=Decimal)
    check.add_argument("backlogs", type=int)
    draft = commands.add_parser("draft")
    draft.add_argument("drive")
    args = parser.parse_args()
    try:
        bundle, pages = load_bundle(args.manifest) if args.manifest else load_bundle()
        if args.command == "drives":
            print("\n".join(bundle["drives"]))
            return
        drive = bundle["drives"][args.drive]
        if args.command == "draft":
            from rag import RAG
            result = RAG([p for p in pages.values() if p.source in drive["sources"]]).draft()
        else:
            profile = Profile(args.branch, args.year, args.cgpa, args.backlogs)
            result = evaluate(profile, drive, pages)
    except (ValueError, InvalidOperation, KeyError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()

