# ADR 0015 — lokalny przegląd linków i kopii źródeł

- **Status:** zaakceptowane
- **Data:** 2027-01-02
- **Kontekst:** Po Fazie 10 vault ma `linkStatus`, `linkCheckedAt` oraz kopie źródeł, ale użytkownik i agent potrzebują jednego widoku, który wskaże martwe/zmienione linki, brak sprawdzenia, przeterminowane sprawdzenie i brak kopii — bez sprawdzania stron w internecie.

## Decyzja

- Przegląd jest **wyliczany** z istniejących danych; nie powstaje nowa encja ani sekcja indeksu.
- Objęte są źródła z `url` lub `canonicalUrl`; źródła bez adresu nie są sztucznie flagowane.
- `unchecked`: brak `linkCheckedAt` lub `linkStatus: unknown`.
- `stale`: `linkCheckedAt` starszy niż 365 dni względem dnia odniesienia (domyślnie dzisiejsza data UTC).
- `deadOrChanged`: `linkStatus` równe `dead` lub `changed`.
- `missingSnapshot`: brak widocznego `media` z `role: source_snapshot` dla tego źródła.
- `needsAttention`: suma logiczna `unchecked`, `stale`, `deadOrChanged`.
- Dzień odniesienia (`today`, `YYYY-MM-DD`) jest opcjonalnym parametrem API/CLI/MCP/JS; pozwala testować progi bez zależności od zegara.
- Odczyt jest dostępny przez `Vault.link_review`, CLI `link-review`, MCP `get_link_review`, JS `Core.linkReview` i panel w zakładce **Źródła**.
- `--hide-private` wpływa na liczenie kopii: ukryte media nie są ujawniane w `snapshotCount` ani na liście.

## Konsekwencje

### Pozytywne

- Jeden spójny model pojęć w Pythonie, JS, CLI, MCP i UI.
- Widok pomaga zaplanować ręczne sprawdzenie linków i dodanie kopii, nie udając automatycznego monitoringu.
- Brak nowych pól i migracji; kompatybilność z vaultami z Fazy 10.

### Negatywne

- Próg 365 dni jest stały; konfigurowalny per źródło termin przeglądu pozostaje możliwym rozszerzeniem.
- Przegląd nie zna prawdziwego stanu stron — opiera się na ręcznych deklaracjach użytkownika/agenta.
- W trybie `--hide-private` źródła z prywatnymi kopiami mogą wyglądać na nieposiadające kopii (zgodnie z filtrem widoczności).

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [13-source-snapshots.md](../13-source-snapshots.md)
- [14-link-review.md](../14-link-review.md)
