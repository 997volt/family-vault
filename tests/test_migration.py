from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from family_vault.migration import migrate_legacy
from family_vault.schema import LEGACY_SCHEMA, SCHEMA
from family_vault.storage import Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index

REPO_ROOT = Path(__file__).resolve().parents[1]


def legacy_index() -> dict:
    index = sample_index()
    index["schema"] = LEGACY_SCHEMA
    index["dossiers"] = [
        {
            "id": "d_example",
            "kind": "biography",
            "title": "Legacy example",
            "subjectIds": ["p_one"],
            "sources": ["s_one"],
            "content": SAMPLE_CONTENT,
        }
    ]
    return index


class MigrationTests(unittest.TestCase):
    def test_migrates_inline_content_to_markdown_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy.json"
            source.write_text(json.dumps(legacy_index(), ensure_ascii=False), encoding="utf-8")
            destination = root / "new-vault"
            summary = migrate_legacy(source, destination)
            self.assertEqual(summary["schema"], SCHEMA)
            self.assertEqual(summary["dossiers"], 1)
            vault = Vault(destination)
            index = vault.load_index()
            self.assertEqual(index["revision"], 0)
            self.assertNotIn("content", index["dossiers"][0])
            self.assertEqual(index["dossiers"][0]["file"], "dossiers/d_example.md")
            self.assertEqual(
                (destination / "dossiers" / "d_example.md").read_text(encoding="utf-8"),
                SAMPLE_CONTENT,
            )
            self.assertTrue(vault.validate()["ok"])
            self.assertEqual(vault.get_dossier("d_example")["content"], SAMPLE_CONTENT)
            # The source file is untouched.
            self.assertEqual(source.read_text(encoding="utf-8"), json.dumps(legacy_index(), ensure_ascii=False))

    def test_refuses_non_empty_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy.json"
            source.write_text(json.dumps(legacy_index(), ensure_ascii=False), encoding="utf-8")
            destination = root / "existing"
            destination.mkdir()
            (destination / "other.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(VaultError):
                migrate_legacy(source, destination)

    def test_refuses_unknown_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = legacy_index()
            raw["schema"] = "family-vault/999"
            source = root / "legacy.json"
            source.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(VaultError):
                migrate_legacy(source, root / "new-vault")

    def test_migration_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy.json"
            source.write_text(json.dumps(legacy_index(), ensure_ascii=False), encoding="utf-8")
            destination = root / "new-vault"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "family_vault.migration",
                    "--legacy",
                    str(source),
                    "--vault",
                    str(destination),
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            summary = json.loads(completed.stdout)
            self.assertEqual(summary["dossiers"], 1)
            self.assertTrue(Vault(destination).validate()["ok"])


if __name__ == "__main__":
    unittest.main()
