# Model danych i walidacja

## 1. Zasady

1. **Zero danych w kodzie.** Wszystkie przykłady używają wyłącznie placeholderów.
2. **Stałe identyfikatory.** ID nie zmieniają się przy zmianie nazwiska, tytułu ani treści.
3. **Brak danych semantycznych w ID.** ID to `p_`, `r_`, `e_`, `s_`, `d_`, `m_`, `q_` + losowy fragment.
4. **Jedno źródło prawdy.** Fakty są w indeksie; treść dokumentów jest w plikach Markdown.
5. **Jawne rozdzielenie warstw.**
   - **Fakty** — dane strukturane potrzebne do drzewa i filtrowania.
   - **Chronologia** — wydarzenia życiowe.
   - **Dokumenty** — długie teksty i opracowania.
   - **Źródła** — biblioteka odniesień.
6. **Walidacja przed zapisem.** Błędna referencja, cykl lub zła ścieżka nie mogą trafić na dysk.

## 2. Encje

### 2.1. Osoba (`Person`)

```json
{
  "id": "p_...",
  "displayName": "",
  "altNames": [],
  "sex": "U",
  "birth": null,
  "death": null,
  "burial": null,
  "occupations": [],
  "notes": "",
  "sources": [],
  "confidence": "unknown"
}
```

| Pole | Typ | Uwagi |
|---|---|---|
| `id` | string | `p_` + unikalny fragment. |
| `displayName` | string | Wymagane; nazwa używana w UI i drzewie. |
| `altNames` | string[] | Warianty nazwiska, pseudonimy, inne formy. |
| `sex` | enum | `M`, `F`, `X`, `U`. |
| `birth` | Event | Urodzenie; może być `null`. |
| `death` | Event | Śmierć; może być `null`. |
| `burial` | Event | Pochówek; może być `null`. |
| `occupations` | string[] | Zawody i role zawodowe. |
| `notes` | string | Krótkie notatki; **nie** pełny życiorys. |
| `sources` | string[] | ID źródeł przypiętych do osoby. |
| `confidence` | enum | `confirmed`, `probable`, `hypothesis`, `unknown`. |

**Zakres:** `birth`, `death` i `burial` są faktami podstawowymi używanymi przez drzewo. Dłuższy opis i kontekst należą do dokumentów (`dossiers`) oraz wydarzeń (`events`).

### 2.2. Relacja (`Relationship`)

Dwa warianty w jednej tablicy:

```json
{
  "id": "r_...",
  "type": "parent-child",
  "parent": "p_...",
  "child": "p_...",
  "qualifier": "unknown",
  "confidence": "unknown",
  "notes": "",
  "sources": []
}
```

```json
{
  "id": "r_...",
  "type": "spouse",
  "personA": "p_...",
  "personB": "p_...",
  "status": "unknown",
  "confidence": "unknown",
  "notes": "",
  "sources": []
}
```

- `parent-child.qualifier`: `biological`, `adoptive`, `step`, `foster`, `unknown`.
- `spouse.status`: `married`, `partner`, `divorced`, `widowed`, `unknown`.
- Relacje nie mogą wskazywać na samą siebie, mieć duplikatów ani tworzyć cykli rodzic–dziecko.
- Planowane (opcjonalne, poza pierwszą wersją): daty rozpoczęcia/zakończenia małżeństwa.

### 2.3. Wydarzenie (`Event`)

```json
{
  "id": "e_...",
  "personId": "p_...",
  "type": "other",
  "date": {
    "text": "",
    "year": null,
    "month": null,
    "day": null,
    "qualifier": "unknown"
  },
  "title": "",
  "description": "",
  "place": "",
  "sources": [],
  "confidence": "unknown"
}
```

- `type`: `residence`, `education`, `military`, `occupation`, `transport`, `migration`, `other` (lista może być rozszerzana).
- Data jest opcjonalna; może być przybliżona, „przed”, „po” lub nieznana.
- `description` to krótki opis strukturalny; dłuższa narracja należy do dokumentu.
- Urodzenie, śmierć i pochówek są przechowywane na osobie; nie należy ich duplikować jako `events`.
- `personId` wskazuje osobę; przyszłościowo można dodać `relatedPersonIds` dla wydarzeń wspólnych.

### 2.4. Źródło (`Source`)

```json
{
  "id": "s_...",
  "title": "",
  "author": "",
  "publication": "",
  "date": "",
  "url": "",
  "citation": "",
  "accessed": "",
  "notes": "",
  "provider": "",
  "externalId": "",
  "canonicalUrl": "",
  "sourceType": "",
  "linkStatus": "unknown",
  "linkCheckedAt": "",
  "reviewIntervalDays": 0
}
```

- `title` jest wymagany.
- `url` nie jest pobierany automatycznie; UI może pokazać link tylko po kliknięciu użytkownika.
- Źródła mogą być przypięte do osoby, relacji, wydarzenia i dokumentu.
- Opcjonalne pola deduplikacji (Faza 9): `provider`, `externalId`, `canonicalUrl`, `sourceType`. Kolejność sprawdzania duplikatu: `provider + externalId`, kanoniczny URL (lub `url`), znormalizowany tytuł + autor + data.
- Pola linku (Faza 10): `linkStatus` (`unknown`, `alive`, `dead`, `changed`) i `linkCheckedAt` (`YYYY-MM-DD`). Służą do odnotowania martwego lub zmienionego linku; nie są wymagane.
- `reviewIntervalDays` (Faza 14): liczba całkowita 0–3650; `0` oznacza domyślny przegląd co 365 dni, wartość dodatnia ustawia indywidualny interwał dla linku i najnowszej kopii.
- Opcjonalnie w przyszłości: lokalne pliki źródłowe (PDF, skany) w `media/` i pole `file`.

### 2.5. Dokument (`Dossier` — metadane)

```json
{
  "id": "d_...",
  "kind": "biography",
  "title": "",
  "subjectIds": ["p_..."],
  "file": "dossiers/d_....md",
  "sources": [],
  "tags": [],
  "confidence": "unknown",
  "privacy": "private",
  "contentHash": "sha256:...",
  "sizeBytes": 0,
  "createdAt": "",
  "updatedAt": ""
}
```

- Treść **nie** znajduje się w tym obiekcie; jest w pliku `file`.
- `kind`: `biography`, `research`, `document`, `interview`, `other`.
- `subjectIds`: mogą wskazywać na wiele osób.
- `file` musi być bezpieczną ścieżką względną wewnątrz `dossiers/`.
- `contentHash` i `sizeBytes` służą do wykrywania rozjazdu.
- `privacy`: `private`, `family`, `public`; domyślnie `private`.

### 2.6. Media

```json
{
  "id": "m_...",
  "dossierId": "d_...",
  "personId": "",
  "sourceId": "",
  "title": "",
  "file": "media/m_.../scan.png",
  "kind": "image",
  "description": "",
  "privacy": "private",
  "role": "attachment",
  "capturedAt": "",
  "capturedUrl": "",
  "captureMethod": "",
  "captureNote": "",
  "extractedText": "",
  "contentType": "image/png",
  "contentHash": "sha256:...",
  "sizeBytes": 0,
  "createdAt": "",
  "updatedAt": ""
}
```

- Pliki medialne są przechowywane jako oddzielne pliki w `media/`, nie jako base64 w JSON.
- `file` ma postać `media/<id>/<filename>`; plik jest objęty walidacją, hashem, rozmiarem i backupem.
- `kind`: `image`, `pdf`, `audio`, `video`, `other`; `privacy` jak przy dokumentach.
- `dossierId`, `personId`, `sourceId` są opcjonalnymi referencjami.
- `role`: `attachment` (domyślnie) lub `source_snapshot` (kopia źródła). Kopia źródła wymaga `sourceId`, `capturedAt` i `captureMethod`.
- `capturedAt` to ISO 8601; `captureMethod`: `browser_pdf`, `browser_screenshot`, `text_copy`, `html_save`, `manual_upload`, `other`. `capturedUrl` i `captureNote` są opcjonalne.
- `captureNote` może przechowywać link do archiwum zewnętrznego lub informacje o stanie strony (logowanie, viewport, język). Aplikacja nie pobiera stron sama.
- `extractedText` (Faza 12) to tekst pochodny wyodrębniony z kopii (HTML/PDF/tekst), normalizowany i ograniczony do 200 000 znaków. Nie zmienia pliku ani `contentHash`. Jest objęty wyszukiwaniem i dziedziczy prywatność media.
- Usunięcie źródła usuwa jego kopie z indeksu i plików po zapisaniu ich do `backups/media`; zwykłe media tracą tylko `sourceId`.

### 2.7. Pytania i hipotezy

Hipotezy i otwarte pytania są przechowywane strukturalnie w sekcji `research` indeksu:

```json
{
  "id": "q_...",
  "subjectIds": ["p_..."],
  "question": "",
  "hypothesis": "",
  "status": "open",
  "notes": "",
  "sources": [],
  "dossierIds": [],
  "confidence": "unknown",
  "createdAt": "",
  "updatedAt": ""
}
```

- `status`: `open`, `in_progress`, `resolved`, `rejected`.
- `subjectIds` wskazują osoby, `dossierIds` dokumenty, `sources` źródła.
- Referencje są czyszczone przy usuwaniu osób, dokumentów i źródeł.

### 2.8. Kwerenda badawcza (`Search`) — Faza 9

Dziennik kwerend jest top-level listą `searches`; starsze vaulty normalizują się do `searches: []`. Jeden wpis = jedna wykonana próba wyszukiwania.

```json
{
  "id": "w_...",
  "provider": "nazwa_serwisu",
  "collection": "",
  "scope": "person",
  "subjectIds": ["p_..."],
  "researchIds": ["q_..."],
  "query": {
    "raw": "",
    "names": [],
    "places": [],
    "dateFrom": null,
    "dateTo": null,
    "filters": {}
  },
  "queryKey": "sha256:...",
  "performedAt": "2027-01-01T12:00:00+00:00",
  "performedBy": "agent",
  "outcome": "no_match",
  "blockedReason": "",
  "resultSummary": "",
  "coverageNote": "",
  "sourceIds": [],
  "dossierIds": [],
  "reviewAfter": "",
  "retryOf": "",
  "notes": ""
}
```

- `provider` i `collection` są normalizowane (wielkość liter, polskie znaki, spacje); `provider` jest wymagany.
- `scope`: `person`, `family`, `place`, `collection`; `subjectIds`, `researchIds`, `sourceIds`, `dossierIds` wskazują istniejące obiekty i są czyszczone przy ich usuwaniu.
- `outcome`: `found`, `no_match`, `partial`, `blocked`, `error`; `performedBy`: `user`, `agent`, `unknown`.
- `queryKey` liczy SHA-256 z kanonicznej postaci zapytania (wersja algorytmu, serwis/zbór, znormalizowany zapis, posortowane nazwiska i miejsca, zakresy dat, filtry). Nie zawiera wyniku ani daty; ten sam algorytm jest w Pythonie i w `app/core.js`.
- `reviewAfter` ma format `YYYY-MM-DD` (lub jest puste = bez terminu). `retryOf` wskazuje wcześniejszą kwerendę; usunięcie kwerendy czyści `retryOf` w innych wpisach.
- Świeży duplikat (ten sam `queryKey` i pokrywające się osoby) wymaga `retryOf` albo jawnego potwierdzenia (`allowDuplicate`); patrz [plan Fazy 9](12-research-ledger.md).
- Dziennik jest traktowany jako prywatny: `--hide-private` ukrywa wpisy i blokuje zapis, a eksport `public`/`family` pomija `searches`.

## 3. Daty i pewność

### 3.1. Data

```json
{
  "text": "",
  "year": null,
  "month": null,
  "day": null,
  "qualifier": "unknown"
}
```

- `text` jest swobodnym zapisem czytelnym dla człowieka.
- `year`, `month`, `day` są opcjonalne; służą do sortowania i walidacji.
- `qualifier`: `exact`, `approx`, `before`, `after`, `unknown`.
- Miesiąc/dzień bez roku jest błędem.
- Jeśli podano pełną datę, musi być poprawna kalendarzowo.
- Jeśli `text` zawiera rozpoznawalną datę (dzień + polska lub angielska nazwa miesiąca, albo ISO `RRRR-MM-DD`), jest ona walidowana kalendarzowo i pod kątem zakresu roku tak samo jak pola strukturalne.
- Data śmierci nie może poprzedzać daty urodzenia; kwalifikatory `before`/`after` są traktowane jako granice zakresu.
- Zakres roku: 1–2200.
- Kalendarz domyślny: gregoriański; inne calendarium nie jest obsługiwane w pierwszej wersji.

### 3.2. Pewność

| Wartość | Znaczenie |
|---|---|
| `confirmed` | Potwierdzone źródłem lub wiarygodnym dokumentem. |
| `probable` | Prawdopodobne na podstawie przesłanek. |
| `hypothesis` | Hipoteza badawcza. |
| `unknown` | Brak oceny. |

Pewność można przypisać do osoby, relacji, wydarzenia, źródła lub dokumentu. Nie należy mylić „pewności” z „prywatnością”.

## 4. Relacje między warstwami

- **Drzewo** czyta osoby i relacje parentingowe; nie czyta dokumentów.
- **Karta osoby** pokazuje fakty, relacje, wydarzenia i listę dokumentów.
- **Dokument** może dotyczyć wielu osób; jest to dokument narracyjny, a nie fakt.
- **Wydarzenie** jest krótkim faktem chronologicznym; może mieć źródło i pewność.
- **Źródło** może być przypięte do wielu obiektów; nie duplikujemy źródła w każdym dokumencie.
- **Notatka** (`notes`) to krótki komentarz; pełny życiorys idzie do dokumentu.

Nie ma wymogu, aby każdy fakt z dokumentu był odwzorowany w `events`; dokument może zawierać narrację, interpretację i hipotezy, a `events` tylko najważniejsze punkty.

## 5. Walidacja

### 5.1. Błędy (blokują zapis)

- brak wymaganego `id` lub duplikat ID,
- osoba bez `displayName`,
- relacja wskazująca nieistniejącą osobę,
- relacja osoby z samą sobą,
- cykl rodzic–dziecko,
- duplikat relacji rodzic–dziecko,
- duplikat relacji małżeńskiej (para bez względu na kolejność),
- źródło bez tytułu,
- referencja do nieistniejącego źródła,
- nieprawidłowy enum (`sex`, `confidence`, `qualifier`, `status`, `kind`),
- nieprawidłowa data (miesiąc/dzień bez roku, niepoprawna data, rok poza zakresem),
- data śmierci poprzedzająca datę urodzenia,
- dokument z brakującym plikiem,
- ścieżka dokumentu poza `dossiers/`,
- ścieżka absolutna lub zawierająca `..`,
- duplikat ID dokumentu/źródła/osoby/relacji/wydarzenia.

### 5.2. Ostrzeżenia (nie blokują zapisu)

- plik w `dossiers/`, którego nie ma w indeksie,
- niezgodny `contentHash` lub `sizeBytes`,
- osoba bez żadnych źródeł,
- relacja bez źródeł,
- pusty dokument,
- duży dokument (np. powyżej ustalonego progu),
- brak `createdAt`/`updatedAt` przy odczycie.

### 5.3. Zasady naprawy

- UI i narzędzia pokazują błędy i ostrzeżenia w czytelnej formie.
- Nie wolno automatycznie „naprawiać” przez usuwanie danych.
- Naprawa indeksu (hash/rozmiar) wymaga akceptacji użytkownika.
- Osierocone pliki można zaimportować lub zignorować; nie usuwać automatycznie.

## 6. Wersjonowanie

- `schema`: `family-vault/2` dla wariantu B.
- `revision`: liczba zwiększana przy każdym zapisie indeksu.
- Migracje są jawne, idempotentne i wykonywane na kopii.
- Nieznana wersja schematu → błąd z instrukcją migracji.
- Brak pola `events`/`dossiers` w starszym pliku → traktowane jako puste listy (po migracji).

## 7. Przykład kompletnego indeksu (bez danych)

```json
{
  "schema": "family-vault/2",
  "revision": 1,
  "meta": {
    "title": "Przykładowy vault",
    "description": "Dane wyłącznie syntetyczne",
    "createdAt": "2000-01-01T00:00:00+00:00",
    "updatedAt": "2000-01-01T00:00:00+00:00"
  },
  "people": [
    {
      "id": "p_example",
      "displayName": "Osoba A",
      "altNames": [],
      "sex": "U",
      "birth": null,
      "death": null,
      "burial": null,
      "occupations": [],
      "notes": "",
      "sources": [],
      "confidence": "unknown"
    }
  ],
  "relationships": [],
  "events": [],
  "sources": [
    {
      "id": "s_example",
      "title": "Przykładowe źródło",
      "author": "",
      "publication": "",
      "date": "",
      "url": "",
      "citation": "",
      "accessed": "",
      "notes": ""
    }
  ],
  "dossiers": [
    {
      "id": "d_example",
      "kind": "biography",
      "title": "Przykładowy dokument",
      "subjectIds": ["p_example"],
      "file": "dossiers/d_example.md",
      "sources": ["s_example"],
      "tags": [],
      "confidence": "unknown",
      "privacy": "private",
      "contentHash": "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "sizeBytes": 0,
      "createdAt": "2000-01-01T00:00:00+00:00",
      "updatedAt": "2000-01-01T00:00:00+00:00"
    }
  ]
}
```

Powyższy przykład nie zawiera prawdziwych danych i nie może być traktowany jako dane produkcyjne.
