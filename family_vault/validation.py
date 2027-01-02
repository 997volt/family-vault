"""Semantic and on-disk validation for Family Vault indexes."""
from __future__ import annotations

import datetime as _datetime
import hashlib
import re
from pathlib import Path
from typing import Any

from .schema import (
    CONFIDENCE,
    DATE_QUALIFIER,
    DOSSIER_KINDS,
    EVENT_TYPES,
    HASH_RE,
    ID_PATTERNS,
    LINK_STATUSES,
    MEDIA_KINDS,
    MEDIA_ROLES,
    CAPTURE_METHODS,
    PARENT_QUALIFIER,
    PRIVACY,
    RESEARCH_STATUS,
    SEARCH_OUTCOMES,
    SEARCH_PERFORMED_BY,
    SEARCH_SCOPES,
    SEX,
    SPOUSE_STATUS,
    SCHEMA,
    compute_search_key,
    content_hash,
    dossier_file,
)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_string(value: Any, label: str, errors: list[str], *, required: bool = False) -> None:
    if not isinstance(value, str):
        errors.append(f"{label}: expected a string")
    elif required and not value.strip():
        errors.append(f"{label}: must not be empty")


def _check_string_list(value: Any, label: str, errors: list[str]) -> None:
    if not isinstance(value, list):
        errors.append(f"{label}: expected a list of strings")
        return
    for index, item in enumerate(value):
        if not isinstance(item, str):
            errors.append(f"{label}[{index}]: expected a string")


def _check_enum(value: Any, allowed: frozenset[str], label: str, errors: list[str]) -> None:
    if value not in allowed:
        errors.append(f"{label}: expected one of {sorted(allowed)}")


def _check_id(
    value: Any,
    kind: str,
    label: str,
    seen: set[str],
    errors: list[str],
) -> None:
    if not isinstance(value, str) or not ID_PATTERNS[kind].match(value):
        errors.append(f"{label}: invalid {kind} id {value!r}")
        return
    if value in seen:
        errors.append(f"{label}: duplicate id {value!r}")
    seen.add(value)


def _check_sources(
    item: dict[str, Any],
    label: str,
    source_ids: set[str],
    errors: list[str],
) -> None:
    sources = item.get("sources")
    if not isinstance(sources, list):
        errors.append(f"{label}: sources must be a list")
        return
    for index, source_id in enumerate(sources):
        if not isinstance(source_id, str):
            errors.append(f"{label}.sources[{index}]: expected a string")
        elif source_id not in source_ids:
            errors.append(f"{label}: unknown source {source_id!r}")


_MONTH_WORDS = {
    "stycznia": 1,
    "styczeń": 1,
    "lutego": 2,
    "luty": 2,
    "marca": 3,
    "marzec": 3,
    "kwietnia": 4,
    "kwiecień": 4,
    "maja": 5,
    "maj": 5,
    "czerwca": 6,
    "czerwiec": 6,
    "lipca": 7,
    "lipiec": 7,
    "sierpnia": 8,
    "sierpień": 8,
    "września": 9,
    "wrzesień": 9,
    "października": 10,
    "październik": 10,
    "listopada": 11,
    "listopad": 11,
    "grudnia": 12,
    "grudzień": 12,
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sept": 9,
    "sep": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}
_MONTH_PATTERN = "|".join(sorted((re.escape(word) for word in _MONTH_WORDS), key=len, reverse=True))
_TEXT_DATE_RE = re.compile(
    rf"(?:^|[^0-9])(\d{{1,2}})\s+({_MONTH_PATTERN})(?:\s+(\d{{1,4}}))?(?![0-9])",
    re.IGNORECASE,
)
_ISO_DATE_RE = re.compile(r"(?:^|[^0-9])(\d{4})-(\d{1,2})-(\d{1,2})(?![0-9])")
_YEAR_RE = re.compile(r"\b(1\d{3}|2\d{3})\b")


def _parse_date_text(value: Any) -> tuple[int | None, int | None, int | None]:
    text = str(value or "")
    if not text.strip():
        return (None, None, None)
    match = _TEXT_DATE_RE.search(text)
    if match:
        day = int(match.group(1))
        month = _MONTH_WORDS[match.group(2).lower()]
        year = int(match.group(3)) if match.group(3) else None
        return (year, month, day)
    match = _ISO_DATE_RE.search(text)
    if match:
        return (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    match = _YEAR_RE.search(text)
    if match:
        return (int(match.group(1)), None, None)
    return (None, None, None)


def _date_year(value: Any) -> int | None:
    if not isinstance(value, dict):
        return None
    year = value.get("year")
    if _is_int(year):
        return year
    return _parse_date_text(value.get("text"))[0]


def _date_year_bounds(value: Any) -> tuple[int | None, int | None] | None:
    year = _date_year(value)
    if year is None:
        return None
    qualifier = value.get("qualifier")
    if qualifier == "before":
        return (None, year - 1)
    if qualifier == "after":
        return (year + 1, None)
    return (year, year)


def _check_life_chronology(person: dict[str, Any], label: str, errors: list[str]) -> None:
    birth = person.get("birth")
    death = person.get("death")
    if not isinstance(birth, dict) or not isinstance(birth.get("date"), dict):
        return
    if not isinstance(death, dict) or not isinstance(death.get("date"), dict):
        return
    birth_bounds = _date_year_bounds(birth["date"])
    death_bounds = _date_year_bounds(death["date"])
    if not birth_bounds or not death_bounds:
        return
    birth_min, _ = birth_bounds
    _, death_max = death_bounds
    if birth_min is not None and death_max is not None and birth_min > death_max:
        errors.append(f"{label}: death date must not precede birth date")


def _check_date(value: Any, label: str, errors: list[str]) -> None:
    if value is None:
        return
    if not isinstance(value, dict):
        errors.append(f"{label}: expected an object")
        return
    text = value.get("text")
    if not isinstance(text, str):
        errors.append(f"{label}.text: expected a string")
    qualifier = value.get("qualifier")
    if qualifier not in DATE_QUALIFIER:
        errors.append(f"{label}.qualifier: expected one of {sorted(DATE_QUALIFIER)}")
    year = value.get("year")
    month = value.get("month")
    day = value.get("day")
    valid_types = True
    for field, field_value in (("year", year), ("month", month), ("day", day)):
        if field_value is None:
            continue
        if not _is_int(field_value):
            errors.append(f"{label}.{field}: expected an integer or null")
            valid_types = False
    if not valid_types:
        return
    if year is None and (month is not None or day is not None):
        errors.append(f"{label}: month/day require a year")
    if day is not None and month is None:
        errors.append(f"{label}: day requires a month")
    if year is not None and not 1 <= year <= 2200:
        errors.append(f"{label}.year: expected 1..2200")
    if month is not None and not 1 <= month <= 12:
        errors.append(f"{label}.month: expected 1..12")
    if day is not None and not 1 <= day <= 31:
        errors.append(f"{label}.day: expected 1..31")
    if year is not None and month is not None and day is not None and 1 <= year <= 2200:
        try:
            _datetime.date(year, month, day)
        except ValueError:
            errors.append(f"{label}: invalid calendar date")
    if isinstance(text, str) and month is None and day is None:
        parsed_year, parsed_month, parsed_day = _parse_date_text(text)
        if parsed_month is not None:
            text_year = year if year is not None else parsed_year
            if text_year is None:
                errors.append(f"{label}: month/day require a year")
            elif not 1 <= text_year <= 2200:
                errors.append(f"{label}.year: expected 1..2200")
            else:
                try:
                    _datetime.date(text_year, parsed_month, parsed_day)
                except ValueError:
                    errors.append(f"{label}: invalid calendar date")
    if not text and year is None and month is None and day is None:
        errors.append(f"{label}: empty date object")


def _check_life_event(value: Any, label: str, errors: list[str]) -> None:
    if value is None:
        return
    if not isinstance(value, dict):
        errors.append(f"{label}: expected an object or null")
        return
    _check_date(value.get("date"), f"{label}.date", errors)
    _check_string(value.get("place"), f"{label}.place", errors)
    _check_string(value.get("note"), f"{label}.note", errors)


def _check_event_record(value: Any, label: str, errors: list[str]) -> None:
    _check_string(value.get("personId"), f"{label}.personId", errors, required=True)
    _check_enum(value.get("type"), EVENT_TYPES, f"{label}.type", errors)
    _check_date(value.get("date"), f"{label}.date", errors)
    for field in ("title", "description", "place"):
        _check_string(value.get(field), f"{label}.{field}", errors)
    _check_enum(value.get("confidence"), CONFIDENCE, f"{label}.confidence", errors)


def _check_review_date(value: Any, label: str, errors: list[str]) -> None:
    if not isinstance(value, str):
        errors.append(f"{label}: expected a string")
        return
    if not value:
        return
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        errors.append(f"{label}: expected YYYY-MM-DD")
        return
    try:
        _datetime.date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label}: invalid calendar date")


def _check_search(
    item: dict[str, Any],
    label: str,
    person_ids: set[str],
    source_ids: set[str],
    dossier_ids: set[str],
    research_ids: set[str],
    search_ids: set[str],
    errors: list[str],
) -> None:
    _check_string(item.get("provider"), f"{label}.provider", errors, required=True)
    _check_string(item.get("collection"), f"{label}.collection", errors)
    _check_enum(item.get("scope"), SEARCH_SCOPES, f"{label}.scope", errors)
    _check_string(item.get("performedAt"), f"{label}.performedAt", errors, required=True)
    _check_enum(
        item.get("performedBy"), SEARCH_PERFORMED_BY, f"{label}.performedBy", errors
    )
    _check_enum(item.get("outcome"), SEARCH_OUTCOMES, f"{label}.outcome", errors)
    for field in (
        "blockedReason",
        "resultSummary",
        "coverageNote",
        "reviewAfter",
        "retryOf",
        "notes",
    ):
        _check_string(item.get(field), f"{label}.{field}", errors)
    _check_review_date(item.get("reviewAfter"), f"{label}.reviewAfter", errors)
    for field, allowed, kind in (
        ("subjectIds", person_ids, "person"),
        ("sourceIds", source_ids, "source"),
        ("dossierIds", dossier_ids, "dossier"),
        ("researchIds", research_ids, "research"),
    ):
        values = item.get(field)
        if not isinstance(values, list):
            errors.append(f"{label}.{field}: expected a list of strings")
            continue
        for value in values:
            if not isinstance(value, str):
                errors.append(f"{label}.{field}: expected strings")
            elif value not in allowed:
                errors.append(f"{label}: unknown {kind} {value!r}")
    retry_of = item.get("retryOf", "")
    if isinstance(retry_of, str) and retry_of:
        if retry_of == item.get("id"):
            errors.append(f"{label}.retryOf: a search cannot retry itself")
        elif retry_of not in search_ids:
            errors.append(f"{label}.retryOf: unknown search {retry_of!r}")
    query = item.get("query")
    if not isinstance(query, dict):
        errors.append(f"{label}.query: expected an object")
    else:
        _check_string(query.get("raw"), f"{label}.query.raw", errors)
        _check_string_list(query.get("names"), f"{label}.query.names", errors)
        _check_string_list(query.get("places"), f"{label}.query.places", errors)
        for field in ("dateFrom", "dateTo"):
            value_for_field = query.get(field)
            if value_for_field is not None and not _is_int(value_for_field):
                errors.append(f"{label}.query.{field}: expected an integer or null")
        date_from = query.get("dateFrom")
        date_to = query.get("dateTo")
        if _is_int(date_from) and _is_int(date_to) and date_from > date_to:
            errors.append(f"{label}.query: dateFrom must not exceed dateTo")
        if not isinstance(query.get("filters"), dict):
            errors.append(f"{label}.query.filters: expected an object")
    query_key = item.get("queryKey")
    if not isinstance(query_key, str) or not HASH_RE.match(query_key):
        errors.append(f"{label}.queryKey: expected sha256:<64 hex characters>")
    elif query_key != compute_search_key(item):
        errors.append(f"{label}.queryKey: does not match canonical query")


def _check_files(
    dossiers: list[dict[str, Any]],
    vault_root: Path,
    errors: list[str],
    warnings: list[str],
) -> None:
    if not vault_root.exists():
        errors.append(f"vault root does not exist: {vault_root}")
        return
    dossiers_dir = vault_root / "dossiers"
    if dossiers_dir.is_symlink():
        errors.append("dossiers directory must not be a symlink")
        return
    if not dossiers_dir.exists():
        errors.append("dossiers directory is missing")
        return
    if not dossiers_dir.is_dir():
        errors.append("dossiers path is not a directory")
        return
    base = dossiers_dir.resolve()
    referenced: set[str] = set()
    for dossier in dossiers:
        dossier_id = dossier.get("id")
        file_value = dossier.get("file")
        if not isinstance(dossier_id, str) or not isinstance(file_value, str):
            continue
        if file_value != dossier_file(dossier_id):
            continue
        referenced.add(file_value)
        path = vault_root / file_value
        if path.is_symlink():
            errors.append(f"{dossier_id}: dossier file must not be a symlink")
            continue
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(base):
                errors.append(f"{dossier_id}: dossier file escapes dossiers/")
                continue
        except OSError as exc:
            errors.append(f"{dossier_id}: cannot resolve dossier file: {exc}")
            continue
        if not path.is_file():
            errors.append(f"{dossier_id}: missing dossier file {file_value}")
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            errors.append(f"{dossier_id}: cannot read dossier file: {exc}")
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{dossier_id}: dossier file is not valid UTF-8")
            continue
        if dossier.get("sizeBytes") != len(data):
            warnings.append(f"{dossier_id}: sizeBytes does not match file size")
        if dossier.get("contentHash") != content_hash(text):
            warnings.append(f"{dossier_id}: contentHash does not match file content")
    for path in sorted(dossiers_dir.glob("*.md")):
        relative = path.relative_to(vault_root).as_posix()
        if relative not in referenced:
            warnings.append(f"orphan dossier file: {relative}")


def _check_iso_timestamp(value: Any, label: str, errors: list[str]) -> None:
    if not isinstance(value, str):
        errors.append(f"{label}: expected a string")
        return
    if not value.strip():
        return
    text = value.strip().replace("Z", "+00:00")
    try:
        _datetime.datetime.fromisoformat(text)
        return
    except ValueError:
        pass
    try:
        _datetime.date.fromisoformat(text)
    except ValueError:
        errors.append(f"{label}: expected ISO date or timestamp")


def _check_media_record(
    media: dict[str, Any],
    label: str,
    person_ids: set[str],
    source_ids: set[str],
    dossier_ids: set[str],
    errors: list[str],
) -> None:
    _check_string(media.get("title"), f"{label}.title", errors, required=True)
    _check_enum(media.get("kind"), MEDIA_KINDS, f"{label}.kind", errors)
    _check_string(media.get("description"), f"{label}.description", errors)
    _check_enum(media.get("privacy"), PRIVACY, f"{label}.privacy", errors)
    _check_enum(media.get("role"), MEDIA_ROLES, f"{label}.role", errors)
    for field in ("capturedUrl", "captureNote", "extractedText"):
        _check_string(media.get(field), f"{label}.{field}", errors)
    _check_string(media.get("capturedAt"), f"{label}.capturedAt", errors)
    _check_iso_timestamp(media.get("capturedAt"), f"{label}.capturedAt", errors)
    capture_method = media.get("captureMethod")
    _check_string(capture_method, f"{label}.captureMethod", errors)
    if isinstance(capture_method, str) and capture_method:
        _check_enum(capture_method, CAPTURE_METHODS, f"{label}.captureMethod", errors)
    if media.get("role") == "source_snapshot":
        if not media.get("sourceId"):
            errors.append(f"{label}.sourceId: a source snapshot requires a source")
        if not str(media.get("capturedAt") or "").strip():
            errors.append(f"{label}.capturedAt: a source snapshot requires capture date")
        if not str(capture_method or "").strip():
            errors.append(f"{label}.captureMethod: a source snapshot requires capture method")
    for field, allowed in (
        ("dossierId", dossier_ids),
        ("personId", person_ids),
        ("sourceId", source_ids),
    ):
        value = media.get(field, "")
        if value not in ("", None) and value not in allowed:
            errors.append(f"{label}.{field}: unknown reference {value!r}")
    file_value = media.get("file")
    _check_string(file_value, f"{label}.file", errors, required=True)
    if isinstance(file_value, str):
        parts = file_value.split("/")
        if (
            len(parts) != 3
            or parts[0] != "media"
            or parts[1] != media.get("id")
            or not parts[2]
            or parts[2] in (".", "..")
            or "\\" in file_value
        ):
            errors.append(
                f"{label}.file: expected media/<id>/<filename>"
            )
    content_hash_value = media.get("contentHash")
    if not isinstance(content_hash_value, str) or not HASH_RE.match(content_hash_value):
        errors.append(f"{label}.contentHash: expected sha256:<64 hex characters>")
    size = media.get("sizeBytes")
    if not _is_int(size) or size < 0:
        errors.append(f"{label}.sizeBytes: expected a non-negative integer")
    _check_string(media.get("contentType"), f"{label}.contentType", errors)
    _check_string(media.get("createdAt"), f"{label}.createdAt", errors)
    _check_string(media.get("updatedAt"), f"{label}.updatedAt", errors)


def _check_media_files(
    media: list[dict[str, Any]],
    vault_root: Path,
    errors: list[str],
    warnings: list[str],
) -> None:
    media_dir = vault_root / "media"
    if media_dir.is_symlink():
        errors.append("media directory must not be a symlink")
        return
    if media_dir.exists() and not media_dir.is_dir():
        errors.append("media path is not a directory")
        return
    referenced: set[str] = set()
    for item in media:
        file_value = item.get("file")
        if not isinstance(file_value, str):
            continue
        parts = file_value.split("/")
        if len(parts) != 3 or parts[0] != "media":
            continue
        referenced.add(file_value)
        path = vault_root / file_value
        if path.is_symlink():
            errors.append(f"{item.get('id')}: media file must not be a symlink")
            continue
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(media_dir.resolve()):
                errors.append(f"{item.get('id')}: media file escapes media/")
                continue
        except OSError as exc:
            errors.append(f"{item.get('id')}: cannot resolve media file: {exc}")
            continue
        if not path.is_file():
            errors.append(f"{item.get('id')}: missing media file {file_value}")
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            errors.append(f"{item.get('id')}: cannot read media file: {exc}")
            continue
        if item.get("sizeBytes") != len(data):
            warnings.append(f"{item.get('id')}: sizeBytes does not match media file")
        digest = "sha256:" + hashlib.sha256(data).hexdigest()
        if item.get("contentHash") != digest:
            warnings.append(f"{item.get('id')}: contentHash does not match media file")
    if media_dir.exists() and media_dir.is_dir():
        try:
            files = sorted(media_dir.rglob("*"))
        except OSError:
            files = []
        for path in files:
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(vault_root).as_posix()
            if relative not in referenced:
                warnings.append(f"orphan media file: {relative}")


def validate_index(
    index: dict[str, Any],
    vault_root: str | Path | None = None,
) -> dict[str, Any]:
    """Validate a version-2 index.

    Returns ``{"ok": bool, "errors": [...], "warnings": [...]}``. Errors block
    writes; warnings highlight recoverable drift (orphan files, stale hashes).
    """
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(index, dict):
        return {
            "ok": False,
            "errors": ["index must be an object"],
            "warnings": [],
        }
    if index.get("schema") != SCHEMA:
        errors.append(f"schema: expected {SCHEMA!r}")
    revision = index.get("revision")
    if not _is_int(revision) or revision < 0:
        errors.append("revision: expected a non-negative integer")
    meta = index.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta: expected an object")
    else:
        for field in ("title", "description", "createdAt", "updatedAt"):
            if not isinstance(meta.get(field), str):
                errors.append(f"meta.{field}: expected a string")

    collections: dict[str, list[Any]] = {}
    for key in (
        "people",
        "relationships",
        "events",
        "sources",
        "dossiers",
        "media",
        "research",
        "searches",
    ):
        value = index.get(key)
        if not isinstance(value, list):
            errors.append(f"{key}: expected a list")
            collections[key] = []
        else:
            collections[key] = value

    people = [item for item in collections["people"] if isinstance(item, dict)]
    sources = [item for item in collections["sources"] if isinstance(item, dict)]
    relationships = [item for item in collections["relationships"] if isinstance(item, dict)]
    events = [item for item in collections["events"] if isinstance(item, dict)]
    dossiers = [item for item in collections["dossiers"] if isinstance(item, dict)]
    media = [item for item in collections["media"] if isinstance(item, dict)]
    research = [item for item in collections["research"] if isinstance(item, dict)]
    searches = [item for item in collections["searches"] if isinstance(item, dict)]
    for key, collection in (
        ("people", collections["people"]),
        ("relationships", collections["relationships"]),
        ("events", collections["events"]),
        ("sources", collections["sources"]),
        ("dossiers", collections["dossiers"]),
        ("media", collections["media"]),
        ("research", collections["research"]),
        ("searches", collections["searches"]),
    ):
        for position, item in enumerate(collection):
            if not isinstance(item, dict):
                errors.append(f"{key}[{position}]: expected an object")

    pids: set[str] = set()
    sids: set[str] = set()
    rids: set[str] = set()
    eids: set[str] = set()
    dids: set[str] = set()
    mids: set[str] = set()
    qids: set[str] = set()
    wids: set[str] = set()
    for item in people:
        _check_id(item.get("id"), "person", "person", pids, errors)
    for item in relationships:
        _check_id(item.get("id"), "relationship", "relationship", rids, errors)
    for item in events:
        _check_id(item.get("id"), "event", "event", eids, errors)
    for item in sources:
        _check_id(item.get("id"), "source", "source", sids, errors)
    for item in dossiers:
        _check_id(item.get("id"), "dossier", "dossier", dids, errors)
    for item in media:
        _check_id(item.get("id"), "media", "media", mids, errors)
    for item in research:
        _check_id(item.get("id"), "research", "research", qids, errors)
    for item in searches:
        _check_id(item.get("id"), "search", "search", wids, errors)

    for source in sources:
        label = f"source {source.get('id')}"
        _check_string(source.get("title"), f"{label}.title", errors, required=True)
        for field in (
            "author",
            "publication",
            "date",
            "url",
            "citation",
            "accessed",
            "notes",
            "provider",
            "externalId",
            "canonicalUrl",
            "sourceType",
            "linkCheckedAt",
        ):
            _check_string(source.get(field), f"{label}.{field}", errors)
        _check_enum(source.get("linkStatus"), LINK_STATUSES, f"{label}.linkStatus", errors)
        _check_review_date(source.get("linkCheckedAt"), f"{label}.linkCheckedAt", errors)
        review_interval = source.get("reviewIntervalDays")
        if not _is_int(review_interval) or not 0 <= review_interval <= 3650:
            errors.append(
                f"{label}.reviewIntervalDays: expected an integer from 0 to 3650"
            )

    for person in people:
        label = f"person {person.get('id')}"
        _check_string(person.get("displayName"), f"{label}.displayName", errors, required=True)
        _check_string_list(person.get("altNames"), f"{label}.altNames", errors)
        _check_enum(person.get("sex"), SEX, f"{label}.sex", errors)
        _check_enum(person.get("confidence"), CONFIDENCE, f"{label}.confidence", errors)
        for field in ("birth", "death", "burial"):
            _check_life_event(person.get(field), f"{label}.{field}", errors)
        _check_life_chronology(person, label, errors)
        _check_string_list(person.get("occupations"), f"{label}.occupations", errors)
        _check_string(person.get("notes"), f"{label}.notes", errors)
        _check_sources(person, label, sids, errors)

    parent_pairs: set[tuple[str, str]] = set()
    spouse_pairs: set[tuple[str, str]] = set()
    for relationship in relationships:
        label = f"relationship {relationship.get('id')}"
        kind = relationship.get("type")
        _check_enum(relationship.get("confidence"), CONFIDENCE, f"{label}.confidence", errors)
        _check_string(relationship.get("notes"), f"{label}.notes", errors)
        _check_sources(relationship, label, sids, errors)
        if kind == "parent-child":
            parent = relationship.get("parent")
            child = relationship.get("child")
            if parent not in pids:
                errors.append(f"{label}: unknown parent {parent!r}")
            if child not in pids:
                errors.append(f"{label}: unknown child {child!r}")
            if parent == child:
                errors.append(f"{label}: a person cannot be their own parent")
            _check_enum(
                relationship.get("qualifier"),
                PARENT_QUALIFIER,
                f"{label}.qualifier",
                errors,
            )
            pair = (str(parent), str(child))
            if pair in parent_pairs:
                errors.append(f"{label}: duplicate parent-child relationship")
            parent_pairs.add(pair)
        elif kind == "spouse":
            person_a = relationship.get("personA")
            person_b = relationship.get("personB")
            if person_a not in pids:
                errors.append(f"{label}: unknown personA {person_a!r}")
            if person_b not in pids:
                errors.append(f"{label}: unknown personB {person_b!r}")
            if person_a == person_b:
                errors.append(f"{label}: a person cannot be their own spouse")
            _check_enum(relationship.get("status"), SPOUSE_STATUS, f"{label}.status", errors)
            pair = tuple(sorted((str(person_a), str(person_b))))
            if pair in spouse_pairs:
                errors.append(f"{label}: duplicate spouse relationship")
            spouse_pairs.add(pair)
        else:
            errors.append(f"{label}.type: expected 'parent-child' or 'spouse'")

    adjacency: dict[str, list[str]] = {}
    for relationship in relationships:
        if relationship.get("type") != "parent-child":
            continue
        parent = relationship.get("parent")
        child = relationship.get("child")
        if parent in pids and child in pids:
            adjacency.setdefault(parent, []).append(child)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(person_id: str) -> None:
        if person_id in visited:
            return
        visiting.add(person_id)
        for child in adjacency.get(person_id, []):
            if child in visiting:
                errors.append(f"parent-child cycle involving {child!r}")
                continue
            if child not in visited:
                visit(child)
        visiting.discard(person_id)
        visited.add(person_id)

    for person_id in pids:
        if person_id not in visited:
            visit(person_id)

    for event in events:
        label = f"event {event.get('id')}"
        _check_event_record(event, label, errors)
        person_id = event.get("personId")
        if person_id not in pids:
            errors.append(f"{label}: unknown person {person_id!r}")
        _check_sources(event, label, sids, errors)

    for dossier in dossiers:
        label = f"dossier {dossier.get('id')}"
        _check_enum(dossier.get("kind"), DOSSIER_KINDS, f"{label}.kind", errors)
        _check_string(dossier.get("title"), f"{label}.title", errors, required=True)
        _check_string_list(dossier.get("subjectIds"), f"{label}.subjectIds", errors)
        for subject_id in dossier.get("subjectIds", []):
            if isinstance(subject_id, str) and subject_id not in pids:
                errors.append(f"{label}: unknown subject {subject_id!r}")
        file_value = dossier.get("file")
        _check_string(file_value, f"{label}.file", errors, required=True)
        if isinstance(file_value, str) and isinstance(dossier.get("id"), str):
            if file_value != dossier_file(dossier["id"]):
                errors.append(f"{label}.file: expected {dossier_file(dossier['id'])!r}")
        _check_sources(dossier, label, sids, errors)
        _check_string_list(dossier.get("tags"), f"{label}.tags", errors)
        _check_enum(dossier.get("confidence"), CONFIDENCE, f"{label}.confidence", errors)
        _check_enum(dossier.get("privacy"), PRIVACY, f"{label}.privacy", errors)
        if "content" in dossier:
            errors.append(f"{label}: inline content is not allowed in variant B")
        content_hash_value = dossier.get("contentHash")
        if not isinstance(content_hash_value, str) or not HASH_RE.match(content_hash_value):
            errors.append(f"{label}.contentHash: expected sha256:<64 hex characters>")
        size = dossier.get("sizeBytes")
        if not _is_int(size) or size < 0:
            errors.append(f"{label}.sizeBytes: expected a non-negative integer")
        _check_string(dossier.get("createdAt"), f"{label}.createdAt", errors)
        _check_string(dossier.get("updatedAt"), f"{label}.updatedAt", errors)

    for item in research:
        label = f"research {item.get('id')}"
        _check_string(item.get("question"), f"{label}.question", errors, required=True)
        _check_enum(item.get("status"), RESEARCH_STATUS, f"{label}.status", errors)
        _check_string(item.get("hypothesis"), f"{label}.hypothesis", errors)
        _check_string(item.get("notes"), f"{label}.notes", errors)
        _check_enum(item.get("confidence"), CONFIDENCE, f"{label}.confidence", errors)
        _check_sources(item, label, sids, errors)
        for field, allowed, kind in (
            ("subjectIds", pids, "person"),
            ("dossierIds", dids, "dossier"),
        ):
            values = item.get(field)
            if not isinstance(values, list):
                errors.append(f"{label}.{field}: expected a list of strings")
                continue
            for value in values:
                if not isinstance(value, str):
                    errors.append(f"{label}.{field}: expected strings")
                elif value not in allowed:
                    errors.append(f"{label}: unknown {kind} {value!r}")
        _check_string(item.get("createdAt"), f"{label}.createdAt", errors)
        _check_string(item.get("updatedAt"), f"{label}.updatedAt", errors)

    for item in searches:
        label = f"search {item.get('id')}"
        _check_search(item, label, pids, sids, dids, qids, wids, errors)

    for item in media:
        label = f"media {item.get('id')}"
        _check_media_record(item, label, pids, sids, dids, errors)

    if vault_root is not None:
        root = Path(vault_root)
        _check_files(dossiers, root, errors, warnings)
        _check_media_files(media, root, errors, warnings)

    return {"ok": not errors, "errors": errors, "warnings": warnings}
