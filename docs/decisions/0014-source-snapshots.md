# ADR 0014 — kopie źródeł internetowych jako media

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 10 ma zachować kopię treści źródła z chwili dostępu, żeby martwy lub zmieniony link nie odbierał możliwości weryfikacji. Aplikacja ma pozostać lokalna i nie pobierać stron samodzielnie.

## Decyzja

- Kopia źródła jest wpisem `media` powiązanym z `sources` przez `sourceId`; nie powstaje nowa top-level encja `snapshots`.
- Media mają nowe pola: `role` (`attachment`/`source_snapshot`), `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`. Stare wpisy normalizują się do `role: attachment` i pustych pól kopii.
- Dla `role: source_snapshot` wymagane są: `sourceId`, `capturedAt` (ISO 8601) i `captureMethod` (`browser_pdf`, `browser_screenshot`, `text_copy`, `html_save`, `manual_upload`, `other`). Przy imporcie brakujące `capturedAt`, `captureMethod` i `capturedUrl` są uzupełniane bieżącym czasem, `manual_upload` i adresem źródła.
- Źródło ma opcjonalne pola `linkStatus` (`unknown`/`alive`/`dead`/`changed`) i `linkCheckedAt` (`YYYY-MM-DD`).
- Wiele kopii tego samego źródła jest dozwolone; każda ma własny plik, hash, rozmiar i metadane. Stare kopie nie są nadpisywane.
- Import jest świadomy: CLI/MCP używają istniejącego `import_media` (base64), a UI dodaje pliki z formularza metadanych. Aplikacja nie wykonuje żądań sieciowych, nie omija logowania/paywalli i nie uruchamia aktywnego HTML-a — HTML/SVG/XML są udostępniane do pobrania.
- Eksport ZIP, backupy i filtry prywatności działają na kopiach jak na mediach. Kopie domyślnie są `private`, są pomijane w eksporcie `public`/`family` i ukrywane przez `--hide-private`.
- Usunięcie pojedynczej kopii działa jak usunięcie media z kopią w `backups/media`. Usunięcie źródła usuwa jego kopie z indeksu i plików po zapisaniu ich do `backups/media`; zwykłe media tracą tylko `sourceId`.
- Linki do archiwów zewnętrznych i metadane zrzutów (viewport, logowanie, język) trafiają do `captureNote`/notatek źródła; brak osobnych pól.
- OCR, automatyczne diffy i pobieranie stron pozostają poza zakresem.

## Konsekwencje

### Pozytywne

- Ponowne użycie `media` daje od razu pliki, hashe, ZIP, backupy, filtry prywatności i profile agentów.
- Dziennik kwerend (Faza 9) i źródła mogą wskazywać na konkretne kopie bez nowego modelu.
- Świadomy import jest zgodny z lokalnością i prywatnością aplikacji.

### Negatywne

- Media pełnią teraz dwie role (zwykły załącznik i kopia źródła), co trzeba uwzględniać w UI i walidacji.
- Brak wersjonowania porównawczego i OCR; użytkownik musi sam zadbać o wybór formatu kopii.
- Usunięcie źródła przenosi kopie do backupów, ale nie są one już widoczne w bieżącym indeksie.

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [13-source-snapshots.md](../13-source-snapshots.md)
- [12-research-ledger.md](../12-research-ledger.md)
