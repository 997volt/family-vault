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


GEDCOM = """0 HEAD
1 GEDC
2 VERS 5.5.1
0 @I1@ INDI
1 NAME Jan /Kowalski/
1 SEX M
1 BIRT
2 DATE ABT 1900
2 PLAC Warszawa
1 DEAT
2 DATE 1980
1 NOTE Synthetic GEDCOM note
0 @I2@ INDI
1 NAME Anna /Nowak/
1 SEX F
0 @I3@ INDI
1 NAME Piotr /Kowalski/
1 SEX M
1 BIRT
2 DATE 1925
0 @F1@ FAM
1 HUSB @I1@
1 WIFE @I2@
1 CHIL @I3@
0 TRLR
"""


class GedcomImportTests(unittest.TestCase):
    def test_import_individuals_and_family(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            report = vault.import_gedcom(GEDCOM)
            self.assertEqual(report["imported"]["people"], 3)
            self.assertEqual(report["imported"]["relationships"], 3)
            self.assertEqual(report["skippedFamilies"], [])
            self.assertTrue(vault.validate()["ok"])
            person = next(item for item in vault.list_people() if item["displayName"] == "Jan Kowalski")
            self.assertEqual(person["sex"], "M")
            self.assertEqual(person["birth"]["date"]["year"], 1900)
            self.assertEqual(person["birth"]["date"]["qualifier"], "approx")
            self.assertEqual(person["birth"]["place"], "Warszawa")
            self.assertEqual(person["death"]["date"]["year"], 1980)
            self.assertIn("Synthetic GEDCOM note", person["notes"])

    def test_import_gedcom_reports_missing_children(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = (
                "0 @I1@ INDI\n1 NAME Jan /Kowalski/\n1 SEX M\n"
                "0 @F1@ FAM\n1 HUSB @I1@\n1 CHIL @I_MISSING@\n0 TRLR\n"
            )
            report = vault.import_gedcom(content)
            self.assertEqual(report["imported"]["people"], 1)
            self.assertEqual(report["skippedFamilies"], ["@F1@"])

    def test_empty_gedcom_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.import_gedcom("   ")


if __name__ == "__main__":
    unittest.main()
