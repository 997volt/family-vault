# Family Vault

**Status: Phases 1–14 implemented: data core, read-only/editing UI, gated MCP/CLI write access, import/export/search, media, research, undo history, privacy filters, agent profiles, structured CSV/GEDCOM interchange, accessibility/performance hardening, the research search ledger with source deduplication, source snapshots for link rot, a network-free link/snapshot review, searchable snapshot text, a snapshot timeline with text-change review and a source refresh/review workflow. The roadmap's planned phases are complete; further work is listed as optional follow-ups.**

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
| Licencja | MIT |

## Stan implementacji

### Faza 1 — fundament danych (zakończona)

- schemat `family-vault/2`,
- walidacja osób, relacji, wydarzeń, źródeł, dokumentów, dat i ścieżek,
- magazyn vaulta w wariancie B (`family-vault.json` + `dossiers/*.md`),
- zapis atomowy, kopie zapasowe, rewizje i wykrywanie konfliktów,
- migracja starego modelu jednoplikowego,
- CLI i MCP odczytu (tryb zapisu dodany w Fazie 4),
- testy z danymi syntetycznymi.

### Faza 2 — UI tylko do odczytu (zakończona)

- statyczny UI w `app/` (HTML/CSS/JS, bez zależności zewnętrznych),
- otwieranie vaulta przez katalog (File System Access API), wybór katalogu (fallback) albo ZIP,
- drzewo potomków z wyborem korzenia i zoomem,
- lista osób i wyszukiwanie po stronie użytkownika,
- karta osoby: fakty, relacje, chronologia, źródła i dokumenty,
- lista dokumentów i czytnik Markdown (nagłówki, listy, tabele, linki, cytowania `[[s_...]]`),
- lista źródeł i powiązanych obiektów,
- raport walidacji,
- tryb ściśle lokalny: CSP `connect-src 'none'`, brak `localStorage`/`IndexedDB`/`fetch`.

### Faza 3 — edycja i bezpieczeństwo zapisu (zakończona)

- edycja osób, relacji, wydarzeń, źródeł i dokumentów Markdown z podglądem,
- jawne zapisywanie przez **Zapisz**; wskaźnik niezapisanych zmian,
- zapis do katalogu przez File System Access API z kontrolą rewizji i hashów,
- kopie zapasowe indeksu i zmienianych dokumentów, z limitem historii,
- cofnięcie zapisu plików przy błędzie; konflikt rewizji nie nadpisuje danych,
- tryb ZIP i wybór katalogu (fallback): edycja w pamięci i eksport nowego ZIP-a.

### Faza 4 — MCP i CLI dla agentów (zakończona)

- domyślnie read-only; zapis wymaga jawnego `--allow-write`,
- pełny zestaw operacji zapisu: osoby, relacje, wydarzenia, źródła i dokumenty,
- CLI i MCP korzystają z tych samych operacji `Vault`,
- kontrola `expectedRevision`, walidacja i wykrywanie konfliktów,
- „data” jako obiekt JSON; brak przyjmowania ścieżek plików,
- kaskadowe usuwanie referencji przy usuwaniu osoby lub źródła,
- opcjonalny lokalny audyt `--audit` (`audit/agent-log.jsonl`, bez treści dokumentów).

### Faza 5 — import, eksport i wyszukiwanie (zakończona)

- import Markdown jako nowy dokument (CLI, MCP, UI) z tytułem z H1 albo nazwy pliku,
- bezpieczny eksport/import ZIP całego vaulta przez CLI; UI ma otwieranie i eksport ZIP w pamięci,
- eksport/import surowego indeksu (diagnostyka/świadoma podmiana; MCP i CLI),
- wyszukiwanie pełnotekstowe w UI: osoby, wydarzenia, źródła i treść dokumentów,
- raporty błędów i ostrzeżeń importu, brak nadpisywania istniejących danych.

### Faza 6 — dopracowanie i rozszerzenia (zakończona dla wybranego zakresu)

- usuwanie dokumentów z UI z zachowaniem kopii,
- tworzenie nowego pustego vaulta z UI (katalog albo pusty ZIP),
- import wielu plików Markdown z raportem,
- media: upload plików do dossier, podgląd, usuwanie, kopie i ZIP,
- strukturalne pytania badawcze i hipotezy (UI, CLI, MCP),
- cofanie/ponawianie zmian w sesji (do 25 stanów) + trwałe kopie zapasowe,
- kaskadowe porządkowanie referencji mediów i badań przy usuwaniu.

### Faza 7 — prywatność, historia i import strukturalny (zakończona)

- filtr eksportu ZIP według `privacy` (public/family/private) z raportem pominięć i redakcją pól,
- profile agentów: `reader`, `editor`, `admin` + `--hide-private`,
- trwała historia kopii w UI (indeks, dokumenty, media) z przywracaniem,
- szybsze wyszukiwanie (debounce), obsługa klawiatury zakładek, `Ctrl+K`, leniwe media i `prefers-reduced-motion`,
- import CSV osób, relacji i źródeł oraz podstawowy import GEDCOM (osoby + relacje rodzinne).

### Faza 8 — interoperacyjność i jakość (zakończona)

- import i eksport CSV/GEDCOM w UI (zakładka **Dane**),
- eksport CSV/GEDCOM przez CLI i MCP,
- podgląd zmian przed przywróceniem kopii, dopasowywanie plików dokumentów/mediów po hashu, paczka kopii ZIP,
- indeks wyszukiwania budowany raz na zmianę stanu, paginacja list i wyników, test z 2000 syntetycznych osób,
- pułapka fokusu i przywracanie fokusu w dialogach, skip link, `aria-live` wyników, `aria-controls` zakładek.

### Faza 9 — dziennik kwerend badawczych (zakończona)

- sekcja `searches` w indeksie (ID `w_...`) z wynikami `found`/`no_match`/`partial`/`blocked`/`error`, `queryKey`, `reviewAfter` i `retryOf`,
- deterministyczny klucz SHA-256 zapytania wspólny dla Pythona i JS, z normalizacją polskich znaków i filtrów,
- wykrywanie świeżych duplikatów (wymagane `retryOf` lub jawne potwierdzenie), pokrycie osoba × serwis i czyszczenie referencji,
- pola deduplikacji źródeł: `provider`, `externalId`, `canonicalUrl`, `sourceType` wraz z pomocnikiem duplikatów,
- obsługa w CLI/MCP i w zakładce **Badania** (lista, filtry, pokrycie, edytor); dziennik jest prywatny i pomijany w eksporcie `public`/`family`,
- nadal brak żądań sieciowych; wpisy są przechowywane wyłącznie w lokalnym vaultcie.

### Faza 10 — kopie źródeł internetowych (zakończona)

- `media` z rolą `source_snapshot` powiązane z `sources` przez `sourceId`, z `capturedAt`, `capturedUrl`, `captureMethod` i `captureNote`,
- wiele kopii bez nadpisywania starszych; świadomy import przez UI, CLI i MCP (bez pobierania stron przez aplikację),
- `linkStatus`/`linkCheckedAt` na źródłach, widok kopii i formularz metadanych w inspektorze źródła,
- HTML/SVG/XML udostępniane do pobrania; PDF i obrazy z podglądem,
- kopie objęte ZIP-em, backupami i filtrem prywatności; usunięcie źródła zachowuje kopie w `backups/media`,
- pełna historia kopii w trybie ZIP nadal poza zakresem.

### Faza 11 — lokalny przegląd linków i kopii (zakończona)

- wyliczany widok `unchecked`/`stale`/`dead`/`changed`/`missingSnapshot`/`needsAttention` na podstawie `linkStatus`, `linkCheckedAt` i kopii `source_snapshot`,
- próg 365 dni, dzień odniesienia `today` opcjonalny w API/CLI/MCP/JS,
- `Vault.link_review`, CLI `link-review`, MCP `get_link_review`, JS `Core.linkReview`,
- panel **Przegląd linków** w zakładce **Źródła** z podsumowaniem i listami; kliknięcie otwiera inspektor źródła,
- brak nowych pól, migracji i żądań sieciowych; `--hide-private` wpływa na widoczność liczenia kopii.

### Faza 12 — przeszukiwalne kopie źródeł (zakończona)

- `media.extractedText` — pochodny tekst HTML/PDF/tekst, normalizowany i ograniczony do 200 000 znaków; plik, `contentHash` i `sizeBytes` bez zmian,
- ekstrakcja przy imporcie kopii, backfill `extract-snapshots`/`extract_snapshots` i przycisk **Wyodrębnij tekst kopii**,
- wyszukiwanie `search-snapshots`, MCP `search_snapshots`, JS `Core.searchSnapshots` i sekcja `snapshots` w globalnym wyszukiwaniu,
- UI: grupa **Kopie źródeł** w wynikach wyszukiwania i podgląd tekstu w inspektorze źródła,
- `--hide-private` i filtry eksportu obejmują tekst pochodny; brak nowych połączeń sieciowych.

### Faza 13 — oś czasu kopii i przegląd zmian (zakończona)

- porównanie kolejnych kopii źródła po `extractedText`: status `changed`/`unchanged`/`unavailable`, liczniki i ograniczone listy dodanych/usuniętych słów,
- `Vault.source_snapshot_timeline`/`Core.snapshotTimeline`, `compare_snapshots`/`compareSnapshots`, CLI `snapshot-timeline`/`compare-snapshots` i MCP `get_snapshot_timeline`/`compare_snapshots`,
- flaga `textChanged` w przeglądzie linków i panelu **Przegląd linków**,
- UI **Historia zmian** w inspektorze źródła; `--hide-private` pomija prywatne kopie,
- brak nowych pól, migracji, żądań sieciowych i zmian w plikach kopii.

### Faza 14 — odświeżanie źródeł i przegląd (zakończona)

- per-źródłowy `reviewIntervalDays` (0–3650; 0 = domyślne 365 dni) i wyliczany `reviewCutoff`,
- flagi `snapshotStale` i `singleSnapshot` w `link_review`/`linkReview`; `needsAttention` obejmuje nieświeżą kopię,
- panel **Przegląd linków** z filtrami (wszystkie / wymagające uwagi / nieświeże kopie / tylko jedna kopia / bez kopii), grupami i szybkim **Sprawdzone**,
- edycja interwału w źródle, podgląd w inspektorze i szybkie oznaczanie sprawdzenia (dzisiejsza data; `unknown` → `alive`),
- `--hide-private` liczy tylko widoczne kopie; brak nowych zależności i sieci.

### Jeszcze nie ma

- pełnej historii kopii w trybie ZIP (backupy nie są częścią ZIP-a),
- szyfrowania w aplikacji (decyzja: na tym etapie brak),
- dalszych testów wydajnościowych na naprawdę dużych vaultach i mediach,
- OCR oraz porównywania semantycznego/kontekstowego kopii źródeł (Faza 13 daje porównanie workowe).

## Co jest w repozytorium

- `app/` — lokalny edytor: `index.html`, `styles.css`, `core.js`, `app.js`, testy Node.
- `family_vault/` — pakiet Python 3 (biblioteka standardowa): schemat, walidacja, magazyn, media, badania, import CSV/GEDCOM, archiwum ZIP, migracja, CLI, MCP, audyt.
- `family_vault_mcp.py` — samodzielny punkt wejścia MCP.
- `tests/` — testy Python i testy UI z danymi syntetycznymi.
- `docs/` — plan: wizja, architektura, model danych, UI, AI, prywatność, migracja, roadmap, ADR-y.
- `CONTRIBUTING.md` — zasady współpracy i zakaz danych prywatnych w repo.

Nie ma tu:

- prawdziwych nazwisk, dat, miejsc, relacji ani źródeł,
- żadnych plików vaulta ani dokumentów Markdown z danymi,
- kluczy, tokenów, konfiguracji agentów z prywatnymi ścieżkami.

## Szybki start

### UI (Faza 8)

Otwórz `app/index.html` w Chrome/Edge albo skorzystaj z hostowanej wersji statycznej (same pliki UI, bez danych). Kod UI nie zawiera danych użytkownika; dane pozostają w wybranym katalogu vaulta.

1. Kliknij **Otwórz katalog vaulta** i wskaż prywatny katalog vaulta. Aplikacja poprosi o prawo zapisu.
2. Jeśli przeglądarka nie udostępnia File System Access API (Firefox/Safari) albo odmówi dostępu, użyj **Wybierz katalog (fallback)** lub **Otwórz ZIP**.
3. Vault musi zawierać `family-vault.json` i katalog `dossiers/` z plikami `.md`.
4. Edytuj osoby, relacje, wydarzenia, źródła, dokumenty, media i badania. Zapisz jawnie przyciskiem **Zapisz**. W trybie ZIP przycisk nazywa się **Eksportuj ZIP**.
5. Użyj **Cofnij**/**Ponów**, skrótu `Ctrl+Z`/`Ctrl+Shift+Z` dla zmian w sesji, zakładki **Szukaj** dla pełnotekstowego wyszukiwania, a w **Dokumentach** — **Importuj .md** dla pojedynczego lub wielu plików.
6. Możesz utworzyć nowy pusty vault przyciskiem **Nowy vault** na ekranie startowym.
7. **Eksport ZIP** pozwala wybrać widoczność (`public`/`family`/`private`) i redakcję pól indeksu.
8. Zakładka **Historia** (dla katalogu z File System Access API) pokazuje kopie, podgląd zmian i paczkę kopii ZIP; `Ctrl+K` otwiera wyszukiwanie.
9. Zakładka **Dane** pozwala importować i eksportować CSV/GEDCOM bez opuszczania aplikacji.

Przykład struktury vaulta:

```text
<vault>/
  family-vault.json
  dossiers/
    d_<id>.md
```

Aplikacja nie zapisuje danych w `localStorage`/`IndexedDB`. W trybie katalogu zmiany trafiają wyłącznie do plików vaulta po kliknięciu **Zapisz**.

### Testy

```bash
python3 -m unittest discover -s tests -t . -v
```

Jeśli Node.js jest dostępny, testy Python uruchamiają też testy `app/core.js`. Można je uruchomić osobno:

```bash
node --test app/tests/core.test.js
node --check app/app.js
node --check app/core.js
```

### Tworzenie i migracja vaulta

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

### CLI — odczyt i zapis

Odczyt działa zawsze. Zapis wymaga flagi `--allow-write` podanej **przed** nazwą polecenia; `--read-only` jest nadal akceptowane i jawnie blokuje zapis.

```bash
python3 -m family_vault --vault /path/to/private-vault info
python3 -m family_vault --vault /path/to/private-vault validate
python3 -m family_vault --vault /path/to/private-vault search "fraza"
python3 -m family_vault --vault /path/to/private-vault document d_...

# Zapis
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  create-person --data '{"displayName":"Nowa osoba"}'

python3 -m family_vault --vault /path/to/private-vault --allow-write \
  update-person --id p_... --data '{"notes":"..."}' --expected-revision 12

python3 -m family_vault --vault /path/to/private-vault --allow-write \
  update-dossier --id d_... --content '# Nowa treść'

python3 -m family_vault --vault /path/to/private-vault --allow-write \
  delete-person --id p_...

# Import Markdown i archiwum vaulta (--vault przy import-zip wskazuje nowy katalog)
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  import-markdown --content - < /path/to/file.md
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  export-zip --output /path/to/vault-export.zip
python3 -m family_vault --vault /path/to/new-vault --allow-write \
  import-zip --input /path/to/vault-export.zip
```

`import-markdown` czyta treść z `--content`; wartość `-` oznacza standardowe wejście. Tytuł można podać w `--data` lub pozostawić do odczytu z pierwszego nagłówka H1. `export-zip` wymaga ścieżki poza vaultem; `import-zip` tworzy nowy katalog docelowy i odmawia zapisu do niepustego.

Dane przekazuj jako obiekt JSON w `--data` (albo `-`, aby przeczytać JSON ze standardowego wejścia). `--expected-revision` włącza optymistyczną kontrolę współbieżności. `--audit` dopisuje wpis do `audit/agent-log.jsonl`. `export-index` wypisuje surowy indeks; `import-index --data ...` podmienia go po walidacji i z kopią zapasową.

### MCP — read-only i write

Read-only jest trybem domyślnym. Klient MCP widzi wtedy wyłącznie narzędzia odczytu. Tryb zapisu włącza `--allow-write`; wtedy lista narzędzi zawiera również operacje zapisu. `--audit` włącza lokalny dziennik operacji.

Przykład konfiguracji klienta w trybie read-only:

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

Tryb zapisu wymaga jawnej zmiany `--read-only` na `--allow-write` albo profilu `--profile editor|admin`. Profile: `reader` (odczyt), `editor` (create/update, import Markdown/CSV/GEDCOM i badania; bez usuwania, mediów, indeksu i ZIP), `admin` (wszystko). `--hide-private` ukrywa prywatne dokumenty/media i blokuje ich modyfikację. Narzędzia zapisu przyjmują obiekt `data`, opcjonalne `expectedRevision` i zwracają zaktualizowany obiekt oraz nową rewizję. Import Markdown, mediów (base64), CSV/GEDCOM i indeksu oraz badania są dostępne również przez MCP; ZIP przez CLI/UI, ponieważ MCP nie przyjmuje ścieżek plików.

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
12. [Dziennik kwerend badawczych](docs/12-research-ledger.md)
13. [Kopie źródeł internetowych](docs/13-source-snapshots.md)
14. [Przegląd linków i kopii źródeł](docs/14-link-review.md)
15. [Przeszukiwalne kopie źródeł](docs/15-searchable-snapshots.md)
16. [Oś czasu kopii i przegląd zmian](docs/16-snapshot-timeline.md)
17. [Odświeżanie źródeł i przegląd](docs/17-source-refresh.md)

Decyzje architektoniczne:

- [ADR 0001 — bezserwerowy UI + MCP/CLI](docs/decisions/0001-serverless-browser-ui-with-mcp-cli.md)
- [ADR 0002 — wariant B: indeks JSON + osobne pliki Markdown](docs/decisions/0002-variant-b-storage-markdown-dossiers.md)
- [ADR 0003 — brak szyfrowania na tym etapie](docs/decisions/0003-no-encryption-for-now.md)
- [ADR 0004 — brak danych osobowych w repozytorium](docs/decisions/0004-no-personal-data-in-repository.md)
- [ADR 0005 — domyślny dostęp agentów tylko do odczytu](docs/decisions/0005-ai-read-only-by-default.md)
- [ADR 0006 — bezserwerowy UI tylko do odczytu](docs/decisions/0006-read-only-browser-ui.md)
- [ADR 0007 — edytowalny UI w przeglądarce](docs/decisions/0007-editable-browser-ui.md)
- [ADR 0008 — zapis agenta przez jawny `--allow-write`](docs/decisions/0008-agent-write-surface.md)
- [ADR 0009 — import/eksport i wyszukiwanie](docs/decisions/0009-import-export-search.md)
- [ADR 0010 — media, badania i historia zmian](docs/decisions/0010-media-research-history.md)
- [ADR 0011 — filtry prywatności, profile agentów i import strukturalny](docs/decisions/0011-privacy-profiles-and-import.md)
- [ADR 0012 — interoperacyjność, historia i jakość](docs/decisions/0012-interoperability-history-quality.md)
- [ADR 0013 — dziennik kwerend badawczych](docs/decisions/0013-research-search-ledger.md)
- [ADR 0014 — kopie źródeł internetowych jako media](docs/decisions/0014-source-snapshots.md)
- [ADR 0015 — lokalny przegląd linków i kopii źródeł](docs/decisions/0015-link-review.md)
- [ADR 0016 — przeszukiwalne kopie źródeł](docs/decisions/0016-searchable-snapshots.md)
- [ADR 0017 — oś czasu kopii i przegląd zmian](docs/decisions/0017-snapshot-timeline.md)
- [ADR 0018 — odświeżanie źródeł i przegląd](docs/decisions/0018-source-refresh.md)

Zasady współpracy i ochrony danych: [CONTRIBUTING.md](CONTRIBUTING.md).

## Stack

- **Dane:** Python 3, biblioteka standardowa; JSON + Markdown.
- **UI:** HTML, CSS i JavaScript bez zależności zewnętrznych; brak CDN, fontów z sieci i telemetrii.
- **Agenci:** MCP przez stdio oraz CLI; Faza 4–14: read-only domyślnie, profile `reader/editor/admin`, `--hide-private`, import/eksport (w tym CSV/GEDCOM), media i kopie źródeł, badania, dziennik kwerend, przegląd linków z interwałami źródeł, wyszukiwanie tekstu kopii, oś czasu kopii.
- **Walidacja:** spójne reguły w walidatorze Python i w `app/core.js`; CLI/MCP korzystają z walidatora Python.

## Zasada prywatności

Kod aplikacji nie może zawierać żadnych danych użytkownika. Aplikacja ma otwierać wyłącznie vault wskazany przez użytkownika. Vault, dokumenty i kopie zapasowe muszą znajdować się poza repozytorium. Repozytorium służy wyłącznie do przechowywania projektu i dokumentacji.

## Licencja

Projekt jest udostępniany na licencji **MIT**. Szczegóły w pliku [LICENSE](LICENSE).
