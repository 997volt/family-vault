from __future__ import annotations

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


if __name__ == "__main__":
    unittest.main()
