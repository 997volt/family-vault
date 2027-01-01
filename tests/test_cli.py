from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from family_vault.storage import Vault

from tests.helpers import SAMPLE_CONTENT, sample_index

REPO_ROOT = Path(__file__).resolve().parents[1]


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


def run_cli(vault_root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "family_vault",
            "--vault",
            str(vault_root),
            *arguments,
        ],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        timeout=15,
    )


class CliTests(unittest.TestCase):
    def test_info_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            info = run_cli(vault.root, "info")
            self.assertEqual(info.returncode, 0, info.stderr)
            self.assertEqual(json.loads(info.stdout)["schema"], "family-vault/2")
            listed = run_cli(vault.root, "list")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            people = json.loads(listed.stdout)
            self.assertEqual({person["id"] for person in people}, {"p_one", "p_two"})

    def test_document_returns_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(vault.root, "document", "d_example")
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["content"], SAMPLE_CONTENT)
            self.assertTrue(result["integrity"]["ok"])

    def test_search_returns_grouped_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(vault.root, "search", "synthetic")
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertTrue(result["people"])
            self.assertTrue(result["dossiers"])

    def test_validate_returns_zero_for_valid_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(vault.root, "validate")
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertTrue(json.loads(completed.stdout)["ok"])

    def test_validate_returns_one_for_broken_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            (vault.root / "dossiers" / "d_example.md").unlink()
            completed = run_cli(vault.root, "validate")
            self.assertEqual(completed.returncode, 1, completed.stderr)
            report = json.loads(completed.stdout)
            self.assertFalse(report["ok"])

    def test_missing_vault_is_json_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            completed = run_cli(Path(tmp) / "does-not-exist", "info")
            self.assertEqual(completed.returncode, 1)
            self.assertIn("error", json.loads(completed.stderr))

    def test_read_only_flag_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "--read-only",
                    "info",
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_mcp_subcommand_starts_and_answers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}},
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "mcp",
                ],
                input=json.dumps(message) + "\n",
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.strip())
            self.assertEqual(response["result"]["serverInfo"]["name"], "family-vault")

    def test_write_requires_allow_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(vault.root, "create-person", "--data", '{"displayName": "CLI person"}')
            self.assertEqual(completed.returncode, 1)
            self.assertIn("--allow-write", json.loads(completed.stderr)["error"])
            self.assertEqual(len(vault.list_people()), 2)

    def test_allow_write_person_crud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = run_cli(
                vault.root,
                "--allow-write",
                "create-person",
                "--data",
                json.dumps({"displayName": "CLI person"}),
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            created_result = json.loads(created.stdout)
            person_id = created_result["person"]["id"]
            self.assertEqual(created_result["person"]["displayName"], "CLI person")
            updated = run_cli(
                vault.root,
                "--allow-write",
                "update-person",
                "--id",
                person_id,
                "--data",
                json.dumps({"displayName": "CLI person updated"}),
                "--expected-revision",
                str(created_result["revision"]),
            )
            self.assertEqual(updated.returncode, 0, updated.stderr)
            self.assertEqual(json.loads(updated.stdout)["person"]["displayName"], "CLI person updated")
            deleted = run_cli(vault.root, "--allow-write", "delete-person", "--id", person_id)
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            self.assertEqual(json.loads(deleted.stdout)["deleted"]["id"], person_id)
            self.assertTrue(vault.validate()["ok"])

    def test_write_revision_conflict_is_json_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            stale = vault.load_index()["revision"]
            vault.update_person("p_one", {"notes": "changed"})
            completed = run_cli(
                vault.root,
                "--allow-write",
                "update-person",
                "--id",
                "p_one",
                "--data",
                '{"notes": "stale"}',
                "--expected-revision",
                str(stale),
            )
            self.assertEqual(completed.returncode, 1)
            self.assertIn("revision conflict", json.loads(completed.stderr)["error"])

    def test_create_update_delete_dossier_via_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = run_cli(
                vault.root,
                "--allow-write",
                "create-dossier",
                "--data",
                json.dumps({"id": "d_cli", "kind": "research", "title": "CLI dossier"}),
                "--content",
                "Initial CLI body\n",
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertEqual(json.loads(created.stdout)["dossier"]["id"], "d_cli")
            self.assertEqual(
                (vault.root / "dossiers" / "d_cli.md").read_text(encoding="utf-8"),
                "Initial CLI body\n",
            )
            updated = run_cli(
                vault.root,
                "--allow-write",
                "update-dossier",
                "--id",
                "d_cli",
                "--data",
                '{"title": "CLI dossier updated"}',
                "--content",
                "Updated CLI body\n",
            )
            self.assertEqual(updated.returncode, 0, updated.stderr)
            updated_result = json.loads(updated.stdout)
            self.assertEqual(updated_result["dossier"]["title"], "CLI dossier updated")
            self.assertEqual(
                vault.get_dossier("d_cli")["content"], "Updated CLI body\n"
            )
            deleted = run_cli(
                vault.root, "--allow-write", "delete-dossier", "--id", "d_cli"
            )
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            self.assertFalse((vault.root / "dossiers" / "d_cli.md").exists())

    def test_write_audit_log_has_no_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(
                vault.root,
                "--allow-write",
                "--audit",
                "create-dossier",
                "--data",
                '{"id": "d_audit", "kind": "research", "title": "Audited"}',
                "--content",
                "Secret synthetic body\n",
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            log = vault.root / "audit" / "agent-log.jsonl"
            self.assertTrue(log.is_file())
            text = log.read_text(encoding="utf-8")
            self.assertIn("create_dossier", text)
            self.assertIn("d_audit", text)
            self.assertNotIn("Secret synthetic body", text)

    def test_read_only_and_allow_write_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(
                vault.root, "--read-only", "--allow-write", "info"
            )
            self.assertEqual(completed.returncode, 1)
            self.assertIn("cannot be used together", json.loads(completed.stderr)["error"])


    def test_import_markdown_and_zip_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            markdown = "# CLI imported dossier\n\nCLI body.\n"
            imported = run_cli(
                vault.root,
                "--allow-write",
                "import-markdown",
                "--content",
                markdown,
            )
            self.assertEqual(imported.returncode, 0, imported.stderr)
            imported_result = json.loads(imported.stdout)
            dossier_id = imported_result["dossier"]["id"]
            self.assertEqual(imported_result["dossier"]["title"], "CLI imported dossier")
            self.assertEqual(
                vault.get_dossier(dossier_id)["content"], markdown
            )

            archive = root / "vault.zip"
            exported = run_cli(
                vault.root,
                "--allow-write",
                "export-zip",
                "--output",
                str(archive),
            )
            self.assertEqual(exported.returncode, 0, exported.stderr)
            self.assertTrue(archive.is_file())
            restored_root = root / "restored"
            restored = run_cli(
                restored_root,
                "--allow-write",
                "import-zip",
                "--input",
                str(archive),
            )
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertEqual(json.loads(restored.stdout)["counts"]["dossiers"], 2)
            restored_vault = Vault(restored_root)
            self.assertTrue(restored_vault.validate()["ok"])
            self.assertEqual(restored_vault.get_dossier(dossier_id)["content"], markdown)

    def test_import_markdown_audit_has_no_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            markdown = "# Audited import\n\nSensitive synthetic body.\n"
            completed = run_cli(
                vault.root,
                "--allow-write",
                "--audit",
                "import-markdown",
                "--content",
                markdown,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            text = (vault.root / "audit" / "agent-log.jsonl").read_text(encoding="utf-8")
            self.assertIn("import_markdown", text)
            self.assertNotIn("Sensitive synthetic body", text)


    def test_export_import_index_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            exported = run_cli(vault.root, "export-index")
            self.assertEqual(exported.returncode, 0, exported.stderr)
            index = json.loads(exported.stdout)
            index["meta"]["title"] = "Imported via CLI"
            imported = run_cli(
                vault.root,
                "--allow-write",
                "import-index",
                "--data",
                json.dumps(index),
                "--expected-revision",
                str(index["revision"]),
            )
            self.assertEqual(imported.returncode, 0, imported.stderr)
            self.assertEqual(vault.load_index()["meta"]["title"], "Imported via CLI")


    def test_media_cli_import_list_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            source = root / "scan.png"
            source.write_bytes(b"\x89PNG\r\n\x1a\nSYNTHETIC")
            imported = run_cli(
                vault.root,
                "--allow-write",
                "import-media",
                "--file",
                str(source),
                "--data",
                '{"dossierId":"d_example","title":"CLI scan","kind":"image"}',
            )
            self.assertEqual(imported.returncode, 0, imported.stderr)
            media_id = json.loads(imported.stdout)["media"]["id"]
            listed = run_cli(vault.root, "list-media")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertEqual(json.loads(listed.stdout)[0]["id"], media_id)
            deleted = run_cli(
                vault.root, "--allow-write", "delete-media", "--id", media_id
            )
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            self.assertEqual(vault.list_media(), [])


    def test_research_cli_crud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = run_cli(
                vault.root,
                "--allow-write",
                "add-research",
                "--data",
                '{"question":"CLI research","status":"open"}',
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            research_id = json.loads(created.stdout)["research"]["id"]
            listed = run_cli(vault.root, "list-research")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertEqual(json.loads(listed.stdout)[0]["question"], "CLI research")
            deleted = run_cli(
                vault.root, "--allow-write", "delete-research", "--id", research_id
            )
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            self.assertEqual(vault.list_research(), [])


    def test_export_zip_privacy_filter_and_redaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            vault.update_dossier("d_example", fields={"privacy": "private"})
            archive = root / "public.zip"
            completed = run_cli(
                vault.root,
                "--allow-write",
                "export-zip",
                "--output",
                str(archive),
                "--privacy",
                "public",
                "--redact",
                "notes,urls",
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["privacy"], "public")
            self.assertIn("d_example", result["omitted"]["dossiers"])
            self.assertIn("notes", result["redacted"])
            with zipfile.ZipFile(archive) as handle:
                index = json.loads(handle.read("family-vault.json"))
            self.assertEqual(index["dossiers"], [])
            self.assertEqual(index["people"][0]["notes"], "")


    def test_editor_profile_allows_update_but_blocks_destructive_and_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = run_cli(
                vault.root,
                "--profile",
                "editor",
                "create-person",
                "--data",
                '{"displayName":"Editor person"}',
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            person_id = json.loads(created.stdout)["person"]["id"]
            denied = run_cli(
                vault.root,
                "--profile",
                "editor",
                "delete-person",
                "--id",
                person_id,
            )
            self.assertEqual(denied.returncode, 1)
            self.assertIn("editor profile", json.loads(denied.stderr)["error"])
            media = run_cli(
                vault.root,
                "--profile",
                "editor",
                "import-media",
                "--file",
                str(Path(tmp) / "missing.png"),
            )
            self.assertEqual(media.returncode, 1)
            self.assertIn("editor profile", json.loads(media.stderr)["error"])
            research = run_cli(
                vault.root,
                "--profile",
                "editor",
                "add-research",
                "--data",
                '{"question":"Editor research"}',
            )
            self.assertEqual(research.returncode, 0, research.stderr)

    def test_profile_validation_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            both = run_cli(vault.root, "--profile", "reader", "--allow-write", "info")
            self.assertEqual(both.returncode, 1)
            self.assertIn("equivalent", json.loads(both.stderr)["error"])
            read_only = run_cli(vault.root, "--profile", "admin", "--read-only", "info")
            self.assertEqual(read_only.returncode, 1)
            self.assertIn("write profile", json.loads(read_only.stderr)["error"])


    def test_import_csv_reports_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            completed = run_cli(
                vault.root,
                "--profile",
                "editor",
                "import-csv",
                "--kind",
                "people",
                "--content",
                "id,displayName,sources\np_three,CSV Person,s_one\np_four,Bad Person,s_missing\n",
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            report = json.loads(completed.stdout)
            self.assertEqual(report["imported"], 1)
            self.assertEqual(report["ids"], ["p_three"])
            self.assertEqual(len(report["errors"]), 1)


    def test_import_gedcom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = (
                "0 @I1@ INDI\n1 NAME Jan /Kowalski/\n1 SEX M\n"
                "0 @I2@ INDI\n1 NAME Anna /Nowak/\n1 SEX F\n"
                "0 @F1@ FAM\n1 HUSB @I1@\n1 WIFE @I2@\n0 TRLR\n"
            )
            completed = run_cli(
                vault.root,
                "--profile",
                "editor",
                "import-gedcom",
                "--content",
                content,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            report = json.loads(completed.stdout)
            self.assertEqual(report["imported"]["people"], 2)
            self.assertEqual(report["imported"]["relationships"], 1)


    def test_hide_private_filters_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            dossiers = run_cli(vault.root, "--hide-private", "dossiers")
            self.assertEqual(dossiers.returncode, 0, dossiers.stderr)
            self.assertEqual(json.loads(dossiers.stdout), [])
            index = run_cli(vault.root, "--hide-private", "export-index")
            self.assertEqual(index.returncode, 1)
            self.assertIn("hide-private", json.loads(index.stderr)["error"])


    def test_hide_private_limits_zip_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            archive = root / "filtered.zip"
            completed = run_cli(
                vault.root,
                "--profile",
                "admin",
                "--hide-private",
                "export-zip",
                "--output",
                str(archive),
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["privacy"], "family")
            self.assertIn("d_example", result["omitted"]["dossiers"])


    def test_export_csv_and_gedcom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            csv_result = run_cli(vault.root, "export-csv", "--kind", "people")
            self.assertEqual(csv_result.returncode, 0, csv_result.stderr)
            csv_payload = json.loads(csv_result.stdout)
            self.assertEqual(csv_payload["kind"], "people")
            self.assertIn("Person A", csv_payload["content"])
            gedcom_result = run_cli(vault.root, "export-gedcom")
            self.assertEqual(gedcom_result.returncode, 0, gedcom_result.stderr)
            self.assertIn("0 @I1@ INDI", json.loads(gedcom_result.stdout)["content"])



if __name__ == "__main__":
    unittest.main()
