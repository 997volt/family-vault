from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from family_vault.schema import content_hash, content_size, dossier_file
from family_vault.storage import RevisionConflict, ValidationError, Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    metadata = sample_index()["dossiers"][0]
    vault.create_dossier(metadata, SAMPLE_CONTENT)
    return vault


class StorageTests(unittest.TestCase):
    def test_create_empty_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = Vault.create(root)
            self.assertTrue((root / "family-vault.json").is_file())
            self.assertTrue((root / "dossiers").is_dir())
            self.assertTrue((root / "backups").is_dir())
            index = vault.load_index()
            self.assertEqual(index["revision"], 0)
            self.assertTrue(vault.validate()["ok"])
            self.assertEqual(vault.get_info()["counts"]["people"], 0)

    def test_create_refuses_non_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "unrelated.txt").write_text("keep me", encoding="utf-8")
            with self.assertRaises(VaultError):
                Vault.create(root)

    def test_save_index_increments_revision_and_backs_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = Vault.create(root)
            index = sample_index()
            index["dossiers"] = []
            saved = vault.save_index(index, expected_revision=0)
            self.assertEqual(saved["revision"], 1)
            self.assertEqual(vault.load_index()["revision"], 1)
            self.assertEqual(len(list((root / "backups").glob("family-vault.json.*.bak"))), 1)
            self.assertTrue(vault.validate()["ok"])

    def test_stale_revision_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            stale = vault.load_index()
            current = vault.load_index()
            current["meta"]["title"] = "changed"
            vault.save_index(current, expected_revision=stale["revision"])
            with self.assertRaises(RevisionConflict):
                vault.save_index(stale, expected_revision=stale["revision"])

    def test_create_dossier_writes_markdown_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = make_sample_vault(root)
            metadata = {
                "id": "d_second",
                "kind": "research",
                "title": "Second example",
            }
            created = vault.create_dossier(metadata, "Second body\n")
            self.assertEqual(created["file"], dossier_file("d_second"))
            self.assertEqual(created["contentHash"], content_hash("Second body\n"))
            self.assertEqual(created["sizeBytes"], content_size("Second body\n"))
            self.assertEqual(
                (root / "dossiers" / "d_second.md").read_text(encoding="utf-8"),
                "Second body\n",
            )
            loaded = vault.get_dossier("d_second")
            self.assertEqual(loaded["content"], "Second body\n")
            self.assertTrue(loaded["integrity"]["ok"])
            self.assertEqual(vault.load_index()["revision"], 3)

    def test_write_dossier_updates_content_and_backs_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = make_sample_vault(root)
            old_revision = vault.load_index()["revision"]
            updated = vault.write_dossier("d_example", "Updated body\n")
            self.assertEqual(updated["contentHash"], content_hash("Updated body\n"))
            self.assertEqual(vault.get_dossier("d_example")["content"], "Updated body\n")
            self.assertEqual(vault.load_index()["revision"], old_revision + 1)
            self.assertEqual(
                len(list((root / "backups" / "dossiers").glob("d_example.*.md"))), 1
            )

    def test_write_dossier_stale_revision_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            current = vault.load_index()
            current["meta"]["title"] = "changed"
            vault.save_index(current)
            with self.assertRaises(RevisionConflict):
                vault.write_dossier("d_example", "stale\n", expected_revision=base)

    def test_invalid_save_is_rejected_without_overwriting_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            before = (vault.root / "family-vault.json").read_bytes()
            index = vault.load_index()
            index["people"][0]["displayName"] = ""
            with self.assertRaises(ValidationError):
                vault.save_index(index)
            self.assertEqual((vault.root / "family-vault.json").read_bytes(), before)

    def test_validation_detects_missing_dossier_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = make_sample_vault(root)
            (root / "dossiers" / "d_example.md").unlink()
            report = vault.validate()
            self.assertFalse(report["ok"])
            self.assertTrue(any("missing dossier file" in error for error in report["errors"]))

    def test_revision_conflict_on_create_dossier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            current = vault.load_index()
            current["meta"]["title"] = "changed"
            vault.save_index(current)
            with self.assertRaises(RevisionConflict):
                vault.create_dossier(
                    {"id": "d_third", "kind": "biography", "title": "Third"},
                    "body\n",
                    expected_revision=base,
                )

    def test_search_all_finds_people_events_and_dossiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            result = vault.search_all("synthetic")
            self.assertTrue(result["people"])
            self.assertTrue(result["dossiers"])
            self.assertTrue(result["events"])
            self.assertEqual(vault.search_people("person a")[0]["id"], "p_one")
            self.assertEqual(vault.search_dossiers("dossier")[0]["id"], "d_example")

    def test_info_and_lists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            info = vault.get_info()
            self.assertEqual(info["schema"], "family-vault/2")
            self.assertEqual(info["counts"]["dossiers"], 1)
            self.assertEqual(len(vault.list_people()), 2)
            self.assertEqual(len(vault.list_sources()), 1)
            self.assertEqual(len(vault.list_events("p_one")), 1)
            with self.assertRaises(VaultError):
                vault.list_events("p_missing")

    def test_dossiers_directory_symlink_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            outside = Path(tmp) / "outside"
            vault = make_sample_vault(root)
            outside.mkdir()
            shutil.move(str(root / "dossiers" / "d_example.md"), str(outside / "d_example.md"))
            (root / "dossiers").rmdir()
            try:
                (root / "dossiers").symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest("symlinks are not available")
            report = vault.validate()
            self.assertFalse(report["ok"])
            self.assertTrue(any("symlink" in error for error in report["errors"]))
            with self.assertRaises(ValidationError):
                vault.get_dossier("d_example")

    def test_no_temporary_files_after_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            vault = make_sample_vault(root)
            leftover = list(root.rglob("*.tmp"))
            self.assertEqual(leftover, [])


if __name__ == "__main__":
    unittest.main()
