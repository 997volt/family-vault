from __future__ import annotations

import copy
import unittest

from family_vault.schema import (
    SchemaError,
    compute_search_key,
    normalize_index,
    normalize_search,
)
from family_vault.validation import validate_index

from tests.helpers import sample_index


def search_payload(**overrides):
    payload = {
        "id": "w_one",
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
        "performedAt": "2027-01-01T12:00:00+00:00",
        "performedBy": "agent",
        "outcome": "no_match",
        "blockedReason": "",
        "resultSummary": "No synthetic record found.",
        "coverageNote": "Synthetic index covers 1890-1915.",
        "sourceIds": ["s_one"],
        "dossierIds": ["d_example"],
        "reviewAfter": "2028-01-01",
        "retryOf": "",
        "notes": "Synthetic search note.",
    }
    payload.update(overrides)
    return payload


class SearchSchemaTests(unittest.TestCase):
    def test_normalize_search_fills_defaults_and_query_key(self) -> None:
        result = normalize_search({"provider": "Geneteka", "outcome": "no_match"})
        self.assertEqual(result["id"], "")
        self.assertEqual(result["scope"], "person")
        self.assertEqual(result["query"]["names"], [])
        self.assertEqual(result["query"]["filters"], {})
        self.assertEqual(result["performedBy"], "unknown")
        self.assertTrue(result["queryKey"].startswith("sha256:"))
        self.assertEqual(len(result["queryKey"]), len("sha256:") + 64)
        self.assertEqual(result["queryKey"], compute_search_key(result))

    def test_query_key_ignores_case_diacritics_order_and_whitespace(self) -> None:
        first = normalize_search(search_payload())
        variant = search_payload(
            provider="  GENETEKA  ",
            collection=" baptisms ",
            query={
                "raw": "halaburda   1900",
                "names": ["HALABURDZIN", "halaburda"],
                "places": ["warszawa"],
                "dateFrom": "1900",
                "dateTo": "1915",
                "filters": {"parish": "sw. wojciech"},
            },
        )
        second = normalize_search(variant)
        self.assertEqual(first["provider"], "geneteka")
        self.assertEqual(first["query"]["dateFrom"], 1900)
        self.assertEqual(first["queryKey"], second["queryKey"])

    def test_query_key_differs_for_scope_of_search(self) -> None:
        base = normalize_search(search_payload())
        cases = [
            search_payload(provider="FamilySearch"),
            search_payload(collection="Marriages"),
            search_payload(query={**search_payload()["query"], "dateTo": 1916}),
            search_payload(query={**search_payload()["query"], "filters": {"parish": "Other"}}),
            search_payload(query={**search_payload()["query"], "names": ["Halaburda"]}),
        ]
        for variant in cases:
            self.assertNotEqual(base["queryKey"], normalize_search(variant)["queryKey"])

    def test_query_key_ignores_result_metadata(self) -> None:
        base = normalize_search(search_payload())
        other = normalize_search(
            search_payload(
                outcome="found",
                resultSummary="Different result",
                performedAt="2028-02-02T00:00:00+00:00",
                notes="Different note",
                reviewAfter="",
                retryOf="",
            )
        )
        self.assertEqual(base["queryKey"], other["queryKey"])

    def test_old_vault_without_searches_normalizes_to_empty_list(self) -> None:
        raw = sample_index()
        raw.pop("searches", None)
        result = normalize_index(raw)
        self.assertEqual(result["searches"], [])

    def test_valid_search_passes_validation(self) -> None:
        index = normalize_index(sample_index())
        index["searches"].append(normalize_search(search_payload()))
        report = validate_index(index)
        self.assertTrue(report["ok"], report)

    def test_search_validation_reports_bad_fields_and_references(self) -> None:
        index = normalize_index(sample_index())
        bad = normalize_search(search_payload())
        bad["outcome"] = "maybe"
        bad["scope"] = "world"
        bad["subjectIds"] = ["p_missing"]
        bad["sourceIds"] = ["s_missing"]
        bad["dossierIds"] = ["d_missing"]
        bad["researchIds"] = ["q_missing"]
        bad["reviewAfter"] = "next year"
        bad["query"]["dateFrom"] = 1920
        bad["query"]["dateTo"] = 1910
        index["searches"].append(bad)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        for fragment in (
            "outcome",
            "scope",
            "unknown person",
            "unknown source",
            "unknown dossier",
            "unknown research",
            "reviewAfter",
            "dateFrom",
        ):
            self.assertIn(fragment, joined)

    def test_query_key_tampering_is_reported(self) -> None:
        index = normalize_index(sample_index())
        item = normalize_search(search_payload())
        item["queryKey"] = "sha256:" + ("0" * 64)
        index["searches"].append(item)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("queryKey" in error for error in report["errors"]))

    def test_retry_of_must_reference_existing_search(self) -> None:
        index = normalize_index(sample_index())
        one = normalize_search(search_payload())
        index["searches"].append(one)
        second = normalize_search(
            search_payload(id="w_two", provider="Other", retryOf="w_missing")
        )
        index["searches"].append(second)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("retryOf" in error for error in report["errors"]))
        second["retryOf"] = "w_two"
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("cannot retry itself" in error for error in report["errors"]))
        second["retryOf"] = "w_one"
        report = validate_index(index)
        self.assertTrue(report["ok"], report)

    def test_missing_provider_and_date_order_are_errors(self) -> None:
        index = normalize_index(sample_index())
        bad = normalize_search(search_payload(provider=""))
        index["searches"].append(bad)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("provider" in error for error in report["errors"]))
        index = normalize_index(sample_index())
        bad = normalize_search(search_payload())
        bad["query"]["dateFrom"] = 1920
        bad["query"]["dateTo"] = 1910
        index["searches"].append(bad)
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("dateFrom" in error for error in report["errors"]))

    def test_non_object_filters_are_schema_error(self) -> None:
        with self.assertRaises(SchemaError):
            normalize_search(search_payload(query={"raw": "x", "filters": []}))

    def test_source_dedupe_fields_normalize_and_validate(self) -> None:
        index = normalize_index(sample_index())
        source = index["sources"][0]
        self.assertEqual(source["provider"], "")
        source.update(
            {
                "provider": "archive",
                "externalId": "A-1",
                "canonicalUrl": "https://example.test/a",
                "sourceType": "record",
            }
        )
        report = validate_index(index)
        self.assertTrue(report["ok"], report)
        source["provider"] = 1
        report = validate_index(index)
        self.assertFalse(report["ok"])
        self.assertTrue(any("provider" in error for error in report["errors"]))


if __name__ == "__main__":
    unittest.main()
