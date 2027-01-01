from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from family_vault.storage import Vault

from tests.helpers import sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    return vault


class StructuredExportTests(unittest.TestCase):
    def test_csv_round_trip_people_relationships_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = make_sample_vault(root / "source")
            target = Vault.create(root / "target")
            csv_sources = source.export_csv("sources")
            csv_people = source.export_csv("people")
            csv_relationships = source.export_csv("relationships")
            self.assertIn("synthetic", csv_sources.lower())
            self.assertEqual(target.import_csv("sources", csv_sources)["imported"], 1)
            self.assertEqual(target.import_csv("people", csv_people)["imported"], 2)
            self.assertEqual(target.import_csv("relationships", csv_relationships)["imported"], 1)
            self.assertTrue(target.validate()["ok"])
            person = next(item for item in target.list_people() if item["id"] == "p_one")
            self.assertEqual(person["sources"], ["s_one"])
            self.assertEqual(person["notes"], "Synthetic person A.")
            self.assertEqual(target.list_relationships()[0]["type"], "parent-child")

    def test_gedcom_round_trip_people_and_family(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = make_sample_vault(root / "source")
            gedcom = source.export_gedcom()
            self.assertIn("0 @I1@ INDI", gedcom)
            self.assertIn("0 @F1@ FAM", gedcom)
            target = Vault.create(root / "target")
            report = target.import_gedcom(gedcom)
            self.assertEqual(report["imported"]["people"], 2)
            self.assertEqual(report["imported"]["relationships"], 1)
            self.assertTrue(target.validate()["ok"])


if __name__ == "__main__":
    unittest.main()
