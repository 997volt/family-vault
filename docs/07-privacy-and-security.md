# Prywatność i bezpieczeństwo

> **Stan Phase 14:** UI i CLI/MCP obsługują edycję, import/eksport, media i kopie źródeł, badania, dziennik kwerend, przegląd linków z interwałami źródeł, wyszukiwanie tekstu kopii, oś czasu i porównanie kopii, historię zmian, eksport z filtrem prywatności i profile agentów. Domyślny agent jest read-only; `editor`/`admin` oraz `--hide-private` zawężają dostęp. Media są lokalne, walidowane i objęte kopiami; audyt jest opcjonalny.

## 1. Model prywatności

Family Vault jest aplikacją **lokalną, jednoosobową i offline**:

- kod nie zawiera żadnych danych,
- dane są wyłącznie w vaultcie użytkownika,
- brak serwera, chmury, telemetrii, analityki i reklam,
- agenci AI otrzymują dostęp lokalny, domyślnie tylko do odczytu.

Granicą prywatności jest konto systemowe użytkownika i katalog vaulta. Aplikacja nie jest systemem wieloużytkownikowym ani usługą sieciową.

## 2. Model zagrożeń

### 2.1. W zakresie ochrony

- przypadkowe wysłanie danych do sieci przez UI,
- przypadkowe dodanie danych do repozytorium,
- przypadkowy zapis agenta AI,
- wyjście narzędzia poza katalog vaulta (path traversal),
- uszkodzenie indeksu lub rozjazd z plikami Markdown,
- utrata danych przez błędny zapis,
- niekontrolowany eksport całości danych,
- wyciek treści przez logi błędów.

### 2.2. Poza zakresem

- przejęcie konta systemowego lub komputera,
- złośliwy program działający z uprawnieniami użytkownika,
- fizyczny dostęp do dysku,
- pełne szyfrowanie danych w aplikacji (decyzja: brak na tym etapie),
- bezpieczne usuwanie danych z nośników,
- ochrona przed kimś, kto ma legalny dostęp do plików użytkownika.

## 3. Brak danych w repozytorium

Obowiązuje zasada: **repozytorium zawiera wyłącznie projekt, nigdy dane**.

Nie wolno commitować:

- prawdziwych nazwisk, imion, dat, miejsc, relacji,
- prawdziwych życiorysów i notatek,
- prawdziwych źródeł, URL-i i cytowań z prywatnych badań,
- plików vaulta, dokumentów `.md`, kopii zapasowych,
- zrzutów ekranu z danymi,
- konfiguracji MCP z prywatnymi ścieżkami,
- tokenów, kluczy i haseł.

Testy i przykłady używają wyłącznie danych syntetycznych. Szczegóły: [CONTRIBUTING.md](../CONTRIBUTING.md) i [ADR 0004](decisions/0004-no-personal-data-in-repository.md).

## 4. Ochrona danych w UI

- Brak `fetch`/XHR do sieci; CSP `connect-src 'none'`.
- Brak zewnętrznych skryptów, fontów, obrazów i CDN.
- Brak zapisywania danych w `localStorage`/`IndexedDB` (poza ewentualnym uchwytem katalogu, jeśli użytkownik świadomie włączy opcję; domyślnie nie).
- Brak service workerów.
- Brak analityki i raportowania błędów.
- Linki źródłowe nie są pobierane automatycznie; otwierane po kliknięciu.
- Markdown jest renderowany bezpiecznie: najpierw escapowanie, potem ograniczony zestaw elementów; bez HTML/JS z treści.
- Komunikaty błędów nie zawierają treści dokumentów ani zbędnych danych osobowych.
- Tryb ZIP: dane są w pamięci lub w katalogu tymczasowym; użytkownik jest informowany, że zmiany nie są zapisane w oryginale do momentu eksportu.

## 5. Ochrona danych po stronie systemu

- Vault powinien znajdować się w prywatnym katalogu użytkownika.
- Zalecane uprawnienia: katalogi `700`, pliki `600`.
- Vault nie może znajdować się w repozytorium Git.
- Należy unikać umieszczania vaulta w katalogu synchronizowanym z chmurą, chyba że użytkownik świadomie tego chce.
- Zalecane jest szyfrowanie całego dysku/konta (np. mechanizm systemowy). Aplikacja nie wymyśla własnej kryptografii.
- Kopie zapasowe powinny być przechowywane tak samo prywatnie jak vault.

## 6. Szyfrowanie

Na tym etapie **nie ma szyfrowania w aplikacji** — decyzja [ADR 0003](decisions/0003-no-encryption-for-now.md).

Konsekwencje:

- pliki JSON i Markdown są czytelne dla każdego, kto ma dostęp do katalogu,
- bezpieczeństwo zależy od uprawnień systemu i szyfrowania dysku,
- nie należy używać własnych, eksperymentalnych szyfrów,
- przyszłe szyfrowanie musi być oparte na sprawdzonych rozwiązaniach i mieć jasny model odzyskiwania klucza.

## 7. Dostęp agentów AI

- Domyślnie read-only; zapis wymaga `--allow-write`.
- Zapis tylko po jawnym uruchomieniu z `--allow-write`.
- Jeden vault na proces; brak dostępu do innych katalogów.
- Walidacja ścieżek, brak `..`, brak podążania za dowiązaniami poza vault.
- Brak sieci; brak pobierania URL-i.
- Konflikty wykrywane przez rewizję i hash; brak cichego nadpisywania.
- Opcjonalny lokalny audyt operacji.
- W przyszłości: profile uprawnień i filtr pól `privacy`.

## 8. Eksport i udostępnianie

- Eksport całości vaulta zawiera wszystkie dane, w tym dokumenty prywatne.
- Przed eksportem UI powinien ostrzegać o zakresie.
- Przyszły eksport częściowy może pomijać dokumenty oznaczone `privacy: private`.
- Nie należy udostępniać ZIP-a ani kopii bez świadomej decyzji.
- Nie należy wrzucać eksportu do publicznego repozytorium.

## 9. Kopie zapasowe i odzyskiwanie

- Przed zapisem indeksu powstaje kopia `.bak`.
- Przed nadpisaniem lub usunięciem dokumentu powstaje kopia w `backups/`.
- UI/MCP powinny wykrywać:
  - brakujący plik dokumentu,
  - osierocony plik `.md`,
  - niezgodny hash,
  - uszkodzony JSON.
- Naprawa nie może automatycznie usuwać danych; wymaga decyzji użytkownika.
- Brak gwarancji odzyskania danych po usunięciu pliku; kopie zapasowe mają ograniczoną retencję.

## 10. Logi i diagnostyka

- Brak centralnych logów.
- Opcjonalny audyt agenta jest lokalny (`--audit`).
- Logi błędów nie mogą zawierać treści dokumentów, pełnych danych osobowych ani sekretów.
- Ścieżki bezwzględne w komunikatach tylko wtedy, gdy są potrzebne do naprawy.

## 11. Zasady bezpiecznego rozwoju

- Nie dodawać zależności sieciowych do UI.
- Nie dodawać telemetrii.
- Nie Łączyć się z zewnętrznymi API w tle.
- Nie wykonywać kodu z danych.
- Nie ufać polom `file` bez walidacji.
- Nie logować danych użytkownika.
- Testy prywatności są częścią definicji ukończenia.
- Przed commitem: skan repozytorium i historii pod kątem danych prywatnych.

## 12. Przyszłe rozszerzenia bezpieczeństwa

- szyfrowanie vaulta (opcjonalne, z jasnym modelem klucza),
- profile uprawnień agentów,
- filtr eksportu według `privacy`,
- podpisy integralności,
- historia zmian z możliwością cofnięcia,
- kontrola dostępu do mediów.

Te elementy nie są częścią pierwszej implementacji i wymagają osobnych decyzji.


## Filtrowanie eksportu i agentów

- `export-zip --privacy public|family|private` ogranicza eksport dokumentów i mediów; media przypięte do pominiętego dokumentu są pomijane. Eksport `public`/`family` pomija też cały dziennik kwerend (`searches`), bo zawiera warianty nazwisk i historię poszukiwań.
- `--redact notes,urls,citations,descriptions` czyści wybrane pola indeksu. Dla wpisów kwerend `notes` czyści `notes`, `resultSummary`, `coverageNote` i `blockedReason`. Treść plików Markdown nie jest częściowo redagowana.
- UI **Eksport ZIP** robi to samo w pamięci i pokazuje raport pominięć (w tym pominięte kwerendy).
- Profile agentów (`reader`, `editor`, `admin`) ograniczają operacje zapisu; `editor` nie ma dostępu do mediów, usuwania, indeksu ani ZIP, ale może tworzyć/aktualizować kwerendy.
- `--hide-private` ukrywa prywatne dokumenty, media (w tym kopie źródeł) i wpisy dziennika kwerend oraz blokuje ich zapis. To filtr aplikacji, nie szyfrowanie; użytkownik z dostępem do plików nadal widzi dane na dysku.
- Kopie źródeł są media domyślnie `private`; ZIP `public`/`family` je pomija. UI nie renderuje aktywnego HTML/SVG/XML — takie pliki są do pobrania. Aplikacja nie pobiera stron i nie omija logowania, paywalli ani captcha.
- Przegląd linków (`link-review`/`get_link_review`/panel UI) jest wyliczany bez sieci z pól `linkStatus`/`linkCheckedAt` i kopii. `--hide-private` ukrywa prywatne kopie, więc w tym trybie źródła z prywatną kopią mogą wyglądać na nieposiadające kopii — to zamierzone zawężenie widoku.
- `extractedText` jest danymi pochodnymi kopii i dziedziczy jej prywatność: `--hide-private` usuwa prywatne kopie z wyników wyszukiwania, a `extract_snapshots` pomija ukryte media. Eksport `public`/`family` nie zawiera tekstu pominiętych kopii. Ekstrakcja nie wykonuje żądań sieciowych; wynik jest escapowany w UI.
- Oś czasu i porównania kopii (`snapshot-timeline`/`get_snapshot_timeline`/`compare-snapshots`/panel UI) pomijają prywatne kopie przy `--hide-private`; porównania używają wyłącznie lokalnego `extractedText` i nie zmieniają plików ani haseł.
- Historia kopii jest sesyjna w UI (do 25 stanów), a trwałe kopie leżą w `backups/`; przywracanie z UI zapisuje się dopiero przez **Zapisz**.


## Paczka kopii

- Paczka ZIP z historii zawiera wszystkie pliki z `backups/` i może zawierać prywatne treści — traktuj ją jak pełny vault.
- Podgląd przywracania nie zapisuje zmian; dopiero **Zapisz** utrwala przywróconą wersję.
- Przywracanie indeksu dopasowuje pliki dokumentów/mediów po `contentHash`; brak dopasowania oznacza zachowanie bieżącego pliku i ostrzeżenie.
