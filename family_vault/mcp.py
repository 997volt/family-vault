"""Local MCP stdio server for Family Vault.

The server is read-only by default. Write tools are exposed only when the
process is started with ``--allow-write``. No network access is used.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import sys
from typing import Any, TextIO

from . import __version__
from .audit import append_audit
from .storage import Vault, VaultError

READ_TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_vault_info",
        "description": "Return schema version, revision, title, and entity counts.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_people",
        "description": "List all people.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_person",
        "description": "Return one person by id.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_people",
        "description": "Search people by name, variant name, occupation, notes, or place.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_relationships",
        "description": "List parent-child and spouse relationships.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_events",
        "description": "List timeline events, optionally filtered by person id.",
        "inputSchema": {
            "type": "object",
            "properties": {"personId": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "list_sources",
        "description": "List sources.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_dossiers",
        "description": "List dossier metadata without Markdown content.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_media",
        "description": "List media metadata without binary content.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_research",
        "description": "List open research questions and hypotheses.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_link_review",
        "description": "Return derived link status, staleness and source-snapshot coverage; optional today (YYYY-MM-DD).",
        "inputSchema": {
            "type": "object",
            "properties": {"today": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "get_dossier",
        "description": "Return dossier metadata, Markdown content, and integrity warnings.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_dossiers",
        "description": "Search dossier titles, tags, and Markdown content.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_snapshots",
        "description": "Search derived text of source snapshots; optional sourceId or dossierId filter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "sourceId": {"type": "string"},
                "dossierId": {"type": "string"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_snapshot_timeline",
        "description": "Return visible snapshots of a source and consecutive text comparisons.",
        "inputSchema": {
            "type": "object",
            "properties": {"sourceId": {"type": "string"}},
            "required": ["sourceId"],
            "additionalProperties": False,
        },
    },
    {
        "name": "compare_snapshots",
        "description": "Compare extracted text of two snapshots (added = right minus left).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "leftId": {"type": "string"},
                "rightId": {"type": "string"},
            },
            "required": ["leftId", "rightId"],
            "additionalProperties": False,
        },
    },
    {
        "name": "validate_vault",
        "description": "Validate the vault and return errors and warnings.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "export_csv",
        "description": "Export people, relationships or sources as CSV text.",
        "inputSchema": {
            "type": "object",
            "properties": {"kind": {"type": "string", "enum": ["people", "relationships", "sources"]}},
            "required": ["kind"],
            "additionalProperties": False,
        },
    },
    {
        "name": "export_gedcom",
        "description": "Export a basic GEDCOM file (individuals and family links).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "export_index",
        "description": "Return the raw vault index JSON for diagnostics/export.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "search_all",
        "description": "Search people, events, sources, and dossiers together.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_searches",
        "description": "List search-ledger entries, optionally filtered by person, provider, outcome, or queryKey.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "subjectId": {"type": "string"},
                "provider": {"type": "string"},
                "outcome": {"type": "string"},
                "queryKey": {"type": "string"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_search",
        "description": "Return one search-ledger entry by id.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_searches",
        "description": "Search search-ledger entries by provider, query, result, and notes text.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_search_coverage",
        "description": "Return derived person × provider coverage rows from the search ledger.",
        "inputSchema": {
            "type": "object",
            "properties": {"personId": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "find_search_duplicates",
        "description": "Find fresh existing searches that match a proposed provider/query/subject combination.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "excludeId": {"type": "string"},
            },
            "required": ["data"],
            "additionalProperties": False,
        },
    },
    {
        "name": "find_source_duplicates",
        "description": "Find existing sources that match provider/externalId, canonical URL, or title/author/date.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "excludeId": {"type": "string"},
            },
            "required": ["data"],
            "additionalProperties": False,
        },
    },
]


def _write_tool(
    name: str,
    description: str,
    *,
    identifier: bool = False,
    data: bool = True,
    optional_data: bool = False,
    content: bool = False,
    content_required: bool = False,
) -> dict[str, Any]:
    properties: dict[str, Any] = {"expectedRevision": {"type": "integer"}}
    required: list[str] = []
    if data:
        properties["data"] = {"type": "object"}
        if not optional_data:
            required.append("data")
    if identifier:
        properties["id"] = {"type": "string"}
        required.append("id")
    if content:
        properties["content"] = {"type": "string"}
        if content_required:
            required.append("content")
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


WRITE_TOOLS: list[dict[str, Any]] = [
    _write_tool("create_person", "Create a person. An id is generated if omitted."),
    _write_tool("update_person", "Update fields of one person.", identifier=True),
    _write_tool("delete_person", "Delete a person and cascade relation/event references.", identifier=True, data=False),
    _write_tool("add_relationship", "Create a parent-child or spouse relationship."),
    _write_tool("update_relationship", "Update fields of one relationship.", identifier=True),
    _write_tool("delete_relationship", "Delete one relationship.", identifier=True, data=False),
    _write_tool("add_event", "Create a timeline event."),
    _write_tool("update_event", "Update fields of one timeline event.", identifier=True),
    _write_tool("delete_event", "Delete one timeline event.", identifier=True, data=False),
    _write_tool("add_source", "Create a source."),
    _write_tool("update_source", "Update fields of one source.", identifier=True),
    _write_tool("delete_source", "Delete a source and remove all references to it.", identifier=True, data=False),
    _write_tool(
        "create_dossier",
        "Create a Markdown dossier and its metadata; content defaults to an empty string.",
        content=True,
    ),
    _write_tool(
        "update_dossier",
        "Update dossier metadata and/or Markdown content in one revision.",
        identifier=True,
        optional_data=True,
        content=True,
    ),
    _write_tool("delete_dossier", "Delete a dossier and its Markdown file (backup is kept).", identifier=True, data=False),
    _write_tool(
        "import_index",
        "Replace the vault index from a JSON object; referenced files must exist.",
    ),
    {
        "name": "import_media",
        "description": "Import base64-encoded media bytes as a new media record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "filename": {"type": "string"},
                "contentBase64": {"type": "string"},
                "expectedRevision": {"type": "integer"},
            },
            "required": ["filename", "contentBase64"],
            "additionalProperties": False,
        },
    },
    _write_tool("delete_media", "Delete a media record and file (backup is kept).", identifier=True, data=False),
    _write_tool("extract_snapshots", "Extract derived text from source snapshot files.", data=False),
    _write_tool("add_research", "Create a research question/hypothesis."),
    _write_tool("update_research", "Update a research question/hypothesis.", identifier=True),
    _write_tool("delete_research", "Delete a research question/hypothesis.", identifier=True, data=False),
    {
        "name": "add_search",
        "description": "Record one search-ledger attempt. Fresh duplicates require retryOf or allowDuplicate.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "expectedRevision": {"type": "integer"},
                "allowDuplicate": {"type": "boolean"},
            },
            "required": ["data"],
            "additionalProperties": False,
        },
    },
    {
        "name": "update_search",
        "description": "Update one search-ledger attempt. Fresh duplicates require retryOf or allowDuplicate.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "data": {"type": "object"},
                "expectedRevision": {"type": "integer"},
                "allowDuplicate": {"type": "boolean"},
            },
            "required": ["id", "data"],
            "additionalProperties": False,
        },
    },
    _write_tool("delete_search", "Delete one search-ledger attempt and clear retryOf references.", identifier=True, data=False),
    _write_tool(
        "import_markdown",
        "Import Markdown as a new dossier; content is required and title falls back to the first H1.",
        optional_data=True,
        content=True,
        content_required=True,
    ),
    {
        "name": "import_csv",
        "description": "Import people, relationships or sources from CSV; invalid rows are reported without being saved.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["people", "relationships", "sources"]},
                "content": {"type": "string"},
                "expectedRevision": {"type": "integer"},
            },
            "required": ["kind", "content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "import_gedcom",
        "description": "Import GEDCOM individuals and basic family links (HUSB/WIFE/CHIL).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string"},
                "expectedRevision": {"type": "integer"},
            },
            "required": ["content"],
            "additionalProperties": False,
        },
    },
]

TOOLS: list[dict[str, Any]] = READ_TOOLS

EDITOR_WRITE_NAMES = {
    "create_person",
    "update_person",
    "add_relationship",
    "update_relationship",
    "add_event",
    "update_event",
    "add_source",
    "update_source",
    "create_dossier",
    "update_dossier",
    "import_markdown",
    "import_csv",
    "import_gedcom",
    "add_research",
    "update_research",
    "add_search",
    "update_search",
}


def _resolve_profile(profile: str, allow_write: bool | None) -> str:
    if allow_write is not None:
        return "admin" if allow_write else "reader"
    if profile not in {"reader", "editor", "admin"}:
        raise VaultError(f"unknown profile: {profile}")
    return profile


def allowed_tools(
    allow_write: bool | None = None,
    profile: str = "reader",
) -> list[dict[str, Any]]:
    resolved = _resolve_profile(profile, allow_write)
    if resolved == "reader":
        return READ_TOOLS
    if resolved == "editor":
        return READ_TOOLS + [tool for tool in WRITE_TOOLS if tool["name"] in EDITOR_WRITE_NAMES]
    return READ_TOOLS + WRITE_TOOLS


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
    return "unknown", ""


def call_tool(
    vault: Vault,
    name: str,
    arguments: dict[str, Any],
    *,
    allow_write: bool | None = None,
    profile: str = "reader",
    audit: bool = False,
) -> Any:
    profile = _resolve_profile(profile, allow_write)
    read_names = {tool["name"] for tool in READ_TOOLS}
    write_names = {tool["name"] for tool in (READ_TOOLS + WRITE_TOOLS)}
    allowed_write = (
        profile == "admin"
        or (profile == "editor" and name in EDITOR_WRITE_NAMES)
    )

    if name in read_names:
        if name == "get_vault_info":
            return vault.get_info()
        if name == "list_people":
            return vault.list_people()
        if name == "get_person":
            return vault.get_person(str(arguments.get("id", "")))
        if name == "search_people":
            return vault.search_people(str(arguments.get("query", "")))
        if name == "list_relationships":
            return vault.list_relationships()
        if name == "list_events":
            person_id = arguments.get("personId")
            return vault.list_events(str(person_id) if person_id is not None else None)
        if name == "list_sources":
            return vault.list_sources()
        if name == "list_dossiers":
            return vault.list_dossiers()
        if name == "list_media":
            return vault.list_media()
        if name == "list_research":
            return vault.list_research()
        if name == "get_link_review":
            today = arguments.get("today")
            return vault.link_review(str(today) if today is not None else None)
        if name == "list_searches":
            subject_id = arguments.get("subjectId")
            provider = arguments.get("provider")
            outcome = arguments.get("outcome")
            query_key = arguments.get("queryKey")
            return vault.list_searches(
                subject_id=str(subject_id) if subject_id is not None else None,
                provider=str(provider) if provider is not None else None,
                outcome=str(outcome) if outcome is not None else None,
                query_key=str(query_key) if query_key is not None else None,
            )
        if name == "get_search":
            return vault.get_search(str(arguments.get("id", "")))
        if name == "search_searches":
            return vault.search_searches(str(arguments.get("query", "")))
        if name == "get_search_coverage":
            person_id = arguments.get("personId")
            return vault.search_coverage(
                str(person_id) if person_id is not None else None
            )
        if name == "find_search_duplicates":
            exclude_id = arguments.get("excludeId")
            return vault.find_search_duplicates(
                arguments.get("data"),
                exclude_id=str(exclude_id) if exclude_id is not None else None,
            )
        if name == "find_source_duplicates":
            exclude_id = arguments.get("excludeId")
            return vault.find_source_duplicates(
                arguments.get("data"),
                exclude_id=str(exclude_id) if exclude_id is not None else None,
            )
        if name == "get_dossier":
            return vault.get_dossier(str(arguments.get("id", "")))
        if name == "search_dossiers":
            return vault.search_dossiers(str(arguments.get("query", "")))
        if name == "search_snapshots":
            source_id = arguments.get("sourceId")
            dossier_id = arguments.get("dossierId")
            return vault.search_snapshots(
                str(arguments.get("query", "")),
                source_id=str(source_id) if source_id is not None else None,
                dossier_id=str(dossier_id) if dossier_id is not None else None,
            )
        if name == "get_snapshot_timeline":
            return vault.source_snapshot_timeline(str(arguments.get("sourceId", "")))
        if name == "compare_snapshots":
            return vault.compare_snapshots(
                str(arguments.get("leftId", "")),
                str(arguments.get("rightId", "")),
            )
        if name == "validate_vault":
            return vault.validate()
        if name == "search_all":
            return vault.search_all(str(arguments.get("query", "")))
        if name == "export_csv":
            return {"kind": str(arguments.get("kind", "")), "content": vault.export_csv(str(arguments.get("kind", "")))}
        if name == "export_gedcom":
            return {"content": vault.export_gedcom()}
        if name == "export_index":
            return vault.export_index_data()

    if name not in write_names or not allowed_write:
        raise VaultError(f"unknown tool: {name}")

    data = arguments.get("data")
    expected = arguments.get("expectedRevision")
    if data is not None and not isinstance(data, dict):
        raise VaultError("data must be an object")
    if expected is not None and (not isinstance(expected, int) or isinstance(expected, bool)):
        raise VaultError("expectedRevision must be an integer")

    if name == "create_person":
        result = vault.create_person(data, expected)
    elif name == "update_person":
        result = vault.update_person(str(arguments.get("id", "")), data, expected)
    elif name == "delete_person":
        result = vault.delete_person(str(arguments.get("id", "")), expected)
    elif name == "add_relationship":
        result = vault.create_relationship(data, expected)
    elif name == "update_relationship":
        result = vault.update_relationship(
            str(arguments.get("id", "")), data, expected
        )
    elif name == "delete_relationship":
        result = vault.delete_relationship(str(arguments.get("id", "")), expected)
    elif name == "add_event":
        result = vault.create_event(data, expected)
    elif name == "update_event":
        result = vault.update_event(str(arguments.get("id", "")), data, expected)
    elif name == "delete_event":
        result = vault.delete_event(str(arguments.get("id", "")), expected)
    elif name == "add_source":
        result = vault.create_source(data, expected)
    elif name == "update_source":
        result = vault.update_source(str(arguments.get("id", "")), data, expected)
    elif name == "delete_source":
        result = vault.delete_source(str(arguments.get("id", "")), expected)
    elif name == "create_dossier":
        content = arguments.get("content", "")
        if not isinstance(content, str):
            raise VaultError("content must be a string")
        metadata = vault.create_dossier(data, content, expected)
        revision = vault.load_index()["revision"]
        result = {"revision": revision, "dossier": metadata}
    elif name == "update_dossier":
        content = arguments.get("content")
        if content is not None and not isinstance(content, str):
            raise VaultError("content must be a string")
        if data is None and content is None:
            raise VaultError("update_dossier requires data and/or content")
        result = vault.update_dossier(
            str(arguments.get("id", "")),
            fields=data,
            content=content,
            expected_revision=expected,
        )
    elif name == "delete_dossier":
        result = vault.delete_dossier(str(arguments.get("id", "")), expected)
    elif name == "import_index":
        result = vault.import_index(data, expected)
    elif name == "import_media":
        filename = arguments.get("filename")
        encoded = arguments.get("contentBase64")
        if not isinstance(filename, str) or not filename.strip():
            raise VaultError("filename must be a non-empty string")
        if not isinstance(encoded, str):
            raise VaultError("contentBase64 must be a string")
        try:
            payload = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise VaultError("contentBase64 is not valid base64") from exc
        metadata = data if data is not None else {}
        result = vault.import_media_bytes(payload, filename, metadata, expected)
    elif name == "delete_media":
        result = vault.delete_media(str(arguments.get("id", "")), expected)
    elif name == "extract_snapshots":
        result = vault.extract_snapshot_texts(expected)
    elif name == "add_research":
        result = vault.create_research(data, expected)
    elif name == "update_research":
        result = vault.update_research(str(arguments.get("id", "")), data, expected)
    elif name == "delete_research":
        result = vault.delete_research(str(arguments.get("id", "")), expected)
    elif name == "add_search":
        allow_duplicate = arguments.get("allowDuplicate", False)
        if not isinstance(allow_duplicate, bool):
            raise VaultError("allowDuplicate must be a boolean")
        result = vault.create_search(data, expected, allow_duplicate=allow_duplicate)
    elif name == "update_search":
        allow_duplicate = arguments.get("allowDuplicate", False)
        if not isinstance(allow_duplicate, bool):
            raise VaultError("allowDuplicate must be a boolean")
        result = vault.update_search(
            str(arguments.get("id", "")),
            data,
            expected,
            allow_duplicate=allow_duplicate,
        )
    elif name == "delete_search":
        result = vault.delete_search(str(arguments.get("id", "")), expected)
    elif name == "import_markdown":
        content = arguments.get("content")
        if not isinstance(content, str):
            raise VaultError("content must be a string")
        metadata = data if data is not None else {}
        result = vault.import_markdown(metadata, content, expected)
    elif name == "import_csv":
        kind = arguments.get("kind")
        content = arguments.get("content")
        if not isinstance(kind, str) or not isinstance(content, str):
            raise VaultError("kind and content must be strings")
        result = vault.import_csv(kind, content, expected)
    elif name == "import_gedcom":
        content = arguments.get("content")
        if not isinstance(content, str):
            raise VaultError("content must be a string")
        result = vault.import_gedcom(content, expected)
    else:  # pragma: no cover - guarded above
        raise VaultError(f"unknown tool: {name}")

    if audit and isinstance(result, dict) and isinstance(result.get("revision"), int):
        kind, object_id = _identity(result)
        try:
            append_audit(
                vault,
                client="mcp",
                operation=name,
                object_type=kind,
                object_id=object_id,
                revision=result["revision"],
            )
        except VaultError as exc:
            result = dict(result)
            result["auditWarning"] = str(exc)
    return result


def run_mcp(
    vault_path: str,
    *,
    input_stream: TextIO | None = None,
    output_stream: TextIO | None = None,
    allow_write: bool | None = None,
    profile: str = "reader",
    hide_private: bool = False,
    audit: bool = False,
) -> None:
    """Run the MCP stdio loop with read/write tools per the process mode."""
    source = input_stream or sys.stdin
    sink = output_stream or sys.stdout
    vault = Vault(vault_path, hide_private=hide_private)
    profile = _resolve_profile(profile, allow_write)
    tools = allowed_tools(profile=profile)

    def send(message: dict[str, Any]) -> None:
        sink.write(json.dumps(message, ensure_ascii=False) + "\n")
        sink.flush()

    mode_text = f"Profile: {profile}."
    for raw_line in source:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            send(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error"},
                }
            )
            continue
        message_id = message.get("id")
        method = message.get("method")
        params = message.get("params") or {}
        if method == "initialize":
            requested = params.get("protocolVersion") or "2024-11-05"
            send(
                {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "result": {
                        "protocolVersion": requested,
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "family-vault", "version": __version__},
                        "instructions": (
                            f"Local Family Vault. {mode_text} "
                            "Write tools, when enabled, are explicit, validate before saving, "
                            "and accept expectedRevision for safe concurrency. No network access is used."
                        ),
                    },
                }
            )
            continue
        if method in ("notifications/initialized", "notifications/cancelled"):
            continue
        if method == "tools/list":
            send({"jsonrpc": "2.0", "id": message_id, "result": {"tools": tools}})
            continue
        if method == "tools/call":
            name = params.get("name", "")
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                arguments = {}
            try:
                result = call_tool(
                    vault,
                    name,
                    arguments,
                    profile=profile,
                    audit=audit,
                )
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "result": {
                            "content": [
                                {"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}
                            ],
                            "isError": False,
                        },
                    }
                )
            except Exception as exc:
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "result": {
                            "content": [{"type": "text", "text": str(exc)}],
                            "isError": True,
                        },
                    }
                )
            continue
        if method == "ping":
            send({"jsonrpc": "2.0", "id": message_id, "result": {}})
            continue
        if message_id is not None:
            send(
                {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "error": {"code": -32601, "message": "Method not found"},
                }
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="family-vault-mcp",
        description="Local MCP server for Family Vault (read-only by default).",
    )
    parser.add_argument("--vault", required=True, help="vault directory")
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="explicitly disable writes (default mode)",
    )
    parser.add_argument(
        "--allow-write",
        action="store_true",
        help="enable all write tools (equivalent to --profile admin)",
    )
    parser.add_argument(
        "--profile",
        choices=("reader", "editor", "admin"),
        help="agent permission profile; editor permits create/update but no deletes, media, index or ZIP operations",
    )
    parser.add_argument(
        "--hide-private",
        action="store_true",
        help="hide private dossiers and media from reads and block writes to them",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="append local metadata-only audit entries on writes",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.profile is not None:
        if args.allow_write and args.profile != "admin":
            parser.error("--allow-write is equivalent to --profile admin")
        profile = args.profile
    else:
        profile = "admin" if args.allow_write else "reader"
    if args.read_only and profile != "reader":
        parser.error("--read-only cannot be combined with a write profile")
    run_mcp(
        args.vault,
        profile=profile,
        hide_private=args.hide_private,
        audit=args.audit,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
