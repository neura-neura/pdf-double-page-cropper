from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import fitz
from reportlab.pdfgen import canvas

from pdf_double_page_cropper.processor import parse_page_range, split_pdf


class SplitPdfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp(prefix="pdf-cropper-test-"))
        self.input_pdf = self.temp_dir / "source.pdf"
        self.output_pdf = self.temp_dir / "output.pdf"
        self._create_source_pdf()

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_parse_page_range_supports_open_intervals(self) -> None:
        self.assertEqual(parse_page_range("1-2,4-", 5), {0, 1, 3, 4})

    def test_split_all_pages_keeps_visible_text_in_order(self) -> None:
        summary = split_pdf(self.input_pdf, self.output_pdf)

        self.assertEqual(summary.original_pages, 2)
        self.assertEqual(summary.output_pages, 4)
        self.assertEqual(summary.split_source_pages, [1, 2])
        self.assertEqual(summary.untouched_source_pages, [])

        with fitz.open(self.output_pdf) as result:
            texts = [page.get_text("text").strip() for page in result]

        self.assertEqual(len(texts), 4)
        self.assertIn("LEFT-1", texts[0])
        self.assertNotIn("RIGHT-2", texts[0])
        self.assertIn("RIGHT-2", texts[1])
        self.assertIn("LEFT-3", texts[2])
        self.assertIn("RIGHT-4", texts[3])

    def test_split_accepts_paths_wrapped_in_quotes(self) -> None:
        summary = split_pdf(f'"{self.input_pdf}"', f'"{self.output_pdf}"')

        self.assertEqual(summary.output_pages, 4)
        self.assertTrue(self.output_pdf.exists())

    def test_partial_range_keeps_other_pages_unchanged(self) -> None:
        summary = split_pdf(self.input_pdf, self.output_pdf, page_range="2")

        self.assertEqual(summary.output_pages, 3)
        self.assertEqual(summary.split_source_pages, [2])
        self.assertEqual(summary.untouched_source_pages, [1])

        with fitz.open(self.output_pdf) as result:
            texts = [page.get_text("text").strip() for page in result]

        self.assertEqual(len(texts), 3)
        self.assertIn("LEFT-1", texts[0])
        self.assertIn("RIGHT-2", texts[0])
        self.assertIn("LEFT-3", texts[1])
        self.assertNotIn("RIGHT-4", texts[1])
        self.assertIn("RIGHT-4", texts[2])

    def _create_source_pdf(self) -> None:
        pdf = canvas.Canvas(str(self.input_pdf), pagesize=(600, 400))
        pages = [
            ("LEFT-1", "RIGHT-2"),
            ("LEFT-3", "RIGHT-4"),
        ]

        for left_text, right_text in pages:
            pdf.setFont("Helvetica", 24)
            pdf.drawString(50, 200, left_text)
            pdf.drawString(350, 200, right_text)
            pdf.showPage()

        pdf.save()


if __name__ == "__main__":
    unittest.main()
