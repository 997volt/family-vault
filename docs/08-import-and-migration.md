# Import, eksport i migracja

> **Stan Phase 10:** import i eksport Markdown/mediów/CSV/GEDCOM, eksport/import ZIP przez CLI/UI (w tym kopie źródeł), dziennik kwerend i wyszukiwanie pełnotekstowe są zaimplementowane.

## 1. Zasady

- Import i eksport odbywają się lokalnie.
- Narzędzia nie pobierają plików z sieci.
- Import nie nadpisuje istniejącego vaulta bez potwierdzenia i kopii.
- Wszystkie operacje przechodzą walidację.
- Repozytorium nie zawiera danych testowych z prawdziwych źródeł.

## 2. Import dokumentu Markdown

Cel: przenieść istniejące opracowania i życiorysy do `dossiers/` bez przepisywania ich na strukturę.

### 2.1. Wejście

- pojedynczy plik `.md`,
- opcjonalnie plik `.md` z nagłówkiem i linkami,
- lub cały katalog Markdownów.

### 2.2. Proces

1. Użytkownik wybiera plik(i).
2. Narzędzie odczytuje treść w UTF-8.
3. Użytkownik podaje lub potwierdza:
   - tytuł,
   - `kind`,
   - osoby (`subjectIds`),
   - tagi,
   - źródła (opcjonalnie),
   - pewność,
   - prywatność.
4. Narzędzie tworzy nowy identyfikator `d_...`, zapisuje plik `dossiers/d_<id>.md`, oblicza hash i rozmiar, dodaje metadane do indeksu.
5. Wynik: raport (utworzono / pominięto / błąd).
6. Przy błędzie nie powstaje częściowy wpis w indeksie.

### 2.3. Linki i źródła

- Linki Markdown w treści pozostają bez zmian.
- Opcjonalnie narzędzie może zaproponować utworzenie rekordów `sources` na podstawie linków, ale wymaga to potwierdzenia użytkownika.
- Nie należy automatycznie uznawać każdego linku za źródło.
- Cytowania `[[s_...]]` można dodawać ręcznie po utworzeniu źródeł.

### 2.4. Pliki z danymi

- Import nie może zapisywać kopii pliku w repozytorium.
- Plik źródłowy pozostaje u użytkownika.
- Po imporcie można go przenieść do prywatnego archiwum; nie jest częścią aplikacji.

## 3. Import wariantu jednoplikowego (0.1 → 0.2)

Wcześniejszy model mógł przechowywać treść dokumentów w JSON. Migracja do wariantu B:

1. Kopia starego pliku.
2. Odczyt i walidacja.
3. Dla każdego dokumentu:
   - utworzenie `dossiers/d_<id>.md`,
   - zapis treści,
   - obliczenie `contentHash` i `sizeBytes`,
   - usunięcie `content` z obiektu dokumentu,
   - dodanie `file`, `contentHash`, `sizeBytes`.
4. Zmiana `schema` na `family-vault/2`.
5. Zapis indeksu i plików.
6. Raport.
7. Weryfikacja liczby dokumentów, hashów i brakujących plików.

Migracja jest idempotentna: jeśli dokument ma już `file` i plik istnieje, nie jest tworzony ponownie.

## 4. Import/eksport całego vaulta

### 4.1. Eksport ZIP

Zawartość:

- `family-vault.json`,
- `dossiers/*.md`,
- opcjonalnie `media/` (później),
- bez `backups/` (chyba że użytkownik wybierze).

Eksport zawiera dane prywatne. UI musi ostrzec i pokazać, co zostanie spakowane.

### 4.2. Import ZIP

1. Wybór pliku.
2. Rozpakowanie do pamięci lub katalogu tymczasowego.
3. Walidacja struktury:
   - indeks,
   - schemat,
   - ścieżki,
   - dokumenty,
   - referencje.
4. Raport błędów/ostrzeżeń.
5. Wybór: otwórz jako nowy vault / pracuj w pamięci / anuluj.
6. Zapis do istniejącego katalogu tylko po potwierdzeniu i kopii.

### 4.3. Eksport pojedynczego dokumentu

- Zapis `.md` w wybranej lokalizacji.
- Metadane można wyeksportować jako oddzielny JSON lub pominąć.
- Eksport nie modyfikuje vaulta.

## 5. Eksport indeksu

- Możliwość eksportu `family-vault.json` (np. do diagnostyki).
- Indeks nie zawiera treści dokumentów, więc nie jest kompletnym backupem.
- Przy eksporcie należy o tym wyraźnie poinformować.

## 6. Import danych strukturalnych

Poza zakresem pierwszej wersji, ale planowane:

- import z prostego JSON zgodnego ze schematem,
- import z CSV (osoby, relacje, źródła),
- import GEDCOM (później, z mapowaniem pól i raportem),
- import z arkuszy (później).

Zasady dla każdego importera:

- podgląd przed zapisem,
- mapowanie pól,
- raport konfliktów,
- nie nadpisywać istniejących rekordów bez decyzji,
- nie zapisywać danych w repozytorium.

## 7. Eksport do innych formatów

Planowane później:

- GEDCOM,
- Markdown + JSON,
- PDF/HTML tylko jako wydruki (opcjonalnie).

Nie należy obiecywać pełnej zgodności GEDCOM bez testów.

## 8. Kolejność operacji i bezpieczeństwo

- Import zawsze waliduje przed zapisem.
- Przy błędzie nie zostawiać połowy danych.
- Kopie zapasowe przed migracją i nadpisaniem.
- Ścieżki importu nie mogą wyjść poza vault.
- Nazwy plików są generowane; nie przyjmujemy dowolnej nazwy z zewnątrz bez sanitizacji.
- Nie importować automatycznie z sieci; tylko pliki lokalne wybrane przez użytkownika.

## 9. Czego nie robić

- Nie umieszczać zaimportowanych danych w repozytorium.
- Nie wysyłać plików do zewnętrznych usług.
- Nie zakładać, że ZIP jest bezpieczny — nadal walidować.
- Nie nadpisywać istniejących dokumentów bez potwierdzenia.
- Nie usuwać plików źródłowych użytkownika.


## Import CSV i GEDCOM

- `import-csv --kind people|relationships|sources` czyta nagłówek CSV (przecinek, średnik lub tabulator). Wiersze są walidowane pojedynczo; poprawne trafiają do jednej rewizji, błędne są raportowane z numerem linii.
- Pola osób: `id`, `displayName`, `firstName`, `lastName`, `altNames`, `sex`, `birthDate`, `birthYear`, `birthPlace`, `deathDate`, `deathYear`, `deathPlace`, `burialDate`, `burialYear`, `burialPlace`, `occupations`, `notes`, `sources`, `confidence`. Listy rozdziela się `;` lub `|`.
- Relacje: `id`, `type`, `parent`, `child`, `personA`, `personB`, `qualifier`, `status`, `notes`, `sources`, `confidence`.
- Źródła: `id`, `title`, `author`, `publication`, `date`, `url`, `citation`, `accessed`, `notes`.
- `import-gedcom` importuje podstawowe dane: `INDI` (imię/nazwisko, płeć, BIRT/DEAT/BURI, notatki) oraz `FAM` (HUSB/WIFE/CHIL). Nie importuje źródeł, multimediów ani pełnych cytowań GEDCOM.
- Import i eksport struktur są dostępne w UI (zakładka **Dane**), CLI i MCP; eksport obejmuje osoby, relacje, źródła i podstawowy GEDCOM.
- Eksport GEDCOM grupuje małżonków i dzieci w rodziny; nie eksportuje źródeł ani multimediów GEDCOM.
