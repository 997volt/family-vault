# ADR 0010 — Media, badania i historia zmian

- **Status:** zaakceptowane
- **Data:** 2027-01-01
- **Kontekst:** Faza 6 domyka luki UI i dodaje załączniki, pytania badawcze oraz cofanie zmian bez rezygnacji z lokalności.

## Decyzja

- **Media** są osobnymi plikami w `media/<media_id>/<filename>` i wpisami w top-level `media`. Mają id `m_`, referencje opcjonalne do dokumentu, osoby i źródła, hash, rozmiar, typ i prywatność.
- UI pozwala dodać media do dossier, wyświetlić podgląd, usunąć je i zapisać razem z vaultem. Usunięcie dokumentu usuwa jego media; kopie trafiają do `backups/media/`.
- ZIP obejmuje `media/`; import waliduje pliki i referencje.
- **Badania** są top-level listą `research` z id `q_`, pytaniem, hipotezą, statusem, notatkami, referencjami i pewnością. Są edytowalne w UI oraz przez CLI/MCP.
- **Historia w UI** to stos cofania/ponawiania do 25 stanów w pamięci sesji. Nie zapisuje się w `localStorage`; po zapisie/eksporcie stos jest resetowany. Trwałe kopie pozostają w `backups/` (indeks, dokumenty, media).
- Usuwanie osób, źródeł i dokumentów czyści referencje w mediach i badaniach; usunięcie dokumentu usuwa przypięte media.
- Nowy vault może powstać z pustego katalogu w UI (albo pustego ZIP-a w trybie fallback). Import wielu Markdownów pokazuje raport sukcesów/błędów.
- Nadal brak encji poza vaultem i brak sieci; testy używają wyłącznie danych syntetycznych.

## Konsekwencje

### Pozytywne

- Użytkownik może dokumentować skany i porządkować pytania badawcze bez zewnętrznych narzędzi.
- Historia w sesji chroni przed omyłkowym usunięciem lub edycją.
- Media i badania są objęte tą samą walidacją, kopiami i ZIP-em co reszta modelu.

### Negatywne

- Historia w UI jest sesyjna; pełne przeglądanie backupów pozostaje poza UI.
- Media zwiększają rozmiar vaulta i ZIP-a; podgląd obrazów korzysta z URL-i blob w pamięci.
- Nowe pola zwiększają złożoność schematu i testów.

## Powiązane

- [04-data-model.md](../04-data-model.md)
- [05-ui-plan.md](../05-ui-plan.md)
- [06-ai-access.md](../06-ai-access.md)
- [ADR 0003](0003-no-encryption-for-now.md)
