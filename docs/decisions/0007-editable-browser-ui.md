# ADR 0007 — Edytowalny UI w przeglądarce z bezpiecznym zapisem

- **Status:** zaakceptowane
- **Data:** 2026-12-31
- **Kontekst:** Faza 3 rozszerza dotychczasowy tylko-do-odczytu UI o edycję vaulta bez wprowadzania serwera, chmury ani zależności runtime.

## Kontekst

Użytkownik chce edytować osoby, relacje, wydarzenia, źródła i dokumenty Markdown w tym samym lokalnym interfejsie. Dane nadal mają pozostać wyłącznie w katalogu vaulta. Trzeba pogodzić:

- brak serwera i brak sieci,
- różne możliwości przeglądarek,
- ochronę przed przypadkowym nadpisaniem zmian,
- kopie zapasowe i odzyskiwalność,
- brak stanu danych w `localStorage`/`IndexedDB`.

## Decyzja

- UI pozostaje statyczne (HTML/CSS/JS), bez zależności runtime i bez żądań sieciowych.
- W Chromium/Edge katalog jest otwierany przez `showDirectoryPicker({ mode: "readwrite" })`.
- Zapis katalogowy odbywa się jawnie po kliknięciu **Zapisz**; nie ma autosave.
- Przed zapisem UI sprawdza rewizję `family-vault.json` oraz hash zmienianych plików. Konflikt przerywa zapis i pozostawia dane w pamięci.
- Zmieniane pliki są zapisywane przed indeksem; przy błędzie zapisu pliki są przywracane, a nowe pliki usuwane.
- Przed nadpisaniem indeksu i zmienianych dokumentów tworzone są kopie w `backups/` (indeks: 20 ostatnich, dokument: 5 ostatnich na dokument).
- Hash i rozmiar dokumentu są aktualizowane przy edycji.
- W trybie ZIP lub wyboru katalogu przez `webkitdirectory` edycja odbywa się w pamięci; **Eksportuj ZIP** tworzy nowe archiwum z indeksem i `dossiers/`.
- Eksport ZIP używa metody stored; parser nadal odrzuca ZIP64, szyfrowanie i niebezpieczne ścieżki.
- Nadal nie używamy `localStorage`, `IndexedDB`, `fetch`, XHR ani WebSocket. Uchwyt katalogu i stan edycji żyją tylko w pamięci karty.

## Konsekwencje

### Pozytywne

- Zachowany model „dane lokalnie, brak serwera”.
- Zmiany są jawne, a konflikt nie nadpisuje cudzej pracy.
- Jest kopia zapasowa i możliwość cofnięcia nieudanego zapisu plików.
- Działa również bez File System Access API, przez eksport ZIP.

### Negatywne

- Bezpośredni zapis działa tylko w przeglądarkach z File System Access API (Chrome/Edge).
- Brak blokady systemowej; ochrona opiera się na rewizji i hashach.
- Zapisywanie większej liczby dokumentów wymaga więcej operacji na plikach.
- Testy jednostkowe nie pokrywają prawdziwego API katalogów; potrzebny jest test manualny w przeglądarce.
- Kopie zapasowe zajmują miejsce i są ograniczone licznikowo, nie polityką czasu.

## Powiązane

- [ADR 0001](0001-serverless-browser-ui-with-mcp-cli.md)
- [ADR 0006](0006-read-only-browser-ui.md)
- [05-ui-plan.md](../05-ui-plan.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
