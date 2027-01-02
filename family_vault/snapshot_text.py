"""Derived text extraction for source snapshots.

Only local bytes are processed. HTML is reduced to visible text; PDFs are
parsed heuristically from text-showing operators in content streams. The
original snapshot files and their hashes are never modified.
"""
from __future__ import annotations

import re
import zlib
from html.parser import HTMLParser

MAX_SNAPSHOT_TEXT_CHARS = 200_000
_SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "math"}
_BLOCK_TAGS = {
    "br",
    "p",
    "div",
    "li",
    "tr",
    "td",
    "th",
    "section",
    "article",
    "header",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "blockquote",
    "pre",
}


class _HtmlText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self.skip_depth += 1
        elif tag in _BLOCK_TAGS and self.skip_depth == 0:
            self.parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in _BLOCK_TAGS and self.skip_depth == 0:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
        elif tag in _BLOCK_TAGS and self.skip_depth == 0:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0:
            self.parts.append(data)


def _normalize(text: str) -> str:
    cleaned = " ".join(str(text or "").replace("\x00", " ").split())
    return cleaned[:MAX_SNAPSHOT_TEXT_CHARS]


def _decode_text(payload: bytes) -> str:
    if payload.startswith(b"\xff\xfe"):
        return payload[2:].decode("utf-16-le", errors="replace")
    if payload.startswith(b"\xfe\xff"):
        return payload[2:].decode("utf-16-be", errors="replace")
    try:
        return payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        return payload.decode("cp1252", errors="replace")


def _html_to_text(payload: bytes) -> str:
    parser = _HtmlText()
    try:
        parser.feed(_decode_text(payload))
        parser.close()
    except Exception:
        return ""
    return "".join(parser.parts)


def _decode_pdf_bytes(value: bytes) -> str:
    if value.startswith(b"\xfe\xff"):
        return value[2:].decode("utf-16-be", errors="replace")
    if value.startswith(b"\xff\xfe"):
        return value[2:].decode("utf-16-le", errors="replace")
    return value.decode("cp1252", errors="replace")


def _parse_pdf_literal(text: str, start: int) -> tuple[bytes, int]:
    result = bytearray()
    depth = 0
    position = start
    while position < len(text):
        char = text[position]
        if char == "\\":
            position += 1
            if position >= len(text):
                break
            escaped = text[position]
            if escaped in "nrtbf":
                result.append({"n": 10, "r": 13, "t": 9, "b": 8, "f": 12}[escaped])
                position += 1
            elif escaped in "()\\":
                result.append(ord(escaped))
                position += 1
            elif escaped == "\r":
                position += 1
                if position < len(text) and text[position] == "\n":
                    position += 1
            elif escaped == "\n":
                position += 1
            elif escaped in "01234567":
                digits = escaped
                position += 1
                for _ in range(2):
                    if position < len(text) and text[position] in "01234567":
                        digits += text[position]
                        position += 1
                    else:
                        break
                result.append(int(digits, 8) & 0xFF)
            else:
                result.append(ord(escaped))
                position += 1
            continue
        if char == "(":
            depth += 1
            result.append(ord(char))
            position += 1
            continue
        if char == ")":
            if depth == 0:
                return bytes(result), position + 1
            depth -= 1
            result.append(ord(char))
            position += 1
            continue
        result.append(ord(char))
        position += 1
    return bytes(result), position


def _decode_pdf_hex(value: str) -> str | None:
    cleaned = re.sub(r"\s+", "", value)
    if not cleaned:
        return ""
    if len(cleaned) % 2:
        cleaned += "0"
    try:
        return _decode_pdf_bytes(bytes.fromhex(cleaned))
    except ValueError:
        return None


def _pdf_content_text(content: bytes) -> str:
    text = content.decode("latin-1", errors="replace")
    chunks: list[str] = []
    blocks = list(re.finditer(r"BT(.*?)ET", text, re.S))
    if not blocks:
        return ""
    for block in blocks:
        segment = block.group(1)
        position = 0
        while position < len(segment):
            char = segment[position]
            if char == "(":
                raw, position = _parse_pdf_literal(segment, position + 1)
                chunks.append(_decode_pdf_bytes(raw))
                continue
            if char == "<" and position + 1 < len(segment) and segment[position + 1] != "<":
                end = segment.find(">", position + 1)
                if end < 0:
                    break
                decoded = _decode_pdf_hex(segment[position + 1 : end])
                if decoded is not None:
                    chunks.append(decoded)
                position = end + 1
                continue
            position += 1
    return " ".join(chunk for chunk in chunks if chunk)


def _extract_pdf_text(payload: bytes) -> str:
    chunks: list[str] = []
    for match in re.finditer(rb"stream\r?\n", payload):
        end = payload.find(b"endstream", match.end())
        if end < 0:
            break
        raw = payload[match.end() : end]
        content = raw
        try:
            decompressor = zlib.decompressobj()
            inflated = decompressor.decompress(raw) + decompressor.flush()
            if decompressor.eof:
                content = inflated
        except zlib.error:
            content = raw
        extracted = _pdf_content_text(content)
        if extracted:
            chunks.append(extracted)
    return " ".join(chunks)


def extract_snapshot_text(
    data: bytes | bytearray, content_type: str = "", filename: str = ""
) -> str:
    """Return a bounded plain-text representation of a snapshot payload."""
    if not isinstance(data, (bytes, bytearray)):
        return ""
    payload = bytes(data)
    if not payload:
        return ""
    kind = str(content_type or "").lower()
    name = str(filename or "").lower()
    if kind.startswith("application/pdf") or name.endswith(".pdf"):
        text = _extract_pdf_text(payload)
    elif "html" in kind or name.endswith((".html", ".htm", ".xhtml")):
        text = _html_to_text(payload)
    elif kind.startswith("text/") or name.endswith(
        (".txt", ".md", ".csv", ".json", ".xml", ".yaml", ".yml", ".log")
    ):
        text = _decode_text(payload)
    else:
        return ""
    return _normalize(text)
