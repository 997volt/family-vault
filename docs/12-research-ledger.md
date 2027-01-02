# Dziennik kwerend badawczych — Faza 9

> **Status:** zrealizowane w Fazie 9 (2027-01-01). Dokument opisuje wdrożony model danych i zachowanie; decyzje architektoniczne: [ADR 0013](decisions/0013-research-search-ledger.md).

## 1. Cel

Wprowadzić lokalny rejestr kwerend internetowych i źródeł, który pozwoli odpowiedzieć na pytanie „czy ja już tego szukałem?” bez powtarzania tych samych wyszukiwań.

Rejestr ma obejmować również wyniki negatywne i próby zablokowane (login, paywall, brak dostępu), bo właśnie one najczęściej są zapominane i powtarzane. Jednocześnie trzeba oddzielić:

- **serwis/zbór** — gdzie się szuka,
- **kwerendę** — co i jak sprawdzono,
- **źródło** — co znaleziono,
- **ustalenie** — co z tego wynika.

Obecny model (`sources`, `research`, `events`, `dossiers`) nie ma osobnego miejsca na kwerendę. Nie należy używać do tego `sources` (kwerenda bez wyniku nie jest źródłem) ani wyłącznie Markdowna (trudno z tego bezpiecznie wnioskować o duplikatach).

## 2. Zakres

### W zakresie (zrealizowane w MVP Fazy 9)

- nowa sekcja `searches` w indeksie vaulta,
- prefiks ID `w_...`,
- statusy wyników kwerendy: `found`, `no_match`, `partial`, `blocked`, `error`,
- deterministyczny `queryKey` do wykrywania powtórzeń,
- powiązania z osobami, badaniami (`q_...`), źródłami (`s_...`) i dokumentami (`d_...`),
- `reviewAfter` i `retryOf` dla świadomych powtórzeń,
- proste pola deduplikacji źródeł w `sources`: `provider`, `externalId`, `canonicalUrl`, `sourceType`,
- widok pokrycia osoby/serwisu wyliczany z kwerend (bez osobnej encji),
- CLI, MCP i UI dla rejestru; zapis tylko w trybie uprawnionym.

### Poza zakresem Fazy 9

- automatyczne wyszukiwanie lub scrapowanie internetu przez aplikację,
- omijanie logowania, captcha i paywalli,
- automatyczna zamiana wyników wyszukiwania na fakty bez weryfikacji,
- przechowywanie haseł, tokenów sesji i innych sekretów,
- osobna encja `findings`/`claims` na niezweryfikowane ustalenia (na start wystarczą `research` i wpisy w dossier),
- pełny katalog serwisów z pokryciem i dostępami (możliwy w kolejnym kroku),
- chmura i synchronizacja.

## 3. Model pojęciowy

| Warstwa | Co przechowuje | Gdzie |
|---|---|---|
| Serwis/zbór | nazwa serwisu, opcjonalnie kolekcja/zbór | pole `provider`/`collection` w kwerendzie; osobny katalog później |
| Kwerenda | kto/czego szukał, gdzie, kiedy, z jakimi filtrami i z jakim wynikiem | nowa sekcja `searches` |
| Źródło | znaleziony dokument, publikacja, rekord | istniejące `sources` + pola deduplikacji |
| Ustalenie | fakt, hipoteza, pytanie badawcze, opis w dossier | istniejące `research`, `events`, `dossiers` |
| Pokrycie | „co już sprawdzono dla tej osoby i gdzie” | widok pochodny z `searches`; nie zapisujemy drugi raz |

## 4. Rekord kwerendy

Przykład (dane wyłącznie przykładowe):

```json
{
  "id": "w_...",
  "provider": "nazwa_serwisu",
  "collection": "opcjonalny_zbior",
  "scope": "person",
  "subjectIds": ["p_..."],
  "researchIds": ["q_..."],
  "query": {
    "raw": "oryginalne zapytanie",
    "names": ["nazwisko", "wariant"],
    "places": ["..."],
    "dateFrom": 1900,
    "dateTo": 1915,
    "filters": {}
  },
  "queryKey": "sha256:...",
  "performedAt": "2027-01-01T12:00:00+00:00",
  "performedBy": "agent",
  "outcome": "no_match",
  "blockedReason": "",
  "resultSummary": "co znaleziono lub czego nie znaleziono",
  "coverageNote": "np. baza obejmuje tylko wskazane lata/parafie",
  "sourceIds": ["s_..."],
  "dossierIds": ["d_..."],
  "reviewAfter": "",
  "retryOf": "",
  "notes": ""
}
```

Proponowane znaczenie pól:

- `provider` — znormalizowana nazwa serwisu (np. klucz), `collection` — opcjonalny zbiór w ramach serwisu,
- `scope` — `person`, `family`, `place` lub `collection`,
- `subjectIds` — osoby, których kwerenda dotyczy; może być wiele, ale pokrycie liczy się tylko dla wymienionych osób,
- `researchIds` — powiązane pytania/hipotezy,
- `query.raw` — dokładny zapis zapytania; `query.names/places/dateFrom/dateTo/filters` — dane użyte do zbudowania `queryKey`,
- `queryKey` — skrót kanonicznej postaci zapytania (wersja algorytmu + serwis/zbór + znormalizowany zapis zapytania + posortowane nazwiska i miejsca + zakres dat + filtry); **nie** zawiera wyniku, daty wykonania ani identyfikatora wpisu. Algorytm jest identyczny w Pythonie i `app/core.js`,
- `outcome` — wynik jednej próby,
- `coverageNote` — ograniczenia pokrycia serwisu; docelowo może zostać zastąpione przez katalog serwisów,
- `reviewAfter` — data, po której warto ponowić kwerendę (dla dynamicznych baz),
- `retryOf` — identyfikator wcześniejszej kwerendy przy świadomym powtórzeniu.

Zasada: **jeden wpis = jedna wykonana próba wyszukiwania**. Ten sam `queryKey` może wystąpić ponownie po `reviewAfter` albo po świadomej decyzji o powtórzeniu; wtedy nowy wpis dostaje `retryOf`, a stary pozostaje bez zmian.

## 5. Deduplikacja

### 5.1. Klucz kwerendy

`queryKey` jest liczony z serwisu/zbioru oraz pełnego zestawu parametrów wpływających na wynik: nazwisk i ich wariantów, miejsc, zakresu dat i filtrów. Sama nazwa serwisu ani sama nazwa osoby nie wystarczają.

Normalizacja nazw powinna uwzględniać co najmniej:

- wielkość liter,
- polskie znaki i typowe warianty zapisu,
- nadmiarowe spacje,
- historyczne warianty nazwiska (zapisujemy je jawnie w `query.names`).

Przed wykonaniem kwerendy aplikacja/agent sprawdza wpisy dla danej osoby i serwisu. Jeśli istnieje świeży `no_match`, kwerendę można pominąć. Jeśli istnieje `blocked`, nie ponawiamy, dopóki nie zmieni się dostęp. Świeżość określa `reviewAfter`; brak tej daty oznacza, że wpis pozostaje aktualny do świadomej decyzji.

### 5.2. Duplikaty źródeł

Źródła nadal są w `sources`. Proponowane nowe opcjonalne pola:

- `provider` — serwis/archiwum, z którego pochodzi rekord,
- `externalId` — identyfikator rekordu/wydania w serwisie,
- `canonicalUrl` — kanoniczny URL bez parametrów śledzących,
- `sourceType` — np. rekord, publikacja, artykuł, strona internetowa.

Kolejność sprawdzania duplikatu przy dodawaniu źródła:

1. `provider + externalId`,
2. `canonicalUrl`,
3. znormalizowany tytuł + autor + data.

Jedno źródło może być przypięte do wielu osób, wydarzeń, badań i dokumentów. Nie tworzymy osobnego źródła dla każdej osoby, o której mówi ta sama publikacja.

## 6. Pokrycie i przepływ pracy

Pokrycie to widok pochodny: dla pary osoba × serwis pokazuje ostatni wynik (`found`/`no_match`/`partial`/`blocked`/`error`), datę i ewentualny `reviewAfter`. Nie jest osobną tabelą, żeby nie duplikować stanu.

Przepływ pracy:

1. Przed wyszukaniem: sprawdź kwerendy dla osoby, serwisu i `queryKey`.
2. Jeśli świeży `no_match` albo `blocked` — pokaż istniejący wpis i nie powtarzaj.
3. Wykonaj kwerendę z zapisanymi wariantami nazwiska, miejscami i filtrami.
4. Zapisz wynik **także wtedy, gdy nic nie znaleziono**; w `coverageNote` opisz ograniczenia.
5. Jeśli znaleziono rekord: sprawdź deduplikację źródła, dodaj lub podlinkuj istniejące źródło i powiąż je z osobą/badaniem/dossier.
6. Pytania badawcze aktualizuj osobno — kwerenda nie zamyka pytania, dopóki nie ma odpowiedzi.
7. Po `reviewAfter` (albo po zmianie dostępu/pokrycia lub nowym wariancie nazwiska) można dodać nową próbę z `retryOf`.

## 7. Integracja z Family Vault (zrealizowane)

- **Schemat i walidacja:** sekcja top-level `searches` w indeksie; starsze vaulty traktowane jak `searches: []`. Referencje czyszczone przy usuwaniu osób, źródeł, dokumentów i badań, analogicznie do `research`; usunięcie kwerendy czyści `retryOf` w pozostałych wpisach.
- **CLI/MCP odczyt:** `list_searches` (filtry osoby/serwisu/wyniku/`queryKey`), `get_search`, `search_searches`, `get_search_coverage`, `find_search_duplicates`, `find_source_duplicates` oraz polecenia CLI `list-searches`, `get-search`, `search-searches`, `search-coverage`, `find-search-duplicates`, `find-source-duplicates`.
- **CLI/MCP zapis:** `add_search`, `update_search`, `delete_search`; przy świeżym duplikacie zapis wymaga `retryOf` albo `allowDuplicate` (CLI `--allow-duplicate`, MCP `allowDuplicate`, UI potwierdzenie). W `reader` brak zapisu; `editor` może tworzyć/aktualizować, a `admin` usuwać.
- **UI:** zakładka **Badania** pokazuje rejestr kwerend, filtry (osoba, serwis, wynik), widok pokrycia oraz edytor kwerend; nadal bez żądań sieciowych i bez `localStorage`.
- **Prywatność:** wpisy dziennika są traktowane jako prywatne. `public`/`family` eksport ZIP pomija `searches`, redakcja `notes` czyści pola tekstowe kwerend, a `--hide-private` ukrywa odczyty i blokuje zapis.
- **Agenci:** przed wyszukiwaniem należy sprawdzić dziennik kwerend i źródła, a po wyszukiwaniu zapisać wynik (także `no_match`/`blocked`) w vaultcie.

## 8. Kryteria wyjścia Fazy 9 (spełnione)

- vault z Fazy 8 (bez `searches`) otwiera się i waliduje bez błędów; `searches` domyślnie puste,
- CRUD kwerend z walidacją pól, statusów, referencji i czyszczeniem referencji przy usuwaniu obiektów,
- deterministyczny `queryKey` z testami dla polskich znaków, wariantów nazwisk, miejsc, dat i filtrów,
- wykrywanie świeżych duplikatów z jasną informacją o istniejącym wpisie i obsługą `retryOf`,
- widok pokrycia osoby/serwisu wyliczany z kwerend,
- deduplikacja źródeł przez `provider`/`externalId`/`canonicalUrl`,
- `reader` nie może zapisywać; `editor`/`admin` zgodnie z profilami; testy prywatności i braku sieci,
- wpisy i testy używają wyłącznie danych syntetycznych; prywatne dane nie trafiają do repozytorium.

## 9. Decyzje z Fazy 9 i rzeczy odłożone

- prefiks ID `w_...`, lista `searches` w indeksie (bez osobnego pliku w MVP),
- jeden wpis = jedna próba, z `queryKey` do wykrywania powtórzeń,
- świeży duplikat jest blokowany, chyba że podano `retryOf` lub jawne potwierdzenie; `reviewAfter` wyznacza świeżość,
- `performedBy`: `user`, `agent`, `unknown`; `outcome`: `found`, `no_match`, `partial`, `blocked`, `error`; `reviewAfter`: opcjonalne `YYYY-MM-DD`,
- dziennik traktowany jako prywatny bez osobnego pola `privacy` (do rozważenia w przyszłości),
- katalog serwisów/zbiorów, domyślne `reviewAfter` per serwis i osobna encja `findings` pozostają na później,
- zakres UI: lista, filtry i widok pokrycia (bez pełnej macierzy i masowych operacji).

## 10. Powiązane dokumenty

- [Model danych i walidacja](04-data-model.md)
- [Dostęp agentów AI — MCP i CLI](06-ai-access.md)
- [Prywatność i bezpieczeństwo](07-privacy-and-security.md)
- [Testy i kryteria akceptacji](09-testing-and-acceptance.md)
- [Roadmap](10-roadmap.md)
- [Otwarte pytania](11-open-questions.md)
- [Kopie źródeł internetowych — plan](13-source-snapshots.md)
