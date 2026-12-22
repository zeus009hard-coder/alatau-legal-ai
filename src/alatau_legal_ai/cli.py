"""JSON command-line interface for reproducible local reviews."""
import argparse
import json
import sys
from pathlib import Path

from .checks import review_text
from .documents import configured_root, read_document
from .terminology import lookup_term


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="alatau-legal-ai")
    parser.add_argument("--root", type=Path, default=configured_root(), help="Allowed document directory")
    sub = parser.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("extract", help="Extract body text")
    extract.add_argument("path")
    review = sub.add_parser("review", help="Run heuristic review")
    review.add_argument("path")
    review.add_argument("--language", choices=["en", "ru", "kk", "kz"], default="en")
    lookup = sub.add_parser("lookup", help="Search illustrative glossary")
    lookup.add_argument("query")
    lookup.add_argument("--language", choices=["en", "ru", "kk", "kz"])
    sub.add_parser("serve", help="Start the MCP stdio server")
    args = parser.parse_args(argv)
    if args.command == "serve":
        import os
        from .server import main as server_main

        os.environ["ALATAU_DOCUMENT_ROOT"] = str(args.root.resolve())
        server_main()
        return 0
    try:
        if args.command == "lookup":
            result = {"entries": lookup_term(args.query, args.language),
                      "notice": "Illustrative, not official terminology."}
        else:
            document = read_document(args.path, args.root)
            if args.command == "extract":
                result = document
            else:
                result = {"path": document["path"], "format": document["format"],
                          "extraction_warnings": document["warnings"],
                          **review_text(document["text"], args.language)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
