# Odświeżanie źródeł i przegląd — Faza 14

> **Status:** zrealizowane w Fazie 14 (2027-01-02). Decyzje architektoniczne: [ADR 0018](decisions/0018-source-refresh.md).

## 1. Cel

Zamienić przegląd linków i kopii w kolejkę pracy:

- źródło ma własny interwał przeglądu,
- przegląd wskazuje źródła bez kopii, z tylko jedną kopią, z nieświeżą najnowszą kopią, z przeterminowanym sprawdzeniem linku oraz z linkiem martwym/zmienionym,
- użytkownik może szybko oznaczyć link jako sprawdzony i filtrować panel według kategorii.

Wszystko pozostaje lokalne i sieciowo niezależne — aplikacja nadal nie sprawdza linków w internecie.

## 2. Model

- Źródło ma opcjonalne pole `reviewIntervalDays` (liczba całkowita 0–3650). `0` oznacza domyślne 365 dni; wartości dodatnie ustawiają indywidualny interwał.
- W przeglądzie linków (`link_review`/`linkReview`) każdy wiersz zawiera wyliczone `reviewIntervalDays` (efektywny interwał) i `reviewCutoff` (data graniczna).
- `stale` linku oznacza, że data `linkCheckedAt` jest starsza niż `reviewCutoff` źródła.
- `snapshotStale` oznacza, że najnowsza widoczna kopia ma `capturedAt` starszy niż `reviewCutoff`.
- `singleSnapshot` oznacza dokładnie jedną widoczną kopię; `missingSnapshot`/`withoutSnapshot` — brak kopii.
- `needsAttention` obejmuje: `unchecked`, `stale`, `deadOrChanged`, `textChanged` i `snapshotStale`. `singleSnapshot` i `missingSnapshot` są osobnymi flagami/grupami.
- Brak kopii, jedna kopia i nieświeża kopia nie zmieniają plików ani nie tworzą nowych rekordów.

## 3. Workflow w UI

- **Pole w edytorze źródła:** „Przegląd co (dni; 0 = domyślnie 365)”.
- **Inspektor źródła:** pokazuje efektywny interwał i przycisk **Oznacz jako sprawdzone**.
- **Panel Przegląd linków:**
  - filtry: wszystkie / wymagające uwagi / nieświeże kopie / tylko jedna kopia / bez kopii,
  - grupy źródeł z licznikami,
  - przycisk **Sprawdzone** przy pozycjach: ustawia `linkCheckedAt` na dzisiejszą datę UTC i zmienia `linkStatus: unknown` na `alive`; statusy `dead`/`changed` zostają bez zmian (do edycji ręcznej).
- Przycisk nie pyta o potwierdzenie; zmiana jest zwykłą edycją w pamięci i można ją cofnąć w historii albo odrzucić bez zapisu.

## 4. Interfejsy i prywatność

- Pola `reviewIntervalDays`, `reviewCutoff`, `snapshotStale`, `singleSnapshot` są dostępne w `link_review`/`linkReview` i CLI/MCP `link-review`/`get_link_review`.
- Interwał i status linku można ustawiać istniejącym `update_source`/`update-source`; UI robi to lokalnie.
- `--hide-private` wpływa na widoczne kopie: ukryta kopia nie liczy się do `snapshotCount`, `latestSnapshotAt`, `snapshotStale` ani `singleSnapshot`.
- Brak nowych połączeń sieciowych i nowych zależności.

## 5. Kryteria wyjścia

- [x] `reviewIntervalDays` w schemacie, walidacji i normalizacji Python/JS,
- [x] per-source `reviewCutoff`, `stale`, `snapshotStale`, `singleSnapshot` i liczniki,
- [x] `needsAttention` uwzględnia nieświeżą kopię,
- [x] filtry panelu, grupy i szybkie **Sprawdzone** w UI,
- [x] edycja interwału w edytorze źródła i podgląd w inspektorze,
- [x] `--hide-private` i brak sieci,
- [x] testy syntetyczne, dokumentacja i ADR.

## 6. Powiązane

- [04-data-model.md](04-data-model.md)
- [14-link-review.md](14-link-review.md)
- [16-snapshot-timeline.md](16-snapshot-timeline.md)
- [10-roadmap.md](10-roadmap.md)
- [ADR 0015 — przegląd linków](decisions/0015-link-review.md)
- [ADR 0018 — odświeżanie źródeł](decisions/0018-source-refresh.md)
