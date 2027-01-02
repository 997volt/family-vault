# ADR 0018 — odświeżanie źródeł i przegląd

- **Status:** zaakceptowane
- **Data:** 2027-01-02
- **Kontekst:** Po Fazach 11–13 vault ma przegląd linków, kopie, ich tekst i historię zmian, ale brakuje per-źródłowego rytmu przeglądu oraz szybkich działań, które zamieniłyby panel w kolejkę pracy.

## Decyzja

- Źródło dostaje opcjonalne pole `reviewIntervalDays` (liczba całkowita 0–3650; 0 = domyślne 365 dni).
- `link_review`/`linkReview` wylicza dla każdego źródła efektywny `reviewIntervalDays` i `reviewCutoff`; `stale` linku i `snapshotStale` najnowszej kopii używają tego samego progu.
- Nowe flagi: `snapshotStale` (najnowsza widoczna kopia starsza niż próg), `singleSnapshot` (dokładnie jedna widoczna kopia). `missingSnapshot`/`withoutSnapshot` zostają.
- `needsAttention` obejmuje `unchecked`, `stale`, `deadOrChanged`, `textChanged` i `snapshotStale`; `singleSnapshot` i `missingSnapshot` są osobnymi kategoriami.
- UI dodaje:
  - edycję interwału w edytorze źródła,
  - filtr panelu (wszystkie / wymagające uwagi / nieświeże kopie / tylko jedna kopia / bez kopii),
  - grupę **Nieświeże kopie** i **Tylko jedna kopia**,
  - szybkie **Sprawdzone** (dashboard i inspektor): `linkCheckedAt = dziś UTC`, a `linkStatus: unknown` → `alive`; `dead`/`changed` bez automatycznej zmiany.
- Brak nowego polecenia CLI/MCP: interwał i status linku ustawia `update_source`/`update-source`; odczyt rozszerzonego przeglądu działa przez istniejące `link-review`/`get_link_review`.
- `--hide-private` liczy tylko widoczne kopie; prywatna kopia nie wpływa na `snapshotStale`/`singleSnapshot`. Brak sieci i nowych zależności.

## Konsekwencje

### Pozytywne

- Użytkownik widzi priorytet: brak kopii, jedna kopia, nieświeża kopia, przeterminowany link, zmiana treści.
- Jeden spójny próg czasowy dla linku i kopii; można go nadpisać per źródło.
- Szybkie oznaczanie sprawdzenia bez wchodzenia w edytor.

### Negatywne

- `reviewIntervalDays` jest stałym interwałem dni, a nie regułą per typ źródła; zmiana wymaga edycji źródła.
- Przy `--hide-private` obraz kopii jest zawężony do widocznych mediów.
- Panel nie wykonuje automatycznego sprawdzania linków; to nadal ręczna deklaracja użytkownika/agenta.

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [14-link-review.md](../14-link-review.md)
- [16-snapshot-timeline.md](../16-snapshot-timeline.md)
- [17-source-refresh.md](../17-source-refresh.md)
- [ADR 0015 — przegląd linków](0015-link-review.md)
