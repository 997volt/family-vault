# Przeszukiwalne kopie źródeł — Faza 12

> **Status:** zrealizowane w Fazie 12 (2027-01-02). Decyzje architektoniczne: [ADR 0016](decisions/0016-searchable-snapshots.md).

## 1. Cel

Wykorzystać kopie źródeł (Faza 10) w wyszukiwaniu: użytkownik ma znaleźć frazę w treści zapisanej kopii, a nie tylko w metadanych źródła. Wyszukiwanie nadal działa lokalnie i offline — nie pobiera stron.

## 2. Model i dane pochodne

- Media z `role: source_snapshot` dostają opcjonalne pole `extractedText` — tekst wyodrębniony z pliku kopii.
- `extractedText` jest **danymi pochodnymi**: oryginalny plik kopii, `contentHash` i `sizeBytes` pozostają nietknięte.
- Tekst jest normalizowany (białe znaki, NUL) i ograniczany do **200 000 znaków** (`SNAPSHOT_TEXT_MAX_CHARS`).
- Nowe kopie importowane przez UI/CLI/MCP są ekstrahowane automatycznie, jeśli wywołujący nie poda tekstu.
- Starsze kopie można uzupełnić przez CLI `extract-snapshots`, MCP `extract_snapshots` albo przycisk **Wyodrębnij tekst kopii** w inspektorze źródła.
- Brak nowej top-level encji i nowego katalogu; `extractedText` jedzie w indeksie i jest objęty ZIP-em/backupami jak pozostałe metadane.

## 3. Ekstrakcja

- **HTML/XHTML:** usuwanie komentarzy, skryptów, stylów, szablonów i treści osadzonych; pozostałe znaczniki zamieniane na spacje; encje HTML dekodowane.
- **PDF:** heurystyczne odczytanie tekstu z operatorów `BT…ET` (literały, stringi heksadecymalne, strumienie FlateDecode) przez `family_vault/snapshot_text.py` w Pythonie i `Core.extractSnapshotText` w JS.
- **Tekst/CSV/JSON/MD/XML:** dekodowanie UTF-8/UTF-16/CP1252 i normalizacja.
- **Inne formaty (np. czysty obraz):** brak tekstu — kopia nadal jest dostępna i przeszukiwalna po metadanych.
- Ekstrakcja PDF jest najlepsza możliwa bez zależności zewnętrznych: nie wykonuje OCR, nie odtwarza map fontów i nie obsługuje wszystkich kompresji/filtrów PDF. Zeskanowany PDF może dać pusty tekst; nie modyfikuje pliku źródłowego.

## 4. Wyszukiwanie

- **Python:** `Vault.search_snapshots(query, source_id=None, dossier_id=None)`; `Vault.search_all` zwraca dodatkowo sekcję `snapshots`.
- **JS:** `Core.searchSnapshots(index, query, sourceId=null, dossierId=null)`; `Core.searchAll` zwraca `snapshots`; indeks wyszukiwania buduje `buildSnapshotSearchIndex`.
- **CLI:** `family-vault search-snapshots <query> [--source ID] [--dossier ID]`, `link-review` i `extract-snapshots`.
- **MCP:** `search_snapshots` (opcjonalne `sourceId`/`dossierId`), `extract_snapshots`.
- **UI:** globalne wyszukiwanie pokazuje grupę **Kopie źródeł** z fragmentem dopasowania; kliknięcie otwiera inspektor źródła. Inspektor pokazuje długość i podgląd tekstu kopii.
- Puste zapytanie w `search_snapshots`/`searchAll` zwraca wszystkie widoczne kopie z pustym `snippet` (analogicznie do dokumentów).

## 5. Prywatność i granice

- `extractedText` dziedziczy prywatność media; `--hide-private` ukrywa prywatne kopie i ich tekst w wynikach wyszukiwania oraz pomija je przy `extract_snapshots`.
- Eksport `public`/`family` pomija prywatne media, więc nie eksportuje też ich wyodrębnionego tekstu.
- Wyszukiwanie nie wykonuje żadnych żądań sieciowych; wyodrębniony tekst jest pokazywany wyłącznie po escapowaniu w UI.
- Brak OCR; porównywanie treści kopii opisuje Faza 13 ([16-snapshot-timeline.md](16-snapshot-timeline.md)).

## 6. Kryteria wyjścia

- [x] `extractedText` w schemacie i walidacji Python/JS,
- [x] ekstrakcja HTML i tekstu oraz heurystyczna ekstrakcja PDF w obu implementacjach,
- [x] import automatycznie wypełnia tekst, istnieje backfill dla starych kopii,
- [x] wyszukiwanie globalne i zakresowe (źródło/dossier) z fragmentami,
- [x] CLI/MCP/UI korzystają z tekstu kopii,
- [x] prywatność i brak sieci,
- [x] testy syntetyczne i dokumentacja.

## 7. Powiązane

- [04-data-model.md](04-data-model.md)
- [06-ai-access.md](06-ai-access.md)
- [07-privacy-and-security.md](07-privacy-and-security.md)
- [09-testing-and-acceptance.md](09-testing-and-acceptance.md)
- [10-roadmap.md](10-roadmap.md)
- [13-source-snapshots.md](13-source-snapshots.md)
- [16-snapshot-timeline.md](16-snapshot-timeline.md)
- [ADR 0014 — kopie źródeł](decisions/0014-source-snapshots.md)
- [ADR 0016 — przeszukiwalne kopie](decisions/0016-searchable-snapshots.md)
