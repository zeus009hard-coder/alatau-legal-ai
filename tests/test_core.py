import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

from alatau_legal_ai.checks import review_text
from alatau_legal_ai.cli import main
from alatau_legal_ai.documents import DocumentError, read_document, validate_text
from alatau_legal_ai.terminology import lookup_term, check_terminology

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_utf8(self):
        (self.root / "a.txt").write_text("Сәлем", encoding="utf-8-sig")
        self.assertEqual(read_document("a.txt", self.root)["text"], "Сәлем")

    def test_markdown(self):
        (self.root / "a.md").write_text("# Article 1", encoding="utf-8")
        self.assertEqual(read_document("a.md", self.root)["format"], "md")

    def test_docx_with_tables(self):
        doc = Document()
        doc.add_paragraph("Article 1. Introduction")
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Governing Body"
        table.cell(0, 1).text = "Орган управления"
        doc.add_paragraph("End")
        doc.save(self.root / "sample.docx")
        text = read_document("sample.docx", self.root)["text"]
        self.assertEqual(text, "Article 1. Introduction\nGoverning Body | Орган управления\nEnd")

    def test_pdf_text(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=400, height=400)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 14 Tf 30 300 Td (Article 1. Sample) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(content)
        with (self.root / "sample.pdf").open("wb") as f:
            writer.write(f)
        self.assertIn("Article 1. Sample", read_document("sample.pdf", self.root)["text"])

    def test_blank_pdf_warns(self):
        writer = PdfWriter()
        writer.add_blank_page(width=400, height=400)
        with (self.root / "blank.pdf").open("wb") as f:
            writer.write(f)
        result = read_document("blank.pdf", self.root)
        self.assertFalse(result["text"])
        self.assertTrue(any("OCR" in w for w in result["warnings"]))

    def test_encrypted_pdf_rejected(self):
        writer = PdfWriter()
        writer.add_blank_page(width=400, height=400)
        writer.encrypt("sample")
        with (self.root / "locked.pdf").open("wb") as f:
            writer.write(f)
        with self.assertRaises(DocumentError):
            read_document("locked.pdf", self.root)

    def test_path_traversal_rejected(self):
        for path in ("../outside.txt", str(self.root / "absolute.txt")):
            with self.subTest(path=path), self.assertRaises(DocumentError):
                read_document(path, self.root)

    def test_symlink_escape_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            external = Path(temp) / "secret.txt"
            external.write_text("synthetic", encoding="utf-8")
            try:
                (self.root / "link.txt").symlink_to(external)
            except (OSError, NotImplementedError):
                self.skipTest("Symlink creation unavailable")
            with self.assertRaises(DocumentError):
                read_document("link.txt", self.root)

    def test_unsupported_extension(self):
        (self.root / "a.exe").write_bytes(b"test")
        with self.assertRaises(DocumentError):
            read_document("a.exe", self.root)

    def test_oversized_input(self):
        with (self.root / "large.txt").open("wb") as f:
            f.truncate(10 * 1024 * 1024 + 1)
        with self.assertRaises(DocumentError):
            read_document("large.txt", self.root)
        with self.assertRaises(DocumentError):
            validate_text("a" * 200_001)

    def test_malformed_document(self):
        (self.root / "bad.docx").write_bytes(b"not a document")
        with self.assertRaises(DocumentError):
            read_document("bad.docx", self.root)

    def test_configured_root(self):
        (self.root / "a.txt").write_text("demo", encoding="utf-8")
        with patch.dict(os.environ, {"ALATAU_DOCUMENT_ROOT": str(self.root)}):
            self.assertEqual(read_document("a.txt")["text"], "demo")


class ReviewTests(unittest.TestCase):
    def test_three_languages(self):
        for lang in ("en", "ru", "kk"):
            with self.subTest(language=lang):
                text = (EXAMPLES / f"sample_{lang}.txt").read_text(encoding="utf-8")
                result = review_text(text, lang)
                codes = [x["code"] for x in result["findings"]]
                self.assertIn("PLACEHOLDER", codes)
                self.assertIn("DUPLICATE_HEADING", codes)
                self.assertIn("UNRESOLVED_INTERNAL_REFERENCE", codes)
                self.assertEqual(codes.count("TERM_VARIANT"), 2)
                self.assertEqual(result["finding_count"], 5)

    def test_resolved_and_external_reference(self):
        text = "Article 1. Intro\nArticle 2. Rules\nSee Article 1 of this Act.\nSee Article 99 of another Act."
        self.assertEqual(review_text(text)["finding_count"], 0)

    def test_reference_at_start_is_not_heading(self):
        text = "Article 1. Intro\nArticle 9 of this Act applies."
        result = review_text(text)
        self.assertNotIn("9", result["recognized_headings"])
        self.assertEqual(result["findings"][0]["code"], "UNRESOLVED_INTERNAL_REFERENCE")

    def test_glossary_multilingual(self):
        for query in ("Digital Asset", "Цифровой актив", "Цифрлық актив"):
            self.assertEqual(lookup_term(query)[0]["id"], "digital_asset")

    def test_language_filter(self):
        self.assertEqual(lookup_term("Цифровой актив", "en"), [])
        self.assertEqual(lookup_term("Цифрлық актив", "kz")[0]["id"], "digital_asset")

    def test_case_and_boundary(self):
        self.assertEqual(len(check_terminology("MANAGEMENT BODY", "en")), 1)
        self.assertEqual(check_terminology("xManagement Bodyshop", "en"), [])

    def test_invalid_language(self):
        with self.assertRaises(ValueError):
            review_text("text", "fr")

    def test_empty_review(self):
        result = review_text("")
        self.assertTrue(any("Empty" in w for w in result["warnings"]))

    def test_cli_json(self):
        output = io.StringIO()
        with redirect_stdout(output):
            status = main(["--root", str(EXAMPLES), "review", "sample_en.txt"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(output.getvalue())["finding_count"], 5)

    def test_cli_error(self):
        output = io.StringIO()
        with redirect_stderr(output):
            status = main(["--root", str(EXAMPLES), "extract", "missing.txt"])
        self.assertEqual(status, 2)
        self.assertIn("error", json.loads(output.getvalue()))


if __name__ == "__main__":
    unittest.main()
