# Family Vault

**Status: Phase 1 data core implemented. Browser UI not yet started.**

Family Vault to lokalna, prywatna aplikacja genealogiczna. Projekt zakłada:

- przeglądarkowy interfejs użytkownika bez serwera i bez połączeń sieciowych (późniejsza faza),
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
| Licencja | MIT |

## Stan implementacji

Zaimplementowana **Faza 1 — fundament danych**:

- schemat `family-vault/2`,
- walidacja osób, relacji, wydarzeń, źródeł, dokumentów, dat i ścieżek,
- magazyn vaulta w wariancie B (`family-vault.json` + `dossiers/*.md`),
- zapis atomowy, kopie zapasowe, rewizje i wykrywanie konfliktów,
- migracja starego modelu jednoplikowego,
- CLI tylko do odczytu,
- serwer MCP tylko do odczytu,
- testy z danymi syntetycznymi.

Nie ma jeszcze:

- UI w przeglądarce (Faza 2),
- zapisu przez CLI/MCP (Faza 4),
- importu/eksportu ZIP (Faza 5),
- obsługi mediów i pytań badawczych (późniejsze fazy),
- szyfrowania w aplikacji (decyzja: na tym etapie brak).

## Co jest w repozytorium

- `family_vault/` — pakiet Python 3 (biblioteka standardowa): schemat, walidacja, magazyn, migracja, CLI, MCP.
- `family_vault_mcp.py` — samodzielny punkt wejścia MCP.
- `tests/` — testy wyłącznie z danymi syntetycznymi.
- `docs/` — plan: wizja, architektura, model danych, UI, AI, prywatność, migracja, roadmap, ADR-y.
- `CONTRIBUTING.md` — zasady współpracy i zakaz danych prywatnych w repo.

Nie ma tu:

- prawdziwych nazwisk, dat, miejsc, relacji ani źródeł,
- żadnych plików vaulta ani dokumentów Markdown z danymi,
- kluczy, tokenów, konfiguracji agentów z prywatnymi ścieżkami.

## Szybki start (Faza 1)

Wymagania: Python 3.10+. Brak zależności zewnętrznych.

Uruchomienie testów z katalogu repozytorium:

```bash
python3 -m unittest discover -s tests -t . -v
```

Utworzenie pustego vaulta przez API (CLI tworzenia vaulta pojawi się z UI/importem):

```bash
python3 -c 'from family_vault.storage import Vault; Vault.create("/path/to/private-vault")'
```

Migracja starego indeksu jednoplikowego do wariantu B:

```bash
python3 -m family_vault.migration \
  --legacy /path/to/legacy-index.json \
  --vault /path/to/new-private-vault
```

CLI tylko do odczytu (uruchamiane z katalogu repozytorium):

```bash
python3 -m family_vault --vault /path/to/private-vault info
python3 -m family_vault --vault /path/to/private-vault list
python3 -m family_vault --vault /path/to/private-vault validate
python3 -m family_vault --vault /path/to/private-vault search "fraza"
python3 -m family_vault --vault /path/to/private-vault document d_...
```

MCP (read-only) — przykład konfiguracji klienta:

```json
{
  "mcpServers": {
    "family-vault": {
      "command": "python3",
      "args": [
        "/path/to/family-vault/family_vault_mcp.py",
        "--vault",
        "/path/to/private-vault",
        "--read-only"
      ]
    }
  }
}
```

`create`, `save_index`, `create_dossier` i `write_dossier` są dostępne w `family_vault.storage.Vault` dla przyszłego UI i przyszłych faz. CLI i MCP w Fazie 1 nie wykonują zapisów.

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

## Stack

- **Dane (Faza 1):** Python 3, biblioteka standardowa; JSON + Markdown.
- **UI (Faza 2):** HTML, CSS i JavaScript bez zależności zewnętrznych; brak CDN, fontów z sieci i telemetrii.
- **Agenci:** MCP przez stdio oraz CLI; Faza 1 tylko do odczytu.
- **Walidacja:** wspólne reguły dla magazynu, CLI i MCP.

## Zasada prywatności

Kod aplikacji nie może zawierać żadnych danych użytkownika. Aplikacja ma otwierać wyłącznie vault wskazany przez użytkownika. Vault, dokumenty i kopie zapasowe muszą znajdować się poza repozytorium. Repozytorium służy wyłącznie do przechowywania projektu i dokumentacji.

## Licencja

Projekt jest udostępniany na licencji **MIT**. Szczegóły w pliku [LICENSE](LICENSE).
