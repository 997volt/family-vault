# Oś czasu kopii i przegląd zmian — Faza 13

> **Status:** zrealizowane w Fazie 13 (2027-01-02). Decyzje architektoniczne: [ADR 0017](decisions/0017-snapshot-timeline.md).

## 1. Cel

Pokazać, jak zmieniała się treść źródła między kolejnymi kopiami i wyróżnić źródła, których najnowsza kopia różni się od poprzedniej. Wszystko jest wyliczane lokalnie z `extractedText` (Faza 12) — bez sieci i bez nowych pól w indeksie.

## 2. Zakres

- **Oś czasu źródła:** kopie widoczne dla źródła sortowane rosnąco po `capturedAt`, a przy remisie — po kolejności w indeksie.
- **Porównanie kolejnych kopii:** dla każdej pary (starsza → nowsza) wyliczany jest status:
  - `changed` — teksty się różnią,
  - `unchanged` — teksty identyczne,
  - `unavailable` — co najmniej jedna kopia nie ma tekstu (np. zeskanowany PDF bez OCR).
- **Porównanie słów:** liczby dodanych/usuniętych słów oraz ograniczone listy unikalnych słów (`addedWords`/`removedWords`, maks. 80) i teksty `addedText`/`removedText`.
- **Flaga w przeglądzie linków:** `textChanged` oznacza, że ostatnia para kopii ma status `changed`; taka pozycja wchodzi do `needsAttention` i jest widoczna w panelu **Przegląd linków**.
- **Ręczne porównanie:** dwa dowolne snapshoty przez `compare_snapshots`/`compareSnapshots` (dodane = prawy minus lewy).
- **Prywatność:** `--hide-private` pomija prywatne kopie na osi czasu, w porównaniach i w liczeniu `textChanged`; ukryte kopie nie są też porównywane.
- **UI:** inspektor źródła pokazuje sekcję **Historia zmian** z kartami zmian, licznikami i listami dodanych/usuniętych słów.

## 3. Interfejsy

- **Python:** `Vault.source_snapshot_timeline(source_id)` i `Vault.compare_snapshots(left_id, right_id)`.
- **CLI:** `snapshot-timeline SOURCE_ID`, `compare-snapshots LEFT_ID RIGHT_ID`.
- **MCP:** `get_snapshot_timeline` i `compare_snapshots` (odczyt).
- **JavaScript:** `Core.snapshotTimeline(index, sourceId)`, `Core.compareSnapshots(index, leftId, rightId)` oraz `Core.compareSnapshotTexts(left, right)`.
- **Przegląd linków:** `linkReview`/`link_review` z polem `textChanged` i licznikiem `counts.textChanged`.

## 4. Ograniczenia

- Porównanie jest **workowe (multizbiór)**: wykrywa zmianę kolejności jako `changed`, ale nie tworzy wtedy dodanych/usuniętych słów; nie pokazuje diffu pozycyjnego ani znaczników punktowych.
- Listy słów są unikalne i ograniczone do 80; pełne liczby są w `addedWordCount`/`removedWordCount`.
- Kopie bez wyodrębnionego tekstu dają status `unavailable`; nie jest to błąd danych.
- Brak OCR, diffu semantycznego i historii wersji poza kopiami.

## 5. Kryteria wyjścia

- [x] deterministyczne porównanie tekstów w Pythonie i JS,
- [x] oś czasu źródła i porównanie kolejnych kopii,
- [x] porównanie dwóch dowolnych kopii,
- [x] `textChanged` w przeglądzie linków i UI,
- [x] `--hide-private` pomija prywatne kopie,
- [x] CLI/MCP/UI i testy syntetyczne,
- [x] dokumentacja i ADR.

## 6. Powiązane

- [04-data-model.md](04-data-model.md)
- [06-ai-access.md](06-ai-access.md)
- [07-privacy-and-security.md](07-privacy-and-security.md)
- [09-testing-and-acceptance.md](09-testing-and-acceptance.md)
- [10-roadmap.md](10-roadmap.md)
- [14-link-review.md](14-link-review.md)
- [15-searchable-snapshots.md](15-searchable-snapshots.md)
- [17-source-refresh.md](17-source-refresh.md)
- [ADR 0016 — przeszukiwalne kopie](decisions/0016-searchable-snapshots.md)
- [ADR 0017 — oś czasu kopii](decisions/0017-snapshot-timeline.md)
