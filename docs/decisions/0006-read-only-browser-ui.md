# ADR 0006 — Bezserwerowy UI tylko do odczytu

- **Status:** zaakceptowane; w części zastąpione przez [ADR 0007](0007-editable-browser-ui.md) (Faza 3 dodaje edycję)
- **Data:** do uzupełnienia
- **Kontekst:** Faza 2 wymaga przeglądania vaulta w przeglądarce bez serwera i bez zapisu danych.

## Kontekst

UI ma:

- otwierać vault w wariancie B (indeks JSON + pliki Markdown),
- działać lokalnie i offline,
- nie zawierać danych użytkownika,
- nie wymagać budowania ani zewnętrznych bibliotek,
- obsługiwać przeglądarki bez File System Access API.

## Decyzja

- UI to statyczne pliki w `app/`: `index.html`, `styles.css`, `core.js`, `app.js`.
- Brak serwera, build-stepu, CDN, fontów sieciowych i zależności runtime.
- Odczyt katalogu przez `showDirectoryPicker({ mode: "read" })` (Chrome/Edge).
- Fallback: wybór katalogu przez `webkitdirectory` oraz archiwum ZIP.
- ZIP jest czytany w przeglądarce: obsługiwane są metody stored i deflate; ZIP64, szyfrowane wpisy i niebezpieczne ścieżki są odrzucane.
- UI wczytuje indeks i pliki dossiers do pamięci, waliduje je i nie zapisuje niczego w `localStorage`, `IndexedDB` ani w plikach.
- Walidacja JS w `app/core.js` jest spójna z walidatorem Python, ale nie jest z nim współdzielona.
- brak testów w prawdziwej przeglądarce w Fazie 2; testy Node pokrywają logikę i parser ZIP, a testy Python sprawdzają assety, CSP i brak sieci.

## Konsekwencje

### Pozytywne

- Brak serwera i brak powierzchni sieciowej.
- Działa offline; vault pozostaje zwykłym katalogiem plików.
- Fallback ZIP i katalogowy pozwalają korzystać z różnych przeglądarek.
- Brak stanu danych w przeglądarce.

### Negatywne

- Różnice wsparcia File System Access API między przeglądarkami.
- Duplikacja logiki walidacji Python/JavaScript.
- Wczytywanie wszystkich dossiers na otwarcie może być kosztowne dla bardzo dużych vaultów.
- Parser ZIP nie obsługuje ZIP64 ani szyfrowania.
- Brak rzeczywistego testu w przeglądarce w tym etapie.

## Powiązane

- [ADR 0001](0001-serverless-browser-ui-with-mcp-cli.md)
- [05-ui-plan.md](../05-ui-plan.md)
- [09-testing-and-acceptance.md](../09-testing-and-acceptance.md)
