"""Clean the IMDB reviews dataset and document the preprocessing results.

Run from the project root with the project's Python environment:
    python src/preprocess.py
"""

from html import unescape
from hashlib import sha256
from pathlib import Path
import re
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = PROJECT_ROOT / "data" / "raw" / "IMDB Dataset.csv"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "reviews_cleaned.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "preprocessing_report.md"

REQUIRED_COLUMNS = {"review", "sentiment"}
VALID_SENTIMENTS = {"positive", "negative"}
HTML_TAG_PATTERN = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
WHITESPACE_PATTERN = re.compile(r"\s+")


def file_sha256(path: Path) -> str:
    """Return a SHA-256 fingerprint without loading the whole file at once."""
    digest = sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def remove_html_tags(review: str) -> tuple[str, int]:
    """Remove HTML tags and return the cleaned text and number of tags found."""
    matches = HTML_TAG_PATTERN.findall(review)
    return HTML_TAG_PATTERN.sub(" ", review), len(matches)


def clean_review(review: str) -> tuple[str, int]:
    """Decode entities, strip tags, lowercase text, and normalize whitespace."""
    decoded_review = unescape(review)
    tag_free_review, removed_tag_count = remove_html_tags(decoded_review)
    lowercase_review = tag_free_review.lower()
    normalized_review = WHITESPACE_PATTERN.sub(" ", lowercase_review).strip()
    return normalized_review, removed_tag_count


def validate_and_remove_invalid_rows(data: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Drop rows with missing/blank reviews or missing/invalid sentiment labels."""
    review_text = data["review"].astype("string")
    sentiment_text = data["sentiment"].astype("string").str.strip().str.lower()

    missing_review = review_text.isna() | review_text.str.strip().eq("").fillna(False)
    missing_sentiment = (
        sentiment_text.isna() | sentiment_text.eq("").fillna(False)
    )
    invalid_sentiment = (
        sentiment_text.notna()
        & sentiment_text.ne("").fillna(False)
        & ~sentiment_text.isin(VALID_SENTIMENTS)
    )
    invalid_records = missing_review | missing_sentiment | invalid_sentiment
    handled_count = int(invalid_records.sum())

    valid_data = data.loc[~invalid_records].copy()
    # Standardize the two accepted labels after checking them, for consistent output.
    valid_data["sentiment"] = sentiment_text.loc[~invalid_records]
    return valid_data, handled_count


def markdown_text(value: str) -> str:
    """Format a text excerpt safely for a Markdown table."""
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def make_excerpt(value: str, limit: int = 400) -> str:
    """Keep the report examples readable while retaining their original wording."""
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "…"


def build_report(
    original_row_count: int,
    duplicate_rows_removed: int,
    normalization_duplicate_rows_removed: int,
    invalid_rows_handled: int,
    html_tags_removed: int,
    cleaned_data: pd.DataFrame,
    examples: list[tuple[str, str]],
    source_unchanged: bool,
) -> str:
    """Create a Markdown report using values calculated from this run."""
    sentiment_counts = cleaned_data["sentiment"].value_counts().reindex(
        ["positive", "negative"], fill_value=0
    )
    sentiment_lines = [
        f"| {label} | {count:,} | {count / len(cleaned_data) * 100:.2f}% |"
        if len(cleaned_data)
        else f"| {label} | 0 | 0.00% |"
        for label, count in sentiment_counts.items()
    ]
    example_lines = []
    for number, (raw_review, cleaned_review) in enumerate(examples, start=1):
        example_lines.append(
            f"### Example {number}\n\n"
            f"- **Raw:** {markdown_text(make_excerpt(raw_review))}\n"
            f"- **Cleaned:** {markdown_text(make_excerpt(cleaned_review))}"
        )
    if not example_lines:
        example_lines.append("No valid review examples remained after validation.")

    return f"""# ReviewSense AI — Preprocessing Report

## Processing summary

- **Input dataset:** `{INPUT_PATH.relative_to(PROJECT_ROOT).as_posix()}`
- **Original dataset row count:** {original_row_count:,}
- **Exact duplicate rows removed before normalization** (matching both `review` and `sentiment`): {duplicate_rows_removed:,}
- **Additional duplicate rows removed after normalization:** {normalization_duplicate_rows_removed:,}
- **Total duplicate rows removed:** {duplicate_rows_removed + normalization_duplicate_rows_removed:,}
- **Missing or invalid records handled:** {invalid_rows_handled:,} (dropped because a review was missing/blank or its sentiment was missing/invalid)
- **Rows after cleaning:** {len(cleaned_data):,}
- **Final dataset dimensions:** {len(cleaned_data):,} rows × {len(cleaned_data.columns):,} columns
- **HTML tags removed:** {html_tags_removed:,} tag occurrences from rows retained for cleaning

## Text normalization

For retained reviews, HTML entities were decoded to their readable characters, HTML tags were removed, text was converted to lowercase, and repeated whitespace was collapsed to single spaces. Important negation terms such as `not`, `never`, and `no` are preserved. Stopwords are not removed, and no stemming or lemmatization is applied.

## Raw and cleaned examples

{chr(10).join(example_lines)}

Examples show the first valid, deduplicated reviews selected from the source. Long examples are shortened for readability.

## Final sentiment distribution

| Sentiment | Count | Percentage |
|---|---:|---:|
{chr(10).join(sentiment_lines)}

## Output and source file

- **Cleaned dataset:** `{OUTPUT_PATH.relative_to(PROJECT_ROOT).as_posix()}`
- **Original CSV modified:** {'No' if source_unchanged else 'Yes — source fingerprints differ'}
- **Original file fingerprint unchanged:** {'Yes' if source_unchanged else 'No'}

The original CSV was read as input and was not written by this script.
"""


def preprocess_data(data: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int], list[tuple[str, str]]]:
    """Apply validation, duplicate removal, and text cleaning to the dataset."""
    original_rows = len(data)

    # Count and remove exact review/sentiment duplicates before other filtering.
    duplicate_mask = data.duplicated(subset=["review", "sentiment"], keep="first")
    duplicate_rows_removed = int(duplicate_mask.sum())
    data = data.loc[~duplicate_mask].copy()

    data, invalid_rows_handled = validate_and_remove_invalid_rows(data)

    # Keep a few raw/cleaned pairs for the report, chosen from the retained data.
    examples: list[tuple[str, str]] = []
    cleaned_reviews: list[str] = []
    html_tags_removed = 0
    for raw_review in data["review"].astype(str):
        cleaned_review, tag_count = clean_review(raw_review)
        cleaned_reviews.append(cleaned_review)
        html_tags_removed += tag_count
        if len(examples) < 3:
            examples.append((raw_review, cleaned_review))

    data["review"] = cleaned_reviews

    # A review made empty by tag removal cannot be used, so remove and count it.
    empty_after_cleaning = data["review"].str.strip().eq("")
    invalid_rows_handled += int(empty_after_cleaning.sum())
    data = data.loc[~empty_after_cleaning].copy()

    # Normalization can make previously different source reviews identical.
    normalized_duplicate_mask = data.duplicated(
        subset=["review", "sentiment"], keep="first"
    )
    normalization_duplicate_rows_removed = int(normalized_duplicate_mask.sum())
    data = data.loc[~normalized_duplicate_mask].copy()

    counts = {
        "original_rows": original_rows,
        "duplicate_rows_removed": duplicate_rows_removed,
        "normalization_duplicate_rows_removed": normalization_duplicate_rows_removed,
        "invalid_rows_handled": invalid_rows_handled,
        "html_tags_removed": html_tags_removed,
    }
    return data.reset_index(drop=True), counts, examples


def main() -> int:
    """Load, validate, clean, save the dataset, and write its report."""
    if not INPUT_PATH.is_file():
        print(
            f"Error: input dataset was not found at {INPUT_PATH}. "
            "Check that data/raw/IMDB Dataset.csv exists.",
            file=sys.stderr,
        )
        return 1

    source_hash_before = file_sha256(INPUT_PATH)
    try:
        original_data = pd.read_csv(INPUT_PATH)
    except (OSError, pd.errors.ParserError, UnicodeError) as error:
        print(f"Error: could not read input dataset {INPUT_PATH}: {error}", file=sys.stderr)
        return 1

    missing_columns = REQUIRED_COLUMNS.difference(original_data.columns)
    if missing_columns:
        names = ", ".join(sorted(missing_columns))
        print(f"Error: input dataset is missing required column(s): {names}", file=sys.stderr)
        return 1

    source_rows = len(original_data)
    cleaned_data, counts, examples = preprocess_data(original_data)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned_data.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")

    source_hash_after = file_sha256(INPUT_PATH)
    source_unchanged = source_hash_before == source_hash_after
    report = build_report(
        original_row_count=counts["original_rows"],
        duplicate_rows_removed=counts["duplicate_rows_removed"],
        normalization_duplicate_rows_removed=counts[
            "normalization_duplicate_rows_removed"
        ],
        invalid_rows_handled=counts["invalid_rows_handled"],
        html_tags_removed=counts["html_tags_removed"],
        cleaned_data=cleaned_data,
        examples=examples,
        source_unchanged=source_unchanged,
    )
    REPORT_PATH.write_text(report, encoding="utf-8")

    print(f"Original rows: {source_rows:,}")
    total_duplicates_removed = (
        counts["duplicate_rows_removed"]
        + counts["normalization_duplicate_rows_removed"]
    )
    print(
        f"Duplicate rows removed: {total_duplicates_removed:,} "
        f"({counts['duplicate_rows_removed']:,} original, "
        f"{counts['normalization_duplicate_rows_removed']:,} after normalization)"
    )
    print(f"Missing or invalid records handled: {counts['invalid_rows_handled']:,}")
    print(f"HTML tags removed: {counts['html_tags_removed']:,}")
    print(f"Cleaned dataset shape: {cleaned_data.shape}")
    print(f"Cleaned CSV saved to: {OUTPUT_PATH}")
    print(f"Preprocessing report saved to: {REPORT_PATH}")
    if not source_unchanged:
        print("Error: input dataset fingerprint changed during preprocessing.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
