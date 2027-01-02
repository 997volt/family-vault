# Przegląd linków i kopii źródeł — Faza 11

> **Status:** zrealizowane w Fazie 11 (2027-01-02). Decyzje architektoniczne: [ADR 0015](decisions/0015-link-review.md).

## 1. Cel

Dać użytkownikowi i agentowi **lokalny, sieciowo niezależny** obraz stanu linków źródeł oraz pokrycia ich kopiami. Widok nie sprawdza stron w internecie — pokazuje wyłącznie dane zapisane w vaultcie: `sources.linkStatus`, `sources.linkCheckedAt` i media z `role: source_snapshot`.

## 2. Model i definicje

Przegląd jest wyliczany, nie jest nową encją ani listą w indeksie.

Dla każdego źródła z niepustym `url` (albo `canonicalUrl`, gdy `url` jest puste):

- `reviewIntervalDays` — efektywny interwał: dodatnia wartość źródła albo domyślne 365 dni (`reviewIntervalDays: 0`),
- `reviewCutoff` — dzień odniesienia minus efektywny interwał,
- `unchecked` — brak poprawnej daty `linkCheckedAt` albo `linkStatus` równe `unknown`,
- `stale` — data `linkCheckedAt` jest starsza niż `reviewCutoff`,
- `deadOrChanged` — `linkStatus` równe `dead` lub `changed`,
- `textChanged` — najnowsza para kopii źródła ma różny tekst (Faza 13); kopie bez tekstu nie ustawiają flagi,
- `snapshotStale` — najnowsza widoczna kopia ma `capturedAt` starszy niż `reviewCutoff`,
- `singleSnapshot` — dokładnie jedna widoczna kopia,
- `missingSnapshot` — brak widocznego media z `role: source_snapshot` powiązanego przez `sourceId`,
- `needsAttention` — `unchecked` lub `stale` lub `deadOrChanged` lub `textChanged` lub `snapshotStale` (`singleSnapshot` i `missingSnapshot` są osobnymi kategoriami).

Próg 365 dni jest stałą `LINK_REVIEW_MAX_AGE_DAYS`; dzień odniesienia można podać jawnie (`today`, `YYYY-MM-DD`) w API/CLI/MCP, żeby wyniki były testowalne i deterministyczne.

## 3. Interfejsy

- **Python:** `Vault.link_review(today=None)` zwraca `today`, `cutoff`, `maxAgeDays`, `counts` i listę `sources` z wyliczonymi flagami (w tym `textChanged`).
- **CLI:** `family-vault link-review [--today YYYY-MM-DD]`.
- **MCP:** narzędzie odczytu `get_link_review` z opcjonalnym `today`.
- **JavaScript:** `Core.linkReview(index, today)` — te same pola i progi co w Pythonie.
- **UI:** panel **Przegląd linków** w zakładce **Źródła** z podsumowaniem, filtrem (wszystkie / wymagające uwagi / nieświeże kopie / tylko jedna kopia / bez kopii), grupami źródeł i szybkim przyciskiem **Sprawdzone**. Kliknięcie pozycji otwiera inspektora źródła, w którym można dodać kopię, wyodrębnić tekst, zmienić status linku i oznaczyć go jako sprawdzony.

## 4. Prywatność i granice

- Widok nie wykonuje żadnych żądań sieciowych i nie korzysta z `localStorage`/`IndexedDB`.
- `--hide-private` ukrywa prywatne kopie przed liczeniem i listą; wpływa to na widoczny `snapshotCount`, `latestSnapshotAt`, `snapshotStale` i `singleSnapshot`, zgodnie z zasadą, że filtr aplikacji nie ujawnia ukrytych rekordów.
- Źródła bez URL nie wchodzą do przeglądu; książki i dane rodzinne nie są sztucznie oznaczane jako brakujące linki.
- `linkStatus`/`linkCheckedAt` nadal są wpisywane ręcznie lub przez agenta; przegląd nie twierdzi, że link jest w danym momencie osiągalny.

## 5. Kryteria wyjścia

- [x] przegląd wyliczany z istniejących pól, bez nowej encji,
- [x] Python/CLI/MCP/JS mają spójne progi i nazwy pól,
- [x] `--hide-private` nie ujawnia prywatnych kopii,
- [x] testy syntetyczne dla `unchecked`, `stale`, `dead`/`changed`, braku kopii, interwału źródła, nieświeżej kopii i `today`,
- [x] UI pokazuje panel i otwiera źródło; brak żądań sieciowych,
- [x] dokumentacja i ADR są aktualne.

## 6. Powiązane

- [04-data-model.md](04-data-model.md)
- [06-ai-access.md](06-ai-access.md)
- [07-privacy-and-security.md](07-privacy-and-security.md)
- [10-roadmap.md](10-roadmap.md)
- [13-source-snapshots.md](13-source-snapshots.md)
- [15-searchable-snapshots.md](15-searchable-snapshots.md)
- [16-snapshot-timeline.md](16-snapshot-timeline.md)
- [17-source-refresh.md](17-source-refresh.md)
- [ADR 0014 — kopie źródeł](decisions/0014-source-snapshots.md)
