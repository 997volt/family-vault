from __future__ import annotations

import base64
import json
import subprocess
import sys
import tempfile
import unittest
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


class SnapshotSearchTests(unittest.TestCase):
    def test_import_extracts_html_text_and_searches_snapshots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(
                b"<html><body><p>Unique Synthetic Snapshot Phrase</p></body></html>",
                "snapshot.html",
                {
                    "sourceId": "s_one",
                    "dossierId": "d_example",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                    "title": "Synthetic snapshot",
                },
            )["media"]
            self.assertIn("Unique Synthetic Snapshot Phrase", created["extractedText"])
            results = vault.search_snapshots("synthetic snapshot phrase")
            self.assertEqual([item["id"] for item in results], [created["id"]])
            self.assertIn("Synthetic", results[0]["snippet"])
            self.assertEqual(vault.search_snapshots("phrase", source_id="s_one")[0]["id"], created["id"])
            self.assertEqual(vault.search_snapshots("phrase", dossier_id="d_example")[0]["id"], created["id"])
            global_results = vault.search_all("unique synthetic")
            self.assertEqual(global_results["snapshots"][0]["id"], created["id"])
            empty = vault.search_all("")
            self.assertIn("snapshots", empty)
            self.assertEqual(empty["snapshots"][0]["snippet"], "")
            with self.assertRaises(Exception):
                vault.search_snapshots("phrase", source_id="s_missing")
            with self.assertRaises(Exception):
                vault.search_snapshots("phrase", dossier_id="d_missing")

    def test_search_and_extract_respect_hide_private(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(
                b"<html><body>Private Snapshot Phrase</body></html>",
                "private.html",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                    "privacy": "private",
                },
            )["media"]
            hidden = Vault(vault.root, hide_private=True)
            self.assertEqual(hidden.search_snapshots("private snapshot phrase"), [])
            self.assertEqual(hidden.search_all("private snapshot phrase")["snapshots"], [])
            index = vault.load_index()
            for media in index["media"]:
                if media["id"] == created["id"]:
                    media["extractedText"] = ""
            vault.save_index(index)
            result = hidden.extract_snapshot_texts()
            self.assertEqual(result["updated"], 0)
            self.assertEqual(
                [item["extractedText"] for item in vault.list_media()],
                [""],
            )

    def test_extract_snapshots_backfills_existing_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.import_media_bytes(
                b"<html><body>Backfill Synthetic Text</body></html>",
                "backfill.html",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                },
            )["media"]
            index = vault.load_index()
            for media in index["media"]:
                if media["id"] == created["id"]:
                    media["extractedText"] = ""
            vault.save_index(index)
            result = vault.extract_snapshot_texts()
            self.assertEqual(result["updated"], 1)
            self.assertEqual(result["mediaIds"], [created["id"]])
            media = vault.list_media()[0]
            self.assertIn("Backfill Synthetic Text", media["extractedText"])
            second = vault.extract_snapshot_texts()
            self.assertEqual(second["updated"], 0)

    def test_cli_and_mcp_snapshot_search_and_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = make_sample_vault(root / "vault")
            payload = b"<html><body>CLI and MCP Searchable Snapshot</body></html>"
            created = vault.import_media_bytes(
                payload,
                "snapshot.html",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                },
            )["media"]
            cli = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "search-snapshots",
                    "searchable snapshot",
                    "--source",
                    "s_one",
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(cli.returncode, 0, cli.stderr)
            results = json.loads(cli.stdout)
            self.assertEqual([item["id"] for item in results], [created["id"]])

            extract = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                    "extract-snapshots",
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(extract.returncode, 0, extract.stderr)
            self.assertEqual(json.loads(extract.stdout)["updated"], 0)

            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "search_snapshots",
                        "arguments": {"query": "searchable snapshot", "sourceId": "s_one"},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "extract_snapshots",
                        "arguments": {},
                    },
                },
            ]
            mcp = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input="".join(json.dumps(message) + "\n" for message in messages),
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(mcp.returncode, 0, mcp.stderr)
            responses = [json.loads(line) for line in mcp.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            self.assertFalse(by_id[1]["result"]["isError"])
            found = json.loads(by_id[1]["result"]["content"][0]["text"])
            self.assertEqual([item["id"] for item in found], [created["id"]])
            self.assertFalse(by_id[2]["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
