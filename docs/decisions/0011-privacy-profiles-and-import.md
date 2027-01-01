# ADR 0011 — filtry prywatności, profile agentów i import strukturalny

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 7 rozszerza kontrolę nad eksportem i dostępem agentów oraz dodaje import danych strukturalnych.

## Decyzja

- Eksport ZIP przyjmuje `privacy` jako maksymalną widoczność (`public` → publiczne, `family` → publiczne i rodzinne, `private` → wszystkie). Media przypięte do pominiętego dokumentu są pomijane.
- `--redact` czyści wybrane pola indeksu (`notes`, `urls`, `citations`, `descriptions`); treść Markdown nie jest częściowo redagowana.
- Agenci mają profile `reader`, `editor`, `admin`. `editor` może tworzyć/aktualizować i importować Markdown/CSV/GEDCOM, ale nie usuwa, nie dotyka mediów, indeksu ani ZIP. `--hide-private` filtruje prywatne dokumenty/media i blokuje ich modyfikację; to filtr aplikacji, nie ACL ani szyfrowanie.
- Historia kopii jest dostępna w UI dla katalogu z File System Access API. Indeks przywraca metadane (z zachowaniem bieżącej rewizji), dokument/media przywracają treść; zapis nadal wymaga **Zapisz**. Tryb ZIP nie zawiera backupów.
- Import CSV obsługuje osoby, relacje i źródła z raportem błędnych wierszy. GEDCOM obsługuje podstawowe `INDI` i `FAM` (HUSB/WIFE/CHIL); pełne cytowania i multimedia GEDCOM są poza zakresem.
- UI dostaje eksport z filtrem prywatności, historię kopii i ulepszenia dostępności (klawiatura zakładek, `Ctrl+K`, debounce, leniwe media, `prefers-reduced-motion`).

## Konsekwencje

### Pozytywne

- Można bezpieczniej eksportować podzbiór danych i ograniczać agentom destrukcyjne operacje.
- Użytkownik widzi i może przywrócić lokalne kopie bez narzędzi zewnętrznych.
- Import CSV/GEDCOM skraca ręczne wprowadzanie danych.

### Negatywne

- `--hide-private` nie jest zabezpieczeniem kryptograficznym.
- Historia w trybie ZIP i pełny GEDCOM pozostają ograniczone.
- Filtrowanie i redakcja wymagają świadomości, że treść plików Markdown nie jest redagowana częściowo.

## Powiązane

- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [08-import-and-migration.md](../08-import-and-migration.md)
- [ADR 0010](0010-media-research-history.md)
