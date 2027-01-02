"""CLI for Family Vault.

Reads are available by default. Writes require the explicit ``--allow-write``
flag; ``--read-only`` remains accepted and blocks writes. No network access is
used.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .archive import export_vault_zip, import_vault_zip
from .audit import append_audit
from .storage import Vault, VaultError

EDITOR_COMMANDS = {
    "create-person",
    "update-person",
    "add-relationship",
    "update-relationship",
    "add-event",
    "update-event",
    "add-source",
    "update-source",
    "create-dossier",
    "update-dossier",
    "import-markdown",
    "import-csv",
    "import-gedcom",
    "add-research",
    "update-research",
    "add-search",
    "update-search",
}

WRITE_COMMANDS = {
    "create-person": "create_person",
    "update-person": "update_person",
    "delete-person": "delete_person",
    "add-relationship": "add_relationship",
    "update-relationship": "update_relationship",
    "delete-relationship": "delete_relationship",
    "add-event": "add_event",
    "update-event": "update_event",
    "delete-event": "delete_event",
    "add-source": "add_source",
    "update-source": "update_source",
    "delete-source": "delete_source",
    "create-dossier": "create_dossier",
    "update-dossier": "update_dossier",
    "delete-dossier": "delete_dossier",
    "import-markdown": "import_markdown",
    "import-csv": "import_csv",
    "import-gedcom": "import_gedcom",
    "import-index": "import_index",
    "import-media": "import_media",
    "delete-media": "delete_media",
    "extract-snapshots": "extract_snapshots",
    "add-research": "add_research",
    "update-research": "update_research",
    "delete-research": "delete_research",
    "add-search": "add_search",
    "update-search": "update_search",
    "delete-search": "delete_search",
    "export-zip": "export_zip",
    "import-zip": "import_zip",
}


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def load_text(raw: str) -> str:
    if raw == "-":
        return sys.stdin.read()
    return raw


def load_payload(raw: str | None) -> dict[str, Any]:
    if raw is None:
        raise VaultError("--data is required")
    source = sys.stdin.read() if raw == "-" else raw
    try:
        value = json.loads(source)
    except json.JSONDecodeError as exc:
        raise VaultError(f"--data is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise VaultError("--data must be a JSON object")
    return value


def add_write_arguments(
    parser: argparse.ArgumentParser,
    *,
    identifier: bool = False,
    data: bool = False,
    data_required: bool = True,
    content: bool = False,
    content_required: bool = False,
    content_default: str | None = None,
) -> None:
    if identifier:
        parser.add_argument("--id", required=True, help="object id")
    if data:
        parser.add_argument(
            "--data",
            required=data_required,
            help="JSON object; use '-' to read it from stdin",
        )
    if content:
        parser.add_argument(
            "--content",
            required=content_required,
            default=content_default,
            help="Markdown content as a string; use '-' to read it from stdin",
        )
    parser.add_argument(
        "--expected-revision",
        type=int,
        help="expected family-vault.json revision (optimistic concurrency)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="family-vault",
        description=(
            "Local Family Vault CLI. Reading is always available; writing "
            "requires --allow-write. No network access is used."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--vault", help="vault directory (required for commands)")
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="explicitly disable writes (default mode)",
    )
    parser.add_argument(
        "--allow-write",
        action="store_true",
        help="enable write commands (equivalent to --profile admin)",
    )
    parser.add_argument(
        "--profile",
        choices=("reader", "editor", "admin"),
        help="agent permission profile; editor allows create/update but no deletes, media, index or ZIP operations",
    )
    parser.add_argument(
        "--hide-private",
        action="store_true",
        help="hide private dossiers and media from reads and block writes to them",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="append local metadata-only entries to audit/agent-log.jsonl on writes",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Read commands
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
    subparsers.add_parser("list-media", help="list media metadata")
    subparsers.add_parser("list-research", help="list research questions")
    link_review = subparsers.add_parser(
        "link-review", help="show derived link-status and snapshot coverage"
    )
    link_review.add_argument(
        "--today", help="reference date YYYY-MM-DD (default: current UTC date)"
    )
    list_searches = subparsers.add_parser(
        "list-searches", help="list search-ledger entries"
    )
    list_searches.add_argument("--person", dest="subject_id", help="filter by person id")
    list_searches.add_argument("--provider", help="filter by normalized provider")
    list_searches.add_argument("--outcome", help="filter by outcome")
    list_searches.add_argument("--query-key", dest="query_key", help="filter by queryKey")
    get_search = subparsers.add_parser("get-search", help="show one search-ledger entry")
    get_search.add_argument("id")
    search_searches = subparsers.add_parser(
        "search-searches", help="search search-ledger entries"
    )
    search_searches.add_argument("query")
    search_snapshots = subparsers.add_parser(
        "search-snapshots", help="search extracted text of source snapshots"
    )
    search_snapshots.add_argument("query")
    search_snapshots.add_argument("--source", dest="source_id", help="filter by source id")
    search_snapshots.add_argument("--dossier", dest="dossier_id", help="filter by dossier id")
    snapshot_timeline = subparsers.add_parser(
        "snapshot-timeline", help="show source snapshots and consecutive text changes"
    )
    snapshot_timeline.add_argument("source_id")
    compare_snapshots = subparsers.add_parser(
        "compare-snapshots", help="compare extracted text of two snapshots"
    )
    compare_snapshots.add_argument("left_id")
    compare_snapshots.add_argument("right_id")
    search_coverage = subparsers.add_parser(
        "search-coverage", help="show derived person × provider coverage"
    )
    search_coverage.add_argument("--person", dest="person_id", help="filter by person id")
    find_search_duplicates = subparsers.add_parser(
        "find-search-duplicates", help="find fresh searches matching proposed data"
    )
    find_search_duplicates.add_argument("--data", required=True, help="JSON object; use '-' for stdin")
    find_search_duplicates.add_argument("--exclude-id", dest="exclude_id")
    find_source_duplicates = subparsers.add_parser(
        "find-source-duplicates", help="find sources matching proposed dedupe fields"
    )
    find_source_duplicates.add_argument("--data", required=True, help="JSON object; use '-' for stdin")
    find_source_duplicates.add_argument("--exclude-id", dest="exclude_id")
    document = subparsers.add_parser("document", help="show one dossier and its Markdown")
    document.add_argument("id")
    export_csv = subparsers.add_parser("export-csv", help="export people, relationships or sources as CSV")
    export_csv.add_argument("--kind", required=True, choices=("people", "relationships", "sources"))
    subparsers.add_parser("export-gedcom", help="export a basic GEDCOM file")
    subparsers.add_parser("export-index", help="print the raw vault index JSON")
    subparsers.add_parser("validate", help="validate the vault")
    subparsers.add_parser("mcp", help="run the MCP stdio server")

    # Write commands
    create_person = subparsers.add_parser("create-person", help="create a person (write)")
    add_write_arguments(create_person, data=True)
    update_person = subparsers.add_parser("update-person", help="update a person (write)")
    add_write_arguments(update_person, identifier=True, data=True)
    delete_person = subparsers.add_parser("delete-person", help="delete a person (write)")
    add_write_arguments(delete_person, identifier=True)

    add_relationship = subparsers.add_parser("add-relationship", help="create a relationship (write)")
    add_write_arguments(add_relationship, data=True)
    update_relationship = subparsers.add_parser(
        "update-relationship", help="update a relationship (write)"
    )
    add_write_arguments(update_relationship, identifier=True, data=True)
    delete_relationship = subparsers.add_parser(
        "delete-relationship", help="delete a relationship (write)"
    )
    add_write_arguments(delete_relationship, identifier=True)

    add_event = subparsers.add_parser("add-event", help="create a timeline event (write)")
    add_write_arguments(add_event, data=True)
    update_event = subparsers.add_parser("update-event", help="update a timeline event (write)")
    add_write_arguments(update_event, identifier=True, data=True)
    delete_event = subparsers.add_parser("delete-event", help="delete a timeline event (write)")
    add_write_arguments(delete_event, identifier=True)

    add_source = subparsers.add_parser("add-source", help="create a source (write)")
    add_write_arguments(add_source, data=True)
    update_source = subparsers.add_parser("update-source", help="update a source (write)")
    add_write_arguments(update_source, identifier=True, data=True)
    delete_source = subparsers.add_parser("delete-source", help="delete a source (write)")
    add_write_arguments(delete_source, identifier=True)

    create_dossier = subparsers.add_parser("create-dossier", help="create a Markdown dossier (write)")
    add_write_arguments(create_dossier, data=True, content=True, content_default="")
    update_dossier = subparsers.add_parser("update-dossier", help="update dossier metadata/content (write)")
    add_write_arguments(
        update_dossier,
        identifier=True,
        data=True,
        data_required=False,
        content=True,
        content_default=None,
    )
    delete_dossier = subparsers.add_parser("delete-dossier", help="delete a dossier and its file (write)")
    add_write_arguments(delete_dossier, identifier=True)

    import_index = subparsers.add_parser(
        "import-index", help="replace the index from a JSON object (write)"
    )
    add_write_arguments(import_index, data=True)

    import_media = subparsers.add_parser(
        "import-media", help="import a local media file (write)"
    )
    import_media.add_argument("--file", required=True, help="local media file to copy")
    add_write_arguments(import_media, data=True, data_required=False)

    delete_media = subparsers.add_parser("delete-media", help="delete a media record (write)")
    add_write_arguments(delete_media, identifier=True)

    extract_snapshots = subparsers.add_parser(
        "extract-snapshots", help="extract derived text from source snapshots (write)"
    )
    add_write_arguments(extract_snapshots)

    add_research = subparsers.add_parser("add-research", help="create a research question (write)")
    add_write_arguments(add_research, data=True)
    update_research = subparsers.add_parser("update-research", help="update a research question (write)")
    add_write_arguments(update_research, identifier=True, data=True)
    delete_research = subparsers.add_parser("delete-research", help="delete a research question (write)")
    add_write_arguments(delete_research, identifier=True)

    add_search = subparsers.add_parser("add-search", help="record one search attempt (write)")
    add_write_arguments(add_search, data=True)
    add_search.add_argument(
        "--allow-duplicate",
        action="store_true",
        help="confirm recording a fresh duplicate search",
    )
    update_search = subparsers.add_parser("update-search", help="update one search attempt (write)")
    add_write_arguments(update_search, identifier=True, data=True)
    update_search.add_argument(
        "--allow-duplicate",
        action="store_true",
        help="confirm recording a fresh duplicate search",
    )
    delete_search = subparsers.add_parser("delete-search", help="delete one search attempt (write)")
    add_write_arguments(delete_search, identifier=True)

    import_csv = subparsers.add_parser(
        "import-csv", help="import people, relationships or sources from CSV (write)"
    )
    import_csv.add_argument(
        "--kind", required=True, choices=("people", "relationships", "sources")
    )
    add_write_arguments(import_csv, content=True, content_required=True)

    import_gedcom = subparsers.add_parser(
        "import-gedcom", help="import GEDCOM individuals and family links (write)"
    )
    add_write_arguments(import_gedcom, content=True, content_required=True)

    import_markdown = subparsers.add_parser(
        "import-markdown", help="import Markdown as a new dossier (write)"
    )
    add_write_arguments(
        import_markdown,
        data=True,
        data_required=False,
        content=True,
        content_required=True,
    )

    export_zip = subparsers.add_parser("export-zip", help="export the vault to a ZIP file (write)")
    export_zip.add_argument("--output", required=True, help="output ZIP path outside the vault")
    export_zip.add_argument(
        "--privacy",
        choices=("public", "family", "private"),
        default="private",
        help="maximum visibility: public, family (public+family), private (all)",
    )
    export_zip.add_argument(
        "--redact",
        help="comma-separated index fields to clear: notes,urls,citations,descriptions,all",
    )
    subparsers.add_parser("import-zip", help="create a new vault from a ZIP file (write)").add_argument(
        "--input", required=True, help="input ZIP path"
    )
    return parser


def _identity(result: dict[str, Any]) -> tuple[str, str]:
    for key, kind in (
        ("person", "person"),
        ("relationship", "relationship"),
        ("event", "event"),
        ("source", "source"),
        ("dossier", "dossier"),
        ("media", "media"),
        ("research", "research"),
        ("search", "search"),
    ):
        value = result.get(key)
        if isinstance(value, dict) and isinstance(value.get("id"), str):
            return kind, value["id"]
    deleted = result.get("deleted")
    if isinstance(deleted, dict):
        return str(deleted.get("type", "unknown")), str(deleted.get("id", ""))
    if "counts" in result and "revision" in result:
        return "index", "family-vault.json"
    return "unknown", ""


def dispatch_write(vault: Vault, command: str, args: argparse.Namespace) -> dict[str, Any]:
    if command == "create-person":
        return vault.create_person(load_payload(args.data), args.expected_revision)
    if command == "update-person":
        return vault.update_person(args.id, load_payload(args.data), args.expected_revision)
    if command == "delete-person":
        return vault.delete_person(args.id, args.expected_revision)
    if command == "add-relationship":
        return vault.create_relationship(load_payload(args.data), args.expected_revision)
    if command == "update-relationship":
        return vault.update_relationship(
            args.id, load_payload(args.data), args.expected_revision
        )
    if command == "delete-relationship":
        return vault.delete_relationship(args.id, args.expected_revision)
    if command == "add-event":
        return vault.create_event(load_payload(args.data), args.expected_revision)
    if command == "update-event":
        return vault.update_event(args.id, load_payload(args.data), args.expected_revision)
    if command == "delete-event":
        return vault.delete_event(args.id, args.expected_revision)
    if command == "add-source":
        return vault.create_source(load_payload(args.data), args.expected_revision)
    if command == "update-source":
        return vault.update_source(args.id, load_payload(args.data), args.expected_revision)
    if command == "delete-source":
        return vault.delete_source(args.id, args.expected_revision)
    if command == "create-dossier":
        metadata = vault.create_dossier(
            load_payload(args.data),
            load_text(args.content) if args.content is not None else "",
            args.expected_revision,
        )
        revision = vault.load_index()["revision"]
        return {"revision": revision, "dossier": metadata}
    if command == "update-dossier":
        data = load_payload(args.data) if args.data is not None else None
        if data is None and args.content is None:
            raise VaultError("update-dossier requires --data and/or --content")
        return vault.update_dossier(
            args.id,
            fields=data,
            content=load_text(args.content) if args.content is not None else None,
            expected_revision=args.expected_revision,
        )
    if command == "delete-dossier":
        return vault.delete_dossier(args.id, args.expected_revision)
    if command == "import-index":
        return vault.import_index(load_payload(args.data), args.expected_revision)
    if command == "import-csv":
        return vault.import_csv(args.kind, load_text(args.content), args.expected_revision)
    if command == "import-gedcom":
        return vault.import_gedcom(load_text(args.content), args.expected_revision)
    if command == "import-media":
        metadata = load_payload(args.data) if args.data is not None else {}
        return vault.import_media(args.file, metadata, args.expected_revision)
    if command == "delete-media":
        return vault.delete_media(args.id, args.expected_revision)
    if command == "extract-snapshots":
        return vault.extract_snapshot_texts(args.expected_revision)
    if command == "add-research":
        return vault.create_research(load_payload(args.data), args.expected_revision)
    if command == "update-research":
        return vault.update_research(args.id, load_payload(args.data), args.expected_revision)
    if command == "delete-research":
        return vault.delete_research(args.id, args.expected_revision)
    if command == "add-search":
        return vault.create_search(
            load_payload(args.data),
            args.expected_revision,
            allow_duplicate=bool(args.allow_duplicate),
        )
    if command == "update-search":
        return vault.update_search(
            args.id,
            load_payload(args.data),
            args.expected_revision,
            allow_duplicate=bool(args.allow_duplicate),
        )
    if command == "delete-search":
        return vault.delete_search(args.id, args.expected_revision)
    if command == "import-markdown":
        metadata = load_payload(args.data) if args.data is not None else {}
        return vault.import_markdown(
            metadata, load_text(args.content), args.expected_revision
        )
    raise VaultError(f"unknown write command: {command}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.vault:
        parser.error("--vault is required")
    if args.read_only and args.allow_write:
        print(
            json.dumps(
                {"error": "--read-only and --allow-write cannot be used together"},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    if args.profile is not None:
        profile = args.profile
        if args.allow_write and profile != "admin":
            print(
                json.dumps(
                    {"error": "--allow-write is equivalent to --profile admin; do not combine it with another profile"},
                    ensure_ascii=False,
                ),
                file=sys.stderr,
            )
            return 1
    else:
        profile = "admin" if args.allow_write else "reader"
    if args.read_only and profile != "reader":
        print(
            json.dumps(
                {"error": "--read-only cannot be combined with a write profile"},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    if args.command in WRITE_COMMANDS:
        if profile == "reader":
            print(
                json.dumps(
                    {"error": f"write command requires --allow-write or a write profile: {args.command}"},
                    ensure_ascii=False,
                ),
                file=sys.stderr,
            )
            return 1
        if profile == "editor" and args.command not in EDITOR_COMMANDS:
            print(
                json.dumps(
                    {"error": f"command not allowed for editor profile: {args.command}"},
                    ensure_ascii=False,
                ),
                file=sys.stderr,
            )
            return 1
    vault = Vault(args.vault, hide_private=args.hide_private)
    try:
        if args.command in WRITE_COMMANDS:
            if args.command == "export-zip":
                privacy = args.privacy
                if args.hide_private and privacy == "private":
                    privacy = "family"
                result = export_vault_zip(
                    vault,
                    args.output,
                    privacy=privacy,
                    redact=args.redact,
                )
            elif args.command == "import-zip":
                result = import_vault_zip(args.input, args.vault)
            else:
                result = dispatch_write(vault, args.command, args)
            if args.audit:
                if args.command in ("export-zip", "import-zip"):
                    kind = "vault"
                    object_id = Path(str(args.output if args.command == "export-zip" else args.vault)).name
                    audit_vault = vault if args.command == "export-zip" else Vault(args.vault)
                else:
                    kind, object_id = _identity(result)
                    audit_vault = vault
                try:
                    append_audit(
                        audit_vault,
                        client="cli",
                        operation=WRITE_COMMANDS[args.command],
                        object_type=kind,
                        object_id=object_id,
                        revision=result["revision"],
                    )
                except VaultError as exc:
                    result = dict(result)
                    result["auditWarning"] = str(exc)
            print_json(result)
            return 0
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
        elif args.command == "list-media":
            print_json(vault.list_media())
        elif args.command == "list-research":
            print_json(vault.list_research())
        elif args.command == "link-review":
            print_json(vault.link_review(args.today))
        elif args.command == "list-searches":
            print_json(
                vault.list_searches(
                    subject_id=args.subject_id,
                    provider=args.provider,
                    outcome=args.outcome,
                    query_key=args.query_key,
                )
            )
        elif args.command == "get-search":
            print_json(vault.get_search(args.id))
        elif args.command == "search-searches":
            print_json(vault.search_searches(args.query))
        elif args.command == "search-snapshots":
            print_json(
                vault.search_snapshots(
                    args.query,
                    source_id=args.source_id,
                    dossier_id=args.dossier_id,
                )
            )
        elif args.command == "snapshot-timeline":
            print_json(vault.source_snapshot_timeline(args.source_id))
        elif args.command == "compare-snapshots":
            print_json(vault.compare_snapshots(args.left_id, args.right_id))
        elif args.command == "search-coverage":
            print_json(vault.search_coverage(args.person_id))
        elif args.command == "find-search-duplicates":
            print_json(
                vault.find_search_duplicates(
                    load_payload(args.data), exclude_id=args.exclude_id
                )
            )
        elif args.command == "find-source-duplicates":
            print_json(
                vault.find_source_duplicates(
                    load_payload(args.data), exclude_id=args.exclude_id
                )
            )
        elif args.command == "document":
            print_json(vault.get_dossier(args.id))
        elif args.command == "export-csv":
            print_json({"kind": args.kind, "content": vault.export_csv(args.kind)})
        elif args.command == "export-gedcom":
            print_json({"content": vault.export_gedcom()})
        elif args.command == "export-index":
            print_json(vault.export_index_data())
        elif args.command == "validate":
            report = vault.validate()
            print_json(report)
            return 0 if report["ok"] else 1
        elif args.command == "mcp":
            from .mcp import run_mcp

            run_mcp(
                args.vault,
                profile=profile,
                hide_private=args.hide_private,
                audit=args.audit,
            )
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
