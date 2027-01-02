# ADR 0013 — dziennik kwerend badawczych

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 9 ma zapobiegać powtarzaniu tych samych wyszukiwań internetowych i oddzielić kwerendę od źródła oraz ustalenia.

## Decyzja

- Dziennik kwerend jest top-level listą `searches` w indeksie vaulta; ID mają prefiks `w_`. Starsze vaulty bez tej listy normalizują się do `searches: []`.
- Jeden wpis oznacza jedną wykonaną próbę wyszukiwania. Wpisy mają m.in.: `provider`, `collection`, `scope`, `subjectIds`, `researchIds`, `query`, `queryKey`, `performedAt`, `performedBy`, `outcome`, `blockedReason`, `resultSummary`, `coverageNote`, `sourceIds`, `dossierIds`, `reviewAfter`, `retryOf` i `notes`.
- `queryKey` jest deterministycznym skrótem SHA-256 kanonicznego zapytania: wersja algorytmu, serwis/zbór, znormalizowany zapis zapytania, posortowane i znormalizowane nazwiska oraz miejsca, zakres dat i filtry. Normalizacja uwzględnia wielkość liter, polskie znaki, nadmiarowe spacje i kolejność wariantów. Ten sam algorytm jest zaimplementowany w Pythonie i w `app/core.js`.
- Statusy wyniku: `found`, `no_match`, `partial`, `blocked`, `error`. `blocked` nie jest brakiem wyniku.
- Duplikat jest wykrywany, gdy istnieje świeży wpis o tym samym `queryKey`, którego zbiór osób obejmuje osoby nowej kwerendy (albo oba zbiory są puste). Świeżość wyznacza `reviewAfter` (YYYY-MM-DD; pusty oznacza brak terminu). Przy świeżym duplikacie zapis wymaga `retryOf` albo jawnego potwierdzenia (`allowDuplicate` w CLI/MCP, potwierdzenie w UI).
- `reviewAfter` i `retryOf` obsługują świadome ponowienie; usunięcie kwerendy czyści referencje `retryOf` w pozostałych wpisach.
- Pokrycie osoby × serwisu jest widokiem wyliczanym z `searches`; nie jest osobną encją. Ostatni wpis wybiera `performedAt`, a przy remisie kolejność w indeksie.
- Źródła dostają opcjonalne pola deduplikacji: `provider`, `externalId`, `canonicalUrl`, `sourceType`. Pomocnik duplikatów sprawdza kolejno: `provider + externalId`, kanoniczny URL (lub `url`) oraz znormalizowany tytuł + autor + data.
- Wyszukiwanie jest dostępne przez CLI, MCP i zakładkę **Badania** w UI; zapis przez `editor`/`admin` (usuwanie tylko `admin`), odczyt przez `reader`. `--hide-private` ukrywa i blokuje wpisy dziennika.
- Dziennik kwerend jest traktowany jako prywatny: eksport `public`/`family` pomija `searches`, a redakcja `notes` czyści pola tekstowe kwerend. Aplikacja nadal nie wykonuje żadnych żądań sieciowych.

## Konsekwencje

### Pozytywne

- Użytkownik i agent mogą sprawdzić, co już zostało przeszukane, zanim ponowią kwerendę.
- Wyniki negatywne i zablokowane są zachowywane, więc nie znikają po zakończeniu sesji.
- Pokrycie i deduplikacja wynikają z jednego źródła prawdy, bez ręcznego duplikowania stanu.
- Kolejne funkcje (np. kopie źródeł) mogą odwoływać się do tego samego dziennika.

### Negatywne

- Indeks rośnie wraz z liczbą kwerend; przy dużym dzienniku może być potrzebny osobny plik lub archiwizacja.
- Normalizacja `queryKey` jest wersjonowana i musi pozostać spójna między Pythonem i JS.
- Brak katalogu serwisów i osobnej encji `findings` w MVP; te elementy pozostają na później.

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [12-research-ledger.md](../12-research-ledger.md)
- [13-source-snapshots.md](../13-source-snapshots.md)
