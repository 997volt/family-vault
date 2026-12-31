# Dostęp agentów AI — MCP i CLI

> **Stan Phase 1:** zaimplementowane są tylko narzędzia odczytu oraz CLI/MCP bez zapisu. Sekcja o narzędziach zapisu opisuje interfejs docelowy (Faza 4). `--read-only` jest akceptowane dla zgodności.

## 1. Zasady

1. **Agent to lokalny klient.** Nie ma zdalnego API, chmury ani połączeń sieciowych.
2. **Jeden vault na uruchomienie.** Narzędzie dostaje ścieżkę katalogu vaulta; nie skanuje dysku.
3. **Domyślnie tylko odczyt.** Zapis wymaga jawnego uruchomienia bez `--read-only`.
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

- Ten sam zestaw operacji co MCP.
- Wynik w JSON na standardowe wyjście; błędy na standardowe wyjście błędów.
- Kody wyjścia: `0` sukces, `1` błąd.
- `--vault <dir>` jest wymagane.
- `--read-only` blokuje wszystkie operacje zapisu.

Przykłady (placeholder, uruchamiane z katalogu repozytorium):

```text
python3 -m family_vault --vault /path/to/private-vault list
python3 -m family_vault --vault /path/to/private-vault search "fraza"
python3 -m family_vault --vault /path/to/private-vault get p_...
python3 -m family_vault --vault /path/to/private-vault validate
python3 -m family_vault --vault /path/to/private-vault document d_...
```

## 3. Narzędzia MCP

### 3.1. Odczyt

| Narzędzie | Opis |
|---|---|
| `get_vault_info` | Wersja schematu, rewizja, liczniki, tryb odczytu/zapisu. |
| `list_people` | Lista osób. |
| `get_person` | Osoba po ID. |
| `search_people` | Wyszukiwanie osób. |
| `list_relationships` | Lista relacji. |
| `list_events` | Lista wydarzeń; opcjonalny filtr po osobie. |
| `list_sources` | Lista źródeł. |
| `list_dossiers` | Lista dokumentów bez treści. |
| `get_dossier` | Metadane + treść dokumentu Markdown. |
| `search_dossiers` | Wyszukiwanie w tytułach i treści dokumentów. |
| `validate_vault` | Raport błędów i ostrzeżeń. |
| `search_all` | Wyszukiwanie osób, wydarzeń, źródeł i dokumentów. |
| `export_document` | Planowane później: zwraca treść dokumentu lub eksportuje plik. |

### 3.2. Zapis (planowany, Faza 4)

| Narzędzie | Opis |
|---|---|
| `create_person`, `update_person`, `delete_person` | CRUD osoby. |
| `add_relationship`, `update_relationship`, `delete_relationship` | CRUD relacji. |
| `add_event`, `update_event`, `delete_event` | CRUD wydarzenia. |
| `add_source`, `update_source`, `delete_source` | CRUD źródła. |
| `create_dossier`, `update_dossier`, `delete_dossier` | CRUD dokumentu (z zapisem pliku Markdown). |
| `import_markdown` | Utworzenie dokumentu z lokalnego pliku `.md` (tylko w obrębie vaulta lub przez kontrolowany import). |

Narzędzia zapisu zwracają zaktualizowany obiekt i nową rewizję. Przy konflikcie zwracają błąd.

## 4. Granice dostępu

- `--vault` wskazuje katalog; narzędzia nie przyjmują dowolnych ścieżek plików.
- `file` dokumentu jest walidowany: względny, w `dossiers/`, bez `..`.
- Brak operacji typu „uruchom polecenie”, „odczytaj dowolny plik”, „wczytaj URL”.
- Brak dostępu do plików spoza vaulta, nawet jeśli agent poda ścieżkę.
- Przy liście plików ignorowane są: `backups/`, pliki tymczasowe, ukryte pliki techniczne.
- Odmowa zapisu, gdy `--read-only`.
- Odmowa zapisu, gdy indeks jest nieprawidłowy lub plik dokumentu był zmieniony poza indeksem (hash).

## 5. Tryb tylko do odczytu

- `--read-only` jest domyślną rekomendacją w konfiguracji klienta.
- W trybie read-only:
  - narzędzia zapisu nie są widoczne na liście,
  - nawet wywołane bezpośrednio zwracają błąd,
  - pliki nie są otwierane do zapisu.
- Użytkownik może uruchomić drugi proces bez `--read-only`, jeśli chce edycji.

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
- Narzędzia Python mogą używać blokady pliku; UI polega na rewizji i hashach.
- Zmiana treści dokumentu poza indeksem jest wykrywana przez `contentHash`.

## 7. Audyt

Opcjonalny, lokalny dziennik:

- plik w vaultcie, np. `audit/agent-log.jsonl`,
- wpisy: czas, identyfikator klienta/narzędzia, operacja, typ i ID obiektu,
- bez pełnej treści dokumentów i bez danych osobowych, jeśli nie jest to konieczne,
- włączany jawnie,
- nie jest wysyłany.

Cel: odpowiedzieć na pytanie „co agent zmienił?”, bez tworzenia drugiego repozytorium danych.

## 8. Bezpieczeństwo agenta

- Agent nie otrzymuje poświadczeń do GitHub ani innych usług.
- Narzędzia nie wykonują kodu z treści dokumentów.
- Markdown nie jest interpretowany jako HTML/JS.
- Linki źródłowe nie są pobierane automatycznie.
- Ścieżki są kanonizowane; dowiązania symboliczne prowadzące poza vault są odrzucane.
- Operacje destrukcyjne (usunięcie osoby/dokumentu) wymagają jawnego wywołania narzędzia; w trybie zapisu mogą być dodatkowo potwierdzane flagą lub osobnym narzędziem (do decyzji).

## 9. Prywatność

- Brak sieci — narzędzia nie mają funkcji wysyłania danych.
- Brak logów do chmury.
- Brak ukrytego kopiowania danych do katalogów tymczasowych poza vaultem; pliki tymczasowe powstają w vaultcie i są usuwane.
- Użytkownik kontroluje, czy agent ma `--read-only`.
- W przyszłości: profile uprawnień per agent i filtr pól/dokumentów oznaczonych `privacy`.

## 10. Zakres późniejszy

- Zdalny MCP/HTTP — poza zakresem; wymagałby modelu uwierzytelniania i szyfrowania.
- Wielu agentów równocześnie — możliwe, ale wymaga blokad i rozstrzygania konfliktów.
- Automatyczne streszczenia/ekstrakcja przez AI — tylko jako jawna operacja użytkownika, z zapisem wyniku do nowego dokumentu, nigdy jako cicha zmiana faktów.
- Podpisy/rewizje — poza zakresem.
