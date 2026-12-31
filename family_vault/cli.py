"""Read-only CLI for Family Vault Phase 1."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import __version__
from .storage import Vault, VaultError


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="family-vault",
        description=(
            "Read-only Family Vault Phase 1 CLI. All commands read the vault; "
            "vault creation/editing will be exposed by later phases."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--vault", help="vault directory (required for commands)")
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="accepted for forward compatibility; Phase 1 commands are read-only",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("info", help="show vault metadata and counts")
    subparsers.add_parser("list", help="list people")
    get = subparsers.add_parser("get", help="show one person")
    get.add_argument("id")
    search = subparsers.add_parser("search", help="search people, events, sources, dossiers")
    search.add_argument("query")
    search_people = subparsers.add_parser("search-people", help="search people only")
    search_people.add_argument("query")
    events = subparsers.add_parser("events", help="list timeline events")
    events.add_argument("--person", dest="person_id", help="filter by person id")
    subparsers.add_parser("sources", help="list sources")
    subparsers.add_parser("relationships", help="list relationships")
    subparsers.add_parser("dossiers", help="list dossier metadata")
    document = subparsers.add_parser("document", help="show one dossier and its Markdown")
    document.add_argument("id")
    subparsers.add_parser("validate", help="validate the vault")
    subparsers.add_parser("mcp", help="run the read-only MCP server over stdio")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.vault:
        parser.error("--vault is required")
    vault = Vault(args.vault)
    try:
        if args.command == "info":
            print_json(vault.get_info())
        elif args.command == "list":
            print_json(vault.list_people())
        elif args.command == "get":
            print_json(vault.get_person(args.id))
        elif args.command == "search":
            print_json(vault.search_all(args.query))
        elif args.command == "search-people":
            print_json(vault.search_people(args.query))
        elif args.command == "events":
            print_json(vault.list_events(args.person_id))
        elif args.command == "sources":
            print_json(vault.list_sources())
        elif args.command == "relationships":
            print_json(vault.list_relationships())
        elif args.command == "dossiers":
            print_json(vault.list_dossiers())
        elif args.command == "document":
            print_json(vault.get_dossier(args.id))
        elif args.command == "validate":
            report = vault.validate()
            print_json(report)
            return 0 if report["ok"] else 1
        elif args.command == "mcp":
            from .mcp import run_mcp

            run_mcp(args.vault)
        else:  # pragma: no cover - argparse prevents this
            parser.error(f"unknown command: {args.command}")
        return 0
    except VaultError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    except Exception as exc:  # keep stderr free of private data/tracebacks
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
