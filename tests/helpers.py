"""Synthetic test fixtures. No real personal data belongs here."""
from __future__ import annotations

import copy

from family_vault.schema import (
    content_hash,
    content_size,
    dossier_file,
    empty_index,
)

SAMPLE_CONTENT = "Synthetic dossier content.\n"


def sample_index(content: str = SAMPLE_CONTENT) -> dict:
    index = empty_index()
    index["meta"].update(
        {
            "title": "Synthetic vault",
            "description": "Fixture used by tests only.",
            "createdAt": "2000-01-01T00:00:00+00:00",
            "updatedAt": "2000-01-01T00:00:00+00:00",
        }
    )
    index["people"] = [
        {
            "id": "p_one",
            "displayName": "Person A",
            "altNames": [],
            "sex": "U",
            "birth": None,
            "death": None,
            "burial": None,
            "occupations": [],
            "notes": "Synthetic person A.",
            "sources": ["s_one"],
            "confidence": "unknown",
        },
        {
            "id": "p_two",
            "displayName": "Person B",
            "altNames": [],
            "sex": "U",
            "birth": None,
            "death": None,
            "burial": None,
            "occupations": [],
            "notes": "Synthetic person B.",
            "sources": [],
            "confidence": "unknown",
        },
    ]
    index["sources"] = [
        {
            "id": "s_one",
            "title": "Synthetic source",
            "author": "",
            "publication": "",
            "date": "",
            "url": "",
            "citation": "",
            "accessed": "",
            "notes": "",
        }
    ]
    index["relationships"] = [
        {
            "id": "r_one",
            "type": "parent-child",
            "parent": "p_one",
            "child": "p_two",
            "qualifier": "unknown",
            "confidence": "unknown",
            "notes": "",
            "sources": [],
        }
    ]
    index["events"] = [
        {
            "id": "e_one",
            "personId": "p_one",
            "type": "other",
            "date": None,
            "title": "Synthetic event",
            "description": "",
            "place": "",
            "sources": [],
            "confidence": "unknown",
        }
    ]
    index["dossiers"] = [
        {
            "id": "d_example",
            "kind": "biography",
            "title": "Example dossier",
            "subjectIds": ["p_one"],
            "file": dossier_file("d_example"),
            "sources": ["s_one"],
            "tags": [],
            "confidence": "unknown",
            "privacy": "private",
            "contentHash": content_hash(content),
            "sizeBytes": content_size(content),
            "createdAt": "2000-01-01T00:00:00+00:00",
            "updatedAt": "2000-01-01T00:00:00+00:00",
        }
    ]
    return index


def valid_index() -> dict:
    return copy.deepcopy(sample_index())
