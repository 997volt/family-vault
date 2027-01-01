from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from family_vault.archive import export_vault_zip, import_vault_zip
from family_vault.storage import RevisionConflict, Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class MediaTests(unittest.TestCase):
    def test_import_media_creates_file_and_validates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            source = root / "scan.png"
            payload = b"\x89PNG\r\n\x1a\nSYNTHETIC"
            source.write_bytes(payload)
            result = vault.import_media(
                source,
                {"dossierId": "d_example", "title": "Synthetic scan", "kind": "image"},
            )
            media = result["media"]
            self.assertEqual(media["kind"], "image")
            self.assertEqual(media["dossierId"], "d_example")
            self.assertEqual(media["sizeBytes"], len(payload))
            self.assertTrue((vault.root / media["file"]).is_file())
            self.assertTrue(vault.validate()["ok"])
            self.assertEqual(vault.list_media()[0]["id"], media["id"])

    def test_import_media_bytes_and_revision_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            created = vault.import_media_bytes(
                b"binary payload", "note.bin", expected_revision=base
            )
            self.assertEqual(created["media"]["kind"], "other")
            vault.update_person("p_one", {"notes": "changed"})
            with self.assertRaises(RevisionConflict):
                vault.import_media_bytes(
                    b"stale", "stale.bin", expected_revision=base
                )
            self.assertEqual(len(vault.list_media()), 1)

    def test_delete_media_removes_file_and_keeps_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(b"media body", "scan.pdf", {"kind": "pdf"})
            media_id = created["media"]["id"]
            deleted = vault.delete_media(media_id)
            self.assertEqual(deleted["deleted"], {"type": "media", "id": media_id})
            self.assertFalse((vault.root / created["media"]["file"]).exists())
            self.assertTrue((vault.root / "backups" / "media").is_dir())
            self.assertTrue(vault.validate()["ok"])

    def test_media_zip_round_trip_preserves_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            created = vault.import_media_bytes(
                b"\x89PNG\r\n\x1a\nSYNTHETIC",
                "scan.png",
                {"kind": "image", "dossierId": "d_example", "title": "Scan"},
            )
            archive = root / "vault.zip"
            exported = export_vault_zip(vault, archive)
            self.assertEqual(exported["files"], 3)
            imported = import_vault_zip(archive, root / "imported")
            self.assertEqual(imported["counts"]["media"], 1)
            restored = Vault(root / "imported")
            self.assertTrue(restored.validate()["ok"])
            self.assertEqual(restored.list_media()[0]["id"], created["media"]["id"])
            self.assertTrue((restored.root / created["media"]["file"]).is_file())

    def test_delete_dossier_removes_attached_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(
                b"scan body", "scan.png", {"kind": "image", "dossierId": "d_example"}
            )
            media_id = created["media"]["id"]
            vault.delete_dossier("d_example")
            self.assertEqual(vault.list_media(), [])
            self.assertFalse((vault.root / created["media"]["file"]).exists())
            self.assertTrue(vault.validate()["ok"])

    def test_missing_media_file_is_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(b"media body", "scan.png", {"kind": "image"})
            (vault.root / created["media"]["file"]).unlink()
            report = vault.validate()
            self.assertFalse(report["ok"])
            self.assertTrue(any("missing media file" in error for error in report["errors"]))

    def test_import_media_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.import_media(Path(tmp) / "missing.png")


if __name__ == "__main__":
    unittest.main()
