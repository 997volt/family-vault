# Dostęp agentów AI — MCP i CLI

> **Stan Phase 14:** CLI i MCP obsługują odczyt, zapis, import, eksport CSV/GEDCOM, media i kopie źródeł, badania, dziennik kwerend, przegląd linków z interwałami źródeł, wyszukiwanie tekstu kopii, oś czasu kopii, profile i ukrywanie prywatnych rekordów. Domyślnie read-only; zapis wymaga `--allow-write` lub profilu `editor`/`admin`. ZIP jest obsługiwany przez CLI/UI, bo MCP nie przyjmuje ścieżek plików.

## 1. Zasady

1. **Agent to lokalny klient.** Nie ma zdalnego API, chmury ani połączeń sieciowych.
2. **Jeden vault na uruchomienie.** Narzędzie dostaje ścieżkę katalogu vaulta; nie skanuje dysku.
3. **Domyślnie tylko odczyt.** Zapis wymaga jawnego `--allow-write` albo profilu `editor`/`admin`; `--read-only` blokuje zapis.
4. **Brak dowolnego dostępu do plików.** Narzędzia operują wyłącznie na indeksie i plikach wewnątrz vaulta.
5. **Walidacja przed zapisem.** Każda operacja zapisu sprawdza schemat, referencje i granice ścieżek.
6. **Konflikty są błędami.** Brak cichego nadpisywania zmian użytkownika.
7. **Audyt jest opcjonalny i lokalny.** Nie wysyła danych.

## 2. Interfejsy

### 2.1. MCP (stdio)

- Protokół: JSON-RPC 2.0, komunikaty rozdzielane nową linią.
- Klient uruchamia proces lokalnie i przekazuje ścieżkę vaulta.
- Serwer nie otwiera gniazd sieciowych.
- Odpowiedzi narzędzi zawierają JSON w polu tekstowym; błędy mają `isError: true`.
- `tools/list` pokazuje tylko narzędzia dostępne w danym trybie (read-only nie pokazuje narzędzi zapisu).

Przykładowa konfiguracja klienta MCP (ścieżki są placeholderami):

```json
{
  "mcpServers": {
    "family-vault": {
      "command": "python3",
      "args": [
        "/path/to/family_vault_mcp.py",
        "--vault",
        "/path/to/private-vault",
        "--read-only"
      ]
    }
  }
}
```

### 2.2. CLI

- Ten sam zestaw operacji CRUD co MCP; CLI dodatkowo ma `export-zip`/`import-zip` (jawne ścieżki plików) oraz `export-index`.
- Wynik w JSON na standardowe wyjście; błędy na standardowe wyjście błędów.
- Kody wyjścia: `0` sukces, `1` błąd.
- `--vault <dir>` jest wymagane.
- `--read-only` blokuje wszystkie operacje zapisu; `--allow-write` je włącza. Te dwie flagi są wzajemnie wykluczające.
- `--profile reader|editor|admin` wybiera poziom uprawnień; `--allow-write` bez profilu oznacza `admin`.
- `--hide-private` ukrywa dokumenty i media z `privacy: private`, blokuje ich odczyt/modyfikację oraz `export-index`. W `export-zip` ogranicza eksport do `family`, czyli pomija prywatne dokumenty i media.

Przykłady (placeholder, uruchamiane z katalogu repozytorium):

```text
python3 -m family_vault --vault /path/to/private-vault list
python3 -m family_vault --vault /path/to/private-vault search "fraza"
python3 -m family_vault --vault /path/to/private-vault get p_...
python3 -m family_vault --vault /path/to/private-vault validate
python3 -m family_vault --vault /path/to/private-vault document d_...

# Zapis (jawne --allow-write przed nazwą polecenia)
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  create-person --data '{"displayName":"Nowa osoba"}'
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  update-person --id p_... --data '{"notes":"..."}' --expected-revision 12
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  update-dossier --id d_... --content '# Nowa treść'
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  import-markdown --content - < /path/to/file.md
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  import-media --file /path/to/scan.png --data '{"dossierId":"d_example"}'
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  add-research --data '{"question":"Gdzie mieszkali?","status":"open"}'
python3 -m family_vault --vault /path/to/private-vault --profile editor \
  import-csv --kind people --content - < /path/to/people.csv
python3 -m family_vault --vault /path/to/private-vault --profile editor \
  import-gedcom --content - < /path/to/family.ged
python3 -m family_vault --vault /path/to/private-vault export-csv --kind people
python3 -m family_vault --vault /path/to/private-vault export-gedcom
python3 -m family_vault --vault /path/to/private-vault --allow-write \
  export-zip --output /path/to/vault-export.zip --privacy public --redact notes,urls
python3 -m family_vault --vault /path/to/new-vault --allow-write \
  import-zip --input /path/to/vault-export.zip
```

`--data` przyjmuje obiekt JSON; wartość `-` czyta JSON ze standardowego wejścia. `--expected-revision` przekazuje oczekiwaną rewizję indeksu. `--audit` dopisuje wpis do lokalnego dziennika.

## 3. Narzędzia MCP

### 3.1. Odczyt

| Narzędzie | Opis |
|---|---|
| `get_vault_info` | Wersja schematu, rewizja i liczniki encji. |
| `list_people` | Lista osób. |
| `get_person` | Osoba po ID. |
| `search_people` | Wyszukiwanie osób. |
| `list_relationships` | Lista relacji. |
| `list_events` | Lista wydarzeń; opcjonalny filtr po osobie. |
| `list_sources` | Lista źródeł. |
| `list_dossiers` | Lista dokumentów bez treści. |
| `list_media` | Lista metadanych mediów. |
| `list_research` | Lista pytań i hipotez badawczych. |
| `get_link_review` | Wyliczony przegląd linków i kopii źródeł (per-source interwał, nieświeże/pojedyncze kopie); opcjonalny `today` (`YYYY-MM-DD`). |
| `list_searches` | Dziennik kwerend; filtry osoby, serwisu, wyniku i `queryKey`. |
| `get_search` | Jedna kwerenda po ID. |
| `search_searches` | Wyszukiwanie w dzienniku kwerend. |
| `get_search_coverage` | Pokrycie osoba × serwis wyliczane z kwerend. |
| `find_search_duplicates` | Świeże duplikaty proponowanej kwerendy. |
| `find_source_duplicates` | Kandydaci duplikatów źródła po polach deduplikacji. |
| `export_csv`, `export_gedcom` | Eksport CSV osób/relacji/źródeł oraz podstawowego GEDCOM. |
| `get_dossier` | Metadane + treść dokumentu Markdown. |
| `search_dossiers` | Wyszukiwanie w tytułach i treści dokumentów. |
| `search_snapshots` | Wyszukiwanie w wyodrębnionym tekście kopii źródeł; opcjonalne `sourceId`/`dossierId`. |
| `get_snapshot_timeline` | Oś czasu kopii źródła z porównaniem kolejnych tekstów. |
| `compare_snapshots` | Porównanie tekstów dwóch kopii (`added` = prawa minus lewa). |
| `validate_vault` | Raport błędów i ostrzeżeń. |
| `search_all` | Wyszukiwanie osób, wydarzeń, źródeł i dokumentów. |
| `export_index` | Zwraca surowy indeks JSON (diagnostyka/eksport). |

### 3.2. Zapis (zaimplementowany w Fazach 4–10, tylko z profilem zapisu)

| Narzędzie | Opis |
|---|---|
| `create_person`, `update_person`, `delete_person` | CRUD osoby. Usunięcie kaskadowo usuwa relacje, wydarzenia i referencje w `subjectIds`. |
| `add_relationship`, `update_relationship`, `delete_relationship` | CRUD relacji. |
| `add_event`, `update_event`, `delete_event` | CRUD wydarzenia. |
| `add_source`, `update_source`, `delete_source` | CRUD źródła; usunięcie źródła usuwa wszystkie referencje do niego. |
| `create_dossier`, `update_dossier`, `delete_dossier` | CRUD dokumentu z plikiem Markdown; usunięcie dokumentu usuwa też jego media, zostawiając kopie w `backups/`. |
| `import_markdown` | Import treści Markdown jako nowy dokument; tytuł z `data` lub pierwszego H1. |
| `import_index` | Świadoma podmiana indeksu z walidacją; pliki dokumentów muszą istnieć. |
| `import_media`, `delete_media`, `extract_snapshots` | Import mediów z base64 / usuwanie z kopią; pliki trafiają do `media/`. `data.role: "source_snapshot"` zapisuje kopię źródła z metadanymi (`sourceId`, `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`); import automatycznie wyodrębnia `extractedText`. `extract_snapshots` uzupełnia tekst starszych kopii. |
| `add_research`, `update_research`, `delete_research` | CRUD pytań badawczych i hipotez. |
| `add_search`, `update_search`, `delete_search` | Dziennik kwerend; świeży duplikat wymaga `retryOf` lub `allowDuplicate`. |
| `import_csv`, `import_gedcom` | Import osób/relacji/źródeł z CSV oraz podstawowych osób i relacji z GEDCOM; CSV raportuje błędne wiersze. |

Narzędzia zapisu przyjmują `data` (obiekt pól), opcjonalne `expectedRevision` i opcjonalne `content` dla dokumentów. `add_search` i `update_search` przyjmują też `allowDuplicate`. `import_media` przyjmuje metadane kopii źródła w `data` (rola `source_snapshot`); przy brakujących wartościach uzupełnia `capturedAt`, `captureMethod` i `capturedUrl`. `update_source`/`update-source` przyjmuje m.in. `reviewIntervalDays` (0–3650; 0 = domyślne 365 dni) oraz `linkCheckedAt`. Zwracają zaktualizowany obiekt i nową rewizję. Przy konflikcie rewizji zwracają błąd. ID obiektu może być podane w `data`; jeśli go brak, jest generowane. CLI udostępnia odpowiedniki `add-search`, `update-search`, `delete-search` (z `--allow-duplicate`) oraz odczyt `link-review` (z opcjonalnym `--today`), `search-snapshots` (z `--source`/`--dossier`), `snapshot-timeline`, `compare-snapshots`, `list-searches`, `get-search`, `search-searches`, `search-coverage`, `find-search-duplicates`, `find-source-duplicates`, a także zapis `extract-snapshots`.

### 3.3. Profile uprawnień

| Profil | Odczyt | Zapis | Ograniczenia |
|---|---|---|---|
| `reader` | tak | nie | domyślny; tylko narzędzia odczytu |
| `editor` | tak | create/update osób, relacji, wydarzeń, źródeł, dokumentów, badań i kwerend; import Markdown/CSV/GEDCOM | bez usuwania, mediów, indeksu i ZIP |
| `admin` | tak | wszystkie operacje | pełny zapis, w tym usuwanie, media, indeks i ZIP |

`--hide-private` można łączyć z każdym profilem: ukrywa prywatne dokumenty, media (w tym kopie źródeł) i wpisy dziennika kwerend w odczytach i blokuje ich modyfikację. Nie jest to szyfrowanie ani zabezpieczenie przed użytkownikiem z dostępem do plików vaulta. W eksporcie ZIP `public`/`family` wpisy kwerend i prywatne media są pomijane.

Eksport/import ZIP nie jest narzędziem MCP, ponieważ wymagałby przyjmowania ścieżek plików; jest dostępny w CLI (`export-zip`, `import-zip`) i w UI. Import pojedynczego Markdown i indeksu jest dostępny w MCP jako operacje na treści/obiekcie JSON.

## 4. Granice dostępu

- `--vault` wskazuje katalog; narzędzia MCP nie przyjmują dowolnych ścieżek plików. Treść dokumentu jest przekazywana jako string, nie jako ścieżka.
- CLI `export-zip` i `import-zip` przyjmują jawne ścieżki wybrane przez użytkownika; `import-zip` używa `--vault` jako katalogu docelowego i nie nadpisuje niepustego katalogu.
- `file` dokumentu jest walidowany: względny, w `dossiers/`, bez `..`.
- Brak operacji typu „uruchom polecenie”, „odczytaj dowolny plik”, „wczytaj URL”.
- MCP nie ma dostępu do plików spoza vaulta, nawet jeśli agent poda ścieżkę.
- Przy liście plików ignorowane są: `backups/`, pliki tymczasowe, ukryte pliki techniczne.
- Odmowa zapisu, gdy brak `--allow-write` (tryb domyślny).
- Odmowa zapisu, gdy indeks jest nieprawidłowy lub plik dokumentu był zmieniony poza indeksem (hash).

## 5. Tryb tylko do odczytu

- Tryb read-only jest domyślny.
- W trybie read-only:
  - narzędzia zapisu nie są widoczne na liście MCP,
  - nawet wywołane bezpośrednio zwracają błąd („unknown tool”),
  - pliki nie są otwierane do zapisu.
- Użytkownik może uruchomić drugi proces z `--allow-write`, jeśli chce edycji.

## 6. Konflikty i współbieżność

- Indeks ma `revision`.
- Narzędzia zapisu:
  1. wczytują indeks i rewizję,
  2. sprawdzają, czy rewizja jest aktualna,
  3. wykonują operację,
  4. zapisują plik dokumentu (jeśli dotyczy), potem indeks,
  5. zwiększają rewizję.
- Jeśli w międzyczasie UI lub inny agent zapisał zmiany:
  - błąd konfliktu,
  - brak automatycznego scalania,
  - agent powinien ponownie wczytać i powtórzyć operację po decyzji użytkownika.
- Narzędzia Python używają blokady pliku i sprawdzają rewizję; UI polega na rewizji i hashach.
- Zmiana treści dokumentu poza indeksem jest wykrywana przez `contentHash`.
- `expectedRevision` jest opcjonalne, ale zalecane dla agentów; brak zgodności kończy się błędem bez zapisu.

## 7. Audyt

Opcjonalny, lokalny dziennik (`--audit`):

- plik w vaultcie: `audit/agent-log.jsonl`,
- wpisy JSON Lines: czas, klient (`cli`/`mcp`), narzędzie, typ i ID obiektu, rewizja,
- bez pełnej treści dokumentów, nazw, miejsc i innych danych osobowych,
- włączany jawnie,
- nie jest wysyłany; katalog jest ignorowany przez git.

Cel: odpowiedzieć na pytanie „co agent zmienił?”, bez tworzenia drugiego repozytorium danych.

## 8. Bezpieczeństwo agenta

- Agent nie otrzymuje poświadczeń do GitHub ani innych usług.
- Narzędzia nie wykonują kodu z treści dokumentów.
- Markdown nie jest interpretowany jako HTML/JS.
- Linki źródłowe nie są pobierane automatycznie.
- Ścieżki są kanonizowane; dowiązania symboliczne prowadzące poza vault są odrzucane.
- Operacje destrukcyjne (usunięcie osoby/dokumentu) wymagają jawnego wywołania narzędzia; dodatkowe potwierdzenie może zostać dodane w przyszłości.

## 9. Prywatność

- Brak sieci — narzędzia nie mają funkcji wysyłania danych.
- Brak logów do chmury.
- Brak ukrytego kopiowania danych do katalogów tymczasowych poza vaultem; pliki tymczasowe powstają w vaultcie i są usuwane.
- Użytkownik kontroluje, czy agent ma `--allow-write`.
- W przyszłości: profile uprawnień per agent i filtr pól/dokumentów oznaczonych `privacy`.

## 10. Zakres późniejszy

- Zdalny MCP/HTTP — poza zakresem; wymagałby modelu uwierzytelniania i szyfrowania.
- Wielu agentów równocześnie — możliwe, ale wymaga blokad i rozstrzygania konfliktów.
- Automatyczne streszczenia/ekstrakcja przez AI — tylko jako jawna operacja użytkownika, z zapisem wyniku do nowego dokumentu, nigdy jako cicha zmiana faktów.
- Podpisy/rewizje — poza zakresem.
