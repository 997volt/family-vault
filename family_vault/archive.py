"""Safe vault ZIP export/import for the CLI.

The archive contains the index, all ``dossiers/*.md`` files and all files under
``media/``. Backups and audit logs are not part of the archive format. Import
never overwrites a non-empty destination and is written through a temporary
directory before validation and rename.
"""
from __future__ import annotations

import copy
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
PRIVACY_ORDER = {"public": 0, "family": 1, "private": 2}
REDACT_FIELDS = frozenset({"notes", "urls", "citations", "descriptions", "all"})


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


def _parse_redactions(redact: Any) -> set[str]:
    if redact is None:
        return set()
    if isinstance(redact, str):
        items = [item.strip() for item in redact.split(",") if item.strip()]
    elif isinstance(redact, (list, tuple, set)):
        items = [str(item).strip() for item in redact if str(item).strip()]
    else:
        raise VaultError("redact must be a string or a list of field names")
    unknown = set(items) - REDACT_FIELDS
    if unknown:
        raise VaultError(f"unknown redaction field(s): {', '.join(sorted(unknown))}")
    if "all" in items:
        return {"notes", "urls", "citations", "descriptions"}
    return set(items)


def _apply_redactions(index: dict[str, Any], redactions: set[str]) -> None:
    if not redactions:
        return
    if "notes" in redactions:
        for collection in ("people", "relationships", "sources", "research"):
            for item in index.get(collection, []):
                item["notes"] = ""
        for item in index.get("searches", []):
            item["notes"] = ""
            item["resultSummary"] = ""
            item["coverageNote"] = ""
            item["blockedReason"] = ""
    if "urls" in redactions:
        for source in index.get("sources", []):
            source["url"] = ""
    if "citations" in redactions:
        for source in index.get("sources", []):
            source["citation"] = ""
    if "descriptions" in redactions:
        for event in index.get("events", []):
            event["description"] = ""
        for media in index.get("media", []):
            media["description"] = ""


def _filtered_index(
    index: dict[str, Any],
    *,
    privacy: str,
    redactions: set[str],
) -> tuple[dict[str, Any], list[str], list[str], list[str]]:
    if privacy not in PRIVACY_ORDER:
        raise VaultError(
            f"privacy must be one of {', '.join(PRIVACY_ORDER)}"
        )
    limit = PRIVACY_ORDER[privacy]
    filtered = copy.deepcopy(index)
    omitted_searches = [
        search["id"]
        for search in index.get("searches", [])
        if privacy != "private"
    ]
    filtered["searches"] = [
        search
        for search in filtered.get("searches", [])
        if search["id"] not in set(omitted_searches)
    ]
    omitted_dossiers = [
        dossier["id"]
        for dossier in index.get("dossiers", [])
        if PRIVACY_ORDER.get(dossier.get("privacy", "private"), 2) > limit
    ]
    kept_dossier_ids = {
        dossier["id"]
        for dossier in index.get("dossiers", [])
        if dossier["id"] not in set(omitted_dossiers)
    }
    omitted_media = []
    for media in index.get("media", []):
        if PRIVACY_ORDER.get(media.get("privacy", "private"), 2) > limit:
            omitted_media.append(media["id"])
        elif media.get("dossierId") and media.get("dossierId") not in kept_dossier_ids:
            omitted_media.append(media["id"])
    omitted_media_set = set(omitted_media)
    filtered["dossiers"] = [
        dossier
        for dossier in filtered.get("dossiers", [])
        if dossier["id"] not in set(omitted_dossiers)
    ]
    filtered["media"] = [
        media
        for media in filtered.get("media", [])
        if media["id"] not in omitted_media_set
    ]
    for research in filtered.get("research", []):
        research["dossierIds"] = [
            dossier_id
            for dossier_id in research.get("dossierIds", [])
            if dossier_id not in set(omitted_dossiers)
        ]
    _apply_redactions(filtered, redactions)
    validation = validate_index(filtered)
    if validation["errors"]:
        raise VaultError(
            "filtered vault validation failed: " + "; ".join(validation["errors"][:5])
        )
    return filtered, omitted_dossiers, omitted_media, omitted_searches


def export_vault_zip(
    vault: Vault,
    output: str | Path,
    *,
    privacy: str = "private",
    redact: Any = None,
) -> dict[str, Any]:
    """Write a portable vault ZIP outside the vault directory.

    ``privacy`` is a maximum visibility: public exports only public dossiers
    and media, family adds family items, private exports everything. ``redact``
    can remove selected note/url/citation/description fields from the exported
    index; dossier Markdown bodies are never partially redacted.
    """
    target = Path(output).expanduser().resolve()
    if target.is_relative_to(vault.root):
        raise VaultError("export target must be outside the vault directory")
    report = vault.validate()
    if not report["ok"]:
        raise VaultError(
            "vault validation failed: " + "; ".join(report["errors"][:5])
        )
    index = vault.load_index()
    redactions = _parse_redactions(redact)
    filtered, omitted_dossiers, omitted_media, omitted_searches = _filtered_index(
        index, privacy=privacy, redactions=redactions
    )
    if vault.dossiers_dir.is_symlink():
        raise VaultError("dossiers directory must not be a symlink")
    media_dir = vault.root / "media"
    if media_dir.is_symlink():
        raise VaultError("media directory must not be a symlink")
    dossier_ids = {item["id"] for item in filtered.get("dossiers", [])}
    media_ids = {item["id"] for item in filtered.get("media", [])}
    included_dossiers: list[Path] = []
    for dossier in filtered.get("dossiers", []):
        path = vault.root / dossier["file"]
        if path.is_symlink() or not path.is_file():
            raise VaultError(f"dossier file must be a regular file: {dossier['file']}")
        included_dossiers.append(path)
    included_media: list[Path] = []
    if media_dir.exists() and not media_dir.is_dir():
        raise VaultError("media path is not a directory")
    for media in filtered.get("media", []):
        path = vault.root / media["file"]
        if path.is_symlink() or not path.is_file():
            raise VaultError(f"media file must be a regular file: {media['file']}")
        included_media.append(path)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "family-vault.json",
            json.dumps(filtered, ensure_ascii=False, indent=2) + "\n",
        )
        for path in included_dossiers:
            archive.writestr(f"dossiers/{path.name}", path.read_bytes())
        for path in included_media:
            archive.writestr(path.relative_to(vault.root).as_posix(), path.read_bytes())
    _atomic_write_bytes(target, buffer.getvalue())
    return {
        "ok": True,
        "output": str(target),
        "revision": index["revision"],
        "privacy": privacy,
        "redacted": sorted(redactions),
        "omitted": {
            "dossiers": sorted(omitted_dossiers),
            "media": sorted(omitted_media),
            "searches": sorted(omitted_searches),
        },
        "files": len(included_dossiers) + len(included_media) + 1,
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
                "searches": len(index.get("searches", [])),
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
