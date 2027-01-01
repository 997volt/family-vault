from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = REPO_ROOT / "app"


class UiAssetTests(unittest.TestCase):
    def test_html_references_local_assets_and_declares_csp(self) -> None:
        html = (APP_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("connect-src 'none'", html)
        self.assertIn('src="core.js"', html)
        self.assertIn('src="app.js"', html)
        self.assertIn('href="styles.css"', html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)

    def test_app_js_dom_ids_exist_in_html(self) -> None:
        html = (APP_ROOT / "index.html").read_text(encoding="utf-8")
        app_js = (APP_ROOT / "app.js").read_text(encoding="utf-8")
        html_ids = set(re.findall(r'id="([^"]+)"', html))
        referenced = set(re.findall(r'\$\("([^"]+)"\)', app_js))
        # Modal fields and the dialog save button are created dynamically.
        dynamic = {
            "dialogSave",
            "pe_notes",
            "ee_description",
            "se_citation",
            "se_notes",
            "re_type",
            "re_notes",
            "re_notes_research",
            "re_hypothesis",
            "st_file",
            "re_qualifier_field",
            "re_status_field",
            "de_content",
            "de_preview",
            "fullSearch",
            "searchResults",
        }
        self.assertEqual(referenced - html_ids - dynamic, set())

    def test_ui_has_no_browser_persistence_or_network_calls(self) -> None:
        forbidden = ("localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket")
        for name in ("app.js", "core.js"):
            text = (APP_ROOT / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, text, f"{name} must not use {token}")

    def test_browser_core_tests(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        completed = subprocess.run(
            [node, "--test", "app/tests/core.test.js"],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(
            completed.returncode,
            0,
            completed.stdout + "\n" + completed.stderr,
        )

    def test_browser_js_syntax(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        for name in ("app.js", "core.js"):
            completed = subprocess.run(
                [node, "--check", str(APP_ROOT / name)],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == "__main__":
    unittest.main()
