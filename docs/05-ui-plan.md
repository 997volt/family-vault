# Plan interfejsu użytkownika

> **Stan Phase 14:** w `app/` działa odczyt, edycja, import/eksport Markdown/mediów/CSV/GEDCOM, nowy pusty vault, usuwanie dokumentów, badania i dziennik kwerend (lista, filtry, pokrycie i edytor w zakładce **Badania**), kopie źródeł z metadanymi i statusem linku w inspektorze źródła, panel przeglądu linków z filtrami, grupami i szybkim **Sprawdzone** w zakładce **Źródła**, per-źródłowy interwał przeglądu, ekstrakcja i wyszukiwanie tekstu kopii (grupa **Kopie źródeł** w wyszukiwaniu), oś czasu i historia zmian kopii w inspektorze źródła, pełnotekstowe wyszukiwanie z indeksem, paginacja list, cofanie/ponawianie, eksport ZIP z filtrem prywatności, historia kopii z podglądem i paczką oraz dostępność klawiatury i fokusa. Zapis katalogowy wymaga File System Access API.

## 1. Zasady UI

- Język polski.
- Bez zewnętrznych bibliotek, fontów, CDN i analityki.
- Działanie offline; brak `fetch`/XHR do sieci.
- Czytelność i dostępność: etykiety, kontrast, obsługa klawiatury, widoczny focus, komunikaty błędów.
- Użytkownik zawsze wie:
  - jaki vault jest otwarty,
  - czy są niezapisane zmiany,
  - czy przeglądarka pracuje w trybie bezpośredniego katalogu czy ZIP,
  - że dane nie są wysyłane.
- Brak automatycznego zapisu do `localStorage`/`IndexedDB` z danymi vaulta.

## 2. Wejście do aplikacji

### 2.1. Ekran startowy

Dostępne akcje:

- **Otwórz vault** — wybór katalogu (File System Access API) lub archiwum ZIP (fallback).
- **Nowy vault** — utworzenie pustej struktury w wybranym katalogu (lub ZIP do pobrania).
- Informacja: „Dane pozostają wyłącznie na tym komputerze. Aplikacja nie łączy się z siecią.”

### 2.2. Wybór katalogu

1. Użytkownik wskazuje katalog vaulta.
2. UI sprawdza:
   - czy istnieje `family-vault.json`,
   - czy schemat jest obsługiwany,
   - czy katalog `dossiers/` istnieje,
   - czy w indeksie są osierocone/błędne referencje.
3. Przy braku indeksu: propozycja utworzenia nowego vaulta (z potwierdzeniem, że nie nadpisze istniejących plików).
4. Przy błędach: ekran diagnostyczny z listą problemów i możliwością:
   - ponownego wyboru katalogu,
   - otwarcia w trybie tylko do odczytu,
   - naprawy indeksu (świadomej).

### 2.3. Tryb ZIP

- Import ZIP: odczyt, walidacja, ekran podsumowania.
- Praca w pamięci lub w rozpakowanym katalogu tymczasowym.
- Eksport ZIP z zachowaniem struktury `family-vault.json` + `dossiers/`.
- Wyraźny komunikat: „Zmiany nie są zapisane w oryginalnym katalogu, dopóki nie wyeksportujesz ZIP-a.”

## 3. Główny układ

```text
┌──────────────────────────────────────────────────────────────┐
│ Nagłówek: Family Vault · nazwa vaulta · status · Zapisz      │
├───────────────┬──────────────────────────────┬───────────────┤
│ Lista osób    │ Widok główny                 │ Inspektor     │
│ + szukaj      │ Drzewo / Dokumenty / Źródła │ osoby / dok.  │
│ + nowa osoba  │                              │               │
└───────────────┴──────────────────────────────┴───────────────┘
```

- **Nagłówek:** nazwa vaulta, wskaźnik niezapisanych zmian, przycisk „Zapisz”, informacja o trybie lokalnym.
- **Lewy panel:** wyszukiwanie osób, lista osób, przycisk „Nowa osoba”, licznik.
- **Środek:** przełącznik widoków (Drzewo / Dokumenty), w drzewie wybór korzenia i zoom.
- **Prawy panel:** inspektor wybranej osoby, wydarzenia, dokumentu lub źródła.
- Na wąskich ekranach panel inspektora przechodzi pod spód, a lista osób jest zwijana.

## 4. Drzewo

### 4.1. Prezentacja

- Drzewo potomków od wybranego korzenia.
- Karty osób: nazwa, daty urodzenia/śmierci, małżonkowie, kropka pewności.
- Kliknięcie karty wybiera osobę i otwiera jej inspektor.
- Węzeł ma oznaczenie, jeśli ma powiązane wydarzenia lub dokumenty (np. mała ikona/etykieta).
- W przypadku wielu korzeni użytkownik wybiera korzeń z listy.
- Drzewo nie pokazuje pełnych życiorysów; one są w dokumentach.

### 4.2. Ograniczenia

- Drzewo to widok potomków, nie pełny graf wszystkich relacji.
- Osoba z dwoma rodzicami w drzewie może być pokazana tylko w jednej gałęzi (pierwsze dojście); relacje pozostają w danych.
- Małżonkowie są pokazywani na karcie osoby; nie są osobnymi kartami w drzewie.
- Przy dużych drzewach: przewijanie, zoom, opcjonalnie później wirtualizacja.

## 5. Inspektor osoby

Zakładki:

1. **Dane**
   - nazwa wyświetlana,
   - inne nazwiska/warianty,
   - płeć,
   - pewność,
   - urodzenie (data, rok, kwalifikator, miejsce),
   - śmierć,
   - pochówek,
   - zawody,
   - krótkie notatki,
   - źródła (wielokrotny wybór).
2. **Chronologia**
   - lista wydarzeń danej osoby,
   - dodanie/edycja wydarzenia,
   - filtr po typie,
   - źródła i pewność.
3. **Dokumenty**
   - lista dokumentów powiązanych z osobą,
   - dodanie nowego dokumentu,
   - przejście do edytora.
4. **Relacje**
   - rodzice, dzieci, małżonkowie,
   - dodawanie z kwalifikatorem/statusem i pewnością,
   - usuwanie z potwierdzeniem.
5. **Badania** (później)
   - otwarte pytania, hipotezy, braki.

## 6. Dokumenty

### 6.1. Lista dokumentów

- Tytuł, typ dokumentu, powiązane osoby, tagi, data aktualizacji.
- Filtry: typ, osoba, tag, pewność.
- Wyszukiwanie pełnotekstowe (po tytułach i treści).
- Oznaczenie dokumentów prywatnych.

### 6.2. Edytor dokumentu

- Metadane: tytuł, typ, osoby, źródła, tagi, pewność, prywatność.
- Treść: pole Markdown.
- Podgląd obok lub w zakładce.
- Przycisk „Zapisz dokument” (aktualizuje plik `.md` i metadane indeksu).
- Ostrzeżenie przy zmianach spoza aplikacji (hash).
- Import `.md` jako nowy dokument.
- Eksport pojedynczego `.md`.
- Usuwanie z potwierdzeniem; nie usuwać pliku fizycznie bez decyzji.

### 6.3. Podgląd Markdown

- Bezpieczne renderowanie: najpierw escapowanie HTML, potem obsługa podstawowych elementów Markdown.
- Zakaz wykonywania HTML/JS z treści.
- Linki zewnętrzne: tylko jawne kliknięcie, `rel="noopener noreferrer"`.
- Cytowania `[[s_...]]`: zamiana na numerowany odnośnik do źródła (jeśli źródło istnieje).
- Nieobsługiwane elementy pokazywane jako tekst.

## 7. Wydarzenia

- Wejście z inspektora osoby lub z globalnej listy (planowanej).
- Formularz:
  - osoba,
  - typ,
  - data (tekst + rok + kwalifikator),
  - tytuł,
  - opis,
  - miejsce,
  - źródła,
  - pewność.
- Lista sortowana po dacie (z obsługą dat niepełnych).
- Walidacja: osoba istnieje, data poprawna, źródła istnieją.

## 8. Źródła

- Lista źródeł z tytułem, autorem, datą, URL.
- Edycja pól źródła.
- Przypinanie źródeł w formularzach osoby, relacji, wydarzenia i dokumentu.
- Usuwanie źródła: potwierdzenie, odpięcie od wszystkich obiektów.
- URL nie jest pobierany; użytkownik może go skopiować/otworzyć świadomie.

## 9. Wyszukiwanie

- Pole w panelu osób filtruje listę osób.
- Globalne wyszukiwanie (planowane) obejmuje:
  - nazwiska i aliasy,
  - notatki,
  - wydarzenia,
  - treść dokumentów (wczytując pliki z `dossiers/`),
  - źródła.
- Wyniki pogrupowane: Osoby / Wydarzenia / Dokumenty / Źródła.
- Wyszukiwanie nie wysyła zapytań do sieci.
- Dla dużych vaultów: indeks w pamięci, później ewentualnie indeks pełnotekstowy.

## 10. Import i eksport

- **Otwórz vault** — katalog lub ZIP.
- **Zapisz** — zapis zmian do plików (w trybie direct directory).
- **Zapisz jako** — kopia vaulta lub ZIP.
- **Import dokumentu .md** — dodanie nowego dokumentu.
- **Eksport** — pojedynczy dokument .md, indeks JSON, cały vault ZIP.
- Przed nadpisaniem istniejącego vaulta: potwierdzenie i kopia zapasowa.
- eksport może w przyszłości pomijać dokumenty oznaczone `privacy: private` (opcja).

## 11. Prywatność w UI

- Stały wskaźnik „Dane lokalne · brak sieci”.
- Brak zewnętrznych zasobów i skryptów.
- Brak analityki, telemetrii i crash reportingu.
- Brak automatycznego zapisu danych do przeglądarki.
- Otwieranie linków tylko po kliknięciu; `rel="noopener noreferrer"`.
- Ostrzeżenie przy eksporcie całości vaulta.
- Nie wyświetlać ścieżek bezwzględnych w komunikatach błędów, jeśli nie jest to konieczne.
- Logi błędów nie zawierają treści dokumentów ani danych osobowych.

## 12. Dostępność i UX

- Wszystkie pola mają etykiety; błędy powiązane z polami.
- Obsługa klawiatury: karty, listy, drzewo, modale.
- Czytelny focus.
- Nie polegać wyłącznie na kolorze (pewność ma też opis/etykietę).
- Potwierdzenia dla operacji destrukcyjnych.
- Stan „niezapisane zmiany” widoczny.
- Komunikaty błędów: co się stało, którego pliku dotyczy, co można zrobić.
- Brak ukrytych operacji w tle.

## 13. Przyszłe elementy UI

- Galeria mediów.
- Panel pytań badawczych i hipotez.
- Historia zmian/audyt agentów.
- Widok „Wszystkie wydarzenia”.
- Eksport częściowy z filtrem prywatności.
- Mapa miejsc (opcjonalnie).
- Wyszukiwanie pełnotekstowe z indeksem.

## 14. Poza zakresem UI na start

- Współpraca w czasie rzeczywistym.
- Logowanie.
- Motywy/elementy zewnętrzne.
- Edycja wielu vaultów jednocześnie.
- Automatyczne zapisywanie do chmury.
- Edytor WYSIWYG (start: Markdown + podgląd).
