from __future__ import annotations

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
