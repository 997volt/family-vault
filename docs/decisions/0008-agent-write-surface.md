# ADR 0008 — Zapis agenta przez jawny `--allow-write`

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 4 udostępnia agentom AI operacje zapisu w CLI i MCP, przy zachowaniu domyślnego bezpieczeństwa read-only.

## Decyzja

- CLI i MCP startują domyślnie w trybie read-only.
- Zapis włącza wyłącznie jawne `--allow-write`; `--read-only` jest akceptowane i blokuje zapis. Obie flagi są wzajemnie wykluczające.
- W trybie read-only MCP nie pokazuje narzędzi zapisu; wywołanie takiego narzędzia kończy się błędem.
- CLI i MCP mają ten sam zestaw operacji: osoby, relacje, wydarzenia, źródła i dokumenty.
- Operacje zapisu przyjmują obiekt `data`, opcjonalne `expectedRevision` i treść dokumentu jako string. Nie przyjmują ścieżek do plików.
- Każda operacja przechodzi przez wspólne metody `Vault`, walidację, blokadę, rewizję i backupy.
- Usuwanie osoby lub źródła kaskadowo usuwa referencje; usunięcie dokumentu usuwa plik po utworzeniu kopii.
- `--audit` włącza lokalny dziennik `audit/agent-log.jsonl` z metadanymi operacji, bez treści dokumentów.
- Brak sieci, brak zdalnego MCP/HTTP.

## Konsekwencje

### Pozytywne

- Domyślny read-only pozostaje bezpieczny.
- Ten sam model danych i walidacja dla CLI, MCP i UI.
- Konflikty rewizji są wykrywane przed zapisem.
- Audyt jest opcjonalny i lokalny.

### Negatywne

- Agent musi jawnie zmienić flagę, aby zapisywać.
- Brak dodatkowego potwierdzenia destrukcyjnych usunięć; są one jawne, ale nieinteraktywne.
- Audyt nie jest kompletnym systemem nieodpartym; jest pomocniczym dziennikiem.

## Powiązane

- [ADR 0005](0005-ai-read-only-by-default.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
