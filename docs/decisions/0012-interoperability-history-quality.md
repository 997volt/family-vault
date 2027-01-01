# ADR 0012 — interoperacyjność, historia i jakość

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 8 domyka wymianę danych z UI, ulepsza historię kopii i przygotowuje UI na większe vaulty.

## Decyzja

- UI (zakładka **Dane**) importuje i eksportuje CSV osób/relacji/źródeł oraz podstawowy GEDCOM.
- Eksport CSV/GEDCOM jest dostępny również w CLI/MCP. GEDCOM eksportuje osoby, relacje małżonków i rodzic–dziecko; nie obejmuje źródeł ani multimediów GEDCOM.
- Historia kopii pokazuje podgląd zmian przed przywróceniem. Przywracanie indeksu dopasowuje wersje dokumentów i mediów po `contentHash`; brak dopasowania zachowuje bieżący plik z ostrzeżeniem. Paczka kopii ZIP zawiera wszystkie pliki z `backups/`.
- Wyszukiwanie korzysta z indeksu budowanego przy zmianie stanu; listy osób/dokumentów i grupy wyników są paginowane (200/200/100, „Pokaż więcej”).
- Dialogi mają pułapkę fokusu i przywracają fokus; dodano skip link, `aria-live` wyników wyszukiwania i `aria-controls` zakładek.

## Konsekwencje

### Pozytywne

- Użytkownik może wymieniać dane z innymi narzędziami genealogicznymi bez opuszczania UI.
- Historia kopii jest bezpieczniejsza: użytkownik widzi skutki przed przywróceniem, a indeks nie zostaje podmieniony bez dopasowanych plików.
- Duże vaulty nie renderują od razu wszystkich rekordów.

### Negatywne

- Paczka kopii może zawierać prywatne treści i musi być traktowana jak pełny vault.
- Paginacja wymaga dodatkowego kliknięcia; wyszukiwanie nadal buduje indeks przy każdej edycji.
- Historia w trybie ZIP pozostaje niedostępna.

## Powiązane

- [05-ui-plan.md](../05-ui-plan.md)
- [06-ai-access.md](../06-ai-access.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [08-import-and-migration.md](../08-import-and-migration.md)
- [ADR 0011](0011-privacy-profiles-and-import.md)
