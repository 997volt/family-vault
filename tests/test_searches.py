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


def search_data(**overrides):
    data = {
        "provider": "Geneteka",
        "collection": "Baptisms",
        "scope": "person",
        "subjectIds": ["p_one"],
        "researchIds": [],
        "query": {
            "raw": "Hałaburda 1900",
            "names": ["Hałaburda", "Hałaburdzin"],
            "places": ["Warszawa"],
            "dateFrom": 1900,
            "dateTo": 1915,
            "filters": {"parish": "Św. Wojciech"},
        },
        "performedBy": "agent",
        "outcome": "no_match",
        "resultSummary": "No synthetic record found.",
        "coverageNote": "Synthetic index covers 1890-1915.",
        "sourceIds": ["s_one"],
        "dossierIds": ["d_example"],
        "reviewAfter": "2999-01-01",
        "notes": "Synthetic search note.",
    }
    data.update(overrides)
    return data


class SearchStorageTests(unittest.TestCase):
    def test_search_crud_and_query_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            created = vault.create_search(search_data())
            self.assertEqual(created["search"]["id"][:2], "w_")
            self.assertEqual(created["search"]["performedBy"], "agent")
            self.assertEqual(created["duplicateIds"], [])
            self.assertTrue(created["search"]["queryKey"].startswith("sha256:"))
            search_id = created["search"]["id"]
            updated = vault.update_search(
                search_id,
                {"outcome": "found", "resultSummary": "Synthetic result"},
                expected_revision=created["revision"],
            )
            self.assertEqual(updated["search"]["outcome"], "found")
            self.assertEqual(updated["search"]["queryKey"], created["search"]["queryKey"])
            self.assertEqual(vault.get_info()["counts"]["searches"], 1)
            self.assertEqual(len(vault.list_searches(outcome="found")), 1)
            self.assertEqual(len(vault.list_searches(outcome="blocked")), 0)
            self.assertEqual(vault.get_search(search_id)["id"], search_id)
            self.assertEqual(vault.list_searches(provider="GENETEKA")[0]["id"], search_id)
            self.assertTrue(vault.validate()["ok"])
            deleted = vault.delete_search(search_id)
            self.assertEqual(deleted["deleted"], {"type": "search", "id": search_id})
            self.assertEqual(vault.list_searches(), [])

    def test_fresh_duplicate_requires_retry_or_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.create_search(search_data())
            with self.assertRaises(VaultError) as context:
                vault.create_search(search_data(provider="  geneteka "))
            self.assertIn("fresh duplicate", str(context.exception))
            self.assertIn(first["search"]["id"], str(context.exception))
            retry = vault.create_search(search_data(retryOf=first["search"]["id"]))
            self.assertEqual(retry["search"]["retryOf"], first["search"]["id"])
            forced = vault.create_search(search_data(), allow_duplicate=True)
            self.assertIn(first["search"]["id"], forced["duplicateIds"])
            # A search for another person is distinct coverage and is not blocked.
            other = vault.create_search(
                search_data(subjectIds=["p_two"], allow_duplicate=False)
            )
            self.assertEqual(other["search"]["subjectIds"], ["p_two"])
            # Filters can be inspected through a read-only duplicate probe.
            duplicates = vault.find_search_duplicates(search_data(subjectIds=["p_two"]))
            self.assertEqual({item["id"] for item in duplicates}, {other["search"]["id"]})

    def test_stale_search_allows_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.create_search(search_data(reviewAfter="2000-01-01"))
            second = vault.create_search(search_data())
            self.assertNotEqual(first["search"]["id"], second["search"]["id"])
            coverage = vault.search_coverage("p_one")
            self.assertEqual(coverage[0]["lastOutcome"], "no_match")
            self.assertEqual(coverage[0]["searchCount"], 2)
            self.assertFalse(coverage[0]["stale"])

    def test_update_search_recomputes_key_and_checks_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.create_search(search_data())
            second = vault.create_search(search_data(provider="Other"))
            updated = vault.update_search(
                second["search"]["id"],
                {"provider": "Other", "resultSummary": "Only notes changed"},
            )
            self.assertEqual(updated["search"]["queryKey"], second["search"]["queryKey"])
            with self.assertRaises(VaultError):
                vault.update_search(
                    second["search"]["id"], {"provider": "geneteka"}, allow_duplicate=False
                )
            moved = vault.update_search(
                second["search"]["id"], {"provider": "geneteka"}, allow_duplicate=True
            )
            self.assertIn(first["search"]["id"], moved["duplicateIds"])
            self.assertTrue(vault.validate()["ok"])

    def test_search_text_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            vault.create_search(search_data())
            self.assertEqual(len(vault.search_searches("baptisms")), 1)
            self.assertEqual(len(vault.search_searches("synthetic index")), 1)
            self.assertEqual(len(vault.search_searches("absent-term")), 0)
            self.assertEqual(len(vault.search_searches("")), 1)

    def test_coverage_is_derived_and_latest_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.create_search(search_data(performedAt="2027-01-01T10:00:00+00:00", reviewAfter="2000-01-01"))
            latest = vault.create_search(
                search_data(provider="Other", performedAt="2027-01-02T10:00:00+00:00")
            )
            stale_latest = vault.create_search(
                search_data(
                    provider="Other",
                    subjectIds=["p_two"],
                    performedAt="2027-01-02T10:00:00+00:00",
                    reviewAfter="2000-01-01",
                )
            )
            coverage = vault.search_coverage()
            self.assertEqual(len(coverage), 3)
            by_key = {(row["personId"], row["provider"]): row for row in coverage}
            self.assertEqual(by_key[("p_one", "geneteka")]["lastSearchId"], first["search"]["id"])
            self.assertTrue(by_key[("p_one", "geneteka")]["stale"])
            self.assertEqual(by_key[("p_one", "other")]["lastSearchId"], latest["search"]["id"])
            self.assertEqual(by_key[("p_two", "other")]["lastSearchId"], stale_latest["search"]["id"])
            p_one = vault.search_coverage("p_one")
            self.assertEqual(len(p_one), 2)
            with self.assertRaises(VaultError):
                vault.search_coverage("p_missing")

    def test_delete_references_clean_searches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            research = vault.create_research({"question": "Synthetic question"})
            research_id = research["research"]["id"]
            created = vault.create_search(
                search_data(researchIds=[research_id])
            )
            retry = vault.create_search(
                search_data(provider="Other", retryOf=created["search"]["id"])
            )
            vault.delete_person("p_one")
            self.assertEqual(vault.get_search(created["search"]["id"])["subjectIds"], [])
            vault.delete_source("s_one")
            self.assertEqual(vault.get_search(created["search"]["id"])["sourceIds"], [])
            vault.delete_dossier("d_example")
            self.assertEqual(vault.get_search(created["search"]["id"])["dossierIds"], [])
            vault.delete_research(research_id)
            self.assertEqual(vault.get_search(created["search"]["id"])["researchIds"], [])
            vault.delete_search(created["search"]["id"])
            self.assertEqual(vault.get_search(retry["search"]["id"])["retryOf"], "")
            self.assertTrue(vault.validate()["ok"])

    def test_source_duplicate_fields_and_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = make_sample_vault(Path(tmp) / "vault")
            first = vault.create_source(
                {
                    "id": "s_two",
                    "title": "Synthetic record",
                    "author": "Author",
                    "date": "1900",
                    "provider": "Archive",
                    "externalId": "A-1",
                    "canonicalUrl": "https://example.test/record/1",
                    "sourceType": "record",
                }
            )
            self.assertEqual(first["duplicateSourceIds"], [])
            by_external = vault.create_source(
                {
                    "id": "s_three",
                    "title": "Other title",
                    "provider": "archive",
                    "externalId": "A-1",
                }
            )
            self.assertIn("s_two", by_external["duplicateSourceIds"])
            by_url = vault.find_source_duplicates(
                {"id": "s_probe", "title": "Other", "url": "https://example.test/record/1"}
            )
            self.assertIn("s_two", {item["id"] for item in by_url})
            by_identity = vault.find_source_duplicates(
                {"title": "synthetic record", "author": "AUTHOR", "date": "1900"}
            )
            self.assertIn("s_two", {item["id"] for item in by_identity})
            self.assertNotIn("s_two", {item["id"] for item in vault.find_source_duplicates({"title": "No match"})})

    def test_hide_private_hides_and_blocks_searches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "vault"
            make_sample_vault(root)
            created = Vault(root).create_search(search_data())
            hidden = Vault(root, hide_private=True)
            self.assertEqual(hidden.list_searches(), [])
            self.assertEqual(hidden.search_searches("synthetic"), [])
            self.assertEqual(hidden.search_coverage(), [])
            self.assertEqual(hidden.find_search_duplicates(search_data()), [])
            self.assertEqual(hidden.get_info()["counts"]["searches"], 0)
            with self.assertRaises(VaultError):
                hidden.get_search(created["search"]["id"])
            with self.assertRaises(VaultError):
                hidden.create_search(search_data(allow_duplicate=True))
            with self.assertRaises(VaultError):
                hidden.update_search(created["search"]["id"], {"outcome": "found"})
            with self.assertRaises(VaultError):
                hidden.delete_search(created["search"]["id"])


if __name__ == "__main__":
    unittest.main()
