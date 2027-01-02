"""Privacy guardrails for the Phase 1 Python package."""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

from family_vault.mcp import TOOLS, WRITE_TOOLS

PACKAGE_ROOT = Path(__file__).resolve().parents[1] / "family_vault"
NETWORK_MODULES = {
    "socket",
    "ssl",
    "urllib",
    "http",
    "requests",
    "httpx",
    "aiohttp",
    "ftplib",
    "smtplib",
    "telnetlib",
}
WRITE_TOOL_NAMES = {
    "create_person",
    "update_person",
    "delete_person",
    "add_relationship",
    "update_relationship",
    "delete_relationship",
    "add_event",
    "update_event",
    "delete_event",
    "add_source",
    "update_source",
    "delete_source",
    "create_dossier",
    "update_dossier",
    "delete_dossier",
    "import_markdown",
    "import_index",
    "import_media",
    "delete_media",
    "extract_snapshots",
    "import_csv",
    "import_gedcom",
    "add_research",
    "update_research",
    "delete_research",
    "add_search",
    "update_search",
    "delete_search",
}


class PrivacyTests(unittest.TestCase):
    def test_package_does_not_import_network_modules(self) -> None:
        for path in sorted(PACKAGE_ROOT.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                names: list[str] = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    self.assertNotIn(
                        name.split(".")[0],
                        NETWORK_MODULES,
                        f"{path.name} imports network module {name!r}",
                    )

    def test_mcp_exposes_no_write_tools_by_default(self) -> None:
        names = {tool["name"] for tool in TOOLS}
        self.assertEqual(names & WRITE_TOOL_NAMES, set())

    def test_write_tools_are_separately_declared(self) -> None:
        names = {tool["name"] for tool in WRITE_TOOLS}
        self.assertEqual(names, WRITE_TOOL_NAMES)


if __name__ == "__main__":
    unittest.main()
