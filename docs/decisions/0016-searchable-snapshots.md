# ADR 0016 — przeszukiwalne kopie źródeł

- **Status:** zaakceptowane
- **Data:** 2027-01-02
- **Kontekst:** Faza 10 zapisuje kopie źródeł jako media, ale ich treść nie jest dostępna w wyszukiwaniu. Użytkownik chce znaleźć frazę w zapisanej kopii bez pobierania stron i bez zewnętrznych bibliotek.

## Decyzja

- Wynik ekstrakcji trafia do opcjonalnego pola `media.extractedText` (tekst pochodny), a nie do nowej top-level encji, nowego katalogu ani osobnego pliku indeksu.
- Oryginalny plik kopii, `contentHash` i `sizeBytes` pozostają nietknięte. Tekst jest normalizowany i ograniczony do 200 000 znaków.
- Nowe kopie (`role: source_snapshot`) są ekstrahowane przy imporcie; istniejące można uzupełnić przez `extract-snapshots`/`extract_snapshots` lub przycisk w inspektorze źródła.
- Ekstrakcja HTML i tekstu jest deterministyczna; PDF jest obsługiwany heurystycznie (strumienie FlateDecode, operatory tekstowe, literały i stringi hex). Brak OCR i pełnego wsparcia wszystkich fontów/filtrów PDF jest świadomym ograniczeniem MVP.
- Logika istnieje po stronie Python (`family_vault/snapshot_text.py`) i JS (`Core.extractSnapshotText`), z zachowaniem wspólnego kształtu wyniku i limitu długości.
- Wyszukiwanie:
  - `Vault.search_snapshots(query, source_id, dossier_id)` i `Core.searchSnapshots(index, query, sourceId, dossierId)`,
  - `search_all`/`searchAll` zwracają sekcję `snapshots`,
  - CLI `search-snapshots`, MCP `search_snapshots`,
  - UI pokazuje grupę **Kopie źródeł** i podgląd tekstu w inspektorze źródła.
- `--hide-private` ukrywa prywatne kopie i ich tekst w wyszukiwaniu i ekstrakcji; filtr eksportu działający na mediach obejmuje też `extractedText`.
- Wyszukiwanie pozostaje lokalne; brak nowych połączeń sieciowych i nowych zależności.

## Konsekwencje

### Pozytywne

- Kopia źródła staje się użyteczna w wyszukiwaniu bez otwierania pliku.
- Jedno źródło prawdy (`extractedText` w indeksie) dla Pythona, JS, CLI, MCP i UI.
- Brak nowej struktury plików upraszcza ZIP, backupy i walidację.

### Negatywne

- Indeks rośnie wraz z liczbą i długością kopii (limit 200 000 znaków na kopię).
- Heurystyczna ekstrakcja PDF może pominąć tekst z niektórych PDF-ów (np. skanów, nietypowych fontów lub filtrów).
- Ekstrakcja nie jest wersjonowana osobno; zmiana algorytmu wymaga ponownego uruchomienia `extract_snapshots`.

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [13-source-snapshots.md](../13-source-snapshots.md)
- [15-searchable-snapshots.md](../15-searchable-snapshots.md)
