# Współpraca

## 1. Najważniejsza zasada: zero danych prywatnych

To repozytorium służy wyłącznie do przechowywania projektu Family Vault. **Nigdy nie dodawaj do niego danych użytkownika.**

Nie commituj:

- prawdziwych nazwisk, imion, dat, miejsc, relacji,
- prawdziwych życiorysów, notatek i opracowań,
- prawdziwych źródeł, URL-i, cytowań i archiwów,
- plików vaulta, dokumentów `.md`, plików ZIP, backupów, logów,
- zrzutów ekranu z danymi,
- konfiguracji MCP z prywatnymi ścieżkami,
- tokenów, kluczy, haseł i plików `.env`.

Testy, dokumentacja i przykłady używają wyłącznie:

- danych syntetycznych,
- placeholderów typu `p_...`, `d_...`, `s_...`,
- opisów bez odniesień do prawdziwych osób i źródeł.

## 2. Etap repozytorium

Faza 1 (fundament danych), Faza 4 (CLI/MCP z zapisem) i backend Fazy 5 są w `family_vault/`; Fazy 2–3 oraz UI Fazy 5 (import i wyszukiwanie) są w `app/`.

Zasady:

- kod i testy nie mogą zawierać danych użytkownika,
- nowe funkcje wymagają testów z danymi syntetycznymi,
- zmiany schematu wymagają aktualizacji planu i testów migracji,
- CLI/MCP w Fazie 1–2 pozostają tylko do odczytu,
- UI nie może używać `localStorage`/`IndexedDB` ani wykonywać połączeń sieciowych,
- nie dodawaj połączeń sieciowych ani zewnętrznych zależności bez decyzji.

Zmiana planu lub kodu powinna:

- być spójna z ADR-ami,
- aktualizować odpowiednie dokumenty,
- nie wprowadzać prawdziwych danych,
- być opisana w commicie.

## 3. Commity

Stosujemy Conventional Commits:

- `docs: ...` — zmiany w planie i dokumentacji,
- `chore: ...` — porządki w repozytorium,
- `feat: ...`, `fix: ...` — dopiero po rozpoczęciu implementacji,
- `test: ...` — testy,
- `refactor: ...` — porządki w kodzie.

Commity powinny być **atomowe**: jedna spójna zmiana na commit. Nie mieszać dokumentacji, kodu i porządków w jednym commicie, jeśli można je rozdzielić.

Przykłady:

```text
docs: specify variant B storage layout
docs: define data model and validation rules
docs: record architecture decisions
```

## 4. Pull requesty

Pull request powinien zawierać:

- krótki opis zmiany,
- listę zmienionych plików,
- informację, czy zmiana dotyczy planu, kodu, testów czy porządków,
- potwierdzenie, że nie zawiera danych prywatnych,
- wyniki testów (gdy kod już istnieje).

Przed otwarciem PR:

- sprawdź diff pod kątem danych prywatnych,
- sprawdź, czy nie dodałeś plików vaulta,
- sprawdź, czy nie dodałeś zależności sieciowej,
- sprawdź, czy dokumentacja jest spójna.

## 5. Zasady bezpieczeństwa

- UI nie może wykonywać żądań sieciowych.
- Nie dodawaj telemetrii, analityki ani zewnętrznych zasobów.
- Nie dodawaj zależności, które wymagają chmury.
- Nie wykonuj kodu z treści Markdown.
- Waliduj ścieżki plików.
- Nie loguj treści dokumentów ani danych osobowych.
- Nie dodawaj domyślnych danych, które mogłyby wyciec.

## 6. Chronienie historii Git

Jeśli omyłkowo dane prywatne trafiły do commita:

1. Nie pushuj dalej.
2. Zgłoś to właścicielowi repozytorium.
3. Usunięcie z bieżącego pliku nie wystarczy — dane pozostają w historii.
4. Historia może wymagać przepisania (np. `git filter-repo`) i unieważnienia starych kopii.

## 7. Testy (po rozpoczęciu implementacji)

- Testy używają wyłącznie danych syntetycznych.
- Fixture'y z danymi syntetycznymi muszą być oznaczone.
- Testy prywatności są częścią definicji ukończenia.
- Testy nie mogą łączyć się z siecią.

## 8. Język

- Dokumentacja: polski.
- Identyfikatory w kodzie i schemacie: angielski.
- Nazwy plików: angielski.
- Komunikaty commitów: angielski.
- UI: polski.

## 9. Licencja

Projekt jest udostępniany na licencji **MIT**. Szczegóły w pliku [LICENSE](LICENSE).
