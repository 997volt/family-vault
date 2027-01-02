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


def search_payload(**overrides):
    data = {
        "provider": "SyntheticIndex",
        "subjectIds": ["p_one"],
        "query": {
            "raw": "Synthetic query",
            "names": ["Synthetic"],
            "places": ["Synthetic City"],
            "dateFrom": 1900,
            "dateTo": 1910,
            "filters": {"kind": "birth"},
        },
        "performedBy": "agent",
        "outcome": "no_match",
        "resultSummary": "Synthetic search result.",
        "coverageNote": "Synthetic coverage.",
        "reviewAfter": "2999-01-01",
        "notes": "Synthetic search note.",
    }
    data.update(overrides)
    return data


def run_cli(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "family_vault",
            "--vault",
            str(root),
            *arguments,
        ],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        timeout=15,
    )


def run_mcp(root: Path, messages: list[dict], *flags: str) -> list[dict]:
    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "family_vault_mcp.py"),
            "--vault",
            str(root),
            *flags,
        ],
        input="\n".join(json.dumps(message) for message in messages) + "\n",
        text=True,
        capture_output=True,
        cwd=REPO_ROOT,
        timeout=15,
    )
    if completed.returncode != 0:
        raise AssertionError(completed.stderr)
    return [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]


class SearchCliTests(unittest.TestCase):
    def test_cli_search_ledger_round_trip_and_dedupe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            payload = json.dumps(search_payload())
            added = run_cli(
                vault.root, "--allow-write", "add-search", "--data", payload
            )
            self.assertEqual(added.returncode, 0, added.stderr)
            created = json.loads(added.stdout)
            search_id = created["search"]["id"]

            duplicate = run_cli(
                vault.root, "--allow-write", "add-search", "--data", payload
            )
            self.assertEqual(duplicate.returncode, 1)
            self.assertIn("fresh duplicate", json.loads(duplicate.stderr)["error"])

            forced = run_cli(
                vault.root,
                "--allow-write",
                "add-search",
                "--allow-duplicate",
                "--data",
                payload,
            )
            self.assertEqual(forced.returncode, 0, forced.stderr)

            listed = run_cli(
                vault.root,
                "list-searches",
                "--person",
                "p_one",
                "--provider",
                "SYNTHETICINDEX",
                "--outcome",
                "no_match",
            )
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertEqual(len(json.loads(listed.stdout)), 2)
            fetched = run_cli(vault.root, "get-search", search_id)
            self.assertEqual(json.loads(fetched.stdout)["id"], search_id)
            searched = run_cli(vault.root, "search-searches", "synthetic coverage")
            self.assertEqual(len(json.loads(searched.stdout)), 2)
            coverage = run_cli(vault.root, "search-coverage", "--person", "p_one")
            rows = json.loads(coverage.stdout)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["searchCount"], 2)

            duplicates = run_cli(
                vault.root,
                "find-search-duplicates",
                "--data",
                payload,
            )
            self.assertEqual(duplicates.returncode, 0, duplicates.stderr)
            self.assertEqual(len(json.loads(duplicates.stdout)), 2)
            source_dupes = run_cli(
                vault.root,
                "find-source-duplicates",
                "--data",
                json.dumps({"title": "Synthetic source"}),
            )
            self.assertEqual(source_dupes.returncode, 0, source_dupes.stderr)
            self.assertIn("s_one", {item["id"] for item in json.loads(source_dupes.stdout)})

            info = run_cli(vault.root, "info")
            self.assertEqual(json.loads(info.stdout)["counts"]["searches"], 2)
            deleted = run_cli(
                vault.root, "--allow-write", "delete-search", "--id", search_id
            )
            self.assertEqual(deleted.returncode, 0, deleted.stderr)
            self.assertTrue(vault.validate()["ok"])

    def test_editor_profile_can_add_but_not_delete_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            payload = json.dumps(search_payload())
            added = run_cli(
                vault.root,
                "--profile",
                "editor",
                "add-search",
                "--data",
                payload,
            )
            self.assertEqual(added.returncode, 0, added.stderr)
            search_id = json.loads(added.stdout)["search"]["id"]
            deleted = run_cli(
                vault.root,
                "--profile",
                "editor",
                "delete-search",
                "--id",
                search_id,
            )
            self.assertEqual(deleted.returncode, 1)
            self.assertIn("not allowed for editor profile", json.loads(deleted.stderr)["error"])


class SearchMcpTests(unittest.TestCase):
    def test_mcp_read_tools_and_write_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            read_only = run_mcp(
                vault.root,
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                ],
                "--read-only",
            )
            names = {tool["name"] for tool in read_only[0]["result"]["tools"]}
            self.assertIn("list_searches", names)
            self.assertIn("search_searches", names)
            self.assertIn("get_search_coverage", names)
            self.assertIn("find_search_duplicates", names)
            self.assertIn("find_source_duplicates", names)
            self.assertNotIn("add_search", names)

            payload = search_payload()
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "add_search", "arguments": {"data": payload}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "add_search", "arguments": {"data": payload}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "list_searches", "arguments": {"subjectId": "p_one"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "get_search_coverage", "arguments": {"personId": "p_one"}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {
                        "name": "find_source_duplicates",
                        "arguments": {"data": {"title": "Synthetic source"}},
                    },
                },
            ]
            responses = run_mcp(vault.root, messages, "--allow-write")
            by_id = {response["id"]: response for response in responses}
            tools = {tool["name"] for tool in by_id[1]["result"]["tools"]}
            self.assertIn("add_search", tools)
            self.assertIn("update_search", tools)
            self.assertIn("delete_search", tools)
            created = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertFalse(by_id[2]["result"]["isError"])
            search_id = created["search"]["id"]
            self.assertTrue(by_id[3]["result"]["isError"])
            self.assertIn("fresh duplicate", by_id[3]["result"]["content"][0]["text"])
            listed = json.loads(by_id[4]["result"]["content"][0]["text"])
            self.assertEqual([item["id"] for item in listed], [search_id])
            coverage = json.loads(by_id[5]["result"]["content"][0]["text"])
            self.assertEqual(coverage[0]["provider"], "syntheticindex")
            duplicates = json.loads(by_id[6]["result"]["content"][0]["text"])
            self.assertIn("s_one", {item["id"] for item in duplicates})

            update_and_delete = run_mcp(
                vault.root,
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "update_search",
                            "arguments": {
                                "id": search_id,
                                "data": {"outcome": "found"},
                                "expectedRevision": created["revision"],
                            },
                        },
                    },
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "delete_search",
                            "arguments": {"id": search_id},
                        },
                    },
                ],
                "--allow-write",
            )
            by_id = {response["id"]: response for response in update_and_delete}
            updated = json.loads(by_id[1]["result"]["content"][0]["text"])
            self.assertEqual(updated["search"]["outcome"], "found")
            deleted = json.loads(by_id[2]["result"]["content"][0]["text"])
            self.assertEqual(deleted["deleted"], {"type": "search", "id": search_id})


if __name__ == "__main__":
    unittest.main()
