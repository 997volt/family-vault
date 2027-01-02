# ADR 0017 — oś czasu kopii i przegląd zmian

- **Status:** zaakceptowane
- **Data:** 2027-01-02
- **Kontekst:** Faza 12 daje kopiom tekst pochodny (`extractedText`). Kolejnym krokiem jest pokazanie zmian między kopiami i wyróżnienie źródeł, których najnowsza kopia różni się od poprzedniej — lokalnie, bez nowych zależności.

## Decyzja

- Oś czasu jest wyliczana z istniejących mediów `source_snapshot`; nie powstaje nowa encja, pole ani plik.
- Kolejność: `capturedAt` rosnąco, remis rozstrzyga kolejność w indeksie.
- Porównanie tekstów jest workowe (multizbiór):
  - `changed` = teksty różnią się dokładnie; `unchanged` = identyczne; `unavailable` = brak tekstu w którejś kopii;
  - `addedWords`/`removedWords` to unikalne listy (maks. 80) w kolejności występowania; `addedWordCount`/`removedWordCount` są pełnymi liczbami;
  - zmiana samej kolejności słów daje `changed` z zerowymi licznikami.
- Porównanie dwóch kopii: `compare_snapshots(left, right)` — dodane = prawy minus lewy; funkcje są identyczne w Pythonie (`snapshot_diff.py`) i JS (`compareSnapshotTexts`).
- `link_review`/`linkReview` dostaje `textChanged` (ostatnia para kopii jest `changed`) i licznik `textChanged`; `textChanged` wchodzi do `needsAttention`. `changed` pozostaje zarezerwowane dla `linkStatus: changed`.
- `--hide-private` pomija prywatne kopie w osi czasu, porównaniach i liczeniu `textChanged`.
- CLI: `snapshot-timeline`, `compare-snapshots`; MCP: `get_snapshot_timeline`, `compare_snapshots`; UI: **Historia zmian** w inspektorze źródła i flaga w panelu **Przegląd linków**.
- Brak OCR i diffu semantycznego; porównanie nie modyfikuje plików ani tekstu pochodnego.

## Konsekwencje

### Pozytywne

- Użytkownik szybko widzi, które źródła zmieniły treść od poprzedniej kopii.
- Spójne, deterministyczne wyniki w Pythonie i JS; brak nowych pól i migracji.
- Przegląd linków łączy stan linku, pokrycie kopiami i zmianę treści.

### Negatywne

- Multizbiór nie pokazuje kontekstu zmiany ani kolejności; przestawienie słów nie ma dodatkowych/usuniętych słów.
- Długie listy zmian są ograniczone do 80 unikalnych słów; pełny tekst pozostaje w kopii i `extractedText`.
- Kopie bez tekstu wymagają OCR lub ręcznej ekstrakcji, żeby dały się porównać.

## Powiązane

- [14-link-review.md](../14-link-review.md)
- [15-searchable-snapshots.md](../15-searchable-snapshots.md)
- [16-snapshot-timeline.md](../16-snapshot-timeline.md)
- [ADR 0016 — przeszukiwalne kopie](0016-searchable-snapshots.md)
