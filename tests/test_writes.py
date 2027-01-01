from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from family_vault.storage import RevisionConflict, ValidationError, Vault, VaultError
from family_vault.schema import content_hash, dossier_file

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class HighLevelWriteTests(unittest.TestCase):
    def test_import_markdown_uses_h1_title_and_creates_new_dossier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = "# Imported synthetic title\n\nImported body.\n"
            result = vault.import_markdown({}, content)
            dossier = result["dossier"]
            self.assertEqual(dossier["title"], "Imported synthetic title")
            self.assertEqual(dossier["kind"], "document")
            self.assertEqual(dossier["file"], dossier_file(dossier["id"]))
            self.assertEqual(
                (vault.root / dossier["file"]).read_text(encoding="utf-8"), content
            )
            self.assertTrue(vault.validate()["ok"])

    def test_import_markdown_without_title_or_heading_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.import_markdown({}, "No heading here.\n")

    def test_import_markdown_does_not_overwrite_existing_dossier_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            before = vault.load_index()["dossiers"][0]
            with self.assertRaises(VaultError):
                vault.import_markdown(
                    {"id": "d_example", "kind": "document", "title": "Collision"},
                    "Collision body\n",
                )
            self.assertEqual(vault.load_index()["dossiers"][0]["title"], before["title"])
            self.assertEqual(vault.get_dossier("d_example")["content"], SAMPLE_CONTENT)

    def test_create_update_person_and_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            created = vault.create_person({"displayName": "Person C"})
            person_id = created["person"]["id"]
            self.assertEqual(created["revision"], base + 1)
            self.assertEqual(created["person"]["displayName"], "Person C")
            updated = vault.update_person(
                person_id,
                {"displayName": "Person C updated", "notes": "Changed."},
                expected_revision=created["revision"],
            )
            self.assertEqual(updated["person"]["displayName"], "Person C updated")
            self.assertEqual(updated["person"]["notes"], "Changed.")
            self.assertEqual(updated["revision"], created["revision"] + 1)
            self.assertTrue(vault.validate()["ok"])

    def test_stale_expected_revision_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            vault.update_person("p_one", {"notes": "new"})
            with self.assertRaises(RevisionConflict):
                vault.update_person("p_one", {"notes": "stale"}, expected_revision=base)

    def test_update_rejects_direct_id_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.update_person("p_one", {"id": "p_other"})

    def test_delete_person_cascades_relations_events_and_subjects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            deleted = vault.delete_person("p_one")
            index = vault.load_index()
            self.assertEqual(deleted["deleted"], {"type": "person", "id": "p_one"})
            self.assertFalse(any(person["id"] == "p_one" for person in index["people"]))
            self.assertEqual(index["relationships"], [])
            self.assertEqual(index["events"], [])
            self.assertEqual(index["dossiers"][0]["subjectIds"], [])
            self.assertTrue(vault.validate()["ok"])

    def test_relationship_update_can_switch_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            updated = vault.update_relationship(
                "r_one",
                {
                    "type": "spouse",
                    "personA": "p_one",
                    "personB": "p_two",
                    "status": "married",
                },
            )
            relationship = updated["relationship"]
            self.assertEqual(relationship["type"], "spouse")
            self.assertEqual(relationship["status"], "married")
            self.assertNotIn("parent", relationship)
            self.assertNotIn("child", relationship)
            self.assertTrue(vault.validate()["ok"])

    def test_import_index_replaces_metadata_and_keeps_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            index = vault.load_index()
            index["meta"]["title"] = "Imported synthetic title"
            result = vault.import_index(index, expected_revision=index["revision"])
            self.assertEqual(result["revision"], index["revision"] + 1)
            self.assertEqual(vault.load_index()["meta"]["title"], "Imported synthetic title")
            self.assertEqual(vault.get_dossier("d_example")["content"], SAMPLE_CONTENT)
            self.assertTrue(vault.validate()["ok"])

    def test_import_index_stale_revision_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            index = vault.load_index()
            base = index["revision"]
            vault.update_person("p_one", {"notes": "changed"})
            with self.assertRaises(RevisionConflict):
                vault.import_index(index, expected_revision=base)

    def test_create_and_delete_relationship_event_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            person = vault.create_person({"displayName": "Person C"})
            person_id = person["person"]["id"]
            relationship = vault.create_relationship(
                {
                    "type": "parent-child",
                    "parent": "p_one",
                    "child": person_id,
                    "qualifier": "unknown",
                },
                expected_revision=person["revision"],
            )
            event = vault.create_event(
                {"personId": person_id, "type": "other", "title": "Event C"},
                expected_revision=relationship["revision"],
            )
            source = vault.create_source(
                {"title": "Source C"},
                expected_revision=event["revision"],
            )
            self.assertEqual(
                relationship["relationship"]["child"], person_id
            )
            self.assertEqual(event["event"]["title"], "Event C")
            self.assertEqual(source["source"]["title"], "Source C")
            deleted_relationship = vault.delete_relationship(
                relationship["relationship"]["id"],
                expected_revision=source["revision"],
            )
            deleted_event = vault.delete_event(
                event["event"]["id"],
                expected_revision=deleted_relationship["revision"],
            )
            deleted_source = vault.delete_source(
                source["source"]["id"],
                expected_revision=deleted_event["revision"],
            )
            self.assertEqual(
                deleted_source["deleted"],
                {"type": "source", "id": source["source"]["id"]},
            )
            self.assertTrue(vault.validate()["ok"])

    def test_update_event_and_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            event = vault.update_event("e_one", {"title": "Updated event"})
            self.assertEqual(event["event"]["title"], "Updated event")
            source = vault.update_source("s_one", {"title": "Updated source"})
            self.assertEqual(source["source"]["title"], "Updated source")
            self.assertTrue(vault.validate()["ok"])

    def test_delete_source_removes_all_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.delete_source("s_one")
            index = vault.load_index()
            self.assertEqual(index["sources"], [])
            self.assertEqual(index["people"][0]["sources"], [])
            self.assertEqual(index["dossiers"][0]["sources"], [])
            self.assertTrue(vault.validate()["ok"])

    def test_update_dossier_writes_content_metadata_and_backups(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            new_content = "Updated synthetic body.\n"
            result = vault.update_dossier(
                "d_example",
                fields={"title": "Updated example"},
                content=new_content,
            )
            self.assertEqual(result["dossier"]["title"], "Updated example")
            self.assertEqual(result["dossier"]["contentHash"], content_hash(new_content))
            self.assertEqual(
                (vault.root / dossier_file("d_example")).read_text(encoding="utf-8"),
                new_content,
            )
            self.assertEqual(
                len(list((vault.root / "backups" / "dossiers").glob("d_example.*.md"))), 1
            )
            self.assertTrue(vault.validate()["ok"])

    def test_update_dossier_rolls_back_file_on_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            before_index = (vault.root / "family-vault.json").read_bytes()
            before_content = (vault.root / "dossiers" / "d_example.md").read_text(encoding="utf-8")
            with self.assertRaises(ValidationError):
                vault.update_dossier(
                    "d_example",
                    fields={"title": ""},
                    content="should be rolled back\n",
                )
            self.assertEqual(
                (vault.root / "dossiers" / "d_example.md").read_text(encoding="utf-8"),
                before_content,
            )
            self.assertEqual((vault.root / "family-vault.json").read_bytes(), before_index)

    def test_update_dossier_rejects_protected_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.update_dossier("d_example", fields={"file": "../outside.md"})
            with self.assertRaises(VaultError):
                vault.update_dossier("d_example", fields={"contentHash": "sha256:" + "0" * 64})

    def test_create_dossier_ignores_unsafe_file_in_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.create_dossier(
                {
                    "id": "d_safe",
                    "kind": "research",
                    "title": "Safe dossier",
                    "file": "../outside.md",
                },
                "Safe body\n",
            )
            self.assertEqual(created["file"], dossier_file("d_safe"))
            self.assertFalse((vault.root.parent / "outside.md").exists())
            self.assertTrue(vault.validate()["ok"])

    def test_delete_dossier_removes_file_and_keeps_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            result = vault.delete_dossier("d_example")
            self.assertEqual(result["deleted"], {"type": "dossier", "id": "d_example"})
            self.assertFalse((vault.root / dossier_file("d_example")).exists())
            self.assertEqual(
                len(list((vault.root / "backups" / "dossiers").glob("d_example.*.md"))), 1
            )
            self.assertTrue(vault.validate()["ok"])

    def test_dossier_expected_revision_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            base = vault.load_index()["revision"]
            vault.update_dossier("d_example", content="first\n")
            with self.assertRaises(RevisionConflict):
                vault.update_dossier(
                    "d_example", content="stale\n", expected_revision=base
                )


if __name__ == "__main__":
    unittest.main()
