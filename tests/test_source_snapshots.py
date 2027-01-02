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


class SourceSnapshotStorageTests(unittest.TestCase):
    def test_import_snapshot_sets_defaults_and_links_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source("s_one", {"url": "https://example.test/source"})
            created = vault.import_media_bytes(
                b"%PDF-1.4 synthetic snapshot",
                "snapshot.pdf",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "title": "Synthetic source snapshot",
                },
            )
            media = created["media"]
            self.assertEqual(media["role"], "source_snapshot")
            self.assertEqual(media["sourceId"], "s_one")
            self.assertEqual(media["captureMethod"], "manual_upload")
            self.assertTrue(media["capturedAt"].endswith("+00:00"))
            self.assertEqual(media["capturedUrl"], "https://example.test/source")
            self.assertEqual(media["kind"], "pdf")
            self.assertTrue((vault.root / media["file"]).is_file())
            self.assertTrue(vault.validate()["ok"], vault.validate())

    def test_multiple_snapshots_are_kept_with_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.import_media_bytes(
                b"first snapshot",
                "snapshot-1.txt",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "title": "First copy",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "capturedUrl": "https://example.test/old",
                    "captureMethod": "text_copy",
                    "captureNote": "First synthetic copy",
                },
            )
            second = vault.import_media_bytes(
                b"second snapshot",
                "snapshot-2.txt",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "title": "Second copy",
                    "capturedAt": "2027-02-01T10:00:00+00:00",
                    "capturedUrl": "https://example.test/new",
                    "captureMethod": "text_copy",
                    "captureNote": "Second synthetic copy",
                },
            )
            self.assertNotEqual(first["media"]["id"], second["media"]["id"])
            self.assertEqual(first["media"]["file"], "media/" + first["media"]["id"] + "/snapshot-1.txt")
            snapshots = [
                item for item in vault.list_media()
                if item.get("sourceId") == "s_one" and item.get("role") == "source_snapshot"
            ]
            self.assertEqual({item["id"] for item in snapshots}, {first["media"]["id"], second["media"]["id"]})
            self.assertEqual({item["capturedAt"] for item in snapshots}, {"2027-01-01T10:00:00+00:00", "2027-02-01T10:00:00+00:00"})
            self.assertTrue(vault.validate()["ok"])

    def test_snapshot_without_source_or_valid_metadata_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.import_media_bytes(
                    b"orphan snapshot",
                    "snapshot.txt",
                    {"role": "source_snapshot", "title": "Orphan"},
                )
            self.assertEqual(vault.list_media(), [])
            with self.assertRaises(VaultError):
                vault.import_media_bytes(
                    b"bad method",
                    "snapshot.txt",
                    {
                        "sourceId": "s_one",
                        "role": "source_snapshot",
                        "captureMethod": "scrape",
                    },
                )
            with self.assertRaises(VaultError):
                vault.import_media_bytes(
                    b"bad date",
                    "snapshot.txt",
                    {
                        "sourceId": "s_one",
                        "role": "source_snapshot",
                        "capturedAt": "yesterday",
                    },
                )
            self.assertEqual(vault.list_media(), [])

    def test_delete_source_removes_snapshots_with_backup_and_keeps_attachments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            attachment = vault.import_media_bytes(
                b"ordinary attachment",
                "attachment.txt",
                {"sourceId": "s_one", "title": "Ordinary attachment"},
            )["media"]
            snapshot = vault.import_media_bytes(
                b"snapshot bytes",
                "snapshot.txt",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "title": "Snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "text_copy",
                },
            )["media"]
            deleted = vault.delete_source("s_one")
            self.assertEqual(deleted["deleted"], {"type": "source", "id": "s_one"})
            self.assertEqual(deleted["removedMediaIds"], [snapshot["id"]])
            remaining_ids = {item["id"] for item in vault.list_media()}
            self.assertIn(attachment["id"], remaining_ids)
            self.assertNotIn(snapshot["id"], remaining_ids)
            self.assertFalse((vault.root / snapshot["file"]).exists())
            self.assertTrue((vault.root / attachment["file"]).is_file())
            self.assertEqual(vault.list_media()[0]["sourceId"], "")
            self.assertEqual(vault.list_media()[0]["role"], "attachment")
            backups = list((vault.root / "backups" / "media").glob(f"{snapshot['id']}.*"))
            self.assertEqual(len(backups), 1)
            self.assertTrue(vault.validate()["ok"], vault.validate())

    def test_source_link_status_can_be_updated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            updated = vault.update_source(
                "s_one", {"linkStatus": "dead", "linkCheckedAt": "2027-01-01"}
            )
            self.assertEqual(updated["source"]["linkStatus"], "dead")
            self.assertEqual(updated["source"]["linkCheckedAt"], "2027-01-01")
            self.assertTrue(vault.validate()["ok"])


if __name__ == "__main__":
    unittest.main()
