"""Read-only MCP server for Family Vault Phase 1.

This is a small JSON-RPC 2.0 server over stdio. It exposes read tools only;
the write tools described in the plan arrive with a later phase.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, TextIO

from . import __version__
from .storage import Vault, VaultError

TOOLS: list[dict[str, Any]] = [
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
        "name": "validate_vault",
        "description": "Validate the vault and return errors and warnings.",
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
]


def call_tool(vault: Vault, name: str, arguments: dict[str, Any]) -> Any:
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
    if name == "get_dossier":
        return vault.get_dossier(str(arguments.get("id", "")))
    if name == "search_dossiers":
        return vault.search_dossiers(str(arguments.get("query", "")))
    if name == "validate_vault":
        return vault.validate()
    if name == "search_all":
        return vault.search_all(str(arguments.get("query", "")))
    raise VaultError(f"unknown tool: {name}")


def run_mcp(
    vault_path: str,
    *,
    input_stream: TextIO | None = None,
    output_stream: TextIO | None = None,
) -> None:
    """Run the MCP stdio loop. Phase 1 exposes read-only tools."""
    source = input_stream or sys.stdin
    sink = output_stream or sys.stdout
    vault = Vault(vault_path)

    def send(message: dict[str, Any]) -> None:
        sink.write(json.dumps(message, ensure_ascii=False) + "\n")
        sink.flush()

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
                            "Local Family Vault Phase 1. Tools are read-only. "
                            "No network access is used."
                        ),
                    },
                }
            )
            continue
        if method in ("notifications/initialized", "notifications/cancelled"):
            continue
        if method == "tools/list":
            send({"jsonrpc": "2.0", "id": message_id, "result": {"tools": TOOLS}})
            continue
        if method == "tools/call":
            name = params.get("name", "")
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                arguments = {}
            try:
                result = call_tool(vault, name, arguments)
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
        description="Read-only MCP server for Family Vault Phase 1.",
    )
    parser.add_argument("--vault", required=True, help="vault directory")
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="accepted for forward compatibility; Phase 1 MCP is read-only",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    run_mcp(args.vault)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
