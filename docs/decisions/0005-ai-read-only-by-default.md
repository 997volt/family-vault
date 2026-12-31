# ADR 0005 — Domyślny dostęp agentów tylko do odczytu

- **Status:** zaakceptowane
- **Data:** do uzupełnienia
- **Kontekst:** Agenci AI mają mieć dostęp do danych genealogicznych, ale przypadkowa edycja lub usunięcie są zbyt kosztowne.

## Kontekst

Agenci mogą pomagać w:

- przeszukiwaniu danych,
- czytaniu dokumentów,
- weryfikacji spójności,
- proponowaniu zmian.

Nie powinni domyślnie zmieniać vaulta. Użytkownik musi jawnie zdecydować o zapisie.

## Decyzja

- MCP i CLI domyślnie uruchamiają się w trybie tylko do odczytu.
- Zapis wymaga usunięcia flagi `--read-only` (lub użycia równoważnej flagi `--allow-write` w przyszłości).
- W trybie tylko do odczytu narzędzia zapisu nie są widoczne na liście MCP.
- Próba wywołania zapisu w read-only kończy się błędem.
- Operacje destrukcyjne mogą wymagać dodatkowego potwierdzenia w przyszłości.

## Konsekwencje

### Pozytywne

- Mniejsza szansa na przypadkową zmianę.
- Użytkownik świadomie włącza zapis.
- Łatwiejsze bezpieczeństwo domyślne.

### Negatywne

- Agent nie może poprawić literówki bez ponownego uruchomienia.
- Użytkownik musi pamiętać o zmianie trybu.
- Konfiguracja MCP musi być jawna.

## Powiązane

- [06-ai-access.md](../06-ai-access.md)
- [02-architecture.md](../02-architecture.md)
