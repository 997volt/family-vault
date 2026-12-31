# ADR 0003 — Brak szyfrowania na tym etapie

- **Status:** zaakceptowane
- **Data:** do uzupełnienia
- **Kontekst:** Aplikacja ma być prosta, lokalna i prywatna; użytkownik zaakceptował brak szyfrowania na początek.

## Kontekst

Szyfrowanie plików w aplikacji wymaga:

- wyboru algorytmu i formatu,
- zarządzania kluczami,
- odzyskiwania danych,
- migracji,
- jasnego modelu zagrożeń.

Na tym etapie nie ma na to zgody ani potrzeby. Użytkownik świadomie wybrał brak szyfrowania w aplikacji.

## Decyzja

Nie implementujemy szyfrowania plików w pierwszej wersji.

Zalecenie: używać szyfrowania dysku/konta dostarczanego przez system operacyjny oraz ograniczeń uprawnień plików.

## Konsekwencje

### Pozytywne

- Prostota i mniejsza liczba błędów.
- Łatwiejszy backup i odzyskiwanie.
- Brak ryzyka utraty danych z powodu zgubionego klucza.

### Negatywne

- Pliki są czytelne dla każdego, kto ma dostęp do dysku/konta.
- Brak ochrony przy kradzieży dysku bez szyfrowania systemowego.
- Agenci AI mają dostęp do plików w postaci jawnej (ograniczany przez uprawnienia procesu).

## Warunki ponownej oceny

- jeśli vault ma być przechowywany w miejscu o niższym zaufaniu,
- jeśli pojawi się wymóg szyfrowania w aplikacji,
- jeśli użytkownik poprosi o funkcję.

Wtedy: osobny ADR, niezależny audyt podejścia, jasny model odzyskiwania klucza. Nie należy wymyślać własnej kryptografii.

## Powiązane

- [07-privacy-and-security.md](../07-privacy-and-security.md)
- [11-open-questions.md](../11-open-questions.md)
