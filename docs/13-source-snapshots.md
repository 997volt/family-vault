# Kopie źródeł internetowych — plan Fazy 10

> **Status:** zaplanowane, jeszcze **niezaimplementowane**. Dokument opisuje kierunek i proponowany model danych; nie jest opisem istniejącego schematu ani API.

## 1. Cel

Zachować w vaultcie kopię tego, co było w źródle w chwili dostępu, żeby wygaśnięcie linku lub zmiana strony nie odbierała możliwości weryfikacji.

Kopia jest **załącznikiem do źródła**, a nie zamiennikiem źródła. Sam „wygląd strony” (screenshot) nie wystarcza: jest trudny do przeszukiwania, zależny od przeglądarki, cookies i reklam oraz może zawierać dane, których nie chcemy przechowywać. Preferowany jest pakiet:

1. metadane i cytowanie (już w `sources`: URL, data dostępu, cytowanie, notatki),
2. kopia treści — najlepiej PDF z tekstem lub zapisany tekst,
3. opcjonalnie zrzut ekranu, gdy układ graficzny ma znaczenie,
4. opcjonalnie link do archiwum zewnętrznego (np. Wayback Machine) jako uzupełnienie.

## 2. Zakres

### W zakresie (MVP)

- wykorzystanie istniejących `media` jako nośnika kopii (plik + `sourceId` + `contentHash` + `sizeBytes` + `contentType` + `privacy`),
- opcjonalne metadane kopii: rola `source_snapshot`, `capturedAt`, `capturedUrl`, `captureMethod`, `captureNote`,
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

Proponowane rozszerzenie wpisu `media` (pola opcjonalne, nieistniejące jeszcze w schemacie):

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

Proponowane znaczenie pól:

- `role` — `source_snapshot` dla kopii źródła; zwykłe załączniki zachowują dotychczasowe zachowanie,
- `capturedAt` — data wykonania kopii (nie tylko `sources.accessed`),
- `capturedUrl` — adres użyty w chwili pobrania, po przekierowaniach; oryginalny `sources.url` pozostaje w źródle,
- `captureMethod` — np. `browser_pdf`, `browser_screenshot`, `text_copy`, `html_save`, `manual_upload`,
- `captureNote` — stan strony (logowanie, widok mobilny, brakujące zasoby, ograniczenia),
- `contentHash` — integralność pliku; nie stanowi potwierdzenia autentyczności strony.

Dla źródła można też rozważyć opcjonalne pola `linkStatus` (`alive`/`dead`/`unknown`) i `linkCheckedAt`, żeby nie zapisywać statusu tylko w luźnej notatce.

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

## 6. Integracja z Family Vault (docelowo)

- **Schemat i walidacja:** rozszerzenie `media` o pola kopii; stare vaulty i zwykłe media działają bez zmian. Referencje do źródeł/dossier są już w modelu mediów.
- **CLI/MCP:** ponowne użycie `import_media`/`delete_media` z nowymi polami metadanych; brak pobierania URL-i i brak przyjmowania ścieżek plików przez MCP (nadal treść base64). Agent może pobrać stronę swoim narzędziem, a następnie zaimportować plik.
- **UI:** inspektor źródła pokazuje listę kopii (data, metoda, rozmiar, hasha, prywatność) i pozwala dodać plik. Nie renderować aktywnego HTML-a wewnątrz aplikacji; PDF/obraz jako podgląd, HTML jako plik do pobrania.
- **Eksport i kopie:** media już są objęte ZIP-em i backupami; trzeba dopisać testy dla kopii źródeł i filtrowania prywatności.
- **Prywatność:** kopie domyślnie `private`; wyłączone z eksportu publicznego i ukrywane przez `--hide-private` (do potwierdzenia w implementacji).
- **Usuwanie:** do ustalenia, czy usunięcie źródła ma usuwać kopie; domyślnie nie kasować ich bez potwierdzenia i zostawiać kopię w backupach zgodnie z zasadami mediów.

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

## 9. Otwarte decyzje

- wykorzystanie `media` vs nowa encja `snapshots` (propozycja: `media` z rolą `source_snapshot`),
- nazwy pól metadanych kopii i wartości `captureMethod`,
- czy dodać `linkStatus`/`linkCheckedAt` do `sources`,
- formaty w MVP i podgląd (PDF/obraz; HTML raczej tylko do pobrania),
- gdzie zapisywać linki do archiwów zewnętrznych (notatki źródła vs osobne pole),
- domyślna polityka kopiowania i retencji (bez automatycznego kasowania),
- zachowanie przy usuwaniu źródła i mediów,
- metadane zrzutów (viewport, logowanie, język),
- ewentualny OCR i przeszukiwanie treści kopii w przyszłości,
- współpraca z filtrami eksportu i `--hide-private`.

## 10. Powiązane dokumenty

- [Model danych i walidacja](04-data-model.md)
- [Dostęp agentów AI — MCP i CLI](06-ai-access.md)
- [Prywatność i bezpieczeństwo](07-privacy-and-security.md)
- [Testy i kryteria akceptacji](09-testing-and-acceptance.md)
- [Roadmap](10-roadmap.md)
- [Otwarte pytania](11-open-questions.md)
- [Dziennik kwerend badawczych — plan](12-research-ledger.md)
