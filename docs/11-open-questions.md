# Otwarte pytania

Poniższe kwestie nie blokują spisania planu, ale powinny zostać rozstrzygnięte przed lub w trakcie implementacji. Dla każdej podano propozycję domyślną.

## 1. Pliki i zapis

| Pytanie | Propozycja domyślna |
|---|---|
| Czy UI ma pamiętać uchwyt katalogu między sesjami? | Nie. Użytkownik wybiera katalog ponownie. |
| Czy zapis dokumentu ma być automatyczny? | Nie. Jawny przycisk „Zapisz dokument”; wskaźnik zmian. |
| Co przy konflikcie rewizji? | Błąd, ponowne wczytanie, brak automatycznego scalania. |
| Czy przy każdym zapisie dokumentu robić kopię? | Tak, z ograniczoną retencją (do ustalenia). |
| Ile wersji backupu trzymać? | Np. 20 dla indeksu i 5 dla dokumentu; konfigurowalne. |
| Czy usuwanie dokumentu ma usuwać plik `.md`? | Domyślnie przenieść do `backups/` lub potwierdzić trwałe usunięcie. |
| Czarny ekran: pamiętać otwarty vault? | Nie; brak stanu w przeglądarce. |

## 2. Format i schemat

| Pytanie | Propozycja domyślna |
|---|---|
| Czy front matter w plikach Markdown? | Nie. Metadane tylko w indeksie. |
| Czy `kind` dokumentu ma być zamkniętą listą? | Tak na start: biography, research, document, interview, other. |
| Czy `events` mają obejmować urodziny/śmierć? | Nie, te są na osobie; `events` to pozostała chronologia. |
| Czy relacja małżeńska ma mieć daty? | Później; opcjonalne `start`, `end`. |
| Czy źródła mają mieć lokalne pliki? | Później; `file` w `sources` lub media. |
| Czy pytania badawcze i hipotezy mają być strukturalne? | Później; na start sekcje w dokumencie `research`. |
| Czy dodać `privacy` do osób i wydarzeń? | Opcjonalnie; na start `privacy` na dokumentach i mediach. |

## 3. Podgląd Markdown

| Pytanie | Propozycja domyślna |
|---|---|
| Jaki zakres Markdown? | Nagłówki, akapity, listy, pogrubienie, kursywa, kod inline, linki, cytaty, tabele (opcjonalnie). |
| Czy obsługiwać surowy HTML? | Nie. Tylko bezpieczny podzbiór Markdown. |
| Jak renderować `[[s_...]]`? | Jako numerowany odnośnik do źródła; brak źródła → widoczny tekst. |
| Czy linki otwierać w nowej karcie? | Tak, po kliknięciu, z `rel="noopener noreferrer"`. |

## 4. Adresowanie źródeł

| Pytanie | Propozycja domyślna |
|---|---|
| Czy źródło ma być identyfikowane przez ID? | Tak, `s_...`. |
| Czy dopuszczać cytowania `[[s_...]]` w Markdown? | Tak; opcjonalnie. |
| Czy auto-import linków tworzy źródła? | Nie automatycznie; propozycja z potwierdzeniem. |
| Czy źródło może być usunięte, gdy jest cytowane? | Tak, z potwierdzeniem i odpięciem. |

## 5. Agenci AI

| Pytanie | Propozycja domyślna |
|---|---|
| Czy domyślny tryb MCP to read-only? | Tak. |
| Czy agent ma widzieć treść dokumentów? | Tak, przez `get_dossier`, jeśli użytkownik dał dostęp. |
| Czy agent ma widzieć wszystkie dokumenty? | Tak w prostym modelu; później filtry `privacy`. |
| Czy zapis agenta wymaga dodatkowego potwierdzenia? | Tryb zapisu + ewentualna flaga dla operacji destrukcyjnych. |
| Czy prowadzić audyt? | Opcjonalny, lokalny; domyślnie wyłączony. |
| Czy agent może importować pliki z dowolnej ścieżki? | Nie; tylko kontrolowany import z wybranego pliku. |

## 6. Przeglądarki i fallback

| Pytanie | Propozycja domyślna |
|---|---|
| Czy wspierać Firefox/Safari bezpośrednio? | Odczyt przez wybór katalogu (`webkitdirectory`) albo ZIP; bezpośredni zapis katalogu w Chromium/Edge. |
| Czy tworzyć rozszerzenie przeglądarki? | Nie. |
| Czy używać lokalnego serwera dla Firefoksa? | Nie; to sprzeczne z decyzją o braku serwera. |
| Czy ZIP ma być tylko transportem czy podstawowym magazynem? | Transportem. |

## 7. Migracja i import

| Pytanie | Propozycja domyślna |
|---|---|
| Czy migrować stary JSON automatycznie? | Tylko na kopii i po potwierdzeniu. |
| Czy importować istniejące pliki Markdown? | Tak, przez jawny import z metadanymi. |
| Czy importować GEDCOM w MVP? | Nie; później. |
| Czy importować drzewo z Markdown/JSON? | Poza zakresem; wymaga mapowania. |

## 8. Repozytorium

| Pytanie | Propozycja domyślna |
|---|---|
| Jaka licencja? | Do ustalenia. |
| Czy repozytorium może być publiczne? | Tak, jeśli zawiera wyłącznie plan/kod i zero danych. Repozytorium jest publiczne. |
| Czy w repo mogą być syntetyczne fixture'y? | Tak, wyraźnie oznaczone. |
| Czy dokumentacja ma być po polsku? | Tak; kod i identyfikatory po angielsku. |
| Czy używać Conventional Commits? | Tak. |

## 9. Zakres pierwszej implementacji

Rozstrzygnięte w Fazach 4–6:

- wyszukiwanie obejmuje treść dokumentów — tak (UI i API),
- media — wdrożone w Fazie 6,
- audyt agentów — opcjonalny lokalny (`--audit`),
- eksport/import ZIP — tak, z mediami (UI/CLI),
- pytania badawcze — strukturalne (UI/CLI/MCP),
- historia — cofanie/ponawianie w sesji, trwałe backupy i przywracanie z UI dla katalogu,
- prywatność eksportu — `--privacy`/`--redact` i dialog UI,
- profile agentów — `reader`/`editor`/`admin` + `--hide-private`,
- import/eksport CSV/GEDCOM — wdrożony w UI, CLI i MCP.

Do potwierdzenia:

- czy UI ma obsługiwać wiele korzeni drzewa od razu,
- czy `--hide-private` ma być twardym ACL zamiast filtrem aplikacji,
- czy historia kopii ma być dostępna również w trybie ZIP (backupy nie są częścią ZIP-a).

## 10. Dziennik kwerend badawczych (Faza 9 — rozstrzygnięte)

Szczegóły: [12-research-ledger.md](12-research-ledger.md), decyzje: [ADR 0013](decisions/0013-research-search-ledger.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Jak dzielić wpisy kwerend? | Jeden wpis = jedna próba; `reviewAfter` wyznacza świeżość, `retryOf` łączy świadome powtórzenie. |
| Gdzie przechowywać dziennik? | Sekcja `searches` w indeksie vaulta (prefiks `w_`). |
| Czy serwisy mają osobną encję? | Na razie pole `provider` w kwerendzie; katalog serwisów odłożony. |
| Jak obsługiwać duplikaty? | Świeży duplikat jest blokowany, chyba że podano `retryOf` lub jawne potwierdzenie (`--allow-duplicate`/`allowDuplicate`/UI). |
| Domyślny `reviewAfter`? | Brak (puste = bez terminu); format `YYYY-MM-DD`, konfigurowalny ręcznie. |
| Czy dziennik trafia do eksportu publicznego? | Nie; wpisy są prywatne, pomijane w eksporcie `public`/`family`, ukrywane przez `--hide-private`. |

## 11. Kopie źródeł internetowych (Faza 10 — rozstrzygnięte)

Szczegóły: [13-source-snapshots.md](13-source-snapshots.md), decyzje: [ADR 0014](decisions/0014-source-snapshots.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Osobna encja `snapshots` czy `media`? | `media` z rolą `source_snapshot`; wykorzystuje istniejące pliki, hash, ZIP i backupy. |
| Jaki format kopii jest domyślny? | PDF z tekstem lub tekst; screenshot opcjonalny; HTML/SVG/XML do pobrania, nie aktywnego renderowania. |
| Czy aplikacja pobiera strony sama? | Nie; import jest świadomy i zewnętrzny, aplikacja tylko zapisuje plik. |
| Jak oznaczać martwy link? | Zachować oryginalny URL, dodać `linkStatus`/`linkCheckedAt` i wskazać kopię; archiwum zewnętrzne w `captureNote`/notatkach. |
| Czy kopie trafiają do eksportu publicznego? | Nie; media domyślnie `private`, pomijane w `public`/`family`, ukrywane przez `--hide-private`. |
| Czy usunięcie źródła usuwa kopie? | Tak, ale najpierw trafiają do `backups/media`; zwykłe media tracą tylko `sourceId`. |

## 12. Przegląd linków i kopii (Faza 11 — rozstrzygnięte)

Szczegóły: [14-link-review.md](14-link-review.md), decyzje: [ADR 0015](decisions/0015-link-review.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Nowa encja czy widok wyliczany? | Widok wyliczany z `sources` i `media`; brak nowych pól i migracji. |
| Kiedy link jest „do sprawdzenia”? | Brak daty sprawdzenia/`linkStatus: unknown`; przeterminowany po 365 dniach; `dead`/`changed` zawsze wymaga uwagi. |
| Skąd dzisiejsza data? | Domyślnie UTC; `today` można podać jawnie w API/CLI/MCP/JS. |
| Co z linkami bez kopii? | Osobna kategoria `missingSnapshot`/`withoutSnapshot`; źródła bez URL nie są objęte przeglądem. |
| Czy przegląd sprawdza sieć? | Nie; opiera się wyłącznie na ręcznych deklaracjach i lokalnych kopiach. |
| Jak działa `--hide-private`? | Ukrywa prywatne kopie, więc liczenie `snapshotCount` obejmuje tylko widoczne media. |

## 13. Przeszukiwalne kopie źródeł (Faza 12 — rozstrzygnięte)

Szczegóły: [15-searchable-snapshots.md](15-searchable-snapshots.md), decyzje: [ADR 0016](decisions/0016-searchable-snapshots.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Gdzie trzymać wyodrębniony tekst? | Pole `media.extractedText` w indeksie; brak nowej encji/pliku, limit 200 000 znaków. |
| Czy zmieniać plik i hash kopii? | Nie; tekst jest danymi pochodnymi, plik, `contentHash` i `sizeBytes` pozostają nietknięte. |
| Jakie formaty? | HTML, tekst i heurystycznie PDF (FlateDecode/operatory tekstowe); brak OCR i pełnych map fontów. |
| Co z istniejącymi kopiami? | `extract-snapshots`/`extract_snapshots` lub przycisk w inspektorze źródła. |
| Jak wyszukiwać? | `search_snapshots`/`searchSnapshots` z opcjonalnym źródłem/dossier; `search_all`/`searchAll` mają sekcję `snapshots`; UI grupa **Kopie źródeł**. |
| Prywatność? | Tekst dziedziczy prywatność media; `--hide-private` i filtry eksportu działają jak dla kopii. |

## 14. Oś czasu i porównanie kopii (Faza 13 — rozstrzygnięte)

Szczegóły: [16-snapshot-timeline.md](16-snapshot-timeline.md), decyzje: [ADR 0017](decisions/0017-snapshot-timeline.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Nowa encja czy dane wyliczane? | Wyliczane z `source_snapshot` i `extractedText`; brak nowych pól. |
| Jak porównywać? | Workowy multizbiór: liczniki i unikalne listy słów (maks. 80); kolejność zmiany wykrywana, ale bez liczników. |
| Skąd kolejność osi czasu? | `capturedAt` rosnąco; remis rozstrzyga kolejność w indeksie. |
| Co gdy brak tekstu? | Status `unavailable`; kopia nadal jest na osi czasu, ale nie da się jej porównać. |
| Jak trafić do przeglądu? | `textChanged` (najnowsza para kopii zmieniona) wchodzi do `needsAttention` i panelu **Przegląd linków**. |
| Prywatność? | `--hide-private` pomija prywatne kopie w osi czasu, porównaniach i liczeniu `textChanged`. |

## 15. Odświeżanie źródeł i kolejka przeglądu (Faza 14 — rozstrzygnięte)

Szczegóły: [17-source-refresh.md](17-source-refresh.md), decyzje: [ADR 0018](decisions/0018-source-refresh.md).

| Pytanie | Decyzja wdrożona |
|---|---|
| Jak ustawić rytm przeglądu? | Źródło ma `reviewIntervalDays` (0–3650); 0 = domyślne 365 dni; dotyczy linku i najnowszej kopii. |
| Kiedy kopia jest nieświeża? | Gdy najnowsza widoczna kopia ma `capturedAt` starszy niż `reviewCutoff`. |
| Czy jedna kopia to problem? | Osobna flaga `singleSnapshot`/grupa **Tylko jedna kopia**, poza `needsAttention`. |
| Co robi szybkie **Sprawdzone**? | Ustawia `linkCheckedAt` na dziś UTC; `unknown` → `alive`; `dead`/`changed` bez zmian. |
| Jak filtrować panel? | Filtr wszystkich / wymagających uwagi / nieświeżych kopii / pojedynczych kopii / bez kopii. |
| Prywatność? | Liczenie kopii i flag obejmuje tylko widoczne media przy `--hide-private`. |

