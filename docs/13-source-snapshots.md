# Kopie źródeł internetowych — Faza 10

> **Status:** zrealizowane w Fazie 10 (2027-01-01). Dokument opisuje wdrożony model danych i zachowanie; decyzje architektoniczne: [ADR 0014](decisions/0014-source-snapshots.md).

## 1. Cel

Zachować w vaultcie kopię tego, co było w źródle w chwili dostępu, żeby wygaśnięcie linku lub zmiana strony nie odbierała możliwości weryfikacji.

Kopia jest **załącznikiem do źródła**, a nie zamiennikiem źródła. Sam „wygląd strony” (screenshot) nie wystarcza: jest trudny do przeszukiwania, zależny od przeglądarki, cookies i reklam oraz może zawierać dane, których nie chcemy przechowywać. Preferowany jest pakiet:

1. metadane i cytowanie (już w `sources`: URL, data dostępu, cytowanie, notatki),
2. kopia treści — najlepiej PDF z tekstem lub zapisany tekst,
3. opcjonalnie zrzut ekranu, gdy układ graficzny ma znaczenie,
4. opcjonalnie link do archiwum zewnętrznego (np. Wayback Machine) jako uzupełnienie.

## 2. Zakres

### W zakresie (zrealizowane w MVP)

- wykorzystanie istniejących `media` jako nośnika kopii (plik + `sourceId` + `contentHash` + `sizeBytes` + `contentType` + `privacy`),
- metadane kopii: rola `source_snapshot`, `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`,
- wiele kopii tego samego źródła w czasie — bez nadpisywania starszych,
- świadomy import plików (PDF, obraz, tekst) przez użytkownika lub agenta; **bez pobierania stron przez aplikację**,
- obsługa wygaśnięcia linku: zachowanie oryginalnego URL-a, oznaczenie martwego linku i wskazanie kopii,
- widok kopii w inspektorze źródła w UI oraz obsługa przez istniejące media w CLI/MCP,
- kopie objęte ZIP-em, kopiami zapasowymi i filtrem prywatności.

### Poza zakresem Fazy 10

- automatyczne pobieranie stron, headless browser i scrapowanie internetu,
- obchodzenie paywalli, logowania i captcha,
- gwarancja archiwizacji zewnętrznej (Wayback Machine, archive.today),
- automatyczne porównywanie/diff treści między kopiami (możliwe później),
- OCR treści ze zrzutów ekranu (możliwe później),
- nowa top-level encja `snapshots` (rekomendacja: wykorzystać `media`).

## 3. Model pojęciowy

| Obiekt | Rola |
|---|---|
| `sources` | opis i cytowanie źródła, oryginalny URL, data dostępu, notatki; tutaj zostaje źródło „biblioteczne” |
| `media` | plik kopii źródła powiązany przez `sourceId`; może też zawierać zwykłe załączniki i kopie wizualne |
| `searches` (Faza 9) | dlaczego i kiedy źródło było przeszukiwane; nie jest kopią treści |

Źródło może mieć wiele kopii. Każda kopia ma własną datę, plik, rozmiar i hash. **Nie nadpisujemy starej kopii** — nowy pobrany stan to nowy wpis mediów.

Rozszerzenie wpisu `media` wdrożone w Fazie 10:

```json
{
  "id": "m_...",
  "sourceId": "s_...",
  "dossierId": "",
  "personId": "",
  "title": "kopia źródła z 2027-01-01",
  "file": "media/m_.../snapshot.pdf",
  "kind": "pdf",
  "contentType": "application/pdf",
  "contentHash": "sha256:...",
  "sizeBytes": 123456,
  "privacy": "private",
  "role": "source_snapshot",
  "capturedAt": "2027-01-01T12:00:00+00:00",
  "capturedUrl": "https://...",
  "captureMethod": "browser_pdf",
  "captureNote": "widok po pełnym wczytaniu; bez logowania"
}
```

Znaczenie pól:

- `role` — `source_snapshot` dla kopii źródła; zwykłe załączniki mają `attachment` i zachowują dotychczasowe zachowanie,
- `capturedAt` — data wykonania kopii (ISO 8601); dla `source_snapshot` wymagana (przy imporcie uzupełniana bieżącym czasem),
- `capturedUrl` — adres użyty w chwili pobrania, po przekierowaniach; oryginalny `sources.url` pozostaje w źródle; przy imporcie, gdy puste, uzupełniany adresem źródła,
- `captureMethod` — `browser_pdf`, `browser_screenshot`, `text_copy`, `html_save`, `manual_upload`, `other`; dla `source_snapshot` wymagana (domyślnie `manual_upload`),
- `captureNote` — stan strony (logowanie, widok mobilny, brakujące zasoby, ograniczenia),
- `contentHash` — integralność pliku; nie stanowi potwierdzenia autentyczności strony.

Źródło ma też pola `linkStatus` (`unknown`/`alive`/`dead`/`changed`) i `linkCheckedAt` (`YYYY-MM-DD`). Nie są wymagane, ale pozwalają odnotować wygaśnięcie lub zmianę linku bez zatrudniania notatki.

## 4. Co kopiować w zależności od źródła

| Typ źródła | Preferowana kopia | Uwagi |
|---|---|---|
| książka, artykuł, skan z biblioteki cyfrowej | PDF i stabilny identyfikator (DOI, handle, sygnatura) | screenshot zwykle zbędny |
| strona internetowa, wpis, artykuł prasowy | PDF z przeglądarki lub tekst/HTML | screenshot opcjonalnie |
| strona dynamiczna / z JavaScriptem | wyrenderowany PDF lub pełny zrzut ekranu | adnotacja o dacie, urządzeniu i stanie strony |
| rekord w bazie genealogicznej | kopia strony konkretnego rekordu | kwerenda/wyniki wyszukiwania należą do dziennika Fazy 9, nie do źródła |
| strona za loginem/paywallem | tylko dozwolony fragment/cytat albo wpis `blocked` | nie obchodzić zabezpieczeń |
| strona już zarchiwizowana zewnętrznie | link do archiwum jako uzupełnienie | własna kopia nadal preferowana |

## 5. Przepływ pracy

1. Dodaj lub zweryfikuj źródło w `sources` (URL, cytowanie, data dostępu).
2. Oceń, czy źródło jest zmienne lub zagrożone wygaśnięciem. Nie kopiuj bezmyślnie każdego źródła.
3. Pobierz kopię świadomie, zewnętrznym narzędziem/przeglądarką (PDF, zrzut, tekst).
4. Zaimportuj plik jako `media`, ustaw `sourceId`, `role`, `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote` i `privacy`.
5. Nie nadpisuj istniejącej kopii; nowa data = nowy wpis.
6. Gdy link wygaśnie lub strona się zmieni: zostaw oryginalny URL, odnotuj stan (np. `linkStatus: dead` i datę), wskaż kopię; archiwum zewnętrzne tylko jako dodatek.
7. Ponowne pobranie wykonuj świadomie — najlepiej razem z ponowną kwerendą z Fazy 9 (`reviewAfter`).

## 6. Integracja z Family Vault (zrealizowane)

- **Schemat i walidacja:** `media` ma pola kopii; stare vaulty i zwykłe media walidują się po normalizacji (domyślny `role: attachment`). Referencje do źródeł/dossier są już w modelu mediów.
- **CLI/MCP:** ponownie użyto `import_media`/`delete_media` z nowymi polami metadanych (`data`); brak pobierania URL-i i brak przyjmowania ścieżek plików przez MCP (nadal treść base64). Agent może pobrać stronę swoim narzędziem, a następnie zaimportować plik.
- **UI:** inspektor źródła pokazuje listę kopii (data, metoda, rozmiar, hasha, prywatność) i pozwala dodać plik z metadanymi (data, metoda, adres, notatka, prywatność). Pliki HTML/SVG/XML są udostępniane do pobrania, nie renderowane aktywnie; PDF/obraz mają podgląd.
- **Eksport i kopie:** media są objęte ZIP-em, backupami i filtrowaniem prywatności; testy obejmują import, wiele kopii, usuwanie źródła i prywatność.
- **Prywatność:** kopie domyślnie `private`; eksport `public`/`family` pomija je przez filtr mediów, a `--hide-private` ukrywa i blokuje ich zapis.
- **Usuwanie:** usunięcie źródła usuwa jego kopie z indeksu i plików, ale najpierw zapisuje je do `backups/media`; zwykłe media tracą tylko `sourceId`. Usunięcie pojedynczej kopii działa jak usunięcie media z backupem.

## 7. Prywatność, prawo i bezpieczeństwo

- Kopie stron to kopia cudzej treści — do prywatnych badań, bez redystrybucji; należy zachować cytowanie i link do oryginału.
- Mogą zawierać dane osobowe, dane innych osób lub ślady sesji. Domyślnie `privacy: private`; nie zapisywać cookies, tokenów ani haseł.
- Pliki z internetu traktować jako niezaufane: nie wykonywać HTML/JS, nie otwierać aktywnej treści w kontekście aplikacji.
- Rozmiar vaulta może szybko rosnąć — polityka „kopiujemy tylko źródła zmienne lub zagrożone zanikiem” jest częścią rozwiązania, nie dodatkiem.
- Pobieranie musi być świadome i zewnętrzne względem aplikacji; obecna zasada braku sieci w UI/CLI/MCP zostaje zachowana.

## 8. Kryteria wyjścia Fazy 10

- istniejące vaulty i zwykłe media walidują się bez zmian,
- można dodać wiele kopii jednego źródła z metadanymi kopii i bez nadpisywania starszych,
- pliki mają hash, rozmiar, typ i prywatność; są objęte ZIP-em i backupami,
- link martwy/zmieniony da się odnotować bez utraty oryginalnego URL-a i bez kasowania kopii,
- filtr prywatności i `--hide-private` działają dla kopii źródeł,
- aplikacja nie wykonuje żadnych żądań sieciowych; testy używają wyłącznie danych syntetycznych,
- UI/CLI/MCP obsługują kopie bez omijania profili uprawnień.

## 9. Decyzje z Fazy 10 i rzeczy odłożone

- wykorzystano `media` (bez nowej encji) z `role`: `attachment` / `source_snapshot`,
- pola kopii: `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`; dozwolone metody: `browser_pdf`, `browser_screenshot`, `text_copy`, `html_save`, `manual_upload`, `other`,
- dodano `linkStatus` (`unknown`/`alive`/`dead`/`changed`) i `linkCheckedAt` do `sources`,
- `capturedAt`, `captureMethod` i `sourceId` są wymagane dla `source_snapshot`; przy imporcie brakujące wartości są uzupełniane (bieżący czas, `manual_upload`, adres źródła),
- linki do archiwów zewnętrznych i metadane zrzutów (viewport, logowanie, język) zapisuje się w `captureNote`/notatkach źródła — bez osobnych pól,
- brak automatycznego kasowania kopii i brak OCR w MVP; kopie przy usuwaniu źródła trafiają do `backups/media`,
- polityka kopiowania pozostaje świadoma (użytkownik/agent decyduje, co kopiować); filtrowanie eksportu i `--hide-private` obejmuje media.

## 10. Powiązane dokumenty

- [Model danych i walidacja](04-data-model.md)
- [Dostęp agentów AI — MCP i CLI](06-ai-access.md)
- [Prywatność i bezpieczeństwo](07-privacy-and-security.md)
- [Testy i kryteria akceptacji](09-testing-and-acceptance.md)
- [Roadmap](10-roadmap.md)
- [Otwarte pytania](11-open-questions.md)
- [Dziennik kwerend badawczych](12-research-ledger.md)
- [Przegląd linków i kopii źródeł](14-link-review.md)
- [Przeszukiwalne kopie źródeł](15-searchable-snapshots.md)
- [Oś czasu kopii i przegląd zmian](16-snapshot-timeline.md)
