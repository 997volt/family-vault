# Testy i kryteria akceptacji

## Stan Phase 1–14

Testy używają wyłącznie danych syntetycznych:

```bash
python3 -m unittest discover -s tests -t . -v
node --test app/tests/core.test.js
```

Zakres:

- Python: schemat, walidacja, wariant B, rewizje, backupy, ścieżki, migracja, CLI i MCP (odczyt i zapis, tryb read-only, konflikty, kaskady, audyt), import Markdown, media, kopie źródeł, ekstrakcja i wyszukiwanie tekstu kopii, oś czasu i porównanie kopii, badania, dziennik kwerend, przegląd linków, CSV/GEDCOM, filtry prywatności, profile, eksport struktur i ZIP/indeks,
- JavaScript/Node: normalizacja, walidacja, drzewo, Markdown, wyszukiwanie pełnotekstowe, media i kopie źródeł, ekstrakcja tekstu HTML/PDF, porównanie tekstu kopii i oś czasu, badania, dziennik kwerend i pokrycie, przegląd linków, parser i writer ZIP,
- testy assetów: CSP, brak sieci, brak `localStorage`/`IndexedDB`/`fetch`, zgodność ID DOM.

Nie ma jeszcze testów w prawdziwej przeglądarce (w tym rzeczywistego File System Access API); wymagają testu manualnego. Zapis przez CLI/MCP, import i ZIP są testowane przez subprocess oraz testy jednostkowe.

## 1. Zasady testowania

- Testy używają wyłącznie danych syntetycznych.
- Żadne dane użytkownika nie trafiają do repozytorium, fixture'ów, logów ani zrzutów ekranu.
- Testy prywatności są tak samo ważne jak testy funkcjonalne.
- Każda faza implementacji ma jasne kryteria ukończenia.

## 2. Poziomy testów

### 2.1. Testy jednostkowe

- normalizacja dat i zdarzeń,
- walidacja ID, referencji, cykli, duplikatów,
- enkody/typy pól,
- operacje na ścieżkach (`dossiers/`, `..`, ścieżki absolutne),
- wyliczanie `contentHash` i `sizeBytes`,
- wersjonowanie i migracje,
- konwersja Markdown (bezpieczeństwo).

### 2.2. Testy integracyjne

- odczyt/zapis indeksu,
- zapis pliku `.md` + aktualizacja metadanych,
- wykrywanie rozjazdu hash/rozmiar,
- wykrywanie osieroconych plików,
- kopie zapasowe,
- konflikt rewizji,
- import/eksport ZIP,
- migracja z wersji 0.1.

### 2.3. Testy UI

- otwarcie vaulta w Chromium,
- brak dostępu do katalogu → czytelny błąd,
- Firefox/Safari → tryb ZIP,
- drzewo, inspektor, dokumenty,
- niezapisane zmiany,
- błędy walidacji,
- dostępność klawiatury.

### 2.4. Testy MCP/CLI

- `tools/list` w trybie read-only i write (w tym import/eksport),
- odczyt osób, wydarzeń, dokumentów,
- odrzucenie zapisu w read-only,
- odrzucenie ścieżek poza vaultem,
- konflikt rewizji,
- kaskadowe usuwanie referencji,
- audyt bez treści dokumentów,
- błąd przy uszkodzonym indeksie,
- brak połączeń sieciowych.

### 2.5. Testy prywatności

- repozytorium nie zawiera danych osobowych,
- brak `fetch`/XHR w UI,
- CSP blokuje połączenia,
- brak zapisu danych w `localStorage`/`IndexedDB`,
- logi nie zawierają treści dokumentów,
- ZIP eksportu nie trafia do repo,
- testy nie używają prawdziwych nazw.

## 3. Przypadki testowe — walidacja

| ID | Scenariusz | Oczekiwanie |
|---|---|---|
| V-01 | Dwie osoby z tym samym ID | Błąd. |
| V-02 | Osoba bez `displayName` | Błąd. |
| V-03 | Relacja do nieistniejącej osoby | Błąd. |
| V-04 | Relacja osoby z samą sobą | Błąd. |
| V-05 | Cykl rodzic–dziecko | Błąd. |
| V-06 | Duplikat relacji rodzic–dziecko | Błąd. |
| V-07 | Duplikat relacji małżeńskiej (odwrócona kolejność) | Błąd. |
| V-08 | Źródło bez tytułu | Błąd. |
| V-09 | Referencja do nieistniejącego źródła | Błąd. |
| V-10 | Miesiąc bez roku | Błąd. |
| V-11 | 31 lutego | Błąd. |
| V-12 | Rok 0 lub 3000 | Błąd. |
| V-13 | Dokument z `file` poza `dossiers/` | Błąd. |
| V-14 | `file` z `../` | Błąd. |
| V-15 | Brakujący plik dokumentu | Błąd/stan brakujący. |
| V-16 | Osierocony plik `.md` | Ostrzeżenie. |
| V-17 | Niezgodny `contentHash` | Ostrzeżenie. |
| V-18 | Nieznany schemat | Błąd. |

## 4. Przypadki testowe — wariant B

| ID | Scenariusz | Oczekiwanie |
|---|---|---|
| B-01 | Utworzenie dokumentu | Powstaje `.md` i wpis w indeksie. |
| B-02 | Edycja treści | Plik zapisany, hash i rozmiar zaktualizowane, rewizja +1. |
| B-03 | Edycja metadanych | Indeks zaktualizowany, plik nietknięty. |
| B-04 | Usunięcie dokumentu | Wpis i plik usunięte zgodnie z decyzją; kopia/confirm. |
| B-05 | Ręczna edycja pliku `.md` | Wykryty hash mismatch, treść z pliku, ostrzeżenie. |
| B-06 | Brak katalogu `dossiers/` | Czytelny błąd/utworzenie przy nowym vaultcie. |
| B-07 | Dwa pliki o tym samym ID | Błąd. |
| B-08 | Nazwa pliku niezgodna z ID | Walidacja/ostrzeżenie. |
| B-09 | Zapis przy zmianie rewizji | Konflikt, brak nadpisania. |
| B-10 | Eksport/import ZIP | Idempotentny round-trip, bez utraty treści. |
| B-11 | Migracja z 0.1 | Treść w plikach, indeks bez `content`, backupy. |

## 5. Przypadki testowe — prywatność i granice

| ID | Scenariusz | Oczekiwanie |
|---|---|---|
| P-01 | UI w trybie offline | Brak żądań sieciowych. |
| P-02 | CSP | Połączenia zablokowane. |
| P-03 | `localStorage`/`IndexedDB` | Brak danych vaulta po zamknięciu. |
| P-04 | MCP read-only | Narzędzia zapisu niedostępne/odrzucone. |
| P-05 | MCP ścieżka `../../` | Odrzucenie. |
| P-06 | MCP ścieżka absolutna | Odrzucenie. |
| P-07 | Dowiązanie symboliczne poza vault | Odrzucenie. |
| P-08 | Log błędu | Brak treści dokumentu. |
| P-09 | Repozytorium | Brak prawdziwych danych. |
| P-10 | Eksport ZIP | Ostrzeżenie o danych prywatnych. |

## 6. Kryteria akceptacji MVP

MVP nie jest gotowe, dopóki:

- [ ] vault w wariancie B otwiera się i przechodzi walidację,
- [ ] można przeglądać drzewo, osoby, wydarzenia, źródła i dokumenty,
- [ ] edycja zapisuje `family-vault.json` i `dossiers/*.md` spójnie,
- [ ] hash/rozmiar są aktualizowane,
- [ ] konflikt rewizji jest wykrywany,
- [ ] MCP i CLI działają w trybie read-only,
- [ ] zapis agenta wymaga `--allow-write`, a `--read-only` go blokuje,
- [ ] ścieżki poza vaultem są odrzucane,
- [ ] brak połączeń sieciowych,
- [ ] testy prywatności przechodzą,
- [ ] repozytorium nie zawiera danych prywatnych,
- [ ] dokumentacja jest aktualna.

## 7. Testy przed commitem (prywatność)

Przed każdym commitem:

1. Sprawdź `git status` — brak plików vaulta, `.md` z danymi, ZIP-ów, backupów.
2. Sprawdź diff pod kątem nazw, dat, miejsc, URL-i i treści dokumentów.
3. Upewnij się, że nowe przykłady są syntetyczne.
4. Upewnij się, że nie został dodany kod sieciowy ani zależność zewnętrzna.
5. Uruchom testy jednostkowe (gdy kod powstanie).
6. Sprawdź, czy README i dokumentacja są zgodne ze zmianą.

## 8. Testy manualne UI

- Otwarcie świeżego vaulta.
- Otwarcie vaulta z brakującym dokumentem.
- Otwarcie vaulta z osieroconym plikiem.
- Edycja osoby i zapis.
- Dodanie relacji i wykrycie duplikatu.
- Dodanie wydarzenia.
- Utworzenie i edycja dokumentu.
- Wyszukiwanie pełnotekstowe.
- Import `.md`.
- Eksport ZIP i ponowny import.
- Praca w trybie prywatnym przeglądarki (bez utraty funkcji).
- Odmowa dostępu do katalogu.
- Odświeżenie strony przy niezapisanych zmianach.
- CLI/MCP: domyślny read-only, zapis po `--allow-write`, `expectedRevision`, audyt.
- UI: wyszukiwanie pełnotekstowe, import pojedynczego/wielu Markdownów, media, badania, nowy vault, usuwanie dokumentów, undo/redo, historia kopii, eksport z filtrem prywatności, klawiatura zakładek
- CLI/MCP: profile `reader/editor/admin`, `--hide-private`, `import-csv`, `import-gedcom`, `export-csv`, `export-gedcom`, eksport z `--privacy`/`--redact`.
- Node: test indeksu wyszukiwania dla 2000 syntetycznych osób.
- UI jsdom: import/eksport struktur, podgląd/przywrócenie historii, paczka kopii, przywracanie indeksu z dopasowanymi plikami.
- ZIP: round-trip oraz odmowa nadpisania niepustego katalogu.
- Faza 9: deterministyczny `queryKey` (Python/JS), świeże duplikaty, `retryOf`, `allowDuplicate`, czyszczenie referencji, pokrycie osoba × serwis, deduplikacja źródeł, prywatność/eksport dziennika kwerend, edytor i filtry w zakładce **Badania**.
- UI (test manualny): dodanie kwerendy, filtry osoby/serwisu/wyniku, pokrycie, edycja i usuwanie kwerendy, potwierdzenie duplikatu.
- Faza 10: kopie źródeł jako media (`role: source_snapshot`), wymagane metadane, wiele kopii, domyślne uzupełnianie pól przy imporcie, import przez CLI/MCP, usuwanie źródła z backupem kopii, pomijanie prywatnych kopii w eksporcie `public`/`family`, brak aktywnego renderowania HTML.
- UI (test manualny): dodanie kopii źródła z pliku, formularz metadanych, widok kopii w inspektorze źródła, status linku, usuwanie kopii.
- Faza 11: przegląd linków (`link_review`/`linkReview`/CLI/MCP) dla `unchecked`, `stale`, `dead`/`changed`, braku kopii, `today` i `--hide-private`; panel w zakładce **Źródła**, kliknięcie pozycji otwiera inspektor źródła.
- Faza 12: ekstrakcja HTML/PDF/tekstu (`extract_snapshot_text`/`extractSnapshotText`), automatyczne wypełnianie `extractedText`, backfill `extract-snapshots`, wyszukiwanie `search-snapshots`/`search_snapshots`/`searchSnapshots` z filtrami źródła i dossier, sekcja `snapshots` w `search_all`, UI grupa **Kopie źródeł**, podgląd tekstu i przycisk wyodrębniania w inspektorze źródła.
- Faza 13: porównanie tekstów kopii (`compare_snapshot_texts`/`compareSnapshotTexts`), oś czasu (`source_snapshot_timeline`/`snapshotTimeline`), porównanie par (`compare-snapshots`/`compare_snapshots`), `textChanged` w przeglądzie linków, UI **Historia zmian** i flaga zmienionej treści; `--hide-private` pomija prywatne kopie.
- Faza 14: `reviewIntervalDays` (walidacja 0–3650), per-source `reviewCutoff`, `snapshotStale`, `singleSnapshot`, `needsAttention`; filtry i grupy panelu **Przegląd linków**, szybkie **Sprawdzone**, edycja interwału w źródle; `--hide-private` liczy tylko widoczne kopie.

## 9. Wydajność

- Vault z kilkoma tysiącami osób: drzewo i listy powinny działać płynnie.
- Dokumenty wczytywane leniwie.
- Wyszukiwanie dokumentów może być liniowe na początku; indeks pełnotekstowy później.
- Nie optymalizować przed pomiarem.

## 10. Definicja ukończenia

Funkcja jest ukończona, gdy:

- ma opis w dokumentacji,
- ma testy (jednostkowe/integracyjne/UI/MCP),
- przechodzi test prywatności,
- nie dodaje połączeń sieciowych ani danych do repo,
- ma jasne komunikaty błędów,
- nie psuje istniejących danych przy błędzie.
