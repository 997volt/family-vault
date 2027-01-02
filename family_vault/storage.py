"""Variant-B vault storage core.

The vault is a directory containing a JSON index and Markdown dossiers. Writes
are validated, use atomic replacement, create backups, and check the index
revision to prevent silent overwrites.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import mimetypes
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

try:  # POSIX only; the UI/other processes still rely on the revision check.
    import fcntl
except ImportError:  # pragma: no cover - exercised on non-POSIX systems
    fcntl = None  # type: ignore[assignment]

from .schema import (
    ID_PATTERNS,
    LINK_REVIEW_MAX_AGE_DAYS,
    SEARCH_OUTCOMES,
    SchemaError,
    content_hash,
    content_size,
    dossier_file,
    empty_index,
    fold_search_text,
    new_id,
    normalize_dossier,
    normalize_index,
    normalize_media,
    normalize_person,
    normalize_relationship,
    normalize_search,
    normalize_source,
    utc_now,
)
from .snapshot_diff import compare_snapshot_texts
from .snapshot_text import extract_snapshot_text
from .validation import validate_index

INDEX_FILENAME = "family-vault.json"
DOSSIERS_DIRNAME = "dossiers"
BACKUPS_DIRNAME = "backups"
LOCK_FILENAME = ".family-vault.lock"
INDEX_BACKUP_KEEP = 20
DOSSIER_BACKUP_KEEP = 5


class VaultError(Exception):
    """Base error for vault operations."""


class RevisionConflict(VaultError):
    """Raised when the on-disk index revision is newer than the caller's base."""


class ValidationError(VaultError):
    """Raised when a vault or index fails validation."""

    def __init__(self, report: dict[str, Any]):
        self.report = report
        errors = report.get("errors") or ["unknown validation error"]
        super().__init__("vault validation failed: " + "; ".join(errors[:5]))


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _atomic_write_bytes(path: Path, data: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        try:
            os.chmod(path, mode)
        except OSError:
            pass
    finally:
        if os.path.exists(temporary):
            try:
                os.unlink(temporary)
            except OSError:
                pass


def _atomic_write_text(path: Path, text: str, mode: int = 0o600) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"), mode)


def _csv_list(value: Any) -> list[str]:
    return [part.strip() for part in re.split(r"[;|]", str(value or "")) if part.strip()]


def _csv_event(row: dict[str, Any], prefix: str) -> dict[str, Any]:
    date_text = str(row.get(prefix + "Date") or "").strip()
    year_raw = str(row.get(prefix + "Year") or "").strip()
    year = None
    if year_raw:
        try:
            year = int(year_raw)
        except ValueError as exc:
            raise ValueError(f"{prefix}Year must be an integer") from exc
    return {
        "date": {
            "text": date_text,
            "year": year,
            "qualifier": str(row.get(prefix + "Qualifier") or "unknown").strip() or "unknown",
        },
        "place": str(row.get(prefix + "Place") or "").strip(),
    }


def _csv_record(kind: str, row: dict[str, Any]) -> dict[str, Any]:
    get = lambda key: str(row.get(key) or "").strip()
    if kind == "people":
        display = get("displayName") or " ".join(
            part for part in (get("firstName"), get("lastName")) if part
        )
        record: dict[str, Any] = {
            "displayName": display,
            "altNames": _csv_list(get("altNames")),
            "sex": get("sex") or "U",
            "birth": _csv_event(row, "birth"),
            "death": _csv_event(row, "death"),
            "burial": _csv_event(row, "burial"),
            "occupations": _csv_list(get("occupations")),
            "notes": get("notes"),
            "sources": _csv_list(get("sources")),
        }
        if get("id"):
            record["id"] = get("id")
        if get("confidence"):
            record["confidence"] = get("confidence")
        return record
    if kind == "relationships":
        rel_type = get("type")
        if rel_type == "parent-child":
            record = {
                "type": rel_type,
                "parent": get("parent"),
                "child": get("child"),
                "qualifier": get("qualifier") or "unknown",
                "confidence": get("confidence") or "unknown",
                "notes": get("notes"),
                "sources": _csv_list(get("sources")),
            }
        elif rel_type == "spouse":
            record = {
                "type": rel_type,
                "personA": get("personA"),
                "personB": get("personB"),
                "status": get("status") or "unknown",
                "confidence": get("confidence") or "unknown",
                "notes": get("notes"),
                "sources": _csv_list(get("sources")),
            }
        else:
            raise ValueError("relationship type must be parent-child or spouse")
        if get("id"):
            record["id"] = get("id")
        return record
    if kind == "sources":
        record = {field: get(field) for field in (
            "title", "author", "publication", "date", "url", "citation", "accessed", "notes"
        )}
        if get("id"):
            record["id"] = get("id")
        return record
    raise ValueError(f"unsupported CSV kind: {kind}")


def _csv_rows(content: str) -> list[tuple[int, dict[str, Any]]]:
    if not isinstance(content, str) or not content.strip():
        raise VaultError("CSV content must be a non-empty string")
    if content.startswith("\ufeff"):
        content = content[1:]
    sample = "\n".join(content.splitlines()[:20])
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(content), dialect=dialect)
    if not reader.fieldnames:
        raise VaultError("CSV must have a header row")
    rows: list[tuple[int, dict[str, Any]]] = []
    for row in reader:
        if not any(str(value or "").strip() for value in row.values() if isinstance(value, str)):
            continue
        rows.append((reader.line_num, row))
    return rows


def _gedcom_line(raw: str) -> tuple[int, str, str, str]:
    match = re.match(
        r"^\s*(\d+)\s+(?:(@[^@]+@)\s+)?([A-Za-z0-9_]+)(?:\s+(.*))?$",
        raw,
    )
    if not match:
        raise ValueError(f"invalid GEDCOM line: {raw!r}")
    return (
        int(match.group(1)),
        match.group(2) or "",
        match.group(3),
        (match.group(4) or "").strip(),
    )


def _gedcom_date(value: str) -> dict[str, Any]:
    text = value.strip()
    year_match = re.search(r"\b(1[0-9]{3}|2[0-9]{3})\b", text)
    year = int(year_match.group(1)) if year_match else None
    qualifier = "unknown"
    upper = text.upper()
    if upper.startswith("ABT"):
        qualifier = "approx"
    elif upper.startswith("BEF"):
        qualifier = "before"
    elif upper.startswith("AFT"):
        qualifier = "after"
    elif year is not None:
        qualifier = "exact"
    return {"text": text, "year": year, "qualifier": qualifier}


def _parse_gedcom(content: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not isinstance(content, str) or not content.strip():
        raise VaultError("GEDCOM content must be a non-empty string")
    people: list[dict[str, Any]] = []
    families: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    current_event: str | None = None
    last_record: tuple[str, dict[str, Any]] | None = None
    for raw in content.splitlines():
        if not raw.strip():
            continue
        try:
            level, xref, tag, value = _gedcom_line(raw)
        except ValueError as exc:
            raise VaultError(str(exc)) from exc
        if level == 0:
            current_event = None
            current = None
            last_record = None
            if xref and tag == "INDI":
                current = {
                    "xref": xref,
                    "names": [],
                    "sex": "U",
                    "birth": None,
                    "death": None,
                    "burial": None,
                    "notes": [],
                }
                people.append(current)
                last_record = ("people", current)
            elif xref and tag == "FAM":
                current = {"xref": xref, "husb": [], "wife": [], "chil": []}
                families.append(current)
                last_record = ("families", current)
            continue
        if current is None:
            continue
        if level == 1:
            if tag in ("BIRT", "DEAT", "BURI"):
                current_event = {"BIRT": "birth", "DEAT": "death", "BURI": "burial"}[tag]
            else:
                current_event = None
                if tag == "NAME" and value:
                    current["names"].append(value)
                elif tag == "SEX" and value:
                    current["sex"] = value.upper()[:1] if value.upper()[:1] in ("M", "F", "X") else "U"
                elif tag in ("HUSB", "WIFE", "CHIL") and value:
                    current[{"HUSB": "husb", "WIFE": "wife", "CHIL": "chil"}[tag]].append(value)
                elif tag == "NOTE" and value:
                    current["notes"].append(value)
            continue
        if level == 2 and current_event and tag in ("DATE", "PLAC"):
            event = current.get(current_event)
            if not isinstance(event, dict):
                event = {"date": {"text": "", "year": None, "qualifier": "unknown"}, "place": ""}
                current[current_event] = event
            if tag == "DATE":
                event["date"] = _gedcom_date(value)
            else:
                event["place"] = value
    return people, families


class Vault:
    """A local Family Vault directory."""

    def __init__(self, root: str | Path, *, hide_private: bool = False):
        self.root = Path(root).expanduser().resolve()
        self.hide_private = bool(hide_private)
        if self.root.exists() and not self.root.is_dir():
            raise VaultError(f"vault root is not a directory: {self.root}")
        self.index_path = self.root / INDEX_FILENAME
        self.dossiers_dir = self.root / DOSSIERS_DIRNAME
        self.backups_dir = self.root / BACKUPS_DIRNAME
        self.lock_path = self.root / LOCK_FILENAME

    # ------------------------------------------------------------------
    # Creation and low-level I/O
    # ------------------------------------------------------------------
    @classmethod
    def create(cls, root: str | Path) -> "Vault":
        """Create a new empty vault.

        Refuses to initialize a non-empty directory so an existing directory
        cannot be silently adopted or overwritten.
        """
        return cls._create_with_index(root, empty_index(), {})

    @classmethod
    def _create_with_index(
        cls,
        root: str | Path,
        index: dict[str, Any],
        contents: dict[str, str],
    ) -> "Vault":
        """Create a vault from a complete index and dossier contents.

        Used by ``create`` and by the legacy migration. Files are written
        first; validation happens before the index is published. Newly
        written files are removed if the operation fails.
        """
        vault = cls(root)
        if vault.root.exists():
            if not vault.root.is_dir():
                raise VaultError(f"vault root is not a directory: {vault.root}")
            if any(vault.root.iterdir()):
                raise VaultError(
                    f"destination directory is not empty: {vault.root}"
                )
        try:
            normalized = normalize_index(index)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc
        vault.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.chmod(vault.root, 0o700)
        except OSError:
            pass
        vault._ensure_layout()
        written: list[Path] = []
        try:
            for metadata in normalized["dossiers"]:
                dossier_id = metadata["id"]
                if dossier_id not in contents:
                    raise VaultError(f"missing content for dossier {dossier_id}")
                path = vault._dossier_path(metadata)
                if path.exists():
                    raise VaultError(f"dossier file already exists: {metadata['file']}")
                _atomic_write_text(path, contents[dossier_id])
                written.append(path)
            vault._validate_for_save(normalized)
            vault._write_index_file(normalized)
        except Exception:
            for path in written:
                try:
                    path.unlink()
                except OSError:
                    pass
            try:
                if vault.index_path.exists():
                    vault.index_path.unlink()
            except OSError:
                pass
            raise
        return vault

    def _ensure_layout(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        for directory in (self.dossiers_dir, self.backups_dir, self.root / "media"):
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            try:
                os.chmod(directory, 0o700)
            except OSError:
                pass

    @contextmanager
    def _lock(self) -> Iterator[None]:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor = os.open(self.lock_path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            if fcntl is not None:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def _backup_index(self) -> None:
        if not self.index_path.exists():
            return
        self.backups_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination = self.backups_dir / f"{INDEX_FILENAME}.{_timestamp()}.bak"
        counter = 1
        while destination.exists():
            destination = (
                self.backups_dir
                / f"{INDEX_FILENAME}.{_timestamp()}.{counter}.bak"
            )
            counter += 1
        try:
            shutil.copy2(self.index_path, destination)
            os.chmod(destination, 0o600)
        except OSError as exc:
            raise VaultError(f"cannot create index backup: {exc}") from exc
        self._prune(self.backups_dir, f"{INDEX_FILENAME}.*.bak", INDEX_BACKUP_KEEP)

    def _backup_dossier(self, path: Path, dossier_id: str) -> None:
        if not path.exists():
            return
        backup_dir = self.backups_dir / "dossiers"
        backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination = backup_dir / f"{dossier_id}.{_timestamp()}.md"
        counter = 1
        while destination.exists():
            destination = backup_dir / f"{dossier_id}.{_timestamp()}.{counter}.md"
            counter += 1
        try:
            shutil.copy2(path, destination)
            os.chmod(destination, 0o600)
        except OSError as exc:
            raise VaultError(f"cannot create dossier backup: {exc}") from exc
        self._prune(backup_dir, f"{dossier_id}.*.md", DOSSIER_BACKUP_KEEP)

    @staticmethod
    def _prune(directory: Path, pattern: str, keep: int) -> None:
        try:
            files = sorted(
                (path for path in directory.glob(pattern) if path.is_file()),
                key=lambda path: path.name,
            )
        except OSError:
            return
        for path in files[:-keep]:
            try:
                path.unlink()
            except OSError:
                pass

    def _write_index_file(self, index: dict[str, Any]) -> None:
        if self.index_path.exists():
            self._backup_index()
        text = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
        _atomic_write_text(self.index_path, text)

    # ------------------------------------------------------------------
    # Reading and validation
    # ------------------------------------------------------------------
    def load_index(self) -> dict[str, Any]:
        if self.index_path.is_symlink():
            raise VaultError("vault index must not be a symlink")
        if not self.index_path.is_file():
            raise VaultError(f"vault index not found: {self.index_path}")
        try:
            raw = json.loads(self.index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise VaultError(f"invalid vault index JSON: {exc}") from exc
        except OSError as exc:
            raise VaultError(f"cannot read vault index: {exc}") from exc
        try:
            return normalize_index(raw)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc

    def validate(self) -> dict[str, Any]:
        try:
            index = self.load_index()
        except VaultError as exc:
            return {"ok": False, "errors": [str(exc)], "warnings": []}
        return validate_index(index, self.root)

    def _validate_for_save(self, index: dict[str, Any]) -> None:
        report = validate_index(index, self.root)
        if report["errors"]:
            raise ValidationError(report)

    def _load_valid_index(self) -> dict[str, Any]:
        index = self.load_index()
        report = validate_index(index, self.root)
        if report["errors"]:
            raise ValidationError(report)
        return index

    def _dossier_path(self, metadata: dict[str, Any]) -> Path:
        dossier_id = metadata.get("id")
        file_value = metadata.get("file")
        if not isinstance(dossier_id, str) or not ID_PATTERNS["dossier"].match(
            dossier_id
        ):
            raise VaultError(f"invalid dossier id: {dossier_id!r}")
        if file_value != dossier_file(dossier_id):
            raise VaultError(
                f"invalid dossier file reference for {dossier_id}: {file_value!r}"
            )
        if self.dossiers_dir.is_symlink():
            raise VaultError("dossiers directory must not be a symlink")
        path = self.root / str(file_value)
        if path.is_symlink():
            raise VaultError(f"dossier file must not be a symlink: {file_value}")
        resolved = path.resolve()
        base = self.dossiers_dir.resolve()
        if not base.is_relative_to(self.root) or not resolved.is_relative_to(base):
            raise VaultError(f"dossier file escapes dossiers/: {file_value}")
        return path

    def _find_dossier(
        self, index: dict[str, Any], dossier_id: str
    ) -> dict[str, Any]:
        for dossier in index.get("dossiers", []):
            if dossier.get("id") == dossier_id:
                return dossier
        raise VaultError(f"dossier not found: {dossier_id}")

    def _dossier_visible(self, dossier: dict[str, Any]) -> bool:
        return not self.hide_private or dossier.get("privacy", "private") != "private"

    def _media_visible(self, media: dict[str, Any]) -> bool:
        return not self.hide_private or media.get("privacy", "private") != "private"

    def export_index_data(self) -> dict[str, Any]:
        if self.hide_private:
            raise VaultError("export-index is disabled while --hide-private is active")
        return self.load_index()

    def get_info(self) -> dict[str, Any]:
        index = self._load_valid_index()
        dossiers = [item for item in index["dossiers"] if self._dossier_visible(item)]
        media = [item for item in index.get("media", []) if self._media_visible(item)]
        return {
            "schema": index["schema"],
            "revision": index["revision"],
            "title": index["meta"].get("title", ""),
            "counts": {
                "people": len(index["people"]),
                "relationships": len(index["relationships"]),
                "events": len(index["events"]),
                "sources": len(index["sources"]),
                "dossiers": len(dossiers),
                "media": len(media),
                "research": len(index.get("research", [])),
                "searches": 0 if self.hide_private else len(index.get("searches", [])),
            },
        }

    def list_people(self) -> list[dict[str, Any]]:
        index = self._load_valid_index()
        return sorted(
            index["people"], key=lambda person: person["displayName"].lower()
        )

    def get_person(self, person_id: str) -> dict[str, Any]:
        for person in self._load_valid_index()["people"]:
            if person["id"] == person_id:
                return person
        raise VaultError(f"person not found: {person_id}")

    def list_relationships(self) -> list[dict[str, Any]]:
        return self._load_valid_index()["relationships"]

    def list_sources(self) -> list[dict[str, Any]]:
        return self._load_valid_index()["sources"]

    @staticmethod
    def _parse_day(value: str, label: str) -> date:
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise VaultError(f"{label} must be YYYY-MM-DD")
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise VaultError(f"{label} must be YYYY-MM-DD") from exc

    @staticmethod
    def _snapshot_timeline_meta(media: dict[str, Any]) -> dict[str, Any]:
        text = str(media.get("extractedText") or "")
        return {
            "id": media.get("id", ""),
            "title": media.get("title", ""),
            "capturedAt": media.get("capturedAt", ""),
            "captureMethod": media.get("captureMethod", ""),
            "contentType": media.get("contentType", ""),
            "textLength": len(text),
        }

    def source_snapshot_timeline(self, source_id: str) -> dict[str, Any]:
        """Return visible snapshots of one source and consecutive text diffs."""
        index = self._load_valid_index()
        source = next(
            (
                item
                for item in index.get("sources", [])
                if item.get("id") == source_id
            ),
            None,
        )
        if source is None:
            raise VaultError(f"source not found: {source_id}")
        ordered = [
            (order, media)
            for order, media in enumerate(index.get("media", []))
            if media.get("role") == "source_snapshot"
            and media.get("sourceId") == source_id
            and self._media_visible(media)
        ]
        ordered.sort(
            key=lambda pair: (str(pair[1].get("capturedAt") or ""), pair[0])
        )
        snapshots = [self._snapshot_timeline_meta(media) for _, media in ordered]
        comparisons: list[dict[str, Any]] = []
        for (_, left), (_, right) in zip(ordered, ordered[1:]):
            comparison = compare_snapshot_texts(
                str(left.get("extractedText") or ""),
                str(right.get("extractedText") or ""),
            )
            comparisons.append(
                {
                    "fromId": left.get("id", ""),
                    "toId": right.get("id", ""),
                    "fromCapturedAt": left.get("capturedAt", ""),
                    "toCapturedAt": right.get("capturedAt", ""),
                    **comparison,
                }
            )
        return {
            "sourceId": source_id,
            "sourceTitle": source.get("title", ""),
            "snapshots": snapshots,
            "comparisons": comparisons,
            "latestChange": comparisons[-1] if comparisons else None,
            "changedSinceLastSnapshot": bool(
                comparisons and comparisons[-1].get("changed")
            ),
        }

    def compare_snapshots(self, left_id: str, right_id: str) -> dict[str, Any]:
        """Compare extracted text of two snapshots (added = right minus left)."""
        index = self._load_valid_index()
        by_id = {
            str(item.get("id") or ""): item for item in index.get("media", [])
        }
        left = by_id.get(left_id)
        right = by_id.get(right_id)
        if (
            left is None
            or right is None
            or left.get("role") != "source_snapshot"
            or right.get("role") != "source_snapshot"
            or not self._media_visible(left)
            or not self._media_visible(right)
        ):
            raise VaultError("media not available for that snapshot")
        return {
            "leftId": left_id,
            "rightId": right_id,
            "leftCapturedAt": left.get("capturedAt", ""),
            "rightCapturedAt": right.get("capturedAt", ""),
            **compare_snapshot_texts(
                str(left.get("extractedText") or ""),
                str(right.get("extractedText") or ""),
            ),
        }

    def link_review(self, today: str | None = None) -> dict[str, Any]:
        """Return a network-free link-check and snapshot overview."""
        index = self._load_valid_index()
        today_date = (
            self._parse_day(today, "today")
            if today is not None
            else datetime.now(timezone.utc).date()
        )
        cutoff = today_date - timedelta(days=LINK_REVIEW_MAX_AGE_DAYS)
        snapshots: dict[str, list[tuple[int, dict[str, Any]]]] = {}
        for order, media in enumerate(index.get("media", [])):
            if media.get("role") != "source_snapshot":
                continue
            if not self._media_visible(media):
                continue
            source_id = str(media.get("sourceId") or "")
            if source_id:
                snapshots.setdefault(source_id, []).append((order, media))
        rows: list[dict[str, Any]] = []
        for source in index.get("sources", []):
            url = str(source.get("url") or source.get("canonicalUrl") or "").strip()
            if not url:
                continue
            status = str(source.get("linkStatus") or "unknown")
            checked_at = str(source.get("linkCheckedAt") or "").strip()
            checked_date: date | None = None
            if checked_at:
                try:
                    checked_date = date.fromisoformat(checked_at)
                except ValueError:
                    checked_date = None
            media_items = sorted(
                snapshots.get(str(source.get("id") or ""), []),
                key=lambda pair: (str(pair[1].get("capturedAt") or ""), pair[0]),
            )
            snapshot_count = len(media_items)
            latest_snapshot_at = max(
                (str(item.get("capturedAt") or "") for _, item in media_items),
                default="",
            )
            text_changed = False
            if len(media_items) >= 2:
                text_changed = bool(
                    compare_snapshot_texts(
                        str(media_items[-2][1].get("extractedText") or ""),
                        str(media_items[-1][1].get("extractedText") or ""),
                    ).get("changed")
                )
            source_interval = source.get("reviewIntervalDays") or 0
            interval_days = (
                int(source_interval)
                if isinstance(source_interval, int) and source_interval > 0
                else LINK_REVIEW_MAX_AGE_DAYS
            )
            row_cutoff = today_date - timedelta(days=interval_days)
            unchecked = checked_date is None or status == "unknown"
            stale = checked_date is not None and checked_date < row_cutoff
            dead_or_changed = status in {"dead", "changed"}
            snapshot_date: date | None = None
            if latest_snapshot_at:
                try:
                    snapshot_date = date.fromisoformat(latest_snapshot_at[:10])
                except ValueError:
                    snapshot_date = None
            snapshot_stale = snapshot_date is not None and snapshot_date < row_cutoff
            single_snapshot = snapshot_count == 1
            rows.append(
                {
                    "sourceId": source.get("id", ""),
                    "title": source.get("title", ""),
                    "url": url,
                    "linkStatus": status,
                    "linkCheckedAt": checked_at,
                    "reviewIntervalDays": interval_days,
                    "reviewCutoff": row_cutoff.isoformat(),
                    "unchecked": unchecked,
                    "stale": stale,
                    "deadOrChanged": dead_or_changed,
                    "textChanged": text_changed,
                    "snapshotCount": snapshot_count,
                    "latestSnapshotAt": latest_snapshot_at,
                    "snapshotStale": snapshot_stale,
                    "singleSnapshot": single_snapshot,
                    "missingSnapshot": snapshot_count == 0,
                    "needsAttention": (
                        unchecked
                        or stale
                        or dead_or_changed
                        or text_changed
                        or snapshot_stale
                    ),
                }
            )
        counts = {
            "withUrl": len(rows),
            "unknown": sum(1 for row in rows if row["linkStatus"] == "unknown"),
            "alive": sum(1 for row in rows if row["linkStatus"] == "alive"),
            "dead": sum(1 for row in rows if row["linkStatus"] == "dead"),
            "changed": sum(1 for row in rows if row["linkStatus"] == "changed"),
            "unchecked": sum(1 for row in rows if row["unchecked"]),
            "stale": sum(1 for row in rows if row["stale"]),
            "deadOrChanged": sum(1 for row in rows if row["deadOrChanged"]),
            "textChanged": sum(1 for row in rows if row["textChanged"]),
            "snapshotStale": sum(1 for row in rows if row["snapshotStale"]),
            "singleSnapshot": sum(1 for row in rows if row["singleSnapshot"]),
            "withSnapshot": sum(1 for row in rows if row["snapshotCount"] > 0),
            "withoutSnapshot": sum(1 for row in rows if row["missingSnapshot"]),
            "needsAttention": sum(1 for row in rows if row["needsAttention"]),
        }
        return {
            "today": today_date.isoformat(),
            "cutoff": cutoff.isoformat(),
            "maxAgeDays": LINK_REVIEW_MAX_AGE_DAYS,
            "counts": counts,
            "sources": rows,
        }

    def list_events(self, person_id: str | None = None) -> list[dict[str, Any]]:
        index = self._load_valid_index()
        if person_id is not None and not any(
            person["id"] == person_id for person in index["people"]
        ):
            raise VaultError(f"person not found: {person_id}")
        events = index["events"]
        if person_id is not None:
            events = [event for event in events if event["personId"] == person_id]
        return events

    def list_dossiers(self) -> list[dict[str, Any]]:
        return [
            item
            for item in self._load_valid_index()["dossiers"]
            if self._dossier_visible(item)
        ]

    def list_media(self) -> list[dict[str, Any]]:
        return [
            item
            for item in self._load_valid_index().get("media", [])
            if self._media_visible(item)
        ]

    def list_research(self) -> list[dict[str, Any]]:
        items = self._load_valid_index().get("research", [])
        if not self.hide_private:
            return items
        visible_dossiers = {
            dossier["id"]
            for dossier in self._load_valid_index()["dossiers"]
            if self._dossier_visible(dossier)
        }
        result = []
        for item in items:
            clone = dict(item)
            clone["dossierIds"] = [
                dossier_id
                for dossier_id in item.get("dossierIds", [])
                if dossier_id in visible_dossiers
            ]
            result.append(clone)
        return result

    @staticmethod
    def _today_iso() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    @classmethod
    def _search_is_fresh(cls, item: dict[str, Any], today: str | None = None) -> bool:
        review_after = str(item.get("reviewAfter") or "")
        if not review_after:
            return True
        return review_after >= (today or cls._today_iso())

    @classmethod
    def _fresh_duplicate_searches(
        cls,
        index: dict[str, Any],
        candidate: dict[str, Any],
        *,
        exclude_id: str | None = None,
        today: str | None = None,
    ) -> list[dict[str, Any]]:
        candidate_subjects = set(candidate.get("subjectIds") or [])
        matches: list[dict[str, Any]] = []
        for item in index.get("searches", []):
            if not isinstance(item, dict):
                continue
            if exclude_id and item.get("id") == exclude_id:
                continue
            if item.get("queryKey") != candidate.get("queryKey"):
                continue
            if not cls._search_is_fresh(item, today):
                continue
            existing_subjects = set(item.get("subjectIds") or [])
            if candidate_subjects == existing_subjects or (
                candidate_subjects
                and existing_subjects
                and candidate_subjects.issubset(existing_subjects)
            ):
                matches.append(item)
        return matches

    @staticmethod
    def _source_url_key(source: dict[str, Any]) -> str:
        value = source.get("canonicalUrl") or source.get("url") or ""
        return str(value).strip()

    @classmethod
    def _source_identity(cls, source: dict[str, Any]) -> tuple[str, str, str]:
        provider = fold_search_text(source.get("provider"))
        external_id = str(source.get("externalId") or "").strip()
        title = fold_search_text(source.get("title"))
        author = fold_search_text(source.get("author"))
        date = fold_search_text(source.get("date"))
        return provider, external_id, "\x1f".join((title, author, date))

    def list_searches(
        self,
        *,
        subject_id: str | None = None,
        provider: str | None = None,
        outcome: str | None = None,
        query_key: str | None = None,
    ) -> list[dict[str, Any]]:
        index = self._load_valid_index()
        if self.hide_private:
            return []
        if subject_id is not None and not any(
            person["id"] == subject_id for person in index["people"]
        ):
            raise VaultError(f"person not found: {subject_id}")
        if outcome is not None and outcome not in SEARCH_OUTCOMES:
            raise VaultError(f"unknown search outcome: {outcome}")
        provider_key = fold_search_text(provider) if provider is not None else None
        result = []
        for item in index.get("searches", []):
            if subject_id is not None and subject_id not in item.get("subjectIds", []):
                continue
            if provider_key is not None and fold_search_text(item.get("provider")) != provider_key:
                continue
            if outcome is not None and item.get("outcome") != outcome:
                continue
            if query_key is not None and item.get("queryKey") != query_key:
                continue
            result.append(item)
        return sorted(
            result,
            key=lambda item: (str(item.get("performedAt") or ""), str(item.get("id") or "")),
            reverse=True,
        )

    def get_search(self, search_id: str) -> dict[str, Any]:
        if self.hide_private:
            raise VaultError(f"search not available: {search_id}")
        return self._find_item(
            self._load_valid_index().get("searches", []), search_id, "search"
        )

    def search_searches(self, query: str) -> list[dict[str, Any]]:
        if self.hide_private:
            return []
        tokens = [token for token in fold_search_text(query).split() if token]
        if not tokens:
            return self.list_searches()
        index = self._load_valid_index()
        result = []
        for item in index.get("searches", []):
            query_value = item.get("query") if isinstance(item.get("query"), dict) else {}
            filters = query_value.get("filters") or {}
            try:
                filters_text = json.dumps(filters, ensure_ascii=False, sort_keys=True)
            except (TypeError, ValueError):
                filters_text = ""
            haystack = fold_search_text(
                " ".join(
                    [
                        str(item.get("provider") or ""),
                        str(item.get("collection") or ""),
                        str(query_value.get("raw") or ""),
                        *[str(value) for value in query_value.get("names") or []],
                        *[str(value) for value in query_value.get("places") or []],
                        str(item.get("outcome") or ""),
                        str(item.get("performedBy") or ""),
                        str(item.get("blockedReason") or ""),
                        str(item.get("resultSummary") or ""),
                        str(item.get("coverageNote") or ""),
                        str(item.get("notes") or ""),
                        filters_text,
                    ]
                )
            )
            if all(token in haystack for token in tokens):
                result.append(item)
        return result

    def search_coverage(self, person_id: str | None = None) -> list[dict[str, Any]]:
        index = self._load_valid_index()
        if person_id is not None and not any(
            person["id"] == person_id for person in index["people"]
        ):
            raise VaultError(f"person not found: {person_id}")
        if self.hide_private:
            return []
        today = self._today_iso()
        rows: dict[tuple[str, str], dict[str, Any]] = {}
        counts: dict[tuple[str, str], int] = {}
        for order, item in enumerate(index.get("searches", [])):
            for subject in item.get("subjectIds", []):
                if person_id is not None and subject != person_id:
                    continue
                key = (subject, str(item.get("provider") or ""))
                counts[key] = counts.get(key, 0) + 1
                previous = rows.get(key)
                if previous is None or (
                    str(item.get("performedAt") or ""),
                    order,
                ) > (
                    str(previous.get("lastPerformedAt") or ""),
                    int(previous.get("_order", -1)),
                ):
                    rows[key] = {
                        "personId": subject,
                        "provider": key[1],
                        "lastSearchId": item.get("id", ""),
                        "lastPerformedAt": item.get("performedAt", ""),
                        "lastOutcome": item.get("outcome", ""),
                        "reviewAfter": item.get("reviewAfter", ""),
                        "stale": bool(
                            item.get("reviewAfter")
                            and str(item.get("reviewAfter")) < today
                        ),
                        "_order": order,
                    }
        result = []
        for key in sorted(rows):
            row = rows[key]
            row["searchCount"] = counts[key]
            row.pop("_order", None)
            result.append(row)
        return result

    def find_search_duplicates(
        self,
        data: Any,
        *,
        exclude_id: str | None = None,
    ) -> list[dict[str, Any]]:
        if not isinstance(data, dict):
            raise VaultError("search data must be an object")
        index = self._load_valid_index()
        if self.hide_private:
            return []
        try:
            candidate = normalize_search(data)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc
        return [
            dict(item)
            for item in self._fresh_duplicate_searches(
                index, candidate, exclude_id=exclude_id or str(data.get("id") or "") or None
            )
        ]

    def find_source_duplicates(
        self,
        data: Any,
        *,
        exclude_id: str | None = None,
    ) -> list[dict[str, Any]]:
        if not isinstance(data, dict):
            raise VaultError("source data must be an object")
        try:
            candidate = normalize_source(data)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc
        index = self._load_valid_index()
        provider, external_id, title_key = self._source_identity(candidate)
        url_key = self._source_url_key(candidate)
        matches: list[dict[str, Any]] = []
        seen: set[str] = set()

        def add(item: dict[str, Any]) -> None:
            identifier = str(item.get("id") or "")
            if identifier and identifier not in seen:
                seen.add(identifier)
                matches.append(dict(item))

        if provider and external_id:
            for item in index["sources"]:
                if item.get("id") == exclude_id:
                    continue
                item_provider, item_external, _ = self._source_identity(item)
                if item_provider == provider and item_external == external_id:
                    add(item)
        if url_key:
            for item in index["sources"]:
                if item.get("id") == exclude_id:
                    continue
                if self._source_url_key(item) == url_key:
                    add(item)
        title, _, _ = title_key.split("\x1f")
        if title:
            for item in index["sources"]:
                if item.get("id") == exclude_id:
                    continue
                _, _, item_identity = self._source_identity(item)
                # Match only when title, author and date all normalize identically.
                if item_identity == title_key:
                    add(item)
        return matches

    def get_dossier(self, dossier_id: str) -> dict[str, Any]:
        index = self._load_valid_index()
        metadata = self._find_dossier(index, dossier_id)
        if not self._dossier_visible(metadata):
            raise VaultError(f"dossier not available: {dossier_id}")
        path = self._dossier_path(metadata)
        if not path.is_file():
            raise VaultError(f"dossier file not found: {metadata['file']}")
        try:
            data = path.read_bytes()
            content = data.decode("utf-8")
        except OSError as exc:
            raise VaultError(f"cannot read dossier file: {exc}") from exc
        except UnicodeDecodeError as exc:
            raise VaultError(f"dossier file is not valid UTF-8: {exc}") from exc
        warnings: list[str] = []
        if len(data) != metadata["sizeBytes"]:
            warnings.append("sizeBytes does not match file size")
        if content_hash(content) != metadata["contentHash"]:
            warnings.append("contentHash does not match file content")
        return {
            "dossier": metadata,
            "content": content,
            "integrity": {"ok": not warnings, "warnings": warnings},
        }

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    @staticmethod
    def _matches(text: str, tokens: list[str]) -> bool:
        haystack = text.lower()
        return all(token in haystack for token in tokens)

    def search_people(self, query: str) -> list[dict[str, Any]]:
        tokens = [token for token in query.lower().split() if token]
        people = self.list_people()
        if not tokens:
            return people
        result = []
        for person in people:
            places = []
            for field in ("birth", "death", "burial"):
                event = person.get(field)
                if isinstance(event, dict):
                    places.append(str(event.get("place", "")))
            haystack = " ".join(
                [
                    person["displayName"],
                    *person["altNames"],
                    *person["occupations"],
                    person["notes"],
                    *places,
                ]
            )
            if self._matches(haystack, tokens):
                result.append(person)
        return result

    def search_dossiers(self, query: str) -> list[dict[str, Any]]:
        tokens = [token for token in query.lower().split() if token]
        index = self._load_valid_index()
        result = []
        for metadata in index["dossiers"]:
            if not self._dossier_visible(metadata):
                continue
            path = self._dossier_path(metadata)
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            haystack = " ".join(
                [metadata["title"], *metadata["tags"], content]
            )
            if not tokens or self._matches(haystack, tokens):
                result.append(
                    {
                        "id": metadata["id"],
                        "title": metadata["title"],
                        "kind": metadata["kind"],
                        "snippet": self._snippet(content, tokens),
                    }
                )
        return result

    @staticmethod
    def _snippet(content: str, tokens: list[str]) -> str:
        lowered = content.lower()
        positions = [lowered.find(token) for token in tokens if lowered.find(token) >= 0]
        position = min(positions) if positions else 0
        start = max(0, position - 80)
        end = min(len(content), position + 160)
        return " ".join(content[start:end].split())

    def _snapshot_results(
        self,
        index: dict[str, Any],
        query: str,
        source_id: str | None = None,
        dossier_id: str | None = None,
    ) -> list[dict[str, Any]]:
        tokens = [token for token in query.lower().split() if token]
        source_titles = {
            str(source.get("id") or ""): str(source.get("title") or "")
            for source in index.get("sources", [])
        }
        results: list[dict[str, Any]] = []
        for media in index.get("media", []):
            if media.get("role") != "source_snapshot":
                continue
            if not self._media_visible(media):
                continue
            if source_id is not None and media.get("sourceId") != source_id:
                continue
            if dossier_id is not None and media.get("dossierId") != dossier_id:
                continue
            text = str(media.get("extractedText") or "")
            haystack = " ".join(
                [
                    str(media.get("title") or ""),
                    source_titles.get(str(media.get("sourceId") or ""), ""),
                    str(media.get("captureNote") or ""),
                    text,
                    str(media.get("contentType") or ""),
                    str(media.get("file") or ""),
                ]
            )
            if tokens and not self._matches(haystack, tokens):
                continue
            results.append(
                {
                    "id": media.get("id", ""),
                    "sourceId": media.get("sourceId", ""),
                    "sourceTitle": source_titles.get(str(media.get("sourceId") or ""), ""),
                    "dossierId": media.get("dossierId", ""),
                    "title": media.get("title", ""),
                    "kind": media.get("kind", ""),
                    "contentType": media.get("contentType", ""),
                    "capturedAt": media.get("capturedAt", ""),
                    "textLength": len(text),
                    "snippet": self._snippet(text, tokens) if tokens else "",
                }
            )
        return results

    def search_snapshots(
        self,
        query: str,
        *,
        source_id: str | None = None,
        dossier_id: str | None = None,
    ) -> list[dict[str, Any]]:
        index = self._load_valid_index()
        if source_id is not None and not any(
            source.get("id") == source_id for source in index.get("sources", [])
        ):
            raise VaultError(f"source not found: {source_id}")
        if dossier_id is not None and not any(
            dossier.get("id") == dossier_id for dossier in index.get("dossiers", [])
        ):
            raise VaultError(f"dossier not found: {dossier_id}")
        return self._snapshot_results(index, str(query), source_id, dossier_id)

    def extract_snapshot_texts(
        self, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Populate derived text for existing source snapshots."""
        index, base = self._load_for_write(expected_revision)
        updated_ids: list[str] = []
        now = utc_now()
        for media in index.get("media", []):
            if media.get("role") != "source_snapshot":
                continue
            if not self._media_visible(media):
                continue
            file_value = media.get("file", "")
            if not isinstance(file_value, str) or not file_value.startswith("media/"):
                raise VaultError(f"invalid media file: {file_value!r}")
            path = self.root / file_value
            if path.is_symlink() or not path.is_file():
                raise VaultError(f"media file not found: {file_value}")
            try:
                payload = path.read_bytes()
            except OSError as exc:
                raise VaultError(f"cannot read media file: {exc}") from exc
            text = extract_snapshot_text(
                payload,
                str(media.get("contentType") or ""),
                Path(file_value).name,
            )
            if text != str(media.get("extractedText") or ""):
                media["extractedText"] = text
                media["updatedAt"] = now
                updated_ids.append(str(media.get("id") or ""))
        if not updated_ids:
            return {"revision": base, "updated": 0, "mediaIds": []}
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "updated": len(updated_ids),
            "mediaIds": updated_ids,
        }

    def search_all(self, query: str) -> dict[str, Any]:
        tokens = [token for token in query.lower().split() if token]
        index = self._load_valid_index()
        if not tokens:
            return {
                "query": query,
                "people": index["people"],
                "events": index["events"],
                "sources": index["sources"],
                "dossiers": [
                    {
                        "id": dossier["id"],
                        "title": dossier["title"],
                        "kind": dossier["kind"],
                        "snippet": "",
                    }
                    for dossier in index["dossiers"]
                    if self._dossier_visible(dossier)
                ],
                "snapshots": self._snapshot_results(index, query),
            }
        people = []
        for person in index["people"]:
            places = []
            for field in ("birth", "death", "burial"):
                event = person.get(field)
                if isinstance(event, dict):
                    places.append(str(event.get("place", "")))
            haystack = " ".join(
                [
                    person["displayName"],
                    *person["altNames"],
                    *person["occupations"],
                    person["notes"],
                    *places,
                ]
            )
            if self._matches(haystack, tokens):
                people.append(person)
        events = []
        for event in index["events"]:
            haystack = " ".join(
                [
                    event["type"],
                    event["title"],
                    event["description"],
                    event["place"],
                ]
            )
            if self._matches(haystack, tokens):
                events.append(event)
        sources = []
        for source in index["sources"]:
            haystack = " ".join(
                [
                    source["title"],
                    source["author"],
                    source["publication"],
                    source["date"],
                    source["url"],
                    source["citation"],
                    source["notes"],
                ]
            )
            if self._matches(haystack, tokens):
                sources.append(source)
        dossiers = []
        for metadata in index["dossiers"]:
            if not self._dossier_visible(metadata):
                continue
            path = self._dossier_path(metadata)
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            haystack = " ".join([metadata["title"], *metadata["tags"], content])
            if self._matches(haystack, tokens):
                dossiers.append(
                    {
                        "id": metadata["id"],
                        "title": metadata["title"],
                        "kind": metadata["kind"],
                        "snippet": self._snippet(content, tokens),
                    }
                )
        return {
            "query": query,
            "people": people,
            "events": events,
            "sources": sources,
            "dossiers": dossiers,
            "snapshots": self._snapshot_results(index, query),
        }

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------
    def save_index(
        self,
        index: dict[str, Any],
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Validate and save the index, incrementing its revision.

        ``expected_revision`` defaults to the revision carried by ``index``.
        If the on-disk revision differs, :class:`RevisionConflict` is raised.
        """
        if not self.index_path.exists():
            raise VaultError("vault is not initialized")
        if not isinstance(index, dict):
            raise VaultError("index must be an object")
        with self._lock():
            current = self.load_index()
            base = (
                expected_revision
                if expected_revision is not None
                else index.get("revision")
            )
            if not _is_int(base) or base != current["revision"]:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current['revision']!r}"
                )
            try:
                new_index = normalize_index(index)
            except SchemaError as exc:
                raise VaultError(str(exc)) from exc
            new_index["revision"] = current["revision"] + 1
            new_index["meta"]["updatedAt"] = utc_now()
            self._validate_for_save(new_index)
            self._write_index_file(new_index)
            return new_index

    def create_dossier(
        self,
        dossier: dict[str, Any],
        content: str,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Create a dossier Markdown file and add its metadata to the index."""
        if not isinstance(dossier, dict):
            raise VaultError("dossier metadata must be an object")
        if not isinstance(content, str):
            raise VaultError("dossier content must be a string")
        if not self.index_path.exists():
            raise VaultError("vault is not initialized")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if not _is_int(base) or base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            try:
                metadata = normalize_dossier(dossier)
            except SchemaError as exc:
                raise VaultError(str(exc)) from exc
            if self.hide_private and metadata.get("privacy") == "private":
                raise VaultError("private dossiers are hidden by --hide-private")
            if not metadata["id"]:
                metadata["id"] = new_id("d")
            if not ID_PATTERNS["dossier"].match(metadata["id"]):
                raise VaultError(f"invalid dossier id: {metadata['id']!r}")
            if any(
                existing["id"] == metadata["id"]
                for existing in index["dossiers"]
            ):
                raise VaultError(f"dossier already exists: {metadata['id']}")
            metadata["file"] = dossier_file(metadata["id"])
            now = utc_now()
            if not metadata["createdAt"]:
                metadata["createdAt"] = now
            metadata["updatedAt"] = now
            metadata["contentHash"] = content_hash(content)
            metadata["sizeBytes"] = content_size(content)
            path = self._dossier_path(metadata)
            if path.exists():
                raise VaultError(f"dossier file already exists: {metadata['file']}")
            _atomic_write_text(path, content)
            index["dossiers"].append(metadata)
            index["revision"] = current_revision + 1
            index["meta"]["updatedAt"] = now
            try:
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                try:
                    path.unlink()
                except OSError:
                    pass
                raise
            return metadata

    def write_dossier(
        self,
        dossier_id: str,
        content: str,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Replace a dossier's Markdown content and update its metadata."""
        if not isinstance(content, str):
            raise VaultError("dossier content must be a string")
        if not self.index_path.exists():
            raise VaultError("vault is not initialized")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if not _is_int(base) or base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            metadata = self._find_dossier(index, dossier_id)
            if not self._dossier_visible(metadata):
                raise VaultError(f"dossier not available: {dossier_id}")
            path = self._dossier_path(metadata)
            if not path.is_file():
                raise VaultError(f"dossier file not found: {metadata['file']}")
            try:
                previous_bytes = path.read_bytes()
            except OSError as exc:
                raise VaultError(f"cannot read dossier file: {exc}") from exc
            self._backup_dossier(path, dossier_id)
            _atomic_write_text(path, content)
            now = utc_now()
            metadata["contentHash"] = content_hash(content)
            metadata["sizeBytes"] = content_size(content)
            metadata["updatedAt"] = now
            index["revision"] = current_revision + 1
            index["meta"]["updatedAt"] = now
            try:
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                try:
                    _atomic_write_bytes(path, previous_bytes)
                except OSError:
                    pass
                raise
            return metadata

    # ------------------------------------------------------------------
    # Phase 4: high-level mutations used by CLI and MCP
    # ------------------------------------------------------------------
    @staticmethod
    def _find_item(
        items: list[dict[str, Any]], item_id: str, kind: str
    ) -> dict[str, Any]:
        for item in items:
            if item.get("id") == item_id:
                return item
        raise VaultError(f"{kind} not found: {item_id}")

    @staticmethod
    def _generate_id(index: dict[str, Any], key: str, prefix: str) -> str:
        existing = {
            item.get("id") for item in index.get(key, []) if isinstance(item, dict)
        }
        while True:
            candidate = new_id(prefix)
            if candidate not in existing:
                return candidate

    def _load_for_write(
        self, expected_revision: int | None
    ) -> tuple[dict[str, Any], int]:
        if expected_revision is not None and not _is_int(expected_revision):
            raise VaultError("expectedRevision must be an integer")
        index = self.load_index()
        if expected_revision is not None and expected_revision != index["revision"]:
            raise RevisionConflict(
                f"index revision conflict: expected {expected_revision!r}, "
                f"on disk {index['revision']!r}"
            )
        return index, index["revision"]

    @staticmethod
    def _update_fields(
        fields: Any,
        kind: str,
        forbidden: tuple[str, ...] = ("id",),
    ) -> dict[str, Any]:
        if not isinstance(fields, dict):
            raise VaultError(f"{kind} fields must be an object")
        cleaned = dict(fields)
        for key in forbidden:
            if key in cleaned:
                raise VaultError(f"cannot update {kind} field {key!r} directly")
        if not cleaned:
            raise VaultError(f"no {kind} fields to update")
        return cleaned

    def _create_item(
        self,
        key: str,
        prefix: str,
        kind: str,
        data: Any,
        expected_revision: int | None,
    ) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise VaultError(f"{kind} data must be an object")
        index, base = self._load_for_write(expected_revision)
        payload = dict(data)
        if not payload.get("id"):
            payload["id"] = self._generate_id(index, key, prefix)
        index[key].append(payload)
        saved = self.save_index(index, expected_revision=base)
        item = self._find_item(saved[key], str(payload["id"]), kind)
        return {"revision": saved["revision"], kind: item}

    def _update_item(
        self,
        key: str,
        kind: str,
        item_id: str,
        fields: Any,
        expected_revision: int | None,
        before_update: Any = None,
    ) -> dict[str, Any]:
        cleaned = self._update_fields(fields, kind)
        index, base = self._load_for_write(expected_revision)
        item = self._find_item(index[key], item_id, kind)
        if before_update is not None:
            before_update(item, cleaned)
        item.update(cleaned)
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            kind: self._find_item(saved[key], item_id, kind),
        }

    def _delete_item(
        self,
        key: str,
        kind: str,
        item_id: str,
        expected_revision: int | None,
    ) -> dict[str, Any]:
        index, base = self._load_for_write(expected_revision)
        item = self._find_item(index[key], item_id, kind)
        index[key] = [entry for entry in index[key] if entry is not item]
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "deleted": {"type": kind, "id": item_id},
        }

    @staticmethod
    def _safe_media_filename(name: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).name).strip("._")
        if not cleaned:
            cleaned = "file"
        return cleaned

    @staticmethod
    def _media_kind(filename: str, content_type: str) -> str:
        if content_type.startswith("image/"):
            return "image"
        if content_type == "application/pdf":
            return "pdf"
        if content_type.startswith("audio/"):
            return "audio"
        if content_type.startswith("video/"):
            return "video"
        return "other"

    def import_media(
        self,
        source_path: str | Path,
        metadata: Any = None,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Copy one local media file into the vault's media/ directory."""
        source = Path(source_path).expanduser().resolve()
        if not source.is_file():
            raise VaultError(f"media source file not found: {source}")
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise VaultError(f"cannot read media source: {exc}") from exc
        return self.import_media_bytes(data, source.name, metadata, expected_revision)

    def import_media_bytes(
        self,
        data: bytes | bytearray,
        filename: str,
        metadata: Any = None,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Create a media record and file from bytes (used by CLI/MCP)."""
        if not isinstance(data, (bytes, bytearray)):
            raise VaultError("media data must be bytes")
        payload = bytes(data)
        if not isinstance(filename, str) or not filename.strip():
            raise VaultError("media filename must be a non-empty string")
        if metadata is None:
            raw: dict[str, Any] = {}
        elif isinstance(metadata, dict):
            raw = dict(metadata)
        else:
            raise VaultError("media metadata must be an object")
        content_type = raw.get("contentType") or (mimetypes.guess_type(filename)[0] or "")
        raw["contentType"] = content_type
        if not raw.get("kind"):
            raw["kind"] = self._media_kind(filename, content_type)
        if not raw.get("title"):
            raw["title"] = filename

        if expected_revision is not None and not _is_int(expected_revision):
            raise VaultError("expectedRevision must be an integer")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            try:
                media = normalize_media(raw)
            except SchemaError as exc:
                raise VaultError(str(exc)) from exc
            if media.get("role") == "source_snapshot":
                if not media.get("captureMethod"):
                    media["captureMethod"] = "manual_upload"
                if not media.get("capturedAt"):
                    media["capturedAt"] = utc_now()
                if not media.get("capturedUrl") and media.get("sourceId"):
                    source = next(
                        (
                            item
                            for item in index.get("sources", [])
                            if item.get("id") == media.get("sourceId")
                        ),
                        None,
                    )
                    if source is not None:
                        media["capturedUrl"] = str(source.get("url") or "")
            if media.get("role") == "source_snapshot" and not media.get("extractedText"):
                media["extractedText"] = extract_snapshot_text(
                    payload,
                    str(media.get("contentType") or ""),
                    filename,
                )
            if self.hide_private and media.get("privacy") == "private":
                raise VaultError("private media are hidden by --hide-private")
            if not media["id"]:
                media["id"] = new_id("m")
            if not ID_PATTERNS["media"].match(media["id"]):
                raise VaultError(f"invalid media id: {media['id']!r}")
            if any(item.get("id") == media["id"] for item in index.get("media", [])):
                raise VaultError(f"media already exists: {media['id']}")
            safe_name = self._safe_media_filename(filename)
            file_value = f"media/{media['id']}/{safe_name}"
            media["file"] = file_value
            media["contentHash"] = "sha256:" + hashlib.sha256(payload).hexdigest()
            media["sizeBytes"] = len(payload)
            media["contentType"] = content_type
            now = utc_now()
            if not media["createdAt"]:
                media["createdAt"] = now
            media["updatedAt"] = now
            media_dir = self.root / "media"
            if media_dir.is_symlink():
                raise VaultError("media directory must not be a symlink")
            media_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            path = self.root / file_value
            if path.exists():
                raise VaultError(f"media file already exists: {file_value}")
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            try:
                _atomic_write_bytes(path, payload)
                index.setdefault("media", []).append(media)
                index["revision"] = current_revision + 1
                index["meta"]["updatedAt"] = now
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                try:
                    path.unlink()
                except OSError:
                    pass
                raise
            return {"revision": index["revision"], "media": media}

    def delete_media(
        self, media_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Delete a media record and its file; a backup is kept."""
        if expected_revision is not None and not _is_int(expected_revision):
            raise VaultError("expectedRevision must be an integer")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            media_items = index.get("media", [])
            media = next(
                (item for item in media_items if item.get("id") == media_id), None
            )
            if media is None:
                raise VaultError(f"media not found: {media_id}")
            if not self._media_visible(media):
                raise VaultError(f"media not available: {media_id}")
            file_value = media.get("file", "")
            if not isinstance(file_value, str) or not file_value.startswith("media/"):
                raise VaultError(f"invalid media file: {file_value!r}")
            path = self.root / file_value
            media_dir = self.root / "media"
            if media_dir.is_symlink():
                raise VaultError("media directory must not be a symlink")
            try:
                resolved = path.resolve()
                if not resolved.is_relative_to(media_dir.resolve()):
                    raise VaultError(f"media file escapes media/: {file_value}")
            except OSError as exc:
                raise VaultError(f"cannot resolve media file: {exc}") from exc
            if path.is_symlink():
                raise VaultError("media file must not be a symlink")
            if not path.is_file():
                raise VaultError(f"media file not found: {file_value}")
            try:
                previous = path.read_bytes()
            except OSError as exc:
                raise VaultError(f"cannot read media file: {exc}") from exc
            backup_dir = self.backups_dir / "media"
            backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            suffix = path.suffix
            destination = backup_dir / f"{media_id}.{_timestamp()}{suffix}"
            try:
                shutil.copy2(path, destination)
                os.chmod(destination, 0o600)
            except OSError as exc:
                raise VaultError(f"cannot create media backup: {exc}") from exc
            self._prune(backup_dir, f"{media_id}.*", 5)
            try:
                path.unlink()
            except OSError as exc:
                raise VaultError(f"cannot delete media file: {exc}") from exc
            index["media"] = [item for item in media_items if item is not media]
            index["revision"] = current_revision + 1
            index["meta"]["updatedAt"] = utc_now()
            try:
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                try:
                    _atomic_write_bytes(path, previous)
                except OSError:
                    pass
                raise
            return {
                "revision": index["revision"],
                "deleted": {"type": "media", "id": media_id},
            }

    def import_index(
        self,
        index: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Replace the index with a validated version-2 index object.

        Dossier files are not changed. Missing referenced files are errors;
        stale hashes/orphan files are reported as warnings by validation.
        """
        if not isinstance(index, dict):
            raise VaultError("imported index must be an object")
        _, base = self._load_for_write(expected_revision)
        saved = self.save_index(index, expected_revision=base)
        report = validate_index(saved, self.root)
        return {
            "revision": saved["revision"],
            "counts": {
                "people": len(saved["people"]),
                "relationships": len(saved["relationships"]),
                "events": len(saved["events"]),
                "sources": len(saved["sources"]),
                "dossiers": len(saved["dossiers"]),
                "media": len(saved.get("media", [])),
                "research": len(saved.get("research", [])),
                "searches": len(saved.get("searches", [])),
            },
            "warnings": report["warnings"],
        }

    def create_person(
        self, data: Any, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Create a person; an id is generated when omitted."""
        return self._create_item("people", "p", "person", data, expected_revision)

    def update_person(
        self,
        person_id: str,
        fields: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Update selected person fields; nested life events are replaced whole."""
        return self._update_item(
            "people", "person", person_id, fields, expected_revision
        )

    def delete_person(
        self, person_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Delete a person and relations/events/subject references that point at them.

        Dossiers themselves remain, with their ``subjectIds`` filtered.
        """
        index, base = self._load_for_write(expected_revision)
        person = self._find_item(index["people"], person_id, "person")
        index["people"] = [item for item in index["people"] if item is not person]
        index["relationships"] = [
            relationship
            for relationship in index["relationships"]
            if not (
                relationship.get("type") == "parent-child"
                and (relationship.get("parent") == person_id or relationship.get("child") == person_id)
            )
            and not (
                relationship.get("type") == "spouse"
                and (relationship.get("personA") == person_id or relationship.get("personB") == person_id)
            )
        ]
        index["events"] = [
            event for event in index["events"] if event.get("personId") != person_id
        ]
        for dossier in index["dossiers"]:
            dossier["subjectIds"] = [
                subject_id
                for subject_id in dossier.get("subjectIds", [])
                if subject_id != person_id
            ]
        for item in index.get("media", []):
            if item.get("personId") == person_id:
                item["personId"] = ""
        for item in index.get("research", []):
            item["subjectIds"] = [
                subject_id
                for subject_id in item.get("subjectIds", [])
                if subject_id != person_id
            ]
        for item in index.get("searches", []):
            item["subjectIds"] = [
                subject_id
                for subject_id in item.get("subjectIds", [])
                if subject_id != person_id
            ]
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "deleted": {"type": "person", "id": person_id},
        }

    def create_relationship(
        self, data: Any, expected_revision: int | None = None
    ) -> dict[str, Any]:
        return self._create_item(
            "relationships", "r", "relationship", data, expected_revision
        )

    def update_relationship(
        self,
        relationship_id: str,
        fields: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        def prepare(item: dict[str, Any], cleaned: dict[str, Any]) -> None:
            old_type = item.get("type")
            new_type = cleaned.get("type", old_type)
            if new_type != old_type:
                if new_type == "parent-child":
                    for key in ("personA", "personB", "status"):
                        item.pop(key, None)
                elif new_type == "spouse":
                    for key in ("parent", "child", "qualifier"):
                        item.pop(key, None)

        return self._update_item(
            "relationships",
            "relationship",
            relationship_id,
            fields,
            expected_revision,
            before_update=prepare,
        )

    def delete_relationship(
        self, relationship_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        return self._delete_item(
            "relationships",
            "relationship",
            relationship_id,
            expected_revision,
        )

    def create_event(
        self, data: Any, expected_revision: int | None = None
    ) -> dict[str, Any]:
        return self._create_item("events", "e", "event", data, expected_revision)

    def update_event(
        self,
        event_id: str,
        fields: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        return self._update_item("events", "event", event_id, fields, expected_revision)

    def delete_event(
        self, event_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        return self._delete_item("events", "event", event_id, expected_revision)

    def create_source(
        self, data: Any, expected_revision: int | None = None
    ) -> dict[str, Any]:
        result = self._create_item("sources", "s", "source", data, expected_revision)
        result["duplicateSourceIds"] = [
            item["id"]
            for item in self.find_source_duplicates(
                result["source"], exclude_id=result["source"]["id"]
            )
        ]
        return result

    def update_source(
        self,
        source_id: str,
        fields: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        result = self._update_item(
            "sources", "source", source_id, fields, expected_revision
        )
        result["duplicateSourceIds"] = [
            item["id"]
            for item in self.find_source_duplicates(
                result["source"], exclude_id=source_id
            )
        ]
        return result

    def delete_source(
        self, source_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Delete a source and remove all source references to it.

        Source snapshots are removed from the index and filesystem after a
        backup copy is written to ``backups/media``. Ordinary media attached
        to the source keep their files and only lose the ``sourceId`` link.
        """
        index, base = self._load_for_write(expected_revision)
        source = self._find_item(index["sources"], source_id, "source")
        snapshot_media = [
            item
            for item in index.get("media", [])
            if item.get("sourceId") == source_id
            and item.get("role") == "source_snapshot"
        ]
        prepared: list[tuple[Path, bytes, dict[str, Any]]] = []
        for item in snapshot_media:
            file_value = item.get("file", "")
            if not isinstance(file_value, str) or not file_value.startswith("media/"):
                raise VaultError(f"invalid media file: {file_value!r}")
            media_path = self.root / file_value
            if media_path.is_symlink() or not media_path.is_file():
                raise VaultError(f"media file not found: {file_value}")
            try:
                media_bytes = media_path.read_bytes()
            except OSError as exc:
                raise VaultError(f"cannot read media file: {exc}") from exc
            prepared.append((media_path, media_bytes, item))
        media_backup_dir = self.backups_dir / "media"
        if prepared:
            media_backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        for media_path, _, item in prepared:
            destination = media_backup_dir / f"{item['id']}.{_timestamp()}{media_path.suffix}"
            try:
                shutil.copy2(media_path, destination)
                os.chmod(destination, 0o600)
            except OSError as exc:
                raise VaultError(f"cannot create media backup: {exc}") from exc
            self._prune(media_backup_dir, f"{item['id']}.*", 5)
        index["sources"] = [item for item in index["sources"] if item is not source]
        for collection in ("people", "relationships", "events", "dossiers", "research"):
            for item in index.get(collection, []):
                item["sources"] = [
                    reference
                    for reference in item.get("sources", [])
                    if reference != source_id
                ]
        snapshot_ids = {item.get("id") for item in snapshot_media}
        index["media"] = [
            item for item in index.get("media", []) if item.get("id") not in snapshot_ids
        ]
        for item in index.get("media", []):
            if item.get("sourceId") == source_id:
                item["sourceId"] = ""
        for item in index.get("searches", []):
            item["sourceIds"] = [
                reference
                for reference in item.get("sourceIds", [])
                if reference != source_id
            ]
        removed_paths: list[Path] = []
        try:
            for media_path, _, _ in prepared:
                try:
                    media_path.unlink()
                    removed_paths.append(media_path)
                except OSError as exc:
                    raise VaultError(f"cannot delete media file: {exc}") from exc
            saved = self.save_index(index, expected_revision=base)
        except Exception:
            for media_path, media_bytes, _ in prepared:
                if media_path in removed_paths:
                    try:
                        _atomic_write_bytes(media_path, media_bytes)
                    except OSError:
                        pass
            raise
        return {
            "revision": saved["revision"],
            "deleted": {"type": "source", "id": source_id},
            "removedMediaIds": sorted(str(item.get("id") or "") for item in snapshot_media),
        }

    @staticmethod
    def _markdown_title(content: str) -> str:
        """Return the first Markdown level-one heading, if present."""
        for line in content.splitlines():
            match = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", line)
            if match:
                return match.group(1).strip()
        return ""

    def import_gedcom(
        self,
        content: str,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Import GEDCOM individuals and family links (HUSB/WIFE/CHIL).

        Only core data is imported: names, sex, birth/death/burial date/place,
        notes and parent-child/spouse relationships. Existing records are kept.
        """
        people_records, families = _parse_gedcom(content)
        index, base = self._load_for_write(expected_revision)
        person_ids: dict[str, str] = {}
        imported_people: list[dict[str, Any]] = []
        for record in people_records:
            person_id = self._generate_id(index, "people", "p")
            names = record["names"]
            display = " ".join(names[0].replace("/", " ").split()) if names else "NN"
            person = normalize_person({
                "id": person_id,
                "displayName": display or "NN",
                "altNames": names[1:],
                "sex": record["sex"],
                "birth": record["birth"],
                "death": record["death"],
                "burial": record["burial"],
                "notes": "\n".join(record["notes"]),
            })
            index["people"].append(person)
            person_ids[record["xref"]] = person_id
            imported_people.append(person)
        imported_relationships: list[str] = []
        skipped_families: list[str] = []
        for family in families:
            husb = person_ids.get(family["husb"][0]) if family["husb"] else None
            wife = person_ids.get(family["wife"][0]) if family["wife"] else None
            if husb and wife:
                rel = normalize_relationship({
                    "id": self._generate_id(index, "relationships", "r"),
                    "type": "spouse",
                    "personA": husb,
                    "personB": wife,
                })
                index["relationships"].append(rel)
                imported_relationships.append(rel["id"])
            children = [person_ids[child] for child in family["chil"] if child in person_ids]
            if family["chil"] and len(children) != len(family["chil"]):
                skipped_families.append(family["xref"])
            for parent in (husb, wife):
                if not parent:
                    continue
                for child in children:
                    rel = normalize_relationship({
                        "id": self._generate_id(index, "relationships", "r"),
                        "type": "parent-child",
                        "parent": parent,
                        "child": child,
                    })
                    index["relationships"].append(rel)
                    imported_relationships.append(rel["id"])
        report = validate_index(index)
        if not report["ok"]:
            raise VaultError("GEDCOM import validation failed: " + "; ".join(report["errors"][:5]))
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "kind": "gedcom",
            "imported": {
                "people": len(imported_people),
                "relationships": len(imported_relationships),
            },
            "skippedFamilies": skipped_families,
        }

    @staticmethod
    def _csv_event_fields(row: dict[str, Any], event: Any) -> None:
        if not isinstance(event, dict):
            return
        date = event.get("date") if isinstance(event.get("date"), dict) else {}
        row["date"] = str(date.get("text") or "")
        row["year"] = "" if date.get("year") is None else str(date.get("year"))
        row["qualifier"] = str(date.get("qualifier") or "")
        row["place"] = str(event.get("place") or "")

    def export_csv(self, kind: str) -> str:
        if kind not in ("people", "relationships", "sources"):
            raise VaultError("CSV kind must be people, relationships or sources")
        index = self._load_valid_index()
        rows: list[dict[str, Any]] = []
        if kind == "people":
            fields = [
                "id", "displayName", "altNames", "sex",
                "birthDate", "birthYear", "birthQualifier", "birthPlace",
                "deathDate", "deathYear", "deathQualifier", "deathPlace",
                "burialDate", "burialYear", "burialQualifier", "burialPlace",
                "occupations", "notes", "sources", "confidence",
            ]
            for person in index["people"]:
                row = {
                    "id": person.get("id", ""),
                    "displayName": person.get("displayName", ""),
                    "altNames": ";".join(person.get("altNames", [])),
                    "sex": person.get("sex", ""),
                    "occupations": ";".join(person.get("occupations", [])),
                    "notes": person.get("notes", ""),
                    "sources": ";".join(person.get("sources", [])),
                    "confidence": person.get("confidence", ""),
                }
                for prefix, key in (("birth", "birth"), ("death", "death"), ("burial", "burial")):
                    fields_event = {}
                    self._csv_event_fields(fields_event, person.get(key))
                    for name in ("date", "year", "qualifier", "place"):
                        row[prefix + name.capitalize()] = fields_event.get(name, "")
                rows.append(row)
        elif kind == "relationships":
            fields = [
                "id", "type", "parent", "child", "personA", "personB",
                "qualifier", "status", "confidence", "notes", "sources",
            ]
            for item in index["relationships"]:
                rows.append({
                    "id": item.get("id", ""),
                    "type": item.get("type", ""),
                    "parent": item.get("parent", ""),
                    "child": item.get("child", ""),
                    "personA": item.get("personA", ""),
                    "personB": item.get("personB", ""),
                    "qualifier": item.get("qualifier", ""),
                    "status": item.get("status", ""),
                    "confidence": item.get("confidence", ""),
                    "notes": item.get("notes", ""),
                    "sources": ";".join(item.get("sources", [])),
                })
        else:
            fields = [
                "id", "title", "author", "publication", "date", "url",
                "citation", "accessed", "notes",
            ]
            for item in index["sources"]:
                rows.append({field: item.get(field, "") for field in fields})
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()

    def export_gedcom(self) -> str:
        index = self._load_valid_index()
        xref = {person["id"]: f"@I{i}@" for i, person in enumerate(index["people"], 1)}
        partner: dict[str, str] = {}
        for relationship in index["relationships"]:
            if relationship.get("type") == "spouse":
                a, b = relationship.get("personA"), relationship.get("personB")
                if a and b:
                    partner[a] = b
                    partner[b] = a
        families: dict[tuple[str, ...], dict[str, Any]] = {}
        for relationship in index["relationships"]:
            if relationship.get("type") != "spouse":
                continue
            a, b = relationship.get("personA"), relationship.get("personB")
            if not a or not b:
                continue
            key = tuple(sorted((a, b)))
            families.setdefault(key, {"parents": list(key), "children": []})
        for relationship in index["relationships"]:
            if relationship.get("type") != "parent-child":
                continue
            parent, child = relationship.get("parent"), relationship.get("child")
            if not parent or not child:
                continue
            spouse = partner.get(parent)
            key = tuple(sorted((parent, spouse))) if spouse else (parent,)
            family = families.setdefault(key, {"parents": list(key), "children": []})
            if child not in family["children"]:
                family["children"].append(child)
        lines = ["0 HEAD", "1 GEDC", "2 VERS 5.5.1", "1 CHAR UTF-8"]
        for person in index["people"]:
            lines.append(f"0 {xref[person['id']]} INDI")
            lines.append(f"1 NAME {person.get('displayName', '')}")
            sex = person.get("sex")
            if sex in ("M", "F", "X"):
                lines.append(f"1 SEX {sex}")
            for tag, key in (("BIRT", "birth"), ("DEAT", "death"), ("BURI", "burial")):
                event = person.get(key)
                if not isinstance(event, dict):
                    continue
                date = event.get("date") if isinstance(event.get("date"), dict) else {}
                date_text = str(date.get("text") or (date.get("year") or ""))
                place = str(event.get("place") or "")
                if not date_text and not place:
                    continue
                lines.append(f"1 {tag}")
                if date_text:
                    lines.append(f"2 DATE {date_text}")
                if place:
                    lines.append(f"2 PLAC {place}")
            notes = str(person.get("notes") or "").replace("\n", " ").strip()
            if notes:
                lines.append(f"1 NOTE {notes}")
        for number, family in enumerate(families.values(), 1):
            lines.append(f"0 @F{number}@ FAM")
            for parent in family["parents"]:
                person = next((item for item in index["people"] if item["id"] == parent), None)
                if not person:
                    continue
                role = "WIFE" if person.get("sex") == "F" else "HUSB"
                lines.append(f"1 {role} {xref[parent]}")
            for child in family["children"]:
                if child in xref:
                    lines.append(f"1 CHIL {xref[child]}")
        lines.append("0 TRLR")
        return "\n".join(lines) + "\n"

    def import_csv(
        self,
        kind: str,
        content: str,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Import people, relationships or sources from CSV; invalid rows are reported.

        Rows are validated one by one and valid rows are saved in a single revision.
        Unknown columns are ignored. List fields use semicolons (or pipes).
        """
        if kind not in ("people", "relationships", "sources"):
            raise VaultError("CSV kind must be people, relationships or sources")
        rows = _csv_rows(content)
        key = kind
        prefix = {"people": "p", "relationships": "r", "sources": "s"}[kind]
        index, base = self._load_for_write(expected_revision)
        imported: list[str] = []
        errors: list[str] = []
        normalizers = {
            "people": normalize_person,
            "relationships": normalize_relationship,
            "sources": normalize_source,
        }
        for line, row in rows:
            try:
                record = normalizers[kind](_csv_record(kind, row))
            except (ValueError, SchemaError) as exc:
                errors.append(f"line {line}: {exc}")
                continue
            if not record.get("id"):
                record["id"] = self._generate_id(index, key, prefix)
            index[key].append(record)
            report = validate_index(index)
            if not report["ok"]:
                index[key].pop()
                message = report["errors"][0] if report["errors"] else "validation failed"
                errors.append(f"line {line}: {message}")
                continue
            imported.append(record["id"])
        if not imported:
            return {
                "revision": index["revision"],
                "kind": kind,
                "imported": 0,
                "ids": [],
                "errors": errors,
            }
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "kind": kind,
            "imported": len(imported),
            "ids": imported,
            "errors": errors,
        }

    def import_markdown(
        self,
        data: Any,
        content: str,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Create a new dossier from Markdown content without overwriting.

        An explicit id that already exists is rejected by ``create_dossier``;
        omitting it generates a new id. The first Markdown H1 is used as title
        only when no title was supplied in ``data``.
        """
        if not isinstance(content, str):
            raise VaultError("imported Markdown content must be a string")
        if data is None:
            metadata: dict[str, Any] = {}
        elif isinstance(data, dict):
            metadata = dict(data)
        else:
            raise VaultError("import metadata must be an object")
        if not str(metadata.get("title") or "").strip():
            title = self._markdown_title(content)
            if title:
                metadata["title"] = title
        if not str(metadata.get("title") or "").strip():
            raise VaultError(
                "imported Markdown requires a title or a level-one Markdown heading"
            )
        metadata.setdefault("kind", "document")
        dossier = self.create_dossier(metadata, content, expected_revision)
        return {"revision": self.load_index()["revision"], "dossier": dossier}

    def create_research(
        self, data: Any, expected_revision: int | None = None
    ) -> dict[str, Any]:
        return self._create_item("research", "q", "research", data, expected_revision)

    def update_research(
        self,
        research_id: str,
        fields: Any,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        return self._update_item("research", "research", research_id, fields, expected_revision)

    def delete_research(
        self, research_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        index, base = self._load_for_write(expected_revision)
        item = self._find_item(index["research"], research_id, "research")
        index["research"] = [entry for entry in index["research"] if entry is not item]
        for search in index.get("searches", []):
            search["researchIds"] = [
                reference
                for reference in search.get("researchIds", [])
                if reference != research_id
            ]
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "deleted": {"type": "research", "id": research_id},
        }

    def create_search(
        self,
        data: Any,
        expected_revision: int | None = None,
        *,
        allow_duplicate: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise VaultError("search data must be an object")
        if not isinstance(allow_duplicate, bool):
            raise VaultError("allowDuplicate must be a boolean")
        if self.hide_private:
            raise VaultError("search records are hidden by --hide-private")
        index, base = self._load_for_write(expected_revision)
        payload = dict(data)
        if not payload.get("id"):
            payload["id"] = self._generate_id(index, "searches", "w")
        if any(item.get("id") == payload["id"] for item in index.get("searches", [])):
            raise VaultError(f"search already exists: {payload['id']}")
        if not payload.get("performedAt"):
            payload["performedAt"] = utc_now()
        try:
            search = normalize_search(payload)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc
        duplicates = self._fresh_duplicate_searches(index, search)
        if duplicates and not allow_duplicate and not search.get("retryOf"):
            ids = ", ".join(str(item.get("id")) for item in duplicates)
            raise VaultError(
                f"fresh duplicate search exists: {ids}; set retryOf or allowDuplicate"
            )
        index.setdefault("searches", []).append(search)
        saved = self.save_index(index, expected_revision=base)
        item = self._find_item(saved["searches"], search["id"], "search")
        return {
            "revision": saved["revision"],
            "search": item,
            "duplicateIds": [str(match.get("id")) for match in duplicates],
        }

    def update_search(
        self,
        search_id: str,
        fields: Any,
        expected_revision: int | None = None,
        *,
        allow_duplicate: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(allow_duplicate, bool):
            raise VaultError("allowDuplicate must be a boolean")
        if self.hide_private:
            raise VaultError("search records are hidden by --hide-private")
        cleaned = self._update_fields(fields, "search")
        index, base = self._load_for_write(expected_revision)
        item = self._find_item(index.get("searches", []), search_id, "search")
        position = next(
            pos for pos, entry in enumerate(index["searches"]) if entry is item
        )
        candidate = dict(item)
        candidate.update(cleaned)
        try:
            search = normalize_search(candidate)
        except SchemaError as exc:
            raise VaultError(str(exc)) from exc
        duplicates = self._fresh_duplicate_searches(
            index, search, exclude_id=search_id
        )
        if duplicates and not allow_duplicate and not search.get("retryOf"):
            ids = ", ".join(str(match.get("id")) for match in duplicates)
            raise VaultError(
                f"fresh duplicate search exists: {ids}; set retryOf or allowDuplicate"
            )
        index["searches"][position] = search
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "search": self._find_item(saved["searches"], search_id, "search"),
            "duplicateIds": [str(match.get("id")) for match in duplicates],
        }

    def delete_search(
        self, search_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        if self.hide_private:
            raise VaultError("search records are hidden by --hide-private")
        index, base = self._load_for_write(expected_revision)
        item = self._find_item(index.get("searches", []), search_id, "search")
        index["searches"] = [entry for entry in index["searches"] if entry is not item]
        for other in index["searches"]:
            if other.get("retryOf") == search_id:
                other["retryOf"] = ""
        saved = self.save_index(index, expected_revision=base)
        return {
            "revision": saved["revision"],
            "deleted": {"type": "search", "id": search_id},
        }

    def update_dossier(
        self,
        dossier_id: str,
        *,
        fields: Any = None,
        content: str | None = None,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Update dossier metadata and/or Markdown content in one revision."""
        if fields is not None and not isinstance(fields, dict):
            raise VaultError("dossier fields must be an object")
        if content is not None and not isinstance(content, str):
            raise VaultError("dossier content must be a string")
        cleaned: dict[str, Any] | None = None
        if fields:
            cleaned = self._update_fields(
                fields,
                "dossier",
                ("id", "file", "contentHash", "sizeBytes", "content"),
            )
        elif fields is not None:
            cleaned = {}
        if not cleaned and content is None:
            raise VaultError("no dossier fields or content to update")
        if expected_revision is not None and not _is_int(expected_revision):
            raise VaultError("expectedRevision must be an integer")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            metadata = self._find_dossier(index, dossier_id)
            if not self._dossier_visible(metadata):
                raise VaultError(f"dossier not available: {dossier_id}")
            if self.hide_private and cleaned and cleaned.get("privacy") == "private":
                raise VaultError("private dossiers are hidden by --hide-private")
            path = self._dossier_path(metadata)
            previous_bytes: bytes | None = None
            file_changed = False
            try:
                if content is not None:
                    if not path.is_file():
                        raise VaultError(f"dossier file not found: {metadata['file']}")
                    try:
                        previous_bytes = path.read_bytes()
                    except OSError as exc:
                        raise VaultError(f"cannot read dossier file: {exc}") from exc
                    self._backup_dossier(path, dossier_id)
                    _atomic_write_text(path, content)
                    file_changed = True
                    metadata["contentHash"] = content_hash(content)
                    metadata["sizeBytes"] = content_size(content)
                if cleaned:
                    metadata.update(cleaned)
                now = utc_now()
                metadata["file"] = dossier_file(dossier_id)
                metadata["updatedAt"] = now
                index["revision"] = current_revision + 1
                index["meta"]["updatedAt"] = now
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                if file_changed and previous_bytes is not None:
                    try:
                        _atomic_write_bytes(path, previous_bytes)
                    except OSError:
                        pass
                raise
            return {"revision": index["revision"], "dossier": metadata}

    def delete_dossier(
        self, dossier_id: str, expected_revision: int | None = None
    ) -> dict[str, Any]:
        """Delete a dossier's Markdown file and metadata; a backup is kept."""
        if expected_revision is not None and not _is_int(expected_revision):
            raise VaultError("expectedRevision must be an integer")
        with self._lock():
            index = self.load_index()
            current_revision = index["revision"]
            base = (
                expected_revision
                if expected_revision is not None
                else current_revision
            )
            if base != current_revision:
                raise RevisionConflict(
                    f"index revision conflict: expected {base!r}, "
                    f"on disk {current_revision!r}"
                )
            metadata = self._find_dossier(index, dossier_id)
            if not self._dossier_visible(metadata):
                raise VaultError(f"dossier not available: {dossier_id}")
            path = self._dossier_path(metadata)
            if not path.is_file():
                raise VaultError(f"dossier file not found: {metadata['file']}")
            try:
                previous_bytes = path.read_bytes()
            except OSError as exc:
                raise VaultError(f"cannot read dossier file: {exc}") from exc
            attached_media = [
                item
                for item in index.get("media", [])
                if item.get("dossierId") == dossier_id
            ]
            prepared_media: list[tuple[Path, bytes, dict[str, Any]]] = []
            for item in attached_media:
                file_value = item.get("file", "")
                if not isinstance(file_value, str) or not file_value.startswith("media/"):
                    raise VaultError(f"invalid media file: {file_value!r}")
                media_path = self.root / file_value
                if media_path.is_symlink() or not media_path.is_file():
                    raise VaultError(f"media file not found: {file_value}")
                try:
                    media_bytes = media_path.read_bytes()
                except OSError as exc:
                    raise VaultError(f"cannot read media file: {exc}") from exc
                prepared_media.append((media_path, media_bytes, item))
            self._backup_dossier(path, dossier_id)
            media_backup_dir = self.backups_dir / "media"
            if prepared_media:
                media_backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            for media_path, _, item in prepared_media:
                destination = media_backup_dir / f"{item['id']}.{_timestamp()}{media_path.suffix}"
                try:
                    shutil.copy2(media_path, destination)
                    os.chmod(destination, 0o600)
                except OSError as exc:
                    raise VaultError(f"cannot create media backup: {exc}") from exc
                self._prune(media_backup_dir, f"{item['id']}.*", 5)
            try:
                path.unlink()
            except OSError as exc:
                raise VaultError(f"cannot delete dossier file: {exc}") from exc
            removed_media: list[Path] = []
            try:
                for media_path, _, _ in prepared_media:
                    media_path.unlink()
                    removed_media.append(media_path)
            except OSError as exc:
                for media_path, media_bytes, _ in prepared_media:
                    if media_path in removed_media:
                        try:
                            _atomic_write_bytes(media_path, media_bytes)
                        except OSError:
                            pass
                try:
                    _atomic_write_bytes(path, previous_bytes)
                except OSError:
                    pass
                raise VaultError(f"cannot delete media file: {exc}") from exc
            index["dossiers"] = [
                dossier for dossier in index["dossiers"] if dossier is not metadata
            ]
            index["media"] = [
                item
                for item in index.get("media", [])
                if item.get("dossierId") != dossier_id
            ]
            for item in index.get("research", []):
                item["dossierIds"] = [
                    dossier_ref
                    for dossier_ref in item.get("dossierIds", [])
                    if dossier_ref != dossier_id
                ]
            for item in index.get("searches", []):
                item["dossierIds"] = [
                    dossier_ref
                    for dossier_ref in item.get("dossierIds", [])
                    if dossier_ref != dossier_id
                ]
            index["revision"] = current_revision + 1
            index["meta"]["updatedAt"] = utc_now()
            try:
                self._validate_for_save(index)
                self._write_index_file(index)
            except Exception:
                try:
                    _atomic_write_bytes(path, previous_bytes)
                except OSError:
                    pass
                for media_path, media_bytes, _ in prepared_media:
                    try:
                        _atomic_write_bytes(media_path, media_bytes)
                    except OSError:
                        pass
                raise
            return {
                "revision": index["revision"],
                "deleted": {"type": "dossier", "id": dossier_id},
            }
