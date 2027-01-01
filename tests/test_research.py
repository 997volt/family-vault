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


class ResearchTests(unittest.TestCase):
    def test_research_crud_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.create_research(
                {
                    "question": "Where did the family live?",
                    "hypothesis": "Synthetic hypothesis",
                    "status": "open",
                    "subjectIds": ["p_one"],
                    "sources": ["s_one"],
                    "dossierIds": ["d_example"],
                }
            )
            research_id = created["research"]["id"]
            self.assertEqual(created["research"]["question"], "Where did the family live?")
            updated = vault.update_research(
                research_id,
                {"status": "resolved", "notes": "Synthetic note"},
                expected_revision=created["revision"],
            )
            self.assertEqual(updated["research"]["status"], "resolved")
            self.assertTrue(vault.validate()["ok"])
            deleted = vault.delete_research(research_id)
            self.assertEqual(deleted["deleted"], {"type": "research", "id": research_id})
            self.assertEqual(vault.list_research(), [])

    def test_research_missing_question_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.create_research({"hypothesis": "No question"})

    def test_delete_person_dossier_source_cleans_research_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.create_research(
                {
                    "question": "References",
                    "subjectIds": ["p_one"],
                    "sources": ["s_one"],
                    "dossierIds": ["d_example"],
                }
            )
            research_id = created["research"]["id"]
            vault.delete_person("p_one")
            item = vault.list_research()[0]
            self.assertEqual(item["subjectIds"], [])
            vault.delete_source("s_one")
            item = vault.list_research()[0]
            self.assertEqual(item["sources"], [])
            vault.delete_dossier("d_example")
            self.assertEqual(vault.list_research()[0]["id"], research_id)
            self.assertEqual(vault.list_research()[0]["dossierIds"], [])

    def test_archive_report_counts_research(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            vault.create_research({"question": "Archived question"})
            from family_vault.archive import export_vault_zip, import_vault_zip

            archive = root / "vault.zip"
            export_vault_zip(vault, archive)
            report = import_vault_zip(archive, root / "imported")
            self.assertEqual(report["counts"]["research"], 1)
            self.assertTrue(Vault(root / "imported").validate()["ok"])


if __name__ == "__main__":
    unittest.main()
