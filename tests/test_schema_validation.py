from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from family_vault.schema import SCHEMA, SchemaError, normalize_index
from family_vault.validation import validate_index

from tests.helpers import SAMPLE_CONTENT, sample_index


class SchemaValidationTests(unittest.TestCase):
    def test_valid_index_passes(self) -> None:
        report = validate_index(normalize_index(sample_index()))
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["errors"], [])

    def test_normalize_fills_optional_defaults(self) -> None:
        raw = {
            "schema": SCHEMA,
            "people": [{"id": "p_one", "displayName": "Person A"}],
        }
        result = normalize_index(raw)
        self.assertEqual(result["revision"], 0)
        self.assertEqual(result["events"], [])
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["dossiers"], [])
        self.assertEqual(result["people"][0]["altNames"], [])
        self.assertEqual(result["people"][0]["sex"], "U")
        self.assertEqual(result["people"][0]["confidence"], "unknown")

    def test_missing_schema_is_a_schema_error(self) -> None:
        with self.assertRaises(SchemaError):
            normalize_index({"people": []})

    def test_unknown_schema_is_a_schema_error(self) -> None:
        with self.assertRaises(SchemaError):
            normalize_index({"schema": "family-vault/999"})

    def test_duplicate_person_id_is_error(self) -> None:
        index = sample_index()
        index["people"].append(copy.deepcopy(index["people"][0]))
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("duplicate id" in error for error in report["errors"]))

    def test_missing_display_name_is_error(self) -> None:
        index = sample_index()
        index["people"][0]["displayName"] = "   "
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("displayName" in error for error in report["errors"]))

    def test_unknown_source_reference_is_error(self) -> None:
        index = sample_index()
        index["people"][0]["sources"] = ["s_missing"]
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("unknown source" in error for error in report["errors"]))

    def test_parent_child_cycle_is_error(self) -> None:
        index = sample_index()
        index["relationships"].append(
            {
                "id": "r_two",
                "type": "parent-child",
                "parent": "p_two",
                "child": "p_one",
                "qualifier": "unknown",
                "confidence": "unknown",
                "notes": "",
                "sources": [],
            }
        )
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("cycle" in error for error in report["errors"]))

    def test_invalid_calendar_date_is_error(self) -> None:
        index = sample_index()
        index["people"][0]["birth"] = {
            "date": {"text": "", "year": 2000, "month": 2, "day": 30, "qualifier": "exact"},
            "place": "",
            "note": "",
        }
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("calendar date" in error for error in report["errors"]))

    def test_invalid_textual_calendar_date_is_error(self) -> None:
        index = sample_index()
        index["people"][0]["birth"] = {
            "date": {"text": "31 lutego 2020", "year": 2020, "qualifier": "exact"},
            "place": "",
            "note": "",
        }
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("calendar date" in error for error in report["errors"]))

    def test_death_before_birth_is_error(self) -> None:
        index = sample_index()
        index["people"][0]["birth"] = {
            "date": {"text": "", "year": 2000, "qualifier": "exact"},
            "place": "",
            "note": "",
        }
        index["people"][0]["death"] = {
            "date": {"text": "", "year": 1990, "qualifier": "exact"},
            "place": "",
            "note": "",
        }
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("death date must not precede birth date" in error for error in report["errors"]))

    def test_valid_polish_textual_date_passes(self) -> None:
        index = sample_index()
        index["people"][0]["birth"] = {
            "date": {"text": "29 lutego 2020", "year": 2020, "qualifier": "exact"},
            "place": "",
            "note": "",
        }
        report = validate_index(normalize_index(index))
        self.assertTrue(report["ok"], report)

    def test_month_without_year_is_error(self) -> None:
        index = sample_index()
        index["events"][0]["date"] = {
            "text": "",
            "year": None,
            "month": 2,
            "day": None,
            "qualifier": "unknown",
        }
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("require a year" in error for error in report["errors"]))

    def test_inline_dossier_content_is_error(self) -> None:
        index = sample_index()
        index["dossiers"][0]["content"] = "must live in a file"
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("inline content" in error for error in report["errors"]))

    def test_bad_dossier_hash_is_error(self) -> None:
        index = sample_index()
        index["dossiers"][0]["contentHash"] = "not-a-hash"
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("contentHash" in error for error in report["errors"]))

    def test_missing_dossier_file_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dossiers").mkdir()
            report = validate_index(normalize_index(sample_index()), root)
            self.assertFalse(report["ok"])
            self.assertTrue(any("missing dossier file" in error for error in report["errors"]))

    def test_hash_mismatch_is_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dossiers").mkdir()
            (root / "dossiers" / "d_example.md").write_text("changed content\n", encoding="utf-8")
            report = validate_index(normalize_index(sample_index()), root)
            self.assertTrue(report["ok"], report)
            self.assertTrue(any("contentHash" in warning for warning in report["warnings"]))

    def test_orphan_dossier_is_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dossiers").mkdir()
            (root / "dossiers" / "d_example.md").write_text(SAMPLE_CONTENT, encoding="utf-8")
            (root / "dossiers" / "d_orphan.md").write_text("orphan\n", encoding="utf-8")
            report = validate_index(normalize_index(sample_index()), root)
            self.assertTrue(report["ok"], report)
            self.assertTrue(any("orphan" in warning for warning in report["warnings"]))

    def test_dossier_path_must_be_canonical(self) -> None:
        index = sample_index()
        index["dossiers"][0]["file"] = "../outside.md"
        report = validate_index(normalize_index(index))
        self.assertFalse(report["ok"])
        self.assertTrue(any("expected 'dossiers/d_example.md'" in error for error in report["errors"]))


if __name__ == "__main__":
    unittest.main()
