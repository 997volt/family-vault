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


def add_snapshot(vault: Vault, text: str, captured_at: str, privacy: str = "private") -> dict:
    return vault.import_media_bytes(
        f"<html><body>{text}</body></html>".encode("utf-8"),
        f"snapshot-{captured_at[:10]}.html",
        {
            "sourceId": "s_one",
            "role": "source_snapshot",
            "capturedAt": captured_at,
            "captureMethod": "html_save",
            "title": f"Snapshot {captured_at[:10]}",
            "privacy": privacy,
        },
    )["media"]


class SnapshotTimelineTests(unittest.TestCase):
    def test_timeline_orders_snapshots_and_compares_consecutive_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = add_snapshot(vault, "Synthetic old page text", "2027-01-01T10:00:00+00:00")
            second = add_snapshot(
                vault, "Synthetic new page text extra", "2027-02-01T10:00:00+00:00"
            )
            third = add_snapshot(
                vault, "Synthetic new page text extra", "2027-03-01T10:00:00+00:00"
            )
            timeline = vault.source_snapshot_timeline("s_one")
            self.assertEqual(timeline["sourceId"], "s_one")
            self.assertEqual(
                [item["id"] for item in timeline["snapshots"]],
                [first["id"], second["id"], third["id"]],
            )
            self.assertEqual(len(timeline["comparisons"]), 2)
            changed, unchanged = timeline["comparisons"]
            self.assertTrue(changed["changed"])
            self.assertEqual(changed["status"], "changed")
            self.assertEqual(changed["fromId"], first["id"])
            self.assertEqual(changed["toId"], second["id"])
            self.assertEqual(changed["addedWords"], ["new", "extra"])
            self.assertEqual(changed["removedWords"], ["old"])
            self.assertFalse(unchanged["changed"])
            self.assertEqual(unchanged["status"], "unchanged")
            self.assertFalse(timeline["changedSinceLastSnapshot"])
            self.assertEqual(timeline["latestChange"]["toId"], third["id"])

            direct = vault.compare_snapshots(first["id"], second["id"])
            self.assertEqual(direct["addedWordCount"], 2)
            self.assertEqual(direct["removedWordCount"], 1)
            self.assertEqual(direct["addedWords"], ["new", "extra"])
            with self.assertRaises(VaultError):
                vault.source_snapshot_timeline("s_missing")
            with self.assertRaises(VaultError):
                vault.compare_snapshots(first["id"], "m_missing")

    def test_timeline_and_compare_respect_hide_private(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            visible = add_snapshot(vault, "Visible synthetic snapshot", "2027-01-01T10:00:00+00:00", privacy="public")
            private = vault.import_media_bytes(
                b"<html><body>Private synthetic snapshot</body></html>",
                "private.html",
                {
                    "sourceId": "s_one",
                    "role": "source_snapshot",
                    "capturedAt": "2027-02-01T10:00:00+00:00",
                    "captureMethod": "html_save",
                    "privacy": "private",
                },
            )["media"]
            hidden = Vault(vault.root, hide_private=True)
            timeline = hidden.source_snapshot_timeline("s_one")
            self.assertEqual([item["id"] for item in timeline["snapshots"]], [visible["id"]])
            self.assertEqual(timeline["comparisons"], [])
            with self.assertRaises(VaultError):
                hidden.compare_snapshots(visible["id"], private["id"])

    def test_link_review_flags_changed_snapshot_text(self) -> None:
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
            add_snapshot(vault, "Old synthetic page text", "2027-01-01T10:00:00+00:00")
            add_snapshot(vault, "New synthetic page text extra", "2027-02-01T10:00:00+00:00")
            review = vault.link_review("2027-01-02")
            row = review["sources"][0]
            self.assertEqual(review["counts"]["textChanged"], 1)
            self.assertTrue(row["textChanged"])
            self.assertTrue(row["needsAttention"])
            self.assertEqual(review["counts"]["needsAttention"], 1)

            add_snapshot(vault, "New synthetic page text extra", "2027-03-01T10:00:00+00:00")
            review = vault.link_review("2027-01-02")
            self.assertEqual(review["counts"]["textChanged"], 0)
            self.assertFalse(review["sources"][0]["textChanged"])
            self.assertFalse(review["sources"][0]["needsAttention"])

    def test_cli_and_mcp_timeline_and_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = add_snapshot(vault, "Old synthetic text", "2027-01-01T10:00:00+00:00")
            second = add_snapshot(vault, "New synthetic text", "2027-02-01T10:00:00+00:00")
            cli = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "snapshot-timeline",
                    "s_one",
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(cli.returncode, 0, cli.stderr)
            timeline = json.loads(cli.stdout)
            self.assertEqual(len(timeline["comparisons"]), 1)
            self.assertTrue(timeline["comparisons"][0]["changed"])
            compare = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault",
                    "--vault",
                    str(vault.root),
                    "compare-snapshots",
                    first["id"],
                    second["id"],
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(compare.returncode, 0, compare.stderr)
            self.assertEqual(json.loads(compare.stdout)["addedWords"], ["new"])

            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "get_snapshot_timeline",
                        "arguments": {"sourceId": "s_one"},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "compare_snapshots",
                        "arguments": {"leftId": first["id"], "rightId": second["id"]},
                    },
                },
            ]
            mcp = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--read-only",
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
            self.assertFalse(by_id[2]["result"]["isError"])
            self.assertTrue(
                json.loads(by_id[1]["result"]["content"][0]["text"])["comparisons"][0]["changed"]
            )


if __name__ == "__main__":
    unittest.main()
