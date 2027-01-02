# Roadmap

## Status

- **Faza 0 — plan:** zakończona.
- **Faza 1 — fundament danych:** zakończona. Kod w `family_vault/`, testy w `tests/`.
- **Faza 2 — UI tylko do odczytu:** zakończona. Kod w `app/`, testy Node w `app/tests/`.
- **Faza 3 — edycja i bezpieczeństwo zapisu:** zakończona. Edytor w `app/`, zapis katalogowy i eksport ZIP.
- **Faza 4 — MCP i CLI dla agentów:** zakończona. Odczyt i zapis, domyślnie read-only, zapis za `--allow-write`, opcjonalny audyt.
- **Faza 5 — import, eksport, wyszukiwanie:** zakończona. Import Markdown, ZIP i indeks, wyszukiwanie pełnotekstowe.
- **Faza 6 — dopracowanie i rozszerzenia:** zakończona dla wybranego zakresu. Usuwanie dokumentów, nowy vault, media, badania, undo/redo.
- **Faza 7 — prywatność, historia i import strukturalny:** zakończona. Filtry eksportu, profile, `--hide-private`, historia kopii, dostępność i CSV/GEDCOM.
- **Faza 8 — interoperacyjność i jakość:** zakończona. Import/eksport CSV/GEDCOM w UI, podgląd historii i paczka kopii, indeks wyszukiwania, paginacja, dostępność.
- **Faza 9 — dziennik kwerend badawczych:** zakończona. Szczegóły: [12-research-ledger.md](12-research-ledger.md), [ADR 0013](decisions/0013-research-search-ledger.md).
- **Faza 10 — kopie źródeł internetowych:** zakończona. Szczegóły: [13-source-snapshots.md](13-source-snapshots.md), [ADR 0014](decisions/0014-source-snapshots.md).
- **Faza 11 — lokalny przegląd linków i kopii:** zakończona. Szczegóły: [14-link-review.md](14-link-review.md), [ADR 0015](decisions/0015-link-review.md).
- **Faza 12 — przeszukiwalne kopie źródeł:** zakończona. Szczegóły: [15-searchable-snapshots.md](15-searchable-snapshots.md), [ADR 0016](decisions/0016-searchable-snapshots.md).
- **Faza 13 — oś czasu kopii i przegląd zmian:** zakończona. Szczegóły: [16-snapshot-timeline.md](16-snapshot-timeline.md), [ADR 0017](decisions/0017-snapshot-timeline.md).
- **Faza 14 — odświeżanie źródeł i przegląd:** zakończona. Szczegóły: [17-source-refresh.md](17-source-refresh.md), [ADR 0018](decisions/0018-source-refresh.md).
- **Kolejne opcjonalne:** dalsza optymalizacja bardzo dużych vaultów i multimediów, szyfrowanie (odroczone).

## Faza 1 — fundament danych (zakończona)

> Zrealizowane: schemat v2, walidacja, magazyn wariantu B, rewizje, backupy, migracja, CLI/MCP read-only i testy syntetyczne.

Zakres:

- wspólny schemat `family-vault/2`,
- walidator (osoby, relacje, wydarzenia, źródła, dokumenty, ścieżki),
- odczyt/zapis indeksu,
- odczyt/zapis `dossiers/*.md`,
- hash/rozmiar/rewizja,
- kopie zapasowe,
- migracja z modelu jednoplikowego,
- CLI tylko do odczytu + `validate`.

Kryteria wyjścia:

- testy walidacji i wariantu B przechodzą,
- uszkodzony vault nie jest zapisywany,
- ścieżki poza `dossiers/` są odrzucane,
- testy prywatności przechodzą.

## Faza 2 — UI tylko do odczytu (zakończona)

> Zrealizowane: statyczny UI w `app/`, katalog/ZIP/fallback, drzewo, osoby, fakty, chronologia, czytnik Markdown, źródła, walidacja, testy Node.

Zakres:

- ekran startowy: otwórz vault / ZIP,
- drzewo potomków,
- lista osób i wyszukiwanie,
- inspektor osoby (fakty),
- chronologia wydarzeń,
- podgląd dokumentów Markdown,
- źródła,
- raport walidacji.

Kryteria wyjścia:

- brak żądań sieciowych,
- brak zapisu danych w przeglądarce,
- wczytywanie treści dokumentów z plików,
- czytelne błędy dla brakujących plików i złego schematu.

## Faza 3 — edycja i bezpieczeństwo zapisu (zakończona)

> Zrealizowane: edycja osób, relacji, wydarzeń, źródeł i dokumentów, podgląd Markdown, jawny zapis, kontrola rewizji i hashów, backupy, wycofywanie zapisu plików, tryb ZIP z eksportem.

Zakres:

- edycja osób, relacji, wydarzeń, źródeł,
- edytor dokumentów Markdown + podgląd,
- zapis treści + metadanych,
- rewizja i konflikty,
- kopie zapasowe,
- obsługa osieroconych plików,
- tryb ZIP dla przeglądarek bez File System Access API.

Kryteria wyjścia:

- konflikt rewizji nie nadpisuje danych,
- hash/rozmiar aktualizowane,
- użytkownik widzi niezapisane zmiany,
- błąd zapisu nie zostawia połowy operacji (lub jest jasno raportowany).

## Faza 4 — MCP i CLI dla agentów (zakończona)

> Zrealizowane: CRUD osób, relacji, wydarzeń, źródeł i dokumentów w CLI i MCP, domyślny read-only, `--allow-write`, `expectedRevision`, blokady i backupy, kaskadowe usuwanie referencji, opcjonalny audyt lokalny.

Zakres:

- MCP po stdio,
- narzędzia odczytu,
- narzędzia zapisu jawne przez `--allow-write`,
- CLI z tym samym zestawem operacji,
- walidacja granic vaulta,
- obsługa konfliktów,
- opcjonalny lokalny audyt.

Kryteria wyjścia:

- read-only nie widzi/nie pozwala na zapis,
- brak dostępu poza vault,
- testy MCP/CLI,
- dokumentacja konfiguracji klienta.

## Faza 5 — import, eksport, wyszukiwanie (zakończona)

> Zrealizowane: import Markdown (CLI/MCP/UI), bezpieczny round-trip ZIP (CLI/UI), eksport/import indeksu, wyszukiwanie pełnotekstowe w UI i API, raporty błędów/ostrzeżeń.

Zakres:

- import istniejących plików Markdown,
- rozszerzony eksport/import ZIP,
- wyszukiwanie pełnotekstowe,
- import/eksport indeksu,
- raporty błędów.

Kryteria wyjścia:

- round-trip ZIP bez utraty danych,
- import nie nadpisuje bez potwierdzenia,
- wyszukiwanie obejmuje treść dokumentów.

## Faza 6 — dopracowanie i rozszerzenia (zakończona dla wybranego zakresu)

> Zrealizowane: usuwanie dokumentów z UI, nowy pusty vault, import wielu Markdownów, media (upload/backupy/ZIP), badania i hipotezy (UI/CLI/MCP), undo/redo w sesji.

Pozostałe kandydatury (poza wybranym zakresem Fazy 6):

- filtr eksportu według `privacy`,
- profile uprawnień agentów,
- przeglądanie kopii zapasowych w UI,
- dostępność i klawiatura,
- większe testy wydajności.

## Odroczone decyzje

- szyfrowanie vaulta — patrz ADR 0003,
- hosting/cloud — poza zakresem,
- wieloużytkownikowość — poza zakresem,
- automatyczna ekstrakcja AI do faktów — wymaga osobnej decyzji i zgody użytkownika.

## Zasady realizacji

- Najpierw schemat, walidacja i bezpieczeństwo zapisu.
- Potem odczyt UI; dopiero potem edycja.
- MCP nie może wyprzedzić walidacji i granic dostępu.
- Każda faza kończy się testami prywatności.
- Żadna faza nie dodaje danych użytkownika do repozytorium.


## Faza 7 — prywatność, historia i import strukturalny (zakończona)

> Zrealizowane: filtr eksportu według `privacy` i redakcja pól, profile `reader/editor/admin`, `--hide-private`, historia kopii w UI, skróty klawiaturowe/debounce/lazy media oraz import CSV i podstawowy GEDCOM przez CLI/MCP.


## Faza 8 — interoperacyjność i jakość (zakończona)

> Zrealizowane: import/eksport CSV/GEDCOM w UI i CLI/MCP, podgląd przywracania z dopasowaniem plików, paczka kopii ZIP, indeks wyszukiwania, paginacja list/wyników, pułapka fokusu, skip link i `aria-live`.

## Faza 9 — dziennik kwerend badawczych (zakończona)

> **Status:** zrealizowane. Plan i opis wdrożenia: [12-research-ledger.md](12-research-ledger.md); decyzje: [ADR 0013](decisions/0013-research-search-ledger.md).

Cel: prowadzić w vaultcie rejestr kwerend internetowych — także nieudanych i zablokowanych — żeby nie powtarzać tych samych wyszukiwań i oddzielić serwis, kwerendę, źródło oraz ustalenie.

Zrealizowany zakres:

- nowa sekcja `searches` w indeksie vaulta (prefiks ID `w_...`, stare vaulty normalizują się do `searches: []`),
- statusy `found`/`no_match`/`partial`/`blocked`/`error`, deterministyczny `queryKey` (SHA-256; Python i JS), `reviewAfter` i `retryOf`,
- powiązania z osobami, badaniami, źródłami i dokumentami z czyszczeniem referencji przy usuwaniu,
- pola deduplikacji źródeł (`provider`, `externalId`, `canonicalUrl`, `sourceType`) i pomocnik duplikatów,
- widok pokrycia osoby/serwisu wyliczany z kwerend,
- CLI/MCP (odczyt, zapis, wykrywanie duplikatów) i UI (zakładka **Badania**: lista, filtry, pokrycie, edytor),
- świeże duplikaty blokowane bez `retryOf`/jawnego potwierdzenia; dziennik prywatny (poza eksportem `public`/`family`, ukrywany przez `--hide-private`).

Testy: `tests/test_search_schema.py`, `tests/test_searches.py`, `tests/test_search_interfaces.py` oraz `app/tests/core.test.js`.

Poza zakresem: automatyczne scrapowanie internetu, katalog serwisów i osobna encja `findings`.

## Faza 10 — kopie źródeł internetowych (zakończona)

> **Status:** zrealizowane. Plan i opis wdrożenia: [13-source-snapshots.md](13-source-snapshots.md); decyzje: [ADR 0014](decisions/0014-source-snapshots.md).

Cel: zachować kopię źródła z chwili dostępu, żeby wygaśnięcie linku lub zmiana strony nie odbierała możliwości weryfikacji. Źródło pozostaje w `sources`; kopia jest osobnym plikiem powiązanym z nim w `media`, a nie zamiennikiem źródła.

Zrealizowany zakres:

- `media` z `role: source_snapshot` powiązane przez `sourceId` (PDF/obraz/tekst/HTML),
- pola kopii: `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`; wymagane `sourceId`, `capturedAt`, `captureMethod`,
- wiele kopii jednego źródła, bez nadpisywania starszych,
- `linkStatus` (`unknown`/`alive`/`dead`/`changed`) i `linkCheckedAt` w źródłach,
- świadomy import plików przez UI oraz istniejące `import_media` w CLI/MCP; bez pobierania stron przez aplikację,
- widok kopii i formularz metadanych w inspektorze źródła; HTML/SVG/XML do pobrania, PDF/obraz do podglądu,
- kopie objęte ZIP-em, kopiami zapasowymi i filtrem prywatności; usunięcie źródła usuwa kopie po backupie do `backups/media`.

Testy: `tests/test_snapshot_schema.py`, `tests/test_source_snapshots.py` oraz testy JS w `app/tests/core.test.js`.

Poza zakresem: automatyczne pobieranie stron, headless browser, scrapowanie, obchodzenie paywalli, OCR i nowa top-level encja `snapshots`.

## Faza 12 — przeszukiwalne kopie źródeł (zakończona)

> **Status:** zrealizowane. Opis: [15-searchable-snapshots.md](15-searchable-snapshots.md); decyzje: [ADR 0016](decisions/0016-searchable-snapshots.md).

Cel: umożliwić wyszukiwanie fraz w treści zapisanych kopii źródeł, bez sieci i bez zewnętrznych bibliotek.

Zrealizowany zakres:

- `media.extractedText` jako pochodny tekst HTML/PDF/tekst, normalizowany i ograniczony do 200 000 znaków; plik i hash bez zmian,
- automatyczna ekstrakcja przy imporcie kopii + backfill `extract-snapshots`/`extract_snapshots` i przycisk w inspektorze źródła,
- `Vault.search_snapshots`, `Core.searchSnapshots`, CLI `search-snapshots` i MCP `search_snapshots` z filtrami źródła/dossier,
- `search_all`/`searchAll` zwracają sekcję `snapshots`; UI pokazuje grupę **Kopie źródeł** i podgląd tekstu kopii,
- `--hide-private` i filtry eksportu obejmują tekst pochodny; brak żądań sieciowych.

Testy: `tests/test_snapshot_text.py`, `tests/test_snapshot_search.py` oraz testy JS w `app/tests/core.test.js`.

## Faza 13 — oś czasu kopii i przegląd zmian (zakończona)

> **Status:** zrealizowane. Opis: [16-snapshot-timeline.md](16-snapshot-timeline.md); decyzje: [ADR 0017](decisions/0017-snapshot-timeline.md).

Cel: pokazać zmiany treści między kolejnymi kopiami źródła i wyróżnić źródła wymagające przeglądu, bez sieci i nowych pól.

Zrealizowany zakres:

- `compare_snapshot_texts`/`compareSnapshotTexts`: status `changed`/`unchanged`/`unavailable`, liczniki słów i ograniczone listy unikalnych słów,
- `Vault.source_snapshot_timeline`/`Core.snapshotTimeline` i `compare_snapshots`/`compareSnapshots`,
- CLI `snapshot-timeline`, `compare-snapshots`; MCP `get_snapshot_timeline`, `compare_snapshots`,
- `textChanged` i licznik w przeglądzie linków; UI **Historia zmian** w inspektorze źródła,
- `--hide-private` pomija prywatne kopie; brak zmian w plikach i hasłach.

Testy: `tests/test_snapshot_diff.py`, `tests/test_snapshot_timeline.py` oraz testy JS w `app/tests/core.test.js`.

## Faza 14 — odświeżanie źródeł i przegląd (zakończona)

> **Status:** zrealizowane. Opis: [17-source-refresh.md](17-source-refresh.md); decyzje: [ADR 0018](decisions/0018-source-refresh.md).

Cel: zamienić przegląd w kolejkę pracy z per-źródłowym interwałem, flagami nieświeżych/pojedynczych kopii i szybkim oznaczaniem sprawdzenia.

Zrealizowany zakres:

- `reviewIntervalDays` (0–3650; 0 = domyślne 365) w źródle, walidacji Python/JS i przeglądzie,
- `reviewCutoff`, `snapshotStale`, `singleSnapshot` i liczniki; `needsAttention` obejmuje nieświeżą kopię,
- filtry panelu **Przegląd linków** (wszystkie / wymagające uwagi / nieświeże kopie / tylko jedna kopia / bez kopii),
- grupy **Nieświeże kopie** i **Tylko jedna kopia**, przycisk **Sprawdzone** w panelu i inspektorze źródła,
- edycja interwału w edytorze źródła i podgląd w inspektorze; `--hide-private` liczy tylko widoczne kopie,
- brak nowych pól poza źródłem, brak sieci i nowych zależności.

Testy: `tests/test_link_review.py`, `tests/test_snapshot_schema.py` oraz testy JS w `app/tests/core.test.js`.

## Faza 11 — lokalny przegląd linków i kopii (zakończona)

> **Status:** zrealizowane. Opis: [14-link-review.md](14-link-review.md); decyzje: [ADR 0015](decisions/0015-link-review.md).

Cel: dać użytkownikowi i agentowi sieciowo niezależny obraz linków wymagających uwagi i źródeł bez kopii, bez udawania automatycznego monitoringu stron.

Zrealizowany zakres:

- wyliczany przegląd źródeł z `url`/`canonicalUrl`: `unchecked`, `stale` (365 dni), `deadOrChanged`, `missingSnapshot`, `needsAttention`,
- `Vault.link_review(today=None)`, CLI `link-review --today`, MCP `get_link_review`, JS `Core.linkReview(index, today)`,
- panel **Przegląd linków** w zakładce **Źródła** z podsumowaniem i listami; kliknięcie otwiera inspektor źródła,
- brak nowych pól i migracji; `--hide-private` wpływa na widoczność liczenia kopii,
- brak żądań sieciowych i brak `localStorage`/`IndexedDB`.

Testy: `tests/test_link_review.py` oraz testy JS w `app/tests/core.test.js`.
