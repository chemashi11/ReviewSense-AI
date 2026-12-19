from __future__ import annotations

from io import BytesIO
import os
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

from PIL import Image
from docx import Document
from pypdf import PdfWriter

from src.file_extraction import (
    extract_uploaded_files,
    inspect_csv_upload,
    records_frame,
    split_blank_line_blocks,
    split_labeled_reviews,
)


class FileExtractionTests(unittest.TestCase):
    def test_csv_keeps_review_and_optional_date(self):
        result = extract_uploaded_files(
            [("feedback.csv", b"review,date\nFast delivery,2026-11-02\n,2026-11-03\n")]
        )
        self.assertEqual(len(result.reviews), 2)
        self.assertEqual(result.reviews[0]["review"], "Fast delivery")
        self.assertEqual(result.reviews[0]["date"], "2026-11-02")
        self.assertEqual(result.reviews[1]["review"], "")

    def test_comment_column_is_detected_as_review_text(self):
        result = extract_uploaded_files([("bad.csv", b"comment\nHello\n")])
        self.assertEqual(result.reviews[0]["review"], "Hello")

    def test_common_review_column_aliases_are_case_and_whitespace_insensitive(self):
        aliases = [
            "review", "reviews", "review_text", "review text", "text", "review_body",
            "customer_review", "customer reviews", "comment", "comments", "feedback",
            "customer_feedback", "content",
        ]
        for alias in aliases:
            with self.subTest(alias=alias):
                header = f"  {alias.upper()}  "
                inspection = inspect_csv_upload(
                    BytesIO(f"record_id,{header},rating\n1,This was a truly excellent experience with helpful staff.,5\n".encode())
                )
                self.assertEqual(inspection.suggested_column, header)

    def test_metadata_fields_are_not_guessed_as_review_text(self):
        inspection = inspect_csv_upload(
            BytesIO(
                b"Customer ID,Date,Rating,Product Name\n"
                b"12345,2026-12-18,5,Desk lamp\n"
                b"23456,2026-12-19,4,Office chair\n"
            )
        )
        self.assertIsNone(inspection.suggested_column)

    def test_unknown_column_requires_manual_selection_with_helpful_error(self):
        result = extract_uploaded_files(
            [("unusual.csv", b"entry_code,opinion_field\nA1,Good\nA2,Bad\n")]
        )
        self.assertFalse(result.reviews)
        self.assertIn("Choose the column containing the actual customer review text", result.errors[0])

    def test_numbered_review_markers_are_used_as_document_boundaries(self):
        text = "Review 1: First experience.\n\nReview 2: Second experience."
        self.assertEqual(split_labeled_reviews(text), ["First experience.", "Second experience."])

    def test_blank_line_split_is_explicit_and_does_not_split_single_lines(self):
        self.assertEqual(split_blank_line_blocks("First review.\nStill first.\n\nSecond review."), ["First review.\nStill first.", "Second review."])

    def test_docx_numbered_reviews_are_extracted(self):
        document = Document()
        document.add_paragraph("Review 1: Helpful staff.")
        document.add_paragraph("Review 2: Slow delivery.")
        buffer = BytesIO()
        document.save(buffer)
        result = extract_uploaded_files([("reviews.docx", buffer.getvalue())])
        self.assertEqual([row["review"] for row in result.reviews], ["Helpful staff.", "Slow delivery."])

    def test_pdf_without_selectable_text_warns(self):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        buffer = BytesIO()
        writer.write(buffer)
        result = extract_uploaded_files([("scan.pdf", buffer.getvalue())])
        self.assertTrue(any("no selectable text" in warning for warning in result.warnings))

    def test_ocr_path_uses_local_extracted_text(self):
        image_buffer = BytesIO()
        Image.new("RGB", (40, 20), "white").save(image_buffer, format="PNG")
        fake_ocr = ModuleType("pytesseract")
        fake_ocr.pytesseract = type("PytesseractConfig", (), {"tesseract_cmd": ""})()
        fake_ocr.get_tesseract_version = lambda: "5.5.3"
        fake_ocr.get_languages = lambda config="": ["eng", "osd"]
        fake_ocr.image_to_string = lambda image, lang="eng", config="": "Friendly service and quick help"
        with patch.dict(sys.modules, {"pytesseract": fake_ocr}), patch(
            "src.file_extraction._find_tesseract", return_value="C:/Tesseract/tesseract.exe"
        ):
            result = extract_uploaded_files([("review.png", image_buffer.getvalue())])
        self.assertEqual(result.reviews[0]["review"], "Friendly service and quick help")

    def test_ocr_reports_missing_tesseract_with_configuration_help(self):
        image_buffer = BytesIO()
        Image.new("RGB", (40, 20), "white").save(image_buffer, format="PNG")
        fake_ocr = ModuleType("pytesseract")
        fake_ocr.pytesseract = type("PytesseractConfig", (), {"tesseract_cmd": ""})()

        class TesseractNotFoundError(Exception):
            pass

        fake_ocr.TesseractNotFoundError = TesseractNotFoundError
        fake_ocr.get_tesseract_version = lambda: "5.5.3"
        fake_ocr.get_languages = lambda config="": ["eng"]
        fake_ocr.image_to_string = lambda image, lang="eng", config="": (_ for _ in ()).throw(
            TesseractNotFoundError("not found")
        )
        with patch.dict(sys.modules, {"pytesseract": fake_ocr}), patch(
            "src.file_extraction._find_tesseract", return_value=None
        ):
            result = extract_uploaded_files([("review.jpg", image_buffer.getvalue())])
        self.assertFalse(result.reviews)
        self.assertIn("REVIEWSENSE_TESSERACT_CMD", result.errors[0])

    def test_configured_tesseract_path_is_detected(self):
        from src.file_extraction import _find_tesseract

        with tempfile.TemporaryDirectory() as temp_dir:
            executable = os.path.join(temp_dir, "tesseract.exe")
            with open(executable, "wb") as file:
                file.write(b"test executable placeholder")
            with patch.dict(os.environ, {"REVIEWSENSE_TESSERACT_CMD": executable}):
                self.assertEqual(_find_tesseract(), executable)

    def test_empty_ocr_output_is_reported_as_unreadable(self):
        image_buffer = BytesIO()
        Image.new("RGB", (40, 20), "white").save(image_buffer, format="JPEG")
        fake_ocr = ModuleType("pytesseract")
        fake_ocr.pytesseract = type("PytesseractConfig", (), {"tesseract_cmd": ""})()
        fake_ocr.get_tesseract_version = lambda: "5.5.3"
        fake_ocr.get_languages = lambda config="": ["eng"]
        fake_ocr.image_to_string = lambda image, lang="eng", config="": "  "
        with patch.dict(sys.modules, {"pytesseract": fake_ocr}), patch(
            "src.file_extraction._find_tesseract", return_value="C:/Tesseract/tesseract.exe"
        ):
            result = extract_uploaded_files([("review.jpeg", image_buffer.getvalue())])
        self.assertFalse(result.reviews)
        self.assertIn("No readable text", result.errors[0])

    def test_missing_english_data_has_a_clear_setup_error(self):
        image_buffer = BytesIO()
        Image.new("RGB", (40, 20), "white").save(image_buffer, format="PNG")
        fake_ocr = ModuleType("pytesseract")
        fake_ocr.pytesseract = type("PytesseractConfig", (), {"tesseract_cmd": ""})()
        fake_ocr.get_tesseract_version = lambda: "5.5.3"
        fake_ocr.get_languages = lambda config="": ["osd"]
        fake_ocr.image_to_string = lambda image, lang="eng", config="": "Should not be called"
        with patch.dict(sys.modules, {"pytesseract": fake_ocr}), patch(
            "src.file_extraction._find_tesseract", return_value="C:/Tesseract/tesseract.exe"
        ):
            result = extract_uploaded_files([("review.png", image_buffer.getvalue())])
        self.assertFalse(result.reviews)
        self.assertIn("eng.traineddata", result.errors[0])

    def test_file_size_limit_is_enforced(self):
        from unittest.mock import patch

        with patch("src.file_extraction.MAX_FILE_BYTES", 10):
            result = extract_uploaded_files([("large.csv", b"x" * 11)])
        self.assertTrue(any("500 MB" in error for error in result.errors))

    def test_txt_reviews_are_extracted(self):
        result = extract_uploaded_files(
            [("reviews.txt", BytesIO(b"Review 1: Great service.\n\nReview 2: Slow delivery."))]
        )
        self.assertEqual([row["review"] for row in result.reviews], ["Great service.", "Slow delivery."])

    def test_file_like_upload_is_reused_and_rewound(self):
        uploaded = BytesIO(b"review,date\nHelpful staff,2026-12-01\n")
        uploaded.seek(4)
        result = extract_uploaded_files([("reviews.csv", uploaded)])
        self.assertEqual(result.reviews[0]["review"], "Helpful staff")

    def test_csv_chunk_processing_preserves_rows_and_reports_progress(self):
        rows = ["body_text"] + [f"A helpful experience with staff member {index}." for index in range(10_005)]
        progress = []
        result = extract_uploaded_files(
            [("large.csv", BytesIO(("\n".join(rows)).encode()))],
            csv_review_columns={"large.csv": "body_text"},
            progress_callback=lambda filename, count: progress.append(count),
        )
        self.assertEqual(len(result.reviews), 10_005)
        self.assertEqual(progress, [10_000, 10_005])

    def test_document_rows_can_be_prepared_as_a_preview(self):
        document_text = "First review.\n\nSecond review."
        from src.file_extraction import ExtractionResult

        result = ExtractionResult(document_text=document_text)
        preview = records_frame(result, split_documents=True)
        self.assertEqual(len(preview), 2)


if __name__ == "__main__":
    unittest.main()
