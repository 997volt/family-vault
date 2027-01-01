# Architektura

## 1. Streszczenie

Family Vault to aplikacja **bezserwerowa**. Nie ma procesu HTTP, portu ani API sieciowego. Dane są przechowywane w katalogu vaulta, do którego dostęp mają:

1. **UI w przeglądarce** — człowiek otwiera katalog vaulta i edytuje dane.
2. **MCP** — serwer stdio dla agentów AI.
3. **CLI** — lokalne narzędzie dla agentów i skryptów.

Wszystkie trzy ścieżki operują na tym samym formacie:

- indeks `family-vault.json`,
- pliki Markdown w `dossiers/`.

Nie ma chmury, zdalnego API, telemetrii ani zewnętrznych bibliotek.

## 2. Diagram komponentów

```text
┌────────────────────────────┐
│  Przeglądarka (UI)         │
│  HTML + CSS + JS           │
│  Directory Picker API      │
└─────────────┬──────────────┘
              │ odczyt/zapis plików
              ▼
┌────────────────────────────┐
│  Vault użytkownika         │
│  family-vault.json         │
│  dossiers/*.md             │
│  media/                    │
│  backups/                  │
└─────────────┬──────────────┘
              │ te same pliki
              ▼
┌────────────────────────────┐      ┌──────────────────┐
│  MCP / CLI (Python)        │◄─────┤  Agent AI        │
│  walidacja + operacje      │      │  (klient MCP/CLI)│
└────────────────────────────┘      └──────────────────┘
```

## 3. Komponenty

### 3.1. UI w przeglądarce

- Statyczne HTML/CSS/JS; mogą być otwarte lokalnie lub serwowane jako pliki statyczne. Dane pozostają lokalne.
- Brak zewnętrznych skryptów, fontów, obrazów i CDN.
- CSP blokuje połączenia sieciowe (`connect-src 'none'`).
- Korzysta z File System Access API do odczytu i zapisu **katalogu vaulta**.
- Nie zapisuje danych w `localStorage`, `IndexedDB` ani w chmurze przeglądarki.
- Sesyjnie trzyma tylko wybrany uchwyt katalogu w pamięci; po zamknięciu karty użytkownik wybiera katalog ponownie.

**Wsparcie przeglądarek:**

- Chrome/Edge: Faza 3 — odczyt i zapis katalogu przez File System Access API.
- Firefox/Safari: Faza 3 — odczyt katalogu przez `webkitdirectory` albo ZIP; edycja w pamięci i eksport nowego ZIP-a.
- UI wskazuje źródło danych: katalog, katalog przez wybór plików albo ZIP.

### 3.2. Silnik vaulta

Wspólny zestaw operacji (w UI i w narzędziach Python):

- odczyt i walidacja indeksu,
- odczyt i zapis plików `dossiers/*.md`,
- CRUD osób, relacji, wydarzeń, źródeł i dokumentów,
- walidacja referencji, cykli, ścieżek i sum kontrolnych,
- atomowy zapis (plik tymczasowy + podmiana),
- kopie zapasowe,
- wykrywanie rozjazdu indeksu i plików.

### 3.3. MCP i CLI

- Python 3, biblioteka standardowa, brak sieci.
- MCP działa po stdio (JSON-RPC).
- CLI ma te same operacje co MCP i zwraca dane w JSON.
- Domyślny tryb: read-only; zapis włącza jawnie `--allow-write`.
- Narzędzia otrzymują wyłącznie ścieżkę jednego vaulta; nie mają dowolnego dostępu do systemu plików.
- Ścieżki dokumentów są walidowane: muszą być względne, wewnątrz `dossiers/`, bez `..` i bez podążania za dowiązaniami symbolicznymi poza vault.

## 4. Przepływ danych

### 4.1. Otwarcie vaulta w UI

1. Użytkownik wybiera katalog vaulta.
2. UI sprawdza obecność `family-vault.json` i wersję schematu.
3. UI wczytuje indeks: osoby, relacje, wydarzenia, źródła i metadane dokumentów.
4. Treść dokumentów jest wczytywana leniwie — po otwarciu konkretnego dokumentu.
5. UI sprawdza: brakujące pliki, osierocone pliki, sumy kontrolne, powtarzające się identyfikatory.
6. Użytkownik widzi drzewo i listy; może przejść do konkretnej osoby lub dokumentu.

### 4.2. Zapis w UI

1. Użytkownik zatwierdza zmianę (osoba, relacja, wydarzenie, źródło, dokument).
2. UI waliduje operację lokalnie.
3. Zmiana trafia do pliku docelowego:
   - dane strukturalne → `family-vault.json`,
   - treść dokumentu → `dossiers/d_<id>.md`.
4. UI zapisuje plik atomowo (tam, gdzie API na to pozwala) i aktualizuje indeks.
5. Przy błędzie użytkownik dostaje komunikat; nie ma cichego nadpisania.

### 4.3. Zapis przez MCP/CLI

1. Agent wywołuje narzędzie z parametrami.
2. Narzędzie sprawdza tryb odczytu/zapisu i granice vaulta.
3. Wczytuje indeks, wykonuje operację, waliduje całość.
4. Zapisuje plik Markdown (jeśli dotyczy) i indeks, tworząc kopię zapasową.
5. Zwraca wynik lub błąd walidacji.

## 5. Wariant B — konsekwencje architektoniczne

Indeks i dokumenty są od siebie zależne:

- indeks zawiera metadane dokumentu i ścieżkę pliku,
- plik Markdown zawiera treść,
- suma kontrolna w indeksie pozwala wykryć ręczną edycję lub rozjazd.

Z tego wynikają:

- **zapis dwuetapowy** dla dokumentów: najpierw plik Markdown, potem indeks (lub odwrotnie z wykrywaniem rozjazdu),
- **rewizje indeksu** (`revision`) do wykrywania konfliktów między UI a agentem,
- **walidacja plików** przy każdym otwarciu i przed zapisem,
- **obsługa plików osieroconych** i brakujących.

Szczegóły: [03-storage-layout.md](03-storage-layout.md).

## 6. Współbieżność i konflikty

Vault może być otwarty jednocześnie w przeglądarce i przez agenta. Nie zakładamy współpracy wielu użytkowników, ale musimy chronić dane przed przypadkowym nadpisaniem.

Plan:

- każdy indeks ma `revision` (liczba całkowita), zwiększaną przy każdym zapisie,
- przed zapisem narzędzie sprawdza, czy wczytana rewizja jest aktualna,
- jeśli nie — zwraca błąd konfliktu i nakazuje ponowne wczytanie,
- pliki dokumentów mają `contentHash` i `sizeBytes`; niezgodność to błąd lub ostrzeżenie zależnie od operacji,
- MCP/CLI używa blokady pliku (np. `.lock`) przy operacjach zapisu,
- UI nie może użyć blokady systemowej; polega na rewizji i hashach,
- UI odmawia zapisu i pozostawia zmiany w pamięci, gdy wykryto konflikt.

Docelowo: prosty mechanizm „reload / overwrite / save as copy” zamiast cichego nadpisywania.

## 7. Granice bezpieczeństwa

- **Katalog vaulta** jest jedynym obszarem, do którego narzędzia mają dostęp.
- **Brak sieci** — UI ma CSP `connect-src 'none'`; MCP/CLI nie otwierają połączeń.
- **Brak wykonywania kodu** z danych (Markdown nie jest wykonywany; linki tylko po kliknięciu).
- **Brak danych w repozytorium** — patrz [ADR 0004](decisions/0004-no-personal-data-in-repository.md).
- **Brak szyfrowania aplikacji** — patrz [ADR 0003](decisions/0003-no-encryption-for-now.md).

## 8. Struktura kodu (Faza 1–8)

```text
family_vault/
  __init__.py
  schema.py          # schemat v2, normalizacja, hashe, identyfikatory
  validation.py      # walidacja semantyczna i plików
  storage.py         # vault: odczyt, zapis, rewizje, backupy, migracja
  migration.py       # migracja legacy -> wariant B + CLI administracyjne
  archive.py         # bezpieczny eksport/import ZIP vaulta
  audit.py           # opcjonalny lokalny dziennik operacji agenta
  cli.py             # CLI: odczyt, zapis, import/eksport
  mcp.py             # MCP stdio: odczyt i zapis za --allow-write
  __main__.py        # python3 -m family_vault
family_vault_mcp.py  # samodzielny launcher MCP
app/
  index.html         # statyczny UI (Fazy 2–3: odczyt i edycja)
  styles.css
  core.js            # normalizacja, walidacja, drzewo, Markdown, ZIP
  app.js             # warstwa DOM, edycja, import .md i wyszukiwanie
  tests/             # testy Node (syntetyczne)
tests/               # testy Python z danymi syntetycznymi
docs/                # plan i decyzje
```

- CLI/MCP korzystają z walidatora Python w `family_vault/validation.py`.
- UI ma własny, spójny walidator w `app/core.js`; zapis katalogowy i eksport ZIP są w `app/app.js`.
- Schemat jest wersjonowany; migracja jest jawna i nie modyfikuje pliku źródłowego.
- Faza 3 dodaje edycję, jawny zapis, backupy i eksport ZIP; Faza 4 dodaje te same operacje w CLI/MCP za `--allow-write`; usuwanie dokumentów z UI i import pozostają poza zakresem.
