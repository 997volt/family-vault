"""One-way migration from the old single-file model to variant B.

This is an explicit admin operation, not part of the read-only CLI/MCP surface.
It never modifies the source file and refuses to write into a non-empty vault.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

from .schema import (
    ID_PATTERNS,
    LEGACY_SCHEMA,
    SCHEMA,
    SchemaError,
    content_hash,
    content_size,
    dossier_file,
    new_id,
    normalize_index,
    utc_now,
)
from .storage import Vault, VaultError


def migrate_legacy(legacy_path: str | Path, dest_root: str | Path) -> dict[str, Any]:
    """Move inline dossier content from a legacy JSON file into ``dossiers/``."""
    source = Path(legacy_path).expanduser()
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise VaultError(f"cannot read legacy file: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise VaultError(f"invalid legacy JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise VaultError("legacy file must contain a JSON object")
    if raw.get("schema") not in (None, LEGACY_SCHEMA):
        raise VaultError(
            f"unsupported legacy schema {raw.get('schema')!r}; "
            f"expected {LEGACY_SCHEMA!r}"
        )
    meta = raw.get("meta") or {}
    if not isinstance(meta, dict):
        raise VaultError("legacy meta must be an object")
    meta = copy.deepcopy(meta)
    now = utc_now()
    meta.setdefault("title", "")
    meta.setdefault("description", "")
    if not meta.get("createdAt"):
        meta["createdAt"] = now
    if not meta.get("updatedAt"):
        meta["updatedAt"] = now
    old_dossiers = raw.get("dossiers") or []
    if not isinstance(old_dossiers, list):
        raise VaultError("legacy dossiers must be a list")
    contents: dict[str, str] = {}
    dossiers: list[dict[str, Any]] = []
    for index, item in enumerate(old_dossiers):
        if not isinstance(item, dict):
            raise VaultError(f"legacy dossier #{index} must be an object")
        dossier = copy.deepcopy(item)
        content = dossier.pop("content", "")
        if not isinstance(content, str):
            raise VaultError(f"legacy dossier #{index} content must be a string")
        dossier_id = dossier.get("id")
        if not dossier_id:
            dossier_id = new_id("d")
            dossier["id"] = dossier_id
        if not isinstance(dossier_id, str) or not ID_PATTERNS["dossier"].match(
            dossier_id
        ):
            raise VaultError(f"legacy dossier #{index} has invalid id {dossier_id!r}")
        if dossier_id in contents:
            raise VaultError(f"duplicate legacy dossier id {dossier_id!r}")
        dossier["file"] = dossier_file(dossier_id)
        dossier["contentHash"] = content_hash(content)
        dossier["sizeBytes"] = content_size(content)
        if not dossier.get("createdAt"):
            dossier["createdAt"] = now
        if not dossier.get("updatedAt"):
            dossier["updatedAt"] = now
        dossiers.append(dossier)
        contents[dossier_id] = content
    new_index: dict[str, Any] = {
        "schema": SCHEMA,
        "revision": 0,
        "meta": meta,
        "people": copy.deepcopy(raw.get("people") or []),
        "relationships": copy.deepcopy(raw.get("relationships") or []),
        "events": copy.deepcopy(raw.get("events") or []),
        "sources": copy.deepcopy(raw.get("sources") or []),
        "dossiers": dossiers,
    }
    try:
        normalized = normalize_index(new_index)
    except SchemaError as exc:
        raise VaultError(str(exc)) from exc
    vault = Vault._create_with_index(dest_root, normalized, contents)
    return {
        "vault": str(vault.root),
        "schema": SCHEMA,
        "people": len(normalized["people"]),
        "relationships": len(normalized["relationships"]),
        "events": len(normalized["events"]),
        "sources": len(normalized["sources"]),
        "dossiers": len(normalized["dossiers"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Migrate a legacy family-vault/1 JSON index to variant B."
    )
    parser.add_argument("--legacy", required=True, help="legacy JSON file")
    parser.add_argument("--vault", required=True, help="new, empty vault directory")
    parser.add_argument("--version", action="version", version="0.1.0")
    args = parser.parse_args(argv)
    try:
        result = migrate_legacy(args.legacy, args.vault)
    except VaultError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    except Exception as exc:  # defensive: never print a traceback with data
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
