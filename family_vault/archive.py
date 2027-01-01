"""Safe vault ZIP export/import for the CLI.

The archive contains the index, all ``dossiers/*.md`` files and all files under
``media/``. Backups and audit logs are not part of the archive format. Import
never overwrites a non-empty destination and is written through a temporary
directory before validation and rename.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from .schema import normalize_index, SchemaError
from .storage import Vault, VaultError, _atomic_write_bytes
from .validation import validate_index

MAX_ENTRIES = 10_000
MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024


def _safe_zip_name(name: str) -> str:
    if not name or "\\" in name or name.startswith("/"):
        raise VaultError(f"unsafe ZIP path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise VaultError(f"unsafe ZIP path: {name!r}")
    normalized = path.as_posix()
    if normalized != name:
        raise VaultError(f"non-canonical ZIP path: {name!r}")
    return normalized


def _read_members(path: Path) -> tuple[list[str], dict[str, bytes]]:
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise VaultError(f"cannot open ZIP: {exc}") from exc
    with archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            raise VaultError("ZIP contains too many entries")
        total = sum(info.file_size for info in infos if not info.is_dir())
        if total > MAX_UNCOMPRESSED_BYTES:
            raise VaultError("ZIP uncompressed content is too large")
        names: list[str] = []
        members: dict[str, bytes] = {}
        for info in infos:
            if info.is_dir():
                continue
            if info.flag_bits & 0x1:
                raise VaultError("encrypted ZIP entries are not supported")
            name = _safe_zip_name(info.filename)
            if name in members:
                raise VaultError(f"duplicate ZIP entry: {name}")
            try:
                members[name] = archive.read(info)
            except (OSError, zipfile.BadZipFile, NotImplementedError) as exc:
                raise VaultError(f"cannot read ZIP entry {name}: {exc}") from exc
            names.append(name)
        return names, members


def export_vault_zip(vault: Vault, output: str | Path) -> dict[str, Any]:
    """Write a portable vault ZIP outside the vault directory."""
    target = Path(output).expanduser().resolve()
    if target.is_relative_to(vault.root):
        raise VaultError("export target must be outside the vault directory")
    report = vault.validate()
    if not report["ok"]:
        raise VaultError(
            "vault validation failed: " + "; ".join(report["errors"][:5])
        )
    index = vault.load_index()
    if vault.dossiers_dir.is_symlink():
        raise VaultError("dossiers directory must not be a symlink")
    media_dir = vault.root / "media"
    if media_dir.is_symlink():
        raise VaultError("media directory must not be a symlink")
    media_files: list[Path] = []
    if media_dir.exists():
        if not media_dir.is_dir():
            raise VaultError("media path is not a directory")
        for path in sorted(media_dir.rglob("*")):
            if not path.is_file():
                continue
            if path.is_symlink():
                raise VaultError(f"media file must be a regular file: {path}")
            rel = path.relative_to(vault.root)
            if len(rel.parts) != 3:
                raise VaultError(f"unsupported media path: {rel}")
            media_files.append(path)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("family-vault.json", vault.index_path.read_bytes())
        for path in sorted(vault.dossiers_dir.glob("*.md")):
            if path.is_symlink() or not path.is_file():
                raise VaultError(f"dossier file must be a regular file: {path.name}")
            archive.writestr(f"dossiers/{path.name}", path.read_bytes())
        for path in media_files:
            rel = path.relative_to(vault.root).as_posix()
            archive.writestr(rel, path.read_bytes())
    _atomic_write_bytes(target, buffer.getvalue())
    return {
        "ok": True,
        "output": str(target),
        "revision": index["revision"],
        "files": len(list(vault.dossiers_dir.glob("*.md"))) + len(media_files) + 1,
        "warnings": report["warnings"],
    }


def import_vault_zip(source: str | Path, destination: str | Path) -> dict[str, Any]:
    """Create a new vault from a ZIP without overwriting existing data."""
    zip_path = Path(source).expanduser().resolve()
    target = Path(destination).expanduser().resolve()
    if target.is_symlink():
        raise VaultError("destination vault must not be a symlink")
    if target.exists():
        if not target.is_dir():
            raise VaultError(f"destination is not a directory: {target}")
        if any(target.iterdir()):
            raise VaultError(f"destination directory is not empty: {target}")
    names, members = _read_members(zip_path)
    if "family-vault.json" not in members:
        raise VaultError("ZIP must contain exactly one root family-vault.json")
    if sum(1 for name in names if name == "family-vault.json") != 1:
        raise VaultError("ZIP must contain exactly one root family-vault.json")
    dossiers: dict[str, bytes] = {}
    media: dict[str, bytes] = {}
    for name in names:
        if name == "family-vault.json":
            continue
        if name.startswith("dossiers/"):
            if not name.endswith(".md"):
                raise VaultError(f"unsupported ZIP entry: {name}")
            if name.count("/") != 1:
                raise VaultError(f"unsupported nested dossier entry: {name}")
            dossiers[name] = members[name]
        elif name.startswith("media/"):
            parts = name.split("/")
            if len(parts) != 3 or not parts[1] or not parts[2]:
                raise VaultError(f"unsupported media entry: {name}")
            media[name] = members[name]
        else:
            raise VaultError(f"unsupported ZIP entry: {name}")
    try:
        index = normalize_index(json.loads(members["family-vault.json"].decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError, SchemaError) as exc:
        raise VaultError(f"invalid vault index in ZIP: {exc}") from exc

    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = Path(
        tempfile.mkdtemp(prefix=".family-vault-import-", dir=str(target.parent))
    )
    moved = False
    destination_existed = target.exists()
    try:
        (temporary / "dossiers").mkdir(mode=0o700)
        (temporary / "backups").mkdir(mode=0o700)
        if media:
            (temporary / "media").mkdir(mode=0o700)
        (temporary / "family-vault.json").write_text(
            json.dumps(index, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        for name, data in dossiers.items():
            (temporary / name).write_bytes(data)
        for name, data in media.items():
            path = temporary / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        validation = validate_index(index, temporary)
        if validation["errors"]:
            raise VaultError(
                "vault validation failed: " + "; ".join(validation["errors"][:5])
            )
        if destination_existed:
            target.rmdir()
        os.replace(temporary, target)
        moved = True
        return {
            "ok": True,
            "destination": str(target),
            "revision": index["revision"],
            "counts": {
                "people": len(index["people"]),
                "relationships": len(index["relationships"]),
                "events": len(index["events"]),
                "sources": len(index["sources"]),
                "dossiers": len(index["dossiers"]),
                "media": len(index.get("media", [])),
                "research": len(index.get("research", [])),
            },
            "warnings": validation["warnings"],
        }
    finally:
        if not moved:
            if destination_existed and not target.exists():
                try:
                    target.mkdir(parents=True, exist_ok=True, mode=0o700)
                except OSError:
                    pass
            shutil.rmtree(temporary, ignore_errors=True)
