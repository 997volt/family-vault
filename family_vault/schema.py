"""Schema constants and normalization for Family Vault.

The on-disk format is ``family-vault/2``: a JSON index plus separate Markdown
dossiers under ``dossiers/``. Normalization fills defaults and preserves
unknown fields; semantic validation lives in :mod:`family_vault.validation`.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

SCHEMA = "family-vault/2"
LEGACY_SCHEMA = "family-vault/1"
VERSION = "0.1.0"

CONFIDENCE = frozenset({"confirmed", "probable", "hypothesis", "unknown"})
SEX = frozenset({"M", "F", "X", "U"})
PARENT_QUALIFIER = frozenset({"biological", "adoptive", "step", "foster", "unknown"})
SPOUSE_STATUS = frozenset({"married", "partner", "divorced", "widowed", "unknown"})
DATE_QUALIFIER = frozenset({"exact", "approx", "before", "after", "unknown"})
EVENT_TYPES = frozenset({
    "residence",
    "education",
    "military",
    "occupation",
    "transport",
    "migration",
    "other",
})
DOSSIER_KINDS = frozenset({"biography", "research", "document", "interview", "other"})
MEDIA_KINDS = frozenset({"image", "pdf", "audio", "video", "other"})
RESEARCH_STATUS = frozenset({"open", "in_progress", "resolved", "rejected"})
SEARCH_OUTCOMES = frozenset({"found", "no_match", "partial", "blocked", "error"})
SEARCH_SCOPES = frozenset({"person", "family", "place", "collection"})
SEARCH_PERFORMED_BY = frozenset({"user", "agent", "unknown"})
MEDIA_ROLES = frozenset({"attachment", "source_snapshot"})
CAPTURE_METHODS = frozenset(
    {"browser_pdf", "browser_screenshot", "text_copy", "html_save", "manual_upload", "other"}
)
LINK_STATUSES = frozenset({"unknown", "alive", "dead", "changed"})
LINK_REVIEW_MAX_AGE_DAYS = 365
PRIVACY = frozenset({"private", "family", "public"})

ID_PATTERNS = {
    "person": re.compile(r"^p_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "relationship": re.compile(r"^r_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "event": re.compile(r"^e_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "source": re.compile(r"^s_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "dossier": re.compile(r"^d_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "media": re.compile(r"^m_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "research": re.compile(r"^q_[A-Za-z0-9][A-Za-z0-9_-]*$"),
    "search": re.compile(r"^w_[A-Za-z0-9][A-Za-z0-9_-]*$"),
}
HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
TOP_LEVEL_LISTS = (
    "people",
    "relationships",
    "events",
    "sources",
    "dossiers",
    "media",
    "research",
    "searches",
)
META_FIELDS = ("title", "description", "createdAt", "updatedAt")


class SchemaError(ValueError):
    """Raised when the JSON cannot be interpreted as a Family Vault index."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def content_size(text: str) -> int:
    return len(text.encode("utf-8"))


def dossier_file(dossier_id: str) -> str:
    return f"dossiers/{dossier_id}.md"


def empty_index() -> dict[str, Any]:
    now = utc_now()
    return {
        "schema": SCHEMA,
        "revision": 0,
        "meta": {
            "title": "",
            "description": "",
            "createdAt": now,
            "updatedAt": now,
        },
        "people": [],
        "relationships": [],
        "events": [],
        "sources": [],
        "dossiers": [],
        "media": [],
        "research": [],
        "searches": [],
    }


def _string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, list):
        return [str(item) for item in value]
    raise SchemaError("expected a list of strings")


def normalize_date(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = {"text": value}
    if not isinstance(value, dict):
        raise SchemaError("date must be an object or a string")
    out = copy.deepcopy(value)
    out["text"] = str(out.get("text") or "")
    for field in ("year", "month", "day"):
        if out.get(field) in (None, ""):
            out[field] = None
    out["qualifier"] = out.get("qualifier") or "unknown"
    if (
        not out["text"]
        and out.get("year") is None
        and out.get("month") is None
        and out.get("day") is None
    ):
        return None
    return out


def normalize_event(value: Any) -> dict[str, Any] | None:
    """Normalize a birth/death/burial event; return None when empty."""
    if value is None:
        return None
    if isinstance(value, str):
        value = {"date": value}
    if not isinstance(value, dict):
        raise SchemaError("event must be an object")
    out = copy.deepcopy(value)
    out["date"] = normalize_date(out.get("date"))
    out["place"] = str(out.get("place") or "")
    out["note"] = str(out.get("note") or "")
    if out["date"] is None and not out["place"] and not out["note"]:
        return None
    return out


def normalize_event_record(value: Any) -> dict[str, Any]:
    """Normalize a top-level timeline event. Unlike birth/death, an event may
    have no date or place as long as it has an id/personId/type."""
    if not isinstance(value, dict):
        raise SchemaError("event record must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["personId"] = str(out.get("personId") or "")
    out["type"] = out.get("type") or "other"
    out["date"] = normalize_date(out.get("date"))
    for field in ("title", "description", "place"):
        out[field] = str(out.get(field) or "")
    out["sources"] = _string_list(out.get("sources"))
    out["confidence"] = out.get("confidence") or "unknown"
    return out


def normalize_person(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("person must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["displayName"] = str(out.get("displayName") or "")
    out["altNames"] = _string_list(out.get("altNames"))
    out["sex"] = out.get("sex") or "U"
    out["birth"] = normalize_event(out.get("birth"))
    out["death"] = normalize_event(out.get("death"))
    out["burial"] = normalize_event(out.get("burial"))
    out["occupations"] = _string_list(out.get("occupations"))
    out["notes"] = str(out.get("notes") or "")
    out["sources"] = _string_list(out.get("sources"))
    out["confidence"] = out.get("confidence") or "unknown"
    return out


def normalize_relationship(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("relationship must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["type"] = out.get("type")
    out["confidence"] = out.get("confidence") or "unknown"
    out["notes"] = str(out.get("notes") or "")
    out["sources"] = _string_list(out.get("sources"))
    if out["type"] == "parent-child":
        out["parent"] = str(out.get("parent") or "")
        out["child"] = str(out.get("child") or "")
        out["qualifier"] = out.get("qualifier") or "unknown"
    elif out["type"] == "spouse":
        out["personA"] = str(out.get("personA") or "")
        out["personB"] = str(out.get("personB") or "")
        out["status"] = out.get("status") or "unknown"
    return out


def normalize_source(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("source must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    for field in (
        "title",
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
    ):
        out[field] = str(out.get(field) or "")
    out["linkStatus"] = out.get("linkStatus") or "unknown"
    out["linkCheckedAt"] = str(out.get("linkCheckedAt") or "")
    interval = out.get("reviewIntervalDays")
    if interval in (None, ""):
        out["reviewIntervalDays"] = 0
    elif isinstance(interval, str) and re.fullmatch(r"\d+", interval.strip()):
        out["reviewIntervalDays"] = int(interval.strip())
    else:
        out["reviewIntervalDays"] = interval
    return out


def normalize_dossier(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("dossier must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["kind"] = out.get("kind") or "other"
    out["title"] = str(out.get("title") or "")
    out["subjectIds"] = _string_list(out.get("subjectIds"))
    out["file"] = str(out.get("file") or "")
    out["sources"] = _string_list(out.get("sources"))
    out["tags"] = _string_list(out.get("tags"))
    out["confidence"] = out.get("confidence") or "unknown"
    out["privacy"] = out.get("privacy") or "private"
    out["contentHash"] = str(out.get("contentHash") or "")
    size = out.get("sizeBytes")
    out["sizeBytes"] = 0 if size is None else size
    out["createdAt"] = str(out.get("createdAt") or "")
    out["updatedAt"] = str(out.get("updatedAt") or "")
    return out


def normalize_media(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("media must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["dossierId"] = str(out.get("dossierId") or "")
    out["personId"] = str(out.get("personId") or "")
    out["sourceId"] = str(out.get("sourceId") or "")
    out["title"] = str(out.get("title") or "")
    out["file"] = str(out.get("file") or "")
    out["kind"] = out.get("kind") or "other"
    out["description"] = str(out.get("description") or "")
    out["privacy"] = out.get("privacy") or "private"
    out["role"] = out.get("role") or "attachment"
    for field in ("capturedAt", "capturedUrl", "captureMethod", "captureNote", "extractedText"):
        out[field] = str(out.get(field) or "")
    out["contentType"] = str(out.get("contentType") or "")
    out["contentHash"] = str(out.get("contentHash") or "")
    size = out.get("sizeBytes")
    out["sizeBytes"] = 0 if size is None else size
    out["createdAt"] = str(out.get("createdAt") or "")
    out["updatedAt"] = str(out.get("updatedAt") or "")
    return out


def normalize_research(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("research must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["subjectIds"] = _string_list(out.get("subjectIds"))
    out["question"] = str(out.get("question") or "")
    out["hypothesis"] = str(out.get("hypothesis") or "")
    out["status"] = out.get("status") or "open"
    out["notes"] = str(out.get("notes") or "")
    out["sources"] = _string_list(out.get("sources"))
    out["dossierIds"] = _string_list(out.get("dossierIds"))
    out["confidence"] = out.get("confidence") or "unknown"
    out["createdAt"] = str(out.get("createdAt") or "")
    out["updatedAt"] = str(out.get("updatedAt") or "")
    return out


def fold_search_text(value: Any) -> str:
    """Normalize search text: lowercase, fold Polish diacritics, collapse spaces."""
    text = unicodedata.normalize("NFD", str(value or "").lower())
    text = text.replace("ł", "l")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(text.split())


def _search_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        items = value.split(",")
    elif isinstance(value, list):
        items = [str(item) for item in value]
    else:
        raise SchemaError("expected a list of strings")
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        cleaned = item.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result


def _canonical_filter_value(value: Any) -> Any:
    if isinstance(value, str):
        return fold_search_text(value)
    if isinstance(value, list):
        return [_canonical_filter_value(item) for item in value]
    if isinstance(value, dict):
        return {
            str(key): _canonical_filter_value(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    return value


def _canonical_search_payload(search: dict[str, Any]) -> dict[str, Any]:
    query = search.get("query")
    if not isinstance(query, dict):
        query = {}
    names = sorted(
        {
            fold_search_text(item)
            for item in _search_string_list(query.get("names"))
            if fold_search_text(item)
        }
    )
    places = sorted(
        {
            fold_search_text(item)
            for item in _search_string_list(query.get("places"))
            if fold_search_text(item)
        }
    )
    filters = query.get("filters")
    if not isinstance(filters, dict):
        filters = {}
    return {
        "v": 1,
        "provider": fold_search_text(search.get("provider")),
        "collection": fold_search_text(search.get("collection")),
        "raw": fold_search_text(query.get("raw")),
        "names": names,
        "places": places,
        "dateFrom": query.get("dateFrom"),
        "dateTo": query.get("dateTo"),
        "filters": _canonical_filter_value(filters),
    }


def compute_search_key(search: dict[str, Any]) -> str:
    """Deterministic SHA-256 key for the canonical search parameters."""
    payload = _canonical_search_payload(search)
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def normalize_search(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError("search must be an object")
    out = copy.deepcopy(value)
    out["id"] = str(out.get("id") or "")
    out["provider"] = fold_search_text(out.get("provider"))
    out["collection"] = fold_search_text(out.get("collection"))
    out["scope"] = out.get("scope") or "person"
    for field in ("subjectIds", "researchIds", "sourceIds", "dossierIds"):
        out[field] = _search_string_list(out.get(field))
    query_value = out.get("query")
    if query_value is None:
        query_value = {}
    if not isinstance(query_value, dict):
        raise SchemaError("search query must be an object")
    query = copy.deepcopy(query_value)
    query["raw"] = str(query.get("raw") or "")
    query["names"] = _search_string_list(query.get("names"))
    query["places"] = _search_string_list(query.get("places"))
    for field in ("dateFrom", "dateTo"):
        value_for_field = query.get(field)
        if value_for_field in (None, ""):
            query[field] = None
        elif isinstance(value_for_field, str) and re.fullmatch(
            r"-?\d+", value_for_field.strip()
        ):
            query[field] = int(value_for_field.strip())
        else:
            query[field] = value_for_field
    filters = query.get("filters")
    if filters is None:
        filters = {}
    if not isinstance(filters, dict):
        raise SchemaError("search query.filters must be an object")
    try:
        json.dumps(filters, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise SchemaError("search query.filters must be JSON-serializable") from exc
    query["filters"] = copy.deepcopy(filters)
    out["query"] = query
    for field in (
        "performedAt",
        "performedBy",
        "outcome",
        "blockedReason",
        "resultSummary",
        "coverageNote",
        "reviewAfter",
        "retryOf",
        "notes",
    ):
        out[field] = str(out.get(field) or "")
    if not out["performedBy"]:
        out["performedBy"] = "unknown"
    out["queryKey"] = compute_search_key(out)
    return out


def normalize_index(raw: Any) -> dict[str, Any]:
    """Return a normalized deep copy of a version-2 index.

    Structural errors raise :class:`SchemaError`; semantic errors (missing
    display names, invalid references, bad dates, etc.) are reported by
    :func:`family_vault.validation.validate_index`.
    """
    if not isinstance(raw, dict):
        raise SchemaError("index must be an object")
    if raw.get("schema") != SCHEMA:
        raise SchemaError(
            f"unsupported schema {raw.get('schema')!r}; expected {SCHEMA!r}"
        )
    out = copy.deepcopy(raw)
    out["schema"] = SCHEMA
    revision = out.get("revision", 0)
    out["revision"] = 0 if revision is None else revision
    meta = out.get("meta")
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        raise SchemaError("meta must be an object")
    for field in META_FIELDS:
        meta.setdefault(field, "")
        if meta[field] is None:
            meta[field] = ""
    out["meta"] = meta
    normalizers = {
        "people": normalize_person,
        "relationships": normalize_relationship,
        "events": normalize_event_record,
        "sources": normalize_source,
        "dossiers": normalize_dossier,
        "media": normalize_media,
        "research": normalize_research,
        "searches": normalize_search,
    }
    for key, normalizer in normalizers.items():
        value = out.get(key)
        if value is None:
            out[key] = []
        elif not isinstance(value, list):
            raise SchemaError(f"{key} must be a list")
        else:
            out[key] = [normalizer(item) for item in value]
    return out
