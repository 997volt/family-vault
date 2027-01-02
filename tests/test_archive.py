from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from family_vault.archive import export_vault_zip, import_vault_zip
from family_vault.storage import Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class ArchiveTests(unittest.TestCase):
    def test_zip_round_trip_preserves_index_and_dossiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            archive = root / "vault.zip"
            exported = export_vault_zip(vault, archive)
            self.assertTrue(archive.is_file())
            self.assertEqual(exported["revision"], vault.load_index()["revision"])
            imported = import_vault_zip(archive, root / "imported")
            self.assertEqual(imported["counts"]["people"], 2)
            self.assertEqual(imported["counts"]["dossiers"], 1)
            restored = Vault(root / "imported")
            self.assertEqual(restored.load_index()["revision"], vault.load_index()["revision"])
            self.assertEqual(restored.get_dossier("d_example")["content"], SAMPLE_CONTENT)
            self.assertTrue(restored.validate()["ok"])

    def test_privacy_filter_omits_private_dossiers_and_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            vault.update_dossier("d_example", fields={"privacy": "private"})
            media = vault.import_media_bytes(
                b"media body", "scan.png", {"kind": "image", "dossierId": "d_example"}
            )
            public_zip = root / "public.zip"
            exported = export_vault_zip(vault, public_zip, privacy="public")
            self.assertEqual(exported["omitted"]["dossiers"], ["d_example"])
            self.assertEqual(exported["omitted"]["media"], [media["media"]["id"]])
            with zipfile.ZipFile(public_zip) as archive:
                index = json.loads(archive.read("family-vault.json"))
                self.assertEqual(index["dossiers"], [])
                self.assertEqual(index["media"], [])
                self.assertNotIn("dossiers/d_example.md", archive.namelist())
            imported = import_vault_zip(public_zip, root / "public-vault")
            self.assertEqual(imported["counts"]["dossiers"], 0)

    def test_family_privacy_includes_family_but_not_private(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            vault.update_dossier("d_example", fields={"privacy": "family"})
            archive = root / "family.zip"
            exported = export_vault_zip(vault, archive, privacy="family")
            self.assertEqual(exported["omitted"]["dossiers"], [])
            with zipfile.ZipFile(archive) as handle:
                index = json.loads(handle.read("family-vault.json"))
                self.assertEqual(len(index["dossiers"]), 1)

    def test_search_ledger_is_private_in_public_exports_and_round_trips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            created = vault.create_search(
                {
                    "provider": "synthetic-index",
                    "subjectIds": ["p_one"],
                    "query": {"raw": "Synthetic query", "names": ["Synthetic"]},
                    "performedBy": "agent",
                    "outcome": "no_match",
                    "resultSummary": "Synthetic result summary",
                    "coverageNote": "Synthetic coverage note",
                    "notes": "Synthetic search note",
                }
            )
            search_id = created["search"]["id"]
            private_zip = root / "private.zip"
            private_export = export_vault_zip(vault, private_zip, privacy="private")
            self.assertEqual(private_export["omitted"]["searches"], [])
            with zipfile.ZipFile(private_zip) as handle:
                private_index = json.loads(handle.read("family-vault.json"))
            self.assertEqual([item["id"] for item in private_index["searches"]], [search_id])
            imported = import_vault_zip(private_zip, root / "imported")
            self.assertEqual(imported["counts"]["searches"], 1)

            public_zip = root / "public.zip"
            public_export = export_vault_zip(vault, public_zip, privacy="public")
            self.assertEqual(public_export["omitted"]["searches"], [search_id])
            with zipfile.ZipFile(public_zip) as handle:
                public_index = json.loads(handle.read("family-vault.json"))
            self.assertEqual(public_index["searches"], [])

            redacted_zip = root / "redacted.zip"
            export_vault_zip(vault, redacted_zip, privacy="private", redact="notes")
            with zipfile.ZipFile(redacted_zip) as handle:
                redacted_index = json.loads(handle.read("family-vault.json"))
            redacted = redacted_index["searches"][0]
            self.assertEqual(redacted["notes"], "")
            self.assertEqual(redacted["resultSummary"], "")
            self.assertEqual(redacted["coverageNote"], "")
            self.assertEqual(vault.get_search(search_id)["notes"], "Synthetic search note")

    def test_redaction_clears_selected_fields_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            source = vault.load_index()["sources"][0]
            source["url"] = "https://example.test/source"
            source["citation"] = "Synthetic citation"
            source["notes"] = "Synthetic note"
            index = vault.load_index()
            index["sources"][0] = source
            vault.save_index(index)
            archive = root / "redacted.zip"
            export_vault_zip(vault, archive, redact="notes,urls,citations")
            with zipfile.ZipFile(archive) as handle:
                exported_index = json.loads(handle.read("family-vault.json"))
            self.assertEqual(exported_index["sources"][0]["notes"], "")
            self.assertEqual(exported_index["sources"][0]["url"], "")
            self.assertEqual(exported_index["sources"][0]["citation"], "")
            self.assertEqual(vault.load_index()["sources"][0]["notes"], "Synthetic note")

    def test_invalid_privacy_or_redaction_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                export_vault_zip(vault, Path(tmp) / "a.zip", privacy="secret")
            with self.assertRaises(VaultError):
                export_vault_zip(vault, Path(tmp) / "b.zip", redact="unknown")

    def test_export_inside_vault_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                export_vault_zip(vault, vault.root / "backup.zip")

    def test_import_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "bad.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("family-vault.json", "{}")
                handle.writestr("../evil.md", "not allowed")
            with self.assertRaises(VaultError):
                import_vault_zip(archive, root / "imported")
            self.assertFalse((root / "imported").exists())

    def test_import_refuses_non_empty_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            archive = root / "vault.zip"
            export_vault_zip(vault, archive)
            destination = root / "existing"
            destination.mkdir()
            (destination / "keep.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(VaultError):
                import_vault_zip(archive, destination)
            self.assertTrue((destination / "keep.txt").is_file())

    def test_import_rejects_unsupported_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "bad.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("family-vault.json", "{}")
                handle.writestr("outside.md", "not allowed")
            with self.assertRaises(VaultError):
                import_vault_zip(archive, root / "imported")
            self.assertFalse((root / "imported").exists())

    def test_import_accepts_empty_existing_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            archive = root / "vault.zip"
            export_vault_zip(vault, archive)
            destination = root / "empty"
            destination.mkdir()
            result = import_vault_zip(archive, destination)
            self.assertTrue(result["ok"])
            self.assertTrue((destination / "family-vault.json").is_file())


if __name__ == "__main__":
    unittest.main()
