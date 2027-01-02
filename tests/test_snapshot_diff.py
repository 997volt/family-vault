from __future__ import annotations

import unittest

from family_vault.snapshot_diff import compare_snapshot_texts


class SnapshotDiffTests(unittest.TestCase):
    def test_identical_text_is_unchanged(self) -> None:
        result = compare_snapshot_texts("Synthetic page text", "Synthetic page text")
        self.assertTrue(result["comparable"])
        self.assertFalse(result["changed"])
        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(result["addedWordCount"], 0)
        self.assertEqual(result["removedWordCount"], 0)

    def test_reports_added_and_removed_words(self) -> None:
        result = compare_snapshot_texts(
            "Synthetic old page with repeated repeated words",
            "Synthetic new page with repeated repeated words extra",
        )
        self.assertTrue(result["changed"])
        self.assertEqual(result["status"], "changed")
        self.assertEqual(result["addedWordCount"], 2)
        self.assertEqual(result["removedWordCount"], 1)
        self.assertEqual(result["addedWords"], ["new", "extra"])
        self.assertEqual(result["removedWords"], ["old"])
        self.assertIn("new extra", result["addedText"])
        self.assertEqual(result["removedText"], "old")

    def test_reordering_is_changed_without_word_counts(self) -> None:
        result = compare_snapshot_texts("one two", "two one")
        self.assertTrue(result["changed"])
        self.assertEqual(result["status"], "changed")
        self.assertEqual(result["addedWordCount"], 0)
        self.assertEqual(result["removedWordCount"], 0)

    def test_empty_or_whitespace_text_is_unavailable(self) -> None:
        for left, right in (("", "text"), ("text", ""), ("  ", "text")):
            result = compare_snapshot_texts(left, right)
            self.assertFalse(result["comparable"])
            self.assertEqual(result["status"], "unavailable")
            self.assertFalse(result["changed"] or result["addedWords"])

    def test_changed_words_are_bounded_and_unique(self) -> None:
        left = " ".join(f"old{index}" for index in range(100))
        right = " ".join(f"new{index}" for index in range(100))
        result = compare_snapshot_texts(left, right)
        self.assertEqual(result["addedWordCount"], 100)
        self.assertEqual(len(result["addedWords"]), 80)
        self.assertEqual(result["removedWords"], [f"old{index}" for index in range(80)])


if __name__ == "__main__":
    unittest.main()
