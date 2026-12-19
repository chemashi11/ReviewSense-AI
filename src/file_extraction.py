"""Local extraction helpers for customer review files."""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO, TextIOWrapper
import os
from pathlib import Path
import re
import shutil
from typing import Callable, Mapping

import pandas as pd


MAX_FILE_BYTES = 500 * 1024 * 1024
SUPPORTED_SUFFIXES = {".csv", ".txt", ".pdf", ".docx", ".png", ".jpg", ".jpeg"}
REVIEW_MARKER = re.compile(
    r"(?:^|\n)\s*(?:customer\s+)?review\s*(?:#\s*)?\d+\s*[:.)-]\s*",
    flags=re.IGNORECASE,
)


@dataclass
class ExtractionResult:
    """Extracted review rows and user-readable extraction feedback."""

    reviews: list[dict[str, str | None]] = field(default_factory=list)
    document_text: str = ""
    documents: list[tuple[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class CSVInspection:
    """CSV headers, small sample values, and a conservative review-column guess."""

    columns: list[str] = field(default_factory=list)
    samples: dict[str, list[str]] = field(default_factory=dict)
    suggested_column: str | None = None
    error: str | None = None


_REVIEW_COLUMN_ALIASES = (
    "review",
    "reviews",
    "review text",
    "review body",
    "customer review",
    "customer reviews",
    "customer review text",
    "customer review body",
    "review content",
    "comment",
    "comments",
    "feedback",
    "customer feedback",
    "content",
    "text",
)
_STRONG_REVIEW_ALIASES = set(_REVIEW_COLUMN_ALIASES) - {"content", "text"}
_NON_REVIEW_NAME_TOKENS = {
    "id", "date", "time", "timestamp", "rating", "ratings", "score", "stars",
    "user", "username", "customer name", "name", "product", "product name", "sku",
    "category", "price", "title", "location", "city", "country",
}


def split_labeled_reviews(text: str) -> list[str]:
    """Split only on explicit, numbered Review markers."""
    matches = list(REVIEW_MARKER.finditer(text))
    if not matches:
        return []
    segments = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        review = text[match.end():end].strip()
        if review:
            segments.append(review)
    return segments


def split_blank_line_blocks(text: str) -> list[str]:
    """Split document text only when the user explicitly requests it."""
    return [part.strip() for part in re.split(r"\n\s*\n+", text) if part.strip()]


def _as_seekable_stream(data):
    """Reuse uploaded file buffers; wrap bytes only for existing callers/tests."""
    if hasattr(data, "read") and hasattr(data, "seek"):
        data.seek(0)
        return data
    return BytesIO(data)


def _normalise_column_name(name: object) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(name).strip().casefold()))


def _samples_for_frame(frame: pd.DataFrame, columns: list[str]) -> dict[str, list[str]]:
    samples = {}
    for original, display_name in zip(frame.columns, columns):
        values = []
        for value in frame[original].head(5).tolist():
            if pd.isna(value):
                continue
            text = str(value).strip()
            if text:
                values.append(text[:240])
        samples[display_name] = values
    return samples


def _looks_like_metadata(values: list[str]) -> bool:
    if not values:
        return True
    numeric = sum(bool(re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value.strip())) for value in values)
    date_like = sum(
        bool(re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(?:[ T].*)?", value.strip()))
        for value in values
    )
    identifiers = sum(bool(re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{20,}", value.strip())) for value in values)
    threshold = max(1, int(len(values) * 0.8))
    return max(numeric, date_like, identifiers) >= threshold


def _looks_like_review_text(values: list[str]) -> bool:
    if not values or _looks_like_metadata(values):
        return False
    phrase_count = sum(len(re.findall(r"\b\w+\b", value)) >= 4 for value in values)
    average_length = sum(len(value) for value in values) / len(values)
    return average_length >= 28 and phrase_count / len(values) >= 0.6


def _suggest_review_column(columns: list[str], samples: dict[str, list[str]]) -> str | None:
    normalized = {column: _normalise_column_name(column) for column in columns}
    for alias in _REVIEW_COLUMN_ALIASES:
        matching = [column for column in columns if normalized[column] == alias]
        for column in matching:
            values = samples.get(column, [])
            if _looks_like_metadata(values):
                continue
            if alias in _STRONG_REVIEW_ALIASES or _looks_like_review_text(values):
                return column

    candidates = []
    for column in columns:
        name = normalized[column]
        if name in _NON_REVIEW_NAME_TOKENS or _looks_like_metadata(samples.get(column, [])):
            continue
        values = samples.get(column, [])
        if _looks_like_review_text(values):
            average_length = sum(len(value) for value in values) / len(values)
            candidates.append((average_length, column))
    candidates.sort(reverse=True)
    if not candidates:
        return None
    if len(candidates) == 1 or candidates[0][0] >= candidates[1][0] * 1.25:
        return candidates[0][1]
    return None


def inspect_csv_upload(data, sample_rows: int = 100) -> CSVInspection:
    """Read only a bounded CSV sample to identify headers without loading the file."""
    try:
        frame = pd.read_csv(
            _as_seekable_stream(data),
            nrows=sample_rows,
            dtype=object,
            keep_default_na=False,
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeError, OSError) as error:
        return CSVInspection(error=f"Could not read the CSV preview: {error}")
    columns = [str(column) for column in frame.columns]
    if not columns:
        return CSVInspection(error="This CSV does not contain column headers.")
    samples = _samples_for_frame(frame, columns)
    return CSVInspection(
        columns=columns,
        samples=samples,
        suggested_column=_suggest_review_column(columns, samples),
    )


def _read_csv(
    data,
    filename: str,
    result: ExtractionResult,
    review_column: str | None = None,
    progress_callback: Callable[[str, int], None] | None = None,
) -> None:
    first_review_index = len(result.reviews)
    try:
        if review_column is None:
            inspection = inspect_csv_upload(data)
            review_column = inspection.suggested_column
            if inspection.error:
                result.errors.append(f"{filename}: {inspection.error}")
                return
            if review_column is None:
                result.errors.append(
                    f"{filename}: Could not confidently identify the review text column. "
                    "Choose the column containing the actual customer review text."
                )
                return

        headers = pd.read_csv(_as_seekable_stream(data), nrows=0).columns
        if review_column not in headers:
            result.errors.append(
                f"{filename}: the selected review column '{review_column}' is not in this CSV."
            )
            return
        chunks = pd.read_csv(_as_seekable_stream(data), chunksize=10_000)
        date_column = None
        for chunk in chunks:
            if date_column is None:
                date_column = next(
                    (column for column in chunk.columns if str(column).strip().lower() == "date"),
                    None,
                )
            reviews = chunk[review_column].tolist()
            dates = chunk[date_column].tolist() if date_column is not None else [None] * len(reviews)
            for review_value, date_value in zip(reviews, dates):
                review = "" if pd.isna(review_value) else str(review_value).strip()
                date = None if date_value is None or pd.isna(date_value) else str(date_value).strip()
                result.reviews.append({"review": review, "date": date, "source": filename})
            if progress_callback:
                progress_callback(filename, len(result.reviews) - first_review_index)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeError, OSError) as error:
        del result.reviews[first_review_index:]
        result.errors.append(f"{filename}: could not read this CSV ({error}).")


def _read_pdf(data) -> str:
    from pypdf import PdfReader

    reader = PdfReader(_as_seekable_stream(data), strict=False)
    return "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()


def _read_docx(data) -> str:
    from docx import Document

    document = Document(_as_seekable_stream(data))
    blocks = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))
    return "\n\n".join(blocks).strip()


def _read_text(data) -> str:
    stream = _as_seekable_stream(data)
    decoding_error = None
    for encoding in ("utf-8-sig", "cp1252"):
        stream.seek(0)
        wrapper = TextIOWrapper(stream, encoding=encoding)
        try:
            text = wrapper.read().strip()
        except UnicodeDecodeError as error:
            decoding_error = error
            wrapper.detach()
            continue
        else:
            wrapper.detach()
            return text
    raise ValueError("the text file must use UTF-8 or Windows-1252 encoding") from decoding_error


def _read_image(data) -> str:
    from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

    try:
        image_source = _as_seekable_stream(data)
        image = Image.open(image_source)
        image.verify()
        image_source.seek(0)
        image = Image.open(image_source).convert("RGB")
    except (UnidentifiedImageError, OSError) as error:
        raise ValueError("the image could not be opened") from error

    try:
        import pytesseract
    except ImportError as error:
        raise RuntimeError(
            "OCR support is not installed. Install the packages in requirements.txt."
        ) from error

    _configure_tesseract(pytesseract)
    # Improve small, low-contrast screenshot text without changing the source image.
    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    if min(image.size) < 1200:
        scale = min(2.0, 1200 / min(image.size))
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    image = image.filter(ImageFilter.MedianFilter(size=3))
    try:
        text = pytesseract.image_to_string(
            image, lang="eng", config="--oem 3 --psm 6"
        ).strip()
        if not text:
            raise RuntimeError(
                "No readable text was found. Try a sharper, well-lit screenshot or replace the image."
            )
        return text
    except Exception as error:
        if isinstance(error, RuntimeError) and str(error).startswith("No readable text"):
            raise
        if _is_tesseract_missing(error):
            raise RuntimeError(_tesseract_setup_message()) from error
        raise RuntimeError(
            "OCR could not read this screenshot. Check that it is clear and readable, then try again."
        ) from error


def _tesseract_candidates() -> list[Path]:
    """Return common Windows Tesseract locations, including 32-bit installs."""
    candidates: list[Path] = []
    configured = os.environ.get("REVIEWSENSE_TESSERACT_CMD", "").strip().strip('"')
    if configured:
        candidate = Path(configured).expanduser()
        if candidate.is_dir():
            candidate /= "tesseract.exe"
        candidates.append(candidate)

    for env_name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(env_name)
        if base:
            candidates.append(Path(base) / "Tesseract-OCR" / "tesseract.exe")
    candidates.extend(
        [
            Path("C:/Program Files/Tesseract-OCR/tesseract.exe"),
            Path("C:/Program Files (x86)/Tesseract-OCR/tesseract.exe"),
        ]
    )
    return candidates


def _find_tesseract() -> str | None:
    """Find a configured, standard-location, or PATH Tesseract executable."""
    configured = os.environ.get("REVIEWSENSE_TESSERACT_CMD", "").strip().strip('"')
    if configured:
        configured_path = Path(configured).expanduser()
        if configured_path.is_dir():
            configured_path /= "tesseract.exe"
        if not configured_path.is_file():
            raise RuntimeError(
                "REVIEWSENSE_TESSERACT_CMD points to a file that does not exist. "
                "Set it to the full path of tesseract.exe."
            )
        return str(configured_path)

    for candidate in _tesseract_candidates():
        if candidate.is_file():
            return str(candidate)
    return shutil.which("tesseract") or shutil.which("tesseract.exe")


def _configure_tesseract(pytesseract) -> None:
    """Configure and validate the OCR executable and required English data."""
    executable = _find_tesseract()
    if not executable:
        raise RuntimeError(_tesseract_setup_message())

    pytesseract.pytesseract.tesseract_cmd = executable
    try:
        pytesseract.get_tesseract_version()
    except Exception as error:
        if _is_tesseract_missing(error):
            raise RuntimeError(_tesseract_setup_message()) from error
        raise RuntimeError(
            "Tesseract was found but could not be started. Check the configured executable path and restart ReviewSense AI."
        ) from error

    try:
        available_languages = pytesseract.get_languages(config="")
    except Exception as error:
        if _is_tesseract_missing(error):
            raise RuntimeError(_tesseract_setup_message()) from error
        if _looks_like_missing_language_data(error):
            raise RuntimeError(_english_data_message()) from error
        raise RuntimeError(
            "Tesseract is installed but its language data could not be checked. Verify the tessdata folder and restart ReviewSense AI."
        ) from error

    if "eng" not in available_languages:
        raise RuntimeError(_english_data_message())


def _is_tesseract_missing(error: Exception) -> bool:
    try:
        import pytesseract

        missing_error = getattr(pytesseract, "TesseractNotFoundError", ())
        if missing_error and isinstance(error, missing_error):
            return True
    except ImportError:
        pass
    message = str(error).lower()
    return any(
        marker in message
        for marker in (
            "tesseract is not installed",
            "tesseractnotfounderror",
            "tesseract.exe not found",
            "the system cannot find the file specified",
        )
    )


def _looks_like_missing_language_data(error: Exception) -> bool:
    message = str(error).lower()
    return any(
        marker in message
        for marker in ("failed loading language", "eng.traineddata", "tessdata", "error opening data file")
    )


def _tesseract_setup_message() -> str:
    return (
        "Tesseract OCR could not be found. Install Tesseract OCR, then restart ReviewSense AI. "
        "If it is installed outside the standard Windows locations, set the "
        "REVIEWSENSE_TESSERACT_CMD environment variable to the full path of tesseract.exe."
    )


def _english_data_message() -> str:
    return (
        "Tesseract is installed, but its English language data is missing. "
        "Install eng.traineddata in Tesseract's tessdata folder, or set "
        "TESSDATA_PREFIX to the folder containing the tessdata directory, then restart ReviewSense AI."
    )


def _uploaded_size(data) -> int:
    if hasattr(data, "getbuffer"):
        return data.getbuffer().nbytes
    if hasattr(data, "size"):
        return int(data.size)
    if hasattr(data, "seek") and hasattr(data, "tell"):
        position = data.tell()
        data.seek(0, 2)
        size = data.tell()
        data.seek(position)
        return size
    return len(data)


def extract_uploaded_files(
    files: list[tuple[str, object]],
    csv_review_columns: Mapping[str, str] | None = None,
    progress_callback: Callable[[str, int], None] | None = None,
) -> ExtractionResult:
    """Extract CSV rows, document text, or OCR text without sending files externally."""
    result = ExtractionResult()
    for filename, data in files:
        suffix = Path(filename).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            result.errors.append(f"{filename}: unsupported file type.")
            continue
        size = _uploaded_size(data)
        if size <= 0:
            result.errors.append(f"{filename}: file is empty.")
            continue
        if size > MAX_FILE_BYTES:
            result.errors.append(f"{filename}: exceeds the 500 MB per-file limit.")
            continue

        try:
            if suffix == ".csv":
                selected_column = (csv_review_columns or {}).get(filename)
                _read_csv(data, filename, result, selected_column, progress_callback)
            elif suffix == ".txt":
                text = _read_text(data)
                _add_document_text(text, filename, result)
            elif suffix == ".pdf":
                text = _read_pdf(data)
                _add_document_text(text, filename, result)
            elif suffix == ".docx":
                text = _read_docx(data)
                _add_document_text(text, filename, result)
            else:
                text = _read_image(data)
                if text:
                    result.reviews.append({"review": text, "date": None, "source": filename})
                else:
                    result.warnings.append(f"{filename}: no readable text was found in this image.")
        except Exception as error:
            result.errors.append(f"{filename}: {error}")

    if not result.reviews and not result.document_text and not result.errors:
        result.warnings.append("No review text was found in the selected files.")
    return result


def _add_document_text(text: str, filename: str, result: ExtractionResult) -> None:
    if not text:
        result.warnings.append(
            f"{filename}: no selectable text was extracted. Scanned PDFs need OCR before their text can be used."
        )
        return
    labeled_reviews = split_labeled_reviews(text)
    if labeled_reviews:
        result.reviews.extend(
            {"review": review, "date": None, "source": filename}
            for review in labeled_reviews
        )
        return
    result.document_text = f"{result.document_text}\n\n{text}".strip()
    result.documents.append((filename, text))
    result.warnings.append(
        f"{filename}: no explicit numbered review labels were found. The document is kept as one review by default."
    )


def records_frame(result: ExtractionResult, split_documents: bool = False) -> pd.DataFrame:
    """Build an editable review preview from extracted content."""
    rows = list(result.reviews)
    if result.document_text:
        documents = result.documents or [("Document", result.document_text)]
        for filename, text in documents:
            document_blocks = split_blank_line_blocks(text) if split_documents else [text]
            rows.extend(
                {"review": block, "date": None, "source": filename}
                for block in document_blocks
            )
    return pd.DataFrame(rows, columns=["review", "date", "source"])
