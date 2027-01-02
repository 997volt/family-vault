from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from family_vault.storage import Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index

REPO_ROOT = Path(__file__).resolve().parents[1]


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class LinkReviewTests(unittest.TestCase):
    def test_review_counts_unchecked_stale_and_snapshot_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source(
                "s_one",
                {
                    "url": "https://example.test/source",
                    "linkStatus": "alive",
                    "linkCheckedAt": "2027-01-01",
                },
            )
            snapshot = vault.import_media_bytes(
                b"snapshot bytes",
                "snapshot.txt",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "text_copy",
                },
            )["media"]
            review = vault.link_review("2027-01-02")
            self.assertEqual(review["today"], "2027-01-02")
            self.assertEqual(review["cutoff"], "2026-01-02")
            self.assertEqual(review["maxAgeDays"], 365)
            self.assertEqual(review["counts"]["withUrl"], 1)
            self.assertEqual(review["counts"]["alive"], 1)
            self.assertEqual(review["counts"]["unchecked"], 0)
            self.assertEqual(review["counts"]["stale"], 0)
            self.assertEqual(review["counts"]["withSnapshot"], 1)
            self.assertEqual(review["counts"]["withoutSnapshot"], 0)
            self.assertEqual(review["counts"]["needsAttention"], 0)
            row = review["sources"][0]
            self.assertEqual(row["sourceId"], "s_one")
            self.assertEqual(row["snapshotCount"], 1)
            self.assertEqual(row["latestSnapshotAt"], "2027-01-01T10:00:00+00:00")
            self.assertFalse(row["missingSnapshot"])
            self.assertFalse(row["needsAttention"])
            self.assertEqual(snapshot["sourceId"], "s_one")

            stale = vault.link_review("2028-01-02")
            self.assertEqual(stale["counts"]["stale"], 1)
            self.assertTrue(stale["sources"][0]["stale"])
            self.assertTrue(stale["sources"][0]["needsAttention"])

    def test_review_marks_dead_changed_unchecked_and_missing_snapshots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source(
                "s_one",
                {
                    "url": "https://example.test/source",
                    "linkStatus": "dead",
                    "linkCheckedAt": "2027-01-01",
                },
            )
            review = vault.link_review("2027-01-02")
            self.assertEqual(review["counts"]["dead"], 1)
            self.assertEqual(review["counts"]["deadOrChanged"], 1)
            self.assertEqual(review["counts"]["unchecked"], 0)
            self.assertEqual(review["counts"]["withoutSnapshot"], 1)
            row = review["sources"][0]
            self.assertTrue(row["deadOrChanged"])
            self.assertTrue(row["missingSnapshot"])
            self.assertTrue(row["needsAttention"])

            vault.update_source(
                "s_one",
                {"linkStatus": "changed", "linkCheckedAt": "2027-01-01"},
            )
            review = vault.link_review("2027-01-02")
            self.assertEqual(review["counts"]["changed"], 1)
            self.assertTrue(review["sources"][0]["deadOrChanged"])

            vault.update_source(
                "s_one",
                {"linkStatus": "unknown", "linkCheckedAt": ""},
            )
            review = vault.link_review("2027-01-02")
            self.assertEqual(review["counts"]["unknown"], 1)
            self.assertEqual(review["counts"]["unchecked"], 1)
            self.assertTrue(review["sources"][0]["unchecked"])
            self.assertTrue(review["sources"][0]["needsAttention"])

    def test_review_uses_canonical_url_fallback_and_hide_private_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source(
                "s_one",
                {
                    "url": "",
                    "canonicalUrl": "https://example.test/canonical",
                    "linkStatus": "alive",
                    "linkCheckedAt": "2027-01-01",
                },
            )
            vault.import_media_bytes(
                b"private snapshot",
                "snapshot.txt",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "privacy": "private",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "text_copy",
                },
            )
            normal = vault.link_review("2027-01-02")
            self.assertEqual(normal["sources"][0]["url"], "https://example.test/canonical")
            self.assertEqual(normal["counts"]["withSnapshot"], 1)
            hidden = Vault(vault.root, hide_private=True)
            review = hidden.link_review("2027-01-02")
            self.assertEqual(review["counts"]["withUrl"], 1)
            self.assertEqual(review["counts"]["withSnapshot"], 0)
            self.assertEqual(review["counts"]["withoutSnapshot"], 1)

    def test_per_source_interval_and_snapshot_freshness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source(
                "s_one",
                {
                    "url": "https://example.test/source",
                    "linkStatus": "alive",
                    "linkCheckedAt": "2027-01-01",
                    "reviewIntervalDays": 30,
                },
            )
            vault.import_media_bytes(
                b"<html><body>Old snapshot</body></html>",
                "snapshot.html",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-01-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                },
            )
            review = vault.link_review("2027-03-01")
            row = review["sources"][0]
            self.assertEqual(row["reviewIntervalDays"], 30)
            self.assertEqual(row["reviewCutoff"], "2027-01-30")
            self.assertTrue(row["stale"])
            self.assertTrue(row["snapshotStale"])
            self.assertTrue(row["singleSnapshot"])
            self.assertEqual(review["counts"]["snapshotStale"], 1)
            self.assertEqual(review["counts"]["singleSnapshot"], 1)
            self.assertTrue(row["needsAttention"])
            self.assertEqual(review["cutoff"], "2026-03-01")

    def test_review_rejects_invalid_today(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            with self.assertRaises(VaultError):
                vault.link_review("2027-1-2")
            with self.assertRaises(VaultError):
                vault.link_review("2027-02-30")


    def test_link_review_cli_and_mcp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.update_source(
                "s_one",
                {
                    "url": "https://example.test/source",
                    "linkStatus": "alive",
                    "linkCheckedAt": "2027-01-01",
                },
            )
            cli = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "link-review",
                    "--today",
                    "2027-01-02",
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(cli.returncode, 0, cli.stderr)
            payload = json.loads(cli.stdout)
            self.assertEqual(payload["today"], "2027-01-02")
            self.assertEqual(payload["counts"]["withUrl"], 1)
            self.assertEqual(payload["counts"]["alive"], 1)

            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "get_link_review",
                        "arguments": {"today": "2027-01-02"},
                    },
                }
            ]
            mcp = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--read-only",
                ],
                input=""
                .join(json.dumps(message) + "\n" for message in messages),
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(mcp.returncode, 0, mcp.stderr)
            responses = [json.loads(line) for line in mcp.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            self.assertFalse(by_id[1]["result"]["isError"])
            reviewed = json.loads(by_id[1]["result"]["content"][0]["text"])
            self.assertEqual(reviewed["counts"]["withUrl"], 1)
            self.assertEqual(reviewed["counts"]["alive"], 1)


if __name__ == "__main__":
    unittest.main()
