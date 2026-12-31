# Family Vault

**Status: plan only — no application code and no application data in this repository.**

Family Vault to lokalna, prywatna aplikacja genealogiczna. Projekt zakłada:

- przeglądarkowy interfejs użytkownika bez serwera i bez połączeń sieciowych,
- bazę danych w prywatnym katalogu użytkownika („vault”),
- osobne pliki Markdown na długie dokumenty i życiorysy (wariant B),
- dostęp dla agentów AI przez MCP oraz CLI, domyślnie tylko do odczytu,
- zero danych osobowych w repozytorium.

## Najważniejsze decyzje

| Obszar | Decyzja |
|---|---|
| Architektura | Bezserwerowy UI w przeglądarce + lokalne pliki + MCP/CLI |
| Przechowywanie | Indeks JSON + osobne pliki Markdown na dokumenty (wariant B) |
| Szyfrowanie | Na tym etapie brak szyfrowania w aplikacji; zalecane szyfrowanie dysku/konta |
| Agenci AI | MCP/CLI, domyślnie `--read-only`, zapis tylko po jawnym włączeniu |
| Dane w repozytorium | Brak jakichkolwiek danych osobowych, prawdziwych źródeł i prawdziwych życiorysów |
| Język UI | Polski |

## Co będzie, a czego nie ma w tym repo

W repozytorium znajduje się wyłącznie plan: wizja, architektura, model danych, plan UI, plan dostępu agentów, model prywatności, plan migracji, testy, roadmap i decyzje architektoniczne.

Nie ma tu:

- kodu aplikacji (HTML/JS/Python),
- prawdziwych nazwisk, dat, miejsc, relacji ani źródeł,
- żadnych plików vaulta ani dokumentów Markdown z danymi,
- kluczy, tokenów, konfiguracji agentów z prywatnymi ścieżkami.

## Dokumentacja

1. [Wizja i zakres](docs/01-vision-and-scope.md)
2. [Architektura](docs/02-architecture.md)
3. [Układ magazynu — wariant B](docs/03-storage-layout.md)
4. [Model danych i walidacja](docs/04-data-model.md)
5. [Plan interfejsu użytkownika](docs/05-ui-plan.md)
6. [Dostęp agentów AI — MCP i CLI](docs/06-ai-access.md)
7. [Prywatność i bezpieczeństwo](docs/07-privacy-and-security.md)
8. [Import, eksport i migracja](docs/08-import-and-migration.md)
9. [Testy i kryteria akceptacji](docs/09-testing-and-acceptance.md)
10. [Roadmap](docs/10-roadmap.md)
11. [Otwarte pytania](docs/11-open-questions.md)

Decyzje architektoniczne:

- [ADR 0001 — bezserwerowy UI + MCP/CLI](docs/decisions/0001-serverless-browser-ui-with-mcp-cli.md)
- [ADR 0002 — wariant B: indeks JSON + osobne pliki Markdown](docs/decisions/0002-variant-b-storage-markdown-dossiers.md)
- [ADR 0003 — brak szyfrowania na tym etapie](docs/decisions/0003-no-encryption-for-now.md)
- [ADR 0004 — brak danych osobowych w repozytorium](docs/decisions/0004-no-personal-data-in-repository.md)
- [ADR 0005 — domyślny dostęp agentów tylko do odczytu](docs/decisions/0005-ai-read-only-by-default.md)

Zasady współpracy i ochrony danych: [CONTRIBUTING.md](CONTRIBUTING.md).

## Planowany stack

- **UI:** HTML, CSS i JavaScript bez zależności zewnętrznych; brak CDN, fontów z sieci i telemetrii.
- **Dane:** katalog vaulta z indeksem JSON i dokumentami Markdown.
- **Narzędzia dla agentów:** Python 3 (biblioteka standardowa), MCP przez stdio oraz CLI.
- **Walidacja:** wspólne reguły dla UI, MCP i CLI, z jednoznacznymi błędami i ostrzeżeniami.

## Zasada prywatności

Kod aplikacji nie może zawierać żadnych danych użytkownika. Aplikacja ma otwierać wyłącznie vault wskazany przez użytkownika. Vault, dokumenty i kopie zapasowe muszą znajdować się poza repozytorium. Repozytorium służy wyłącznie do przechowywania projektu i dokumentacji.

## Licencja

Jeszcze nie wybrana. Do czasu jej ustalenia repozytorium jest dokumentacją projektową, a nie gotowym oprogramowaniem.
