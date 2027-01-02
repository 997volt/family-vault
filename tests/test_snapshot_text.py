from __future__ import annotations

import unittest
import zlib

from family_vault.snapshot_text import (
    MAX_SNAPSHOT_TEXT_CHARS,
    extract_snapshot_text,
)


def pdf_with_stream(content: bytes, compress: bool = False) -> bytes:
    stream = zlib.compress(content) if compress else content
    return (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Length "
        + str(len(stream)).encode("ascii")
        + b" /Filter /FlateDecode >>\nstream\n"
        + stream
        + b"\nendstream\nendobj\n%%EOF\n"
    )


class SnapshotTextTests(unittest.TestCase):
    def test_extracts_visible_html_text_and_skips_scripts(self) -> None:
        payload = (
            b"<html><head><title>Synthetic</title><style>.x{color:red}</style></head>"
            b"<body><h1>Piotr Ha\xc5\x82aburda</h1><script>alert('x')</script>"
            b"<p>Synthetic &amp; useful text.</p></body></html>"
        )
        text = extract_snapshot_text(payload, "text/html", "snapshot.html")
        self.assertIn("Piotr", text)
        self.assertIn("Synthetic", text)
        self.assertIn("useful text", text)
        self.assertNotIn("alert", text)
        self.assertNotIn("color:red", text)

    def test_extracts_plain_text_and_ignores_binary_unknown(self) -> None:
        self.assertEqual(
            extract_snapshot_text(b"  Synthetic\n\t text  ", "text/plain", "note.txt"),
            "Synthetic text",
        )
        self.assertEqual(extract_snapshot_text(b"\x00\x01binary", "application/octet-stream", "a.bin"), "")

    def test_extracts_uncompressed_pdf_text(self) -> None:
        content = b"BT /F1 12 Tf 72 720 Td (Synthetic snapshot text) Tj ET"
        text = extract_snapshot_text(pdf_with_stream(content), "application/pdf", "snapshot.pdf")
        self.assertEqual(text, "Synthetic snapshot text")

    def test_extracts_flate_compressed_pdf_text(self) -> None:
        content = b"BT /F1 12 Tf 72 720 Td [(Synthetic) -20 (compressed PDF)] TJ ET"
        text = extract_snapshot_text(
            pdf_with_stream(content, compress=True), "application/pdf", "snapshot.pdf"
        )
        self.assertIn("Synthetic", text)
        self.assertIn("compressed PDF", text)

    def test_extracts_pdf_escapes_and_hex_unicode(self) -> None:
        content = (
            b"BT (Line \\(one\\)\\\\next) Tj "
            b"<feff00530079006e007400680065007400690063> Tj ET"
        )
        text = extract_snapshot_text(pdf_with_stream(content), "application/pdf", "snapshot.pdf")
        self.assertIn("Line (one)", text)
        self.assertIn("Synthetic", text)

    def test_text_is_bounded(self) -> None:
        payload = ("word " * (MAX_SNAPSHOT_TEXT_CHARS // 5 + 100)).encode("ascii")
        text = extract_snapshot_text(payload, "text/plain", "large.txt")
        self.assertEqual(len(text), MAX_SNAPSHOT_TEXT_CHARS)


if __name__ == "__main__":
    unittest.main()
