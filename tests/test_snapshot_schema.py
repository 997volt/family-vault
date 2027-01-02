from __future__ import annotations

import unittest

from family_vault.schema import normalize_index, normalize_media, normalize_source
from family_vault.validation import validate_index

from tests.helpers import sample_index


def snapshot_media(**overrides):
    media = {
        "id": "m_snapshot",
        "dossierId": "",
        "personId": "",
        "sourceId": "s_one",
        "title": "Synthetic snapshot",
        "file": "media/m_snapshot/snapshot.pdf",
        "kind": "pdf",
        "description": "",
        "privacy": "private",
        "role": "source_snapshot",
        "capturedAt": "2027-01-01T12:00:00+00:00",
        "capturedUrl": "https://example.test/source",
        "captureMethod": "browser_pdf",
        "captureNote": "Synthetic capture note",
        "contentType": "application/pdf",
        "contentHash": "sha256:" + "a" * 64,
        "sizeBytes": 1234,
        "createdAt": "2027-01-01T12:00:00+00:00",
        "updatedAt": "2027-01-01T12:00:00+00:00",
    }
    media.update(overrides)
    return media


class SnapshotSchemaTests(unittest.TestCase):
    def test_media_defaults_are_regular_attachments(self) -> None:
        result = normalize_media({"title": "Attachment", "file": "media/m_x/a.txt"})
        self.assertEqual(result["role"], "attachment")
        self.assertEqual(result["capturedAt"], "")
        self.assertEqual(result["capturedUrl"], "")
        self.assertEqual(result["captureMethod"], "")
        self.assertEqual(result["captureNote"], "")
        self.assertEqual(result["extractedText"], "")

    def test_source_defaults_include_link_status(self) -> None:
        result = normalize_source({"title": "Synthetic source"})
        self.assertEqual(result["linkStatus"], "unknown")
        self.assertEqual(result["linkCheckedAt"], "")
        self.assertEqual(result["reviewIntervalDays"], 0)

    def test_valid_source_snapshot_passes_validation(self) -> None:
        index = normalize_index(sample_index())
        index["media"].append(normalize_media(snapshot_media()))
        report = validate_index(index)
        self.assertTrue(report["ok"], report)

    def test_snapshot_requires_source_date_and_capture_method(self) -> None:
        index = normalize_index(sample_index())
        bad = normalize_media(
            snapshot_media(sourceId="", capturedAt="", captureMethod="")
        )
        index["media"].append(bad)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        for fragment in ("requires a source", "requires capture date", "requires capture method"):
            self.assertIn(fragment, joined)

    def test_snapshot_enums_and_timestamp_are_validated(self) -> None:
        index = normalize_index(sample_index())
        bad = normalize_media(
            snapshot_media(
                role="other_role",
                captureMethod="scrape_everything",
                capturedAt="yesterday",
            )
        )
        index["media"].append(bad)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        self.assertIn("role", joined)
        self.assertIn("captureMethod", joined)
        self.assertIn("capturedAt", joined)

    def test_source_link_status_and_date_are_validated(self) -> None:
        index = normalize_index(sample_index())
        index["sources"][0]["linkStatus"] = "dead"
        index["sources"][0]["linkCheckedAt"] = "2027-01-01"
        report = validate_index(index)
        self.assertTrue(report["ok"], report)
        index["sources"][0]["linkStatus"] = "maybe"
        index["sources"][0]["linkCheckedAt"] = "last week"
        report = validate_index(index)
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        self.assertIn("linkStatus", joined)
        self.assertIn("linkCheckedAt", joined)
        index["sources"][0]["linkStatus"] = "unknown"
        index["sources"][0]["linkCheckedAt"] = ""
        index["sources"][0]["reviewIntervalDays"] = 99999
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertIn("reviewIntervalDays", "\n".join(report["errors"]))


if __name__ == "__main__":
    unittest.main()
