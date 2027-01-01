# Wizja i zakres

## 1. Problem

Dane genealogiczne są zwykle rozproszone między:

- faktami strukturalnymi (osoby, daty, relacje),
- chronologią wydarzeń,
- długimi tekstami źródłowymi i opracowaniami,
- cytowaniami i linkami do źródeł,
- hipotezami, wątpliwościami i otwartymi pytaniami.

Aplikacje drzewa genealogicznego często wymuszają jeden model danych i nie pozwalają wygodnie przechowywać całego kontekstu badawczego. Z kolei zwykłe pliki Markdown są prywatne i elastyczne, ale trudno w nich przeglądać relacje, filtrować osoby i udostępniać dane agentom AI w kontrolowany sposób.

Family Vault ma połączyć jedno i drugie:

- **struktura** do nawigacji, wyszukiwania i walidacji,
- **Markdown** do pełnych życiorysów i opracowań,
- **lokalny plik** jako jedyne miejsce przechowywania danych,
- **MCP/CLI** jako kontrolowany interfejs dla agentów AI.

## 2. Cele

1. **Prywatność z założenia.** Aplikacja nie zawiera żadnych danych. Dane są wyłącznie w vaultcie użytkownika. Brak serwera, chmury, telemetrii i zewnętrznych zasobów.
2. **Trzy warstwy danych.** Fakty, chronologia i dokumenty są osobnymi bytami, ale wzajemnie się wiążą.
3. **Wariant B przechowywania.** Indeks JSON zawiera metadane; treść dokumentów jest w osobnych plikach Markdown w katalogu `dossiers/`.
4. **Pełna edytowalność.** Użytkownik może edytować osoby, relacje, wydarzenia, źródła i dokumenty; nic nie jest tylko do odczytu po stronie człowieka.
5. **Dostęp agentów AI.** Agenci korzystają z MCP oraz CLI. Domyślnie mają dostęp tylko do odczytu; zapis wymaga jawnego włączenia.
6. **Walidacja i przewidywalność.** Każda zmiana jest sprawdzana; błędne dane nie powinny cicho psuć vaulta.
7. **Brak danych w repozytorium.** Repozytorium zawiera wyłącznie projekt. Testy i przykłady używają wyłącznie danych syntetycznych.

## 3. Zakres początkowy

### W zakresie

- otwieranie vaulta wskazanego przez użytkownika,
- drzewo osób w układzie potomków,
- karty osób z podstawowymi faktami,
- edycja nazwisk, wariantów nazwiska, płci, pewności,
- daty i miejsca urodzenia, śmierci i pochówku,
- relacje rodzic–dziecko i małżeństwo,
- źródła i przypinanie ich do osób, relacji, wydarzeń i dokumentów,
- wydarzenia życiowe (chronologia),
- dokumenty Markdown z metadanymi, edytorem i podglądem,
- wyszukiwanie osób, wydarzeń i dokumentów,
- import/eksport całego vaulta (w tym wariant zip),
- MCP oraz CLI z trybem read-only i jawnym zapisem przez `--allow-write`,
- kopie zapasowe i walidacja.

### Poza zakresem na tym etapie

- szyfrowanie plików w aplikacji (decyzja: ADR 0003),
- hosting, chmura, synchronizacja, współpraca wielu użytkowników,
- logowanie i konta,
- automatyczne wnioskowanie AI i ekstrakcja danych bez zgody użytkownika,
- edycja konfliktów „last-write-wins” bez ostrzeżenia,
- pełny GEDCOM jako format podstawowy (może być późniejszym importem/eksportem),
- analiza DNA, statystyki zaawansowane, mapy,
- aplikacja mobilna.

## 4. Użytkownicy

### 4.1. Właściciel vaulta

Jedna osoba, która zarządza swoimi danymi genealogicznymi. Chce:

- mieć pewność, że dane nie opuszczają jej komputera,
- móc swobodnie edytować fakty i długie teksty,
- mieć kontrolę nad tym, co widzi agent AI.

### 4.2. Agent AI

Lokalny klient (np. asystent programistyczny lub klient MCP), który:

- otrzymuje ścieżkę do jednego vaulta,
- domyślnie tylko czyta,
- ma dostęp do zapisu wyłącznie po decyzji użytkownika,
- nie może wyjść poza katalog vaulta.

## 5. Zasady projektowe

1. **Dane należą do użytkownika.** Aplikacja jest narzędziem, a nie usługą.
2. **Brak danych w kodzie.** Zero domyślnych osób, prawdziwych życiorysów, źródłowych URL-i z prywatnych badań.
3. **Jawne uprawnienia.** Odczyt i zapis są rozdzielone; agent nie otrzymuje zapisu przypadkiem.
4. **Jeden vault na operację.** Narzędzie nie skanuje dysku i nie otwiera innych katalogów.
5. **Walidacja przed zapisem.** Uszkodzona lub sprzeczna baza nie powinna zostać zapisana.
6. **Czytelny format.** JSON i Markdown mają być zrozumiałe również bez aplikacji.
7. **Brak ukrytego stanu.** UI nie zapisuje danych w `localStorage` ani w chmurze przeglądarki; użytkownik wie, gdzie są pliki.
8. **Możliwość odzyskania.** Kopie zapasowe, wykrywanie rozjazdu indeksu i plików, jasne komunikaty błędów.
9. **Dokumentacja i kod są zgodne.** Plan jest aktualizowany wraz z implementacją; Faza 1, 4 oraz backendy 5–7 są w `family_vault/`; Fazy 2–3, UI Fazy 5–6 i UI Fazy 7 są w `app/`.

## 6. Kryteria sukcesu

Projekt uznajemy za gotowy do implementacji, gdy:

- istnieje kompletny, spójny opis modelu danych i walidacji,
- wiadomo, jak UI otwiera i zapisuje vault w wariancie B,
- wiadomo, jak MCP/CLI egzekwują tryb tylko do odczytu i granice katalogu,
- istnieje plan migracji i importu istniejących plików Markdown,
- istnieje plan testów prywatności i braku danych w repozytorium,
- wszystkie decyzje architektoniczne są spisane w ADR-ach.

## 7. Słownik pojęć

| Pojęcie | Znaczenie |
|---|---|
| **Vault** | Prywatny katalog użytkownika zawierający całą bazę i pliki dokumentów. |
| **Indeks** | Plik `family-vault.json` z metadanymi, faktami, relacjami, wydarzeniami i źródłami. |
| **Dossier / dokument** | Długi tekst w Markdown, przechowywany jako osobny plik w `dossiers/`. |
| **Fakt** | Ustrukturyzowana informacja o osobie lub relacji. |
| **Wydarzenie** | Ustrukturyzowany wpis chronologiczny powiązany z osobą. |
| **Źródło** | Opis źródła (książka, archiwum, strona, rozmowa) z cytowaniem. |
| **Pewność** | Status: potwierdzone, prawdopodobne, hipoteza, nieznane. |
| **Agent** | Lokalny klient AI korzystający z MCP lub CLI. |
| **Read-only** | Tryb, w którym narzędzia mogą tylko czytać dane. |
| **Wariant B** | Model przechowywania: indeks JSON + osobne pliki Markdown na dokumenty. |
