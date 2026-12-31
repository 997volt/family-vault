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


class McpTests(unittest.TestCase):
    def test_initialize_list_and_read_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized",
                    "params": {},
                },
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "list_people", "arguments": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "get_dossier", "arguments": {"id": "d_example"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "search_all", "arguments": {"query": "synthetic"}},
                },
            ]
            input_text = "\n".join(json.dumps(message) for message in messages) + "\n"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--read-only",
                ],
                input=input_text,
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(completed.stderr, "")
            responses = [
                json.loads(line)
                for line in completed.stdout.splitlines()
                if line.strip()
            ]
            by_id = {response.get("id"): response for response in responses}
            self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "family-vault")
            tools = [tool["name"] for tool in by_id[2]["result"]["tools"]]
            self.assertIn("get_dossier", tools)
            self.assertIn("search_all", tools)
            self.assertNotIn("create_person", tools)
            people = json.loads(by_id[3]["result"]["content"][0]["text"])
            self.assertEqual({person["id"] for person in people}, {"p_one", "p_two"})
            dossier = json.loads(by_id[4]["result"]["content"][0]["text"])
            self.assertEqual(dossier["content"], SAMPLE_CONTENT)
            search = json.loads(by_id[5]["result"]["content"][0]["text"])
            self.assertTrue(search["people"])
            self.assertTrue(search["dossiers"])

    def test_unknown_tool_is_error_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "delete_person", "arguments": {"id": "p_one"}},
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                ],
                input=json.dumps(message) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.strip())
            self.assertTrue(response["result"]["isError"])
            self.assertIn("unknown tool", response["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
