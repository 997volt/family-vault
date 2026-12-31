# ADR 0004 — Brak danych osobowych w repozytorium

- **Status:** zaakceptowane
- **Data:** do uzupełnienia
- **Kontekst:** Repozytorium może stać się publiczne; nawet jeśli pozostanie prywatne, nie jest miejscem na dane użytkownika.

## Kontekst

Family Vault dotyczy danych wrażliwych: relacji rodzinnych, dat, miejsc, życiorysów, źródeł i potencjalnie informacji o osobach żyjących.

Dane użytkownika muszą znajdować się wyłącznie w jego prywatnym vaultcie. Repozytorium służy do przechowywania projektu.

## Decyzja

Repozytorium **nigdy** nie zawiera:

- prawdziwych danych osobowych,
- prawdziwych życiorysów i notatek,
- prawdziwych źródeł i URL-i,
- plików vaulta, dokumentów `.md`, backupów i ZIP-ów,
- zrzutów ekranu z danymi,
- konfiguracji z prywatnymi ścieżkami,
- tokenów, kluczy i haseł.

Testy, przykłady i dokumentacja używają wyłącznie danych syntetycznych lub placeholderów.

## Konsekwencje

### Pozytywne

- Repozytorium można w przyszłości upublicznić bez ujawniania danych.
- Historia Git nie zawiera prywatnych informacji.
- Łatwiejszy audyt i współpraca.

### Negatywne

- Nie można używać prawdziwych danych w testach ani zrzutach.
- Trzeba pilnować `.gitignore` i procesu przeglądu.
- Ewentualny wyciek wymaga usunięcia z historii, nie tylko z bieżącego commita.

## Egzekwowanie

- `.gitignore` blokuje typowe katalogi vaulta.
- CONTRIBUTING zawiera listę kontrolną.
- Testy prywatności są częścią definicji ukończenia.
- Przed push/PR sprawdzać diff i historię.

## Powiązane

- [CONTRIBUTING.md](../../CONTRIBUTING.md)
- [07-privacy-and-security.md](../07-privacy-and-security.md)
