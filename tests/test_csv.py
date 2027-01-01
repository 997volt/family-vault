from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from family_vault.storage import Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class CsvImportTests(unittest.TestCase):
    def test_import_people_with_life_fields_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = (
                "id,displayName,sex,birthDate,birthYear,birthPlace,occupations,sources,notes\n"
                "p_three,Person C,F,about 1900,1900,Synthetic City,teacher;writer,s_one,Imported note\n"
                "p_four,Person D,U,,,,,s_missing,Bad source\n"
            )
            report = vault.import_csv("people", content)
            self.assertEqual(report["imported"], 1)
            self.assertEqual(report["ids"], ["p_three"])
            self.assertEqual(len(report["errors"]), 1)
            self.assertIn("line 3", report["errors"][0])
            person = next(item for item in vault.list_people() if item["id"] == "p_three")
            self.assertEqual(person["displayName"], "Person C")
            self.assertEqual(person["birth"]["date"]["year"], 1900)
            self.assertEqual(person["occupations"], ["teacher", "writer"])
            self.assertTrue(vault.validate()["ok"])

    def test_import_relationships_requires_known_people(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.create_person({"id": "p_three", "displayName": "Person C"})
            content = (
                "id,type,parent,child,qualifier,notes\n"
                "r_two,parent-child,p_one,p_three,unknown,Valid synthetic relationship\n"
                "r_three,parent-child,p_one,p_missing,unknown,Invalid reference\n"
                "r_four,unknown,p_one,p_two,,Invalid type\n"
            )
            report = vault.import_csv("relationships", content)
            self.assertEqual(report["imported"], 1)
            self.assertEqual(report["ids"], ["r_two"])
            self.assertEqual(len(report["errors"]), 2)
            self.assertTrue(vault.validate()["ok"])

    def test_import_sources_with_semicolon_delimiter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = (
                "id;title;author;url\n"
                "s_two;Synthetic source 2;Synthetic Author;https://example.test/two\n"
            )
            report = vault.import_csv("sources", content)
            self.assertEqual(report["imported"], 1)
            self.assertEqual(vault.list_sources()[-1]["title"], "Synthetic source 2")
            self.assertTrue(vault.validate()["ok"])

    def test_invalid_kind_and_empty_content_are_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.import_csv("events", "title\n")
            with self.assertRaises(VaultError):
                vault.import_csv("people", " ")


if __name__ == "__main__":
    unittest.main()
