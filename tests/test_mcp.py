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

    def test_allow_write_lists_and_creates_person(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "create_person",
                        "arguments": {"data": {"displayName": "MCP person"}},
                    },
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            tools = {tool["name"]: tool for tool in by_id[1]["result"]["tools"]}
            names = set(tools)
            self.assertIn("create_person", names)
            self.assertIn("delete_dossier", names)
            self.assertIn("import_index", names)
            self.assertIn("import_markdown", names)
            self.assertNotIn("data", tools["delete_dossier"]["inputSchema"].get("required", []))
            created = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertFalse(by_id[2]["result"]["isError"])
            self.assertEqual(created["person"]["displayName"], "MCP person")
            self.assertEqual(created["revision"], vault.load_index()["revision"])

    def test_allow_write_revision_conflict_is_tool_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "update_person",
                    "arguments": {
                        "id": "p_one",
                        "data": {"notes": "stale"},
                        "expectedRevision": 0,
                    },
                },
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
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
            self.assertIn("revision conflict", response["result"]["content"][0]["text"])

    def test_mcp_dossier_write_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "create_dossier",
                    "arguments": {
                        "data": {"id": "d_mcp", "kind": "research", "title": "MCP dossier"},
                        "content": "MCP dossier body\n",
                    },
                },
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                    "--audit",
                ],
                input=json.dumps(message) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.strip())
            self.assertFalse(response["result"]["isError"])
            self.assertEqual(
                (vault.root / "dossiers" / "d_mcp.md").read_text(encoding="utf-8"),
                "MCP dossier body\n",
            )
            log = (vault.root / "audit" / "agent-log.jsonl").read_text(encoding="utf-8")
            self.assertIn("mcp", log)
            self.assertIn("create_dossier", log)
            self.assertNotIn("MCP dossier body", log)

    def test_read_only_mode_refuses_write_tool(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "create_person",
                    "arguments": {"data": {"displayName": "Blocked"}},
                },
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--read-only",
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
            self.assertEqual(len(vault.list_people()), 2)


    def test_mcp_import_markdown_uses_heading_title(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            message = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "import_markdown",
                    "arguments": {
                        "content": "# MCP imported dossier\n\nMCP body.\n",
                    },
                },
            }
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input=json.dumps(message) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.strip())
            self.assertFalse(response["result"]["isError"])
            result = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual(result["dossier"]["title"], "MCP imported dossier")
            self.assertEqual(result["dossier"]["kind"], "document")
            self.assertEqual(
                vault.get_dossier(result["dossier"]["id"])["content"],
                "# MCP imported dossier\n\nMCP body.\n",
            )


    def test_mcp_export_import_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            index = vault.load_index()
            index["meta"]["title"] = "MCP imported index"
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "export_index", "arguments": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "import_index",
                        "arguments": {
                            "data": index,
                            "expectedRevision": index["revision"],
                        },
                    },
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            exported = json.loads(by_id[1]["result"]["content"][0]["text"])
            self.assertEqual(exported["schema"], "family-vault/2")
            self.assertFalse(by_id[2]["result"]["isError"])
            self.assertEqual(vault.load_index()["meta"]["title"], "MCP imported index")


    def test_mcp_media_import_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            payload = b"\x89PNG\r\n\x1a\nSYNTHETIC"
            import base64
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "import_media",
                        "arguments": {
                            "filename": "mcp-scan.png",
                            "contentBase64": base64.b64encode(payload).decode("ascii"),
                            "data": {"kind": "image", "dossierId": "d_example"},
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "list_media", "arguments": {}},
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            self.assertFalse(by_id[1]["result"]["isError"])
            media = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertEqual(media[0]["title"], "mcp-scan.png")


    def test_mcp_research_add_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "add_research",
                        "arguments": {"data": {"question": "MCP research", "status": "open"}},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "list_research", "arguments": {}},
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--allow-write",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            self.assertFalse(by_id[1]["result"]["isError"])
            research = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertEqual(research[0]["question"], "MCP research")


    def test_editor_profile_tool_visibility_and_delete_denial(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "create_person",
                        "arguments": {"data": {"displayName": "MCP editor"}},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "delete_person", "arguments": {"id": "p_one"}},
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--profile",
                    "editor",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            names = {tool["name"] for tool in by_id[1]["result"]["tools"]}
            self.assertIn("create_person", names)
            self.assertNotIn("delete_person", names)
            self.assertNotIn("import_media", names)
            self.assertFalse(by_id[2]["result"]["isError"])
            self.assertTrue(by_id[3]["result"]["isError"])


    def test_mcp_import_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "import_csv",
                        "arguments": {
                            "kind": "sources",
                            "content": "id,title\ns_two,MCP source\n",
                        },
                    },
                }
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--profile",
                    "editor",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.splitlines()[0])
            self.assertFalse(response["result"]["isError"])
            report = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual(report["imported"], 1)


    def test_mcp_import_gedcom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            content = "0 @I1@ INDI\n1 NAME Jan /Kowalski/\n1 SEX M\n0 TRLR\n"
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "import_gedcom",
                        "arguments": {"content": content},
                    },
                }
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--profile",
                    "editor",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout.splitlines()[0])
            self.assertFalse(response["result"]["isError"])
            report = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual(report["imported"]["people"], 1)


    def test_mcp_hide_private_filters_dossiers_and_blocks_export_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "list_dossiers", "arguments": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "export_index", "arguments": {}},
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                    "--hide-private",
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            self.assertEqual(json.loads(by_id[1]["result"]["content"][0]["text"]), [])
            self.assertTrue(by_id[2]["result"]["isError"])


    def test_mcp_export_csv_and_gedcom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            messages = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "export_csv", "arguments": {"kind": "sources"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "export_gedcom", "arguments": {}},
                },
            ]
            completed = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "family_vault_mcp.py"),
                    "--vault",
                    str(vault.root),
                ],
                input="\n".join(json.dumps(message) for message in messages) + "\n",
                text=True,
                capture_output=True,
                cwd=REPO_ROOT,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
            by_id = {response["id"]: response for response in responses}
            csv_payload = json.loads(by_id[1]["result"]["content"][0]["text"])
            self.assertEqual(csv_payload["kind"], "sources")
            gedcom_payload = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertIn("0 TRLR", gedcom_payload["content"])



if __name__ == "__main__":
    unittest.main()
