# ADR 0001 — Bezserwerowy UI + MCP/CLI

- **Status:** zaakceptowane
- **Data:** do uzupełnienia
- **Kontekst:** Family Vault ma być prywatną aplikacją genealogiczną z dostępem dla agentów AI.

## Kontekst

Potrzebujemy:

- prywatnego narzędzia bez chmury,
- UI do przeglądania i edycji danych,
- dostępu dla agentów AI,
- minimalnej powierzchni ataku,
- braku danych w kodzie.

Alternatywy:

1. Serwer HTTP + API REST + UI web.
2. Aplikacja desktopowa (Electron/Tauri).
3. UI w przeglądarce na plikach + MCP/CLI.

## Decyzja

Wybieramy **UI w przeglądarce na lokalnych plikach** oraz **MCP/CLI** dla agentów.

- Brak serwera HTTP i portu.
- UI działa na katalogu vaulta przez File System Access API.
- MCP (stdio) i CLI (Python) operują na tym samym katalogu.
- Brak sieci, chmury i telemetrii.

## Konsekwencje

### Pozytywne

- Brak powierzchni sieciowej.
- Użytkownik widzi dane w zwykłych plikach.
- Agenci dostają kontrolowany interfejs lokalny.
- Brak zależności od hostingu.

### Negatywne

- Wsparcie przeglądarek jest ograniczone (File System Access API).
- Potrzebny fallback ZIP.
- Współbieżność UI i agenta wymaga rewizji/hashy.
- Brak zdalnego dostępu.

## Powiązane

- [ADR 0002](0002-variant-b-storage-markdown-dossiers.md)
- [ADR 0005](0005-ai-read-only-by-default.md)
- [06-ai-access.md](../06-ai-access.md)
