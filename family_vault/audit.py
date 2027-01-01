"""Optional local audit log for agent writes.

The log is append-only JSON Lines inside the vault. It records only operation
metadata (client, tool name, object type/id, revision), never dossier content.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .schema import utc_now
from .storage import Vault, VaultError

AUDIT_DIRNAME = "audit"
AUDIT_FILENAME = "agent-log.jsonl"


def append_audit(
    vault: Vault,
    *,
    client: str,
    operation: str,
    object_type: str,
    object_id: str,
    revision: int,
) -> dict[str, Any]:
    """Append one local audit entry and return it.

    The audit directory must not be a symlink; entries never include document
    bodies, names, places, or other personal content.
    """
    directory = vault.root / AUDIT_DIRNAME
    if directory.is_symlink():
        raise VaultError("audit directory must not be a symlink")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(directory, 0o700)
    except OSError:
        pass
    entry = {
        "timestamp": utc_now(),
        "client": client,
        "operation": operation,
        "objectType": object_type,
        "objectId": object_id,
        "revision": revision,
    }
    path: Path = directory / AUDIT_FILENAME
    if path.is_symlink():
        raise VaultError("audit log must not be a symlink")
    line = json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n"
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(descriptor, line.encode("utf-8"))
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise VaultError(f"cannot append audit entry: {exc}") from exc
    return entry
