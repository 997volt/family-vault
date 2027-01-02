"""Derived, offline comparison of source-snapshot text."""
from __future__ import annotations

import re
from collections import Counter

MAX_CHANGED_WORDS = 80


def _tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", str(text or "").lower(), flags=re.UNICODE)


def _unique_limited(tokens: list[str], limit: int = MAX_CHANGED_WORDS) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        result.append(token)
        if len(result) >= limit:
            break
    return result


def compare_snapshot_texts(left: str, right: str) -> dict[str, object]:
    """Compare two extracted snapshot texts without touching files or network.

    This is a word-multiset comparison: it reports total added/removed word
    counts and bounded unique excerpts. Reordering alone is detected as a
    text change but does not produce added/removed words.
    """
    left_text = str(left or "")
    right_text = str(right or "")
    result: dict[str, object] = {
        "comparable": bool(left_text.strip()) and bool(right_text.strip()),
        "changed": left_text != right_text,
        "status": "unavailable",
        "leftTextLength": len(left_text),
        "rightTextLength": len(right_text),
        "addedWordCount": 0,
        "removedWordCount": 0,
        "addedWords": [],
        "removedWords": [],
        "addedText": "",
        "removedText": "",
    }
    if not result["comparable"]:
        result["changed"] = False
        return result
    if not result["changed"]:
        result["status"] = "unchanged"
        return result
    left_tokens = _tokens(left_text)
    right_tokens = _tokens(right_text)
    common = Counter(left_tokens) & Counter(right_tokens)
    remaining = common.copy()
    added = []
    for token in right_tokens:
        if remaining[token] > 0:
            remaining[token] -= 1
        else:
            added.append(token)
    remaining = common.copy()
    removed = []
    for token in left_tokens:
        if remaining[token] > 0:
            remaining[token] -= 1
        else:
            removed.append(token)
    added_words = _unique_limited(added)
    removed_words = _unique_limited(removed)
    result.update(
        {
            "status": "changed",
            "addedWordCount": len(added),
            "removedWordCount": len(removed),
            "addedWords": added_words,
            "removedWords": removed_words,
            "addedText": " ".join(added_words),
            "removedText": " ".join(removed_words),
        }
    )
    return result
