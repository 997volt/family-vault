from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from family_vault.storage import Vault, VaultError

from tests.helpers import SAMPLE_CONTENT, sample_index


def make_sample_vault(root: Path) -> Vault:
    vault = Vault.create(root)
    base = sample_index()
    base["dossiers"] = []
    vault.save_index(base)
    vault.create_dossier(sample_index()["dossiers"][0], SAMPLE_CONTENT)
    return vault


class PrivateFilterTests(unittest.TestCase):
    def test_hide_private_filters_reads_and_blocks_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            make_sample_vault(Path(tmp) / "vault")
            hidden = Vault(Path(tmp) / "vault", hide_private=True)
            self.assertEqual(hidden.list_dossiers(), [])
            with self.assertRaises(VaultError):
                hidden.get_dossier("d_example")
            self.assertEqual(hidden.search_all("Synthetic")["dossiers"], [])
            self.assertEqual(hidden.search_dossiers("Synthetic"), [])
            with self.assertRaises(VaultError):
                hidden.export_index_data()
            self.assertEqual(hidden.get_info()["counts"]["dossiers"], 0)

    def test_hide_private_blocks_private_writes_but_allows_public(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            make_sample_vault(Path(tmp) / "vault")
            hidden = Vault(Path(tmp) / "vault", hide_private=True)
            with self.assertRaises(VaultError):
                hidden.update_dossier("d_example", fields={"title": "Hidden"})
            with self.assertRaises(VaultError):
                hidden.delete_dossier("d_example")
            with self.assertRaises(VaultError):
                hidden.create_dossier({"title": "Private by default"}, "text")
            with self.assertRaises(VaultError):
                hidden.import_media_bytes(b"media", "scan.bin", {"privacy": "private"})
            created = hidden.create_dossier(
                {"title": "Public dossier", "privacy": "public"}, "public text"
            )
            self.assertEqual(created["privacy"], "public")


if __name__ == "__main__":
    unittest.main()
