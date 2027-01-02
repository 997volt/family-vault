# Układ magazynu — wariant B

## 1. Decyzja

Wybrany został **wariant B**:

- `family-vault.json` — indeks z metadanymi i danymi strukturalnymi,
- `dossiers/*.md` — osobne pliki Markdown na długie teksty (życiorysy, opracowania, dokumenty, wywiady).

Treść dokumentów **nie** jest przechowywana w JSON. Indeks zawiera tylko metadane i odniesienie do pliku.

## 2. Katalog vaulta

Przykładowy układ (nazwy przykładowe; vault użytkownika jest poza repozytorium):

```text
<vault>/
  family-vault.json
  dossiers/
    d_<id>.md
    d_<id>.md
  media/
    <id>/
      ...
  backups/
    family-vault.json.<timestamp>.bak
    dossiers/
      d_<id>.<timestamp>.md
  audit/
    agent-log.jsonl
```

- `family-vault.json` — indeks.
- `dossiers/` — źródło prawdy dla treści dokumentów.
- `media/` — pliki graficzne i skany, z walidacją i kopiami; wpisy w sekcji `media` indeksu.
- `backups/` — kopie zapasowe tworzone przez narzędzia; nie jest to część logicznego modelu danych.
- `audit/agent-log.jsonl` — opcjonalny lokalny dziennik operacji agenta (`--audit`), bez treści dokumentów; nie jest częścią modelu danych.

Katalog vaulta powinien mieć uprawnienia ograniczone do właściciela (np. `700`, pliki `600`). Nie wolno umieszczać go w repozytorium.

## 3. Indeks `family-vault.json`

### 3.1. Przykład szkieletu

```json
{
  "schema": "family-vault/2",
  "revision": 7,
  "meta": {
    "title": "",
    "description": "",
    "createdAt": "",
    "updatedAt": ""
  },
  "people": [],
  "relationships": [],
  "events": [],
  "sources": [],
  "dossiers": [],
  "media": [],
  "research": [],
  "searches": []
}
```

### 3.2. Metadane dokumentu

```json
{
  "id": "d_...",
  "kind": "biography",
  "title": "",
  "subjectIds": ["p_..."],
  "file": "dossiers/d_....md",
  "sources": ["s_..."],
  "tags": [],
  "confidence": "unknown",
  "privacy": "private",
  "contentHash": "sha256:...",
  "sizeBytes": 0,
  "createdAt": "",
  "updatedAt": ""
}
```

Pola:

| Pole | Znaczenie |
|---|---|
| `id` | Stały identyfikator dokumentu, np. `d_` + losowy fragment. |
| `kind` | `biography`, `research`, `document`, `interview`, `other`. |
| `title` | Tytuł widoczny w UI; może być pusty tylko roboczo, docelowo wymagany. |
| `subjectIds` | Osoby, których dotyczy dokument (może być wiele). |
| `file` | Ścieżka względna do pliku Markdown wewnątrz vaulta. |
| `sources` | Źródła powiązane z dokumentem. |
| `tags` | Etykiety porządkujące. |
| `confidence` | Pewność co do treści lub statusu dokumentu. |
| `privacy` | Domyślnie `private`; opcjonalne przyszłe filtrowanie eksportu. |
| `contentHash` | SHA-256 treści pliku, np. `sha256:<hex>`. |
| `sizeBytes` | Rozmiar pliku w bajtach. |
| `createdAt`, `updatedAt` | Znaczniki czasu ISO 8601. |

Treść dokumentu znajduje się wyłącznie w `file`. Nie należy duplikować treści w JSON.

## 4. Pliki dokumentów

### 4.1. Nazwy

- Nazwa pliku: `d_<id>.md`.
- Identyfikator w nazwie jest zgodny z `dossiers[].id`.
- ID są niezmienne; zmiana tytułu nie zmienia nazwy pliku.
- Preferowany UTF-8, końce linii LF.

### 4.2. Zawartość

- Czysty Markdown; bez YAML front matter (metadane są w indeksie, nie w pliku).
- Pierwszy nagłówek może być tytułem, ale nie jest źródłem prawdy.
- Linki `[opis](https://...)` są dozwolone jako zwykły Markdown.
- Cytowania źródeł: proponowana konwencja `[[s_...]]`; opcjonalna, rozwijana w UI.
- Plik może być pusty; UI powinien to obsłużyć.

### 4.3. Bezpieczeństwo ścieżek

Walidacja `file`:

- musi być ścieżką względną,
- musi zaczynać się od `dossiers/`,
- nie może zawierać `..`,
- nie może być ścieżką absolutną ani zawierać napędu Windows,
- po normalizacji musi znajdować się wewnątrz `<vault>/dossiers/`,
- nie może wskazywać na dowiązanie symboliczne prowadzące poza vault,
- nazwa pliku powinna odpowiadać identyfikatorowi dokumentu.

Narzędzia MCP/CLI muszą egzekwować te reguły niezależnie od UI.

## 5. Zapis i spójność

### 5.1. Operacje

- **Utworzenie dokumentu:** zapis nowego `.md`, następnie dopisanie metadanych do indeksu.
- **Edycja treści:** zapis `.md` (atomowo), aktualizacja `contentHash`, `sizeBytes`, `updatedAt` i `revision` w indeksie.
- **Edycja metadanych:** aktualizacja indeksu bez dotykania `.md`.
- **Usunięcie dokumentu:** usunięcie wpisu z indeksu i pliku `.md` (z kopią lub bez — decyzja w roadmapie).

### 5.2. Atomowość

- Zapis pliku: plik tymczasowy w tym samym katalogu + `fsync` + `rename` (po stronie Pythona).
- Zapis indeksu: to samo; przed nadpisaniem kopia `.bak`.
- UI: File System Access API nie gwarantuje transakcji między dwoma plikami. Dlatego:
  - UI zapisuje treść, potem indeks; przy błędzie użytkownik dostaje komunikat,
  - rozjazd wykrywany jest przez `contentHash`/`sizeBytes`,
  - planowany jest przycisk „napraw indeks” (przelicz hash/rozmiar z pliku).

### 5.3. Rewizja i konflikty

- Indeks ma `revision`; każdy zapis zwiększa ją o 1.
- Narzędzie zapisujące sprawdza aktualność rewizji.
- Konflikt → błąd, bez cichego nadpisania.
- UI przy otwarciu i przed zapisem może porównać rewizję i wyświetlić ostrzeżenie, jeśli plik zmienił agent.

## 6. Pliki osierocone i brakujące

- **Brakujący plik** wskazany w indeksie → błąd (lub stan „document missing”); UI nie może udawać, że dokument istnieje.
- **Plik w `dossiers/` bez wpisu w indeksie** → ostrzeżenie; możliwość zaimportowania jako nowy dokument.
- **Niezgodny hash** → ostrzeżenie; treść jest ładowana z pliku, ale użytkownik widzi, że plik zmieniono poza aplikacją.
- **Wiele plików o tym samym ID** → błąd walidacji.

## 7. Kopie zapasowe

Plan:

- katalog `backups/` w vaultcie,
- przed zapisem indeksu: kopia `family-vault.json.<timestamp>.bak`,
- przed nadpisaniem dokumentu: opcjonalna kopia `dossiers/d_<id>.<timestamp>.md`,
- retencja: do ustalenia (np. ostatnie 20 wersji indeksu i ostatnie 5 wersji każdego dokumentu),
- kopie nie powinny być domyślnie ładowane do UI; to materiał techniczny.

## 8. Tryb awaryjny ZIP

Dla przeglądarek bez File System Access API oraz do wymiany całego vaulta:

- **Eksport:** `family-vault.json` + `dossiers/` + `media/` → ZIP.
- **Import:** rozpakowanie do tymczasowego obszaru, walidacja, pokazanie raportu, dopiero potem zapis.
- ZIP nie może nadpisać istniejącego vaulta bez potwierdzenia.
- ZIP jest formatem transportowym, nie podstawowym magazynem.

## 9. Migracja z modelu jednoplikowego (0.1)

Wcześniejszy pomysł (0.1) trzymał treść dokumentów w JSON. Wariant B wymaga migracji:

1. Wczytaj stary JSON.
2. Dla każdego dokumentu z polem `content`:
   - utwórz `dossiers/d_<id>.md`,
   - zapisz treść w UTF-8,
   - oblicz hash i rozmiar,
   - usuń `content` z rekordu, dodaj `file`, `contentHash`, `sizeBytes`.
3. Podnieś schemat do `family-vault/2`.
4. Zapisz nowy indeks i nowe pliki.
5. Zrób kopię starego pliku.
6. Zweryfikuj: liczba dokumentów, hashe, brak pustych plików (jeśli treść była pusta, to dopuszczalne).

Migracja ma być idempotentna i wykonywana tylko na kopii.

## 10. Czego nie wolno robić

- Nie zapisywać treści dokumentów w `family-vault.json`.
- Nie tworzyć plików dokumentów poza `dossiers/`.
- Nie przyjmować ścieżek absolutnych z zewnątrz.
- Nie polegać na samym rozszerzeniu `.md` przy walidacji ścieżki.
- Nie usuwać plików, których nie ma w indeksie, bez pytania.
- Nie zapisywać danych użytkownika w repozytorium, testach, zrzutach ekranu ani logach.
