# ADR 0009 — Import Markdown, ZIP/indeks i wyszukiwanie pełnotekstowe

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 5 dodaje import istniejącej treści i pełnotekstowe wyszukiwanie bez rezygnacji z lokalności i walidacji.

## Decyzja

- Import Markdown tworzy **nowy** dokument o generowanym ID (albo jawnie podanym unikalnym ID); istniejący dokument nie jest nadpisywany.
- Tytuł importu pochodzi z `title` w metadanych, a gdy go brak — z pierwszego nagłówka H1. Brak obu jest błędem.
- Treść Markdown nie jest wykonywana ani interpretowana jako HTML; linki pozostają tekstem.
- Import jest dostępny w CLI (`import-markdown --content`, także `-` ze stdin), MCP (`import_markdown` z `content`) i UI (wybór pliku `.md`).
- Eksport ZIP zawiera `family-vault.json` i wszystkie `dossiers/*.md`; nie zawiera `backups/`, `audit/` ani mediów. Import ZIP używa katalogu tymczasowego, waliduje całość i przenosi do **pustego lub nieistniejącego** katalogu docelowego dopiero po sukcesie; nie nadpisuje istniejących danych.
- ZIP jest dostępny w CLI (`export-zip`, `import-zip`) i UI (import do pamięci/eksport); MCP nie przyjmuje ścieżek plików.
- Eksport indeksu zwraca `family-vault.json`; import indeksu waliduje schemat i referencje, tworzy backup i wymaga `expectedRevision`.
- Wyszukiwanie pełnotekstowe w UI obejmuje osoby, wydarzenia, źródła i treść dokumentów; wyszukiwanie Python/MCP już obejmuje dokumenty i zostaje spójne.
- Wyniki importu/ZIP zwracają raport (rewizja, liczniki, ostrzeżenia); błędy nie zostawiają połowy wpisu.

## Konsekwencje

### Pozytywne

- Można przenieść istniejące opracowania bez przepisywania i bez nadpisywania danych.
- ZIP jest przenośny i sprawdzany przed publikacją.
- Pełnotekstowe wyszukiwanie jest dostępne lokalnie, bez indeksu zewnętrznego.

### Negatywne

- Import indeksu jest operacją zaawansowaną i może zostawić osierocone pliki (raportowane jako ostrzeżenia).
- ZIP nie zawiera jeszcze mediów ani backupów.
- Wyszukiwanie UI skanuje pliki w pamięci; przy bardzo dużych vaultach może wymagać indeksu w przyszłości.

## Powiązane

- [08-import-and-migration.md](../08-import-and-migration.md)
- [06-ai-access.md](../06-ai-access.md)
- [ADR 0002](0002-variant-b-storage-markdown-dossiers.md)
