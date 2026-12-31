# ADR 0002 — Wariant B: indeks JSON + osobne pliki Markdown

- **Status:** zaakceptowane
- **Data:** do uzupełnienia
- **Kontekst:** Długie życiorysy i opracowania nie mieszczą się wygodnie w jednym polu `notes` ani w jednym pliku JSON.

## Kontekst

Rozważano:

- **Wariant A:** cała treść dokumentów w `family-vault.json`.
- **Wariant B:** indeks JSON z metadanymi + osobne pliki `dossiers/*.md`.

Wariant A jest prostszy technicznie i wygodniejszy w backupie jednego pliku, ale:

- długie teksty w JSON są trudne w edycji ręcznej,
- trudniej używać zewnętrznych edytorów Markdown,
- agenci AI wolą pracować na plikach `.md`,
- JSON rośnie i miesza dane strukturalne z narracją.

Wariant B jest bardziej złożony, ale lepiej pasuje do pracy z długimi tekstami i istniejącymi plikami Markdown.

## Decyzja

Wybieramy **wariant B**:

- `family-vault.json` przechowuje fakty i metadane dokumentów,
- treść dokumentów jest w `dossiers/d_<id>.md`,
- indeks zawiera `file`, `contentHash`, `sizeBytes` i `revision`,
- vault jest katalogiem, nie pojedynczym plikiem.

## Konsekwencje

### Pozytywne

- Długie teksty są w czytelnych plikach Markdown.
- Można edytować je zewnętrznymi narzędziami.
- Agenci AI mogą czytać i zapisywać dokumenty.
- Łatwiejszy import istniejących opracowań.

### Negatywne

- Zapis jest dwuetapowy (plik + indeks).
- Trzeba wykrywać rozjazd hash/indeks.
- Więcej plików do backupu.
- Ścieżki i nazwy plików wymagają walidacji.
- UI potrzebuje dostępu do katalogu, nie tylko pojedynczego pliku.

## Alternatywy

- Wariant A — odrzucony.
- Hybryda: JSON z opcjonalnym `content` i plikami — odrzucona, zbyt wiele źródeł prawdy.

## Powiązane

- [03-storage-layout.md](../03-storage-layout.md)
- [04-data-model.md](../04-data-model.md)
