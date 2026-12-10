"""Inspect the IMDB reviews dataset and write a beginner-friendly report.

Run from the project root with the project's Python environment:
    python src/inspect_data.py
"""

from pathlib import Path
import re
import sys

import pandas as pd


# This file lives in <project root>/src, so its parent is the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "IMDB Dataset.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_understanding.md"

HTML_TAG_PATTERN = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
HTML_BREAK_PATTERN = re.compile(r"<\s*br\s*/?\s*>", re.IGNORECASE)


def build_report(data: pd.DataFrame) -> str:
    """Calculate dataset findings and return the complete Markdown report."""
    rows, columns = data.shape
    missing = data.isna().sum()
    reviews = data["review"].fillna("").astype(str)
    review_lengths = reviews.str.len()
    word_lengths = reviews.str.split().str.len()
    empty_reviews = reviews.str.strip().eq("")
    html_reviews = reviews.str.contains(HTML_TAG_PATTERN, na=False)
    break_reviews = reviews.str.contains(HTML_BREAK_PATTERN, na=False)
    duplicate_count = int(data.duplicated().sum())

    sentiment_counts = data["sentiment"].value_counts(dropna=False)
    sentiment_percentages = data["sentiment"].value_counts(
        dropna=False, normalize=True
    ).mul(100)
    present_reviews = data["review"].notna()
    character_lengths = review_lengths[present_reviews]
    word_lengths = word_lengths[present_reviews]

    column_descriptions = {
        "review": "Movie review text.",
        "sentiment": "Review label, expected to be positive or negative.",
    }
    column_lines = [
        f"| `{column}` | {column_descriptions.get(column, 'Dataset field.')} |"
        for column in data.columns
    ]
    distribution_lines = [
        f"| {label} | {count:,} | {sentiment_percentages[label]:.2f}% |"
        for label, count in sentiment_counts.items()
    ]

    def sample_section(sentiment: str) -> str:
        """Return up to three original reviews matching a sentiment label."""
        mask = data["sentiment"].astype("string").str.casefold().eq(sentiment.casefold())
        selected = data.loc[mask, "review"].dropna().head(3)
        if selected.empty:
            return "No non-missing examples found."
        return "\n\n".join(
            f"{index}. {str(review).replace(chr(10), ' ').replace(chr(13), ' ')}"
            for index, review in enumerate(selected, start=1)
        )

    def statistic(series: pd.Series, method: str) -> str:
        """Format a length statistic, or report N/A when no values exist."""
        if series.empty:
            return "N/A"
        value = getattr(series, method)()
        return f"{value:,.2f}" if method in {"mean", "median"} else f"{int(value):,}"

    return f"""# ReviewSense AI — Dataset Understanding

## Project and dataset overview

ReviewSense AI analyzes movie reviews and their sentiment labels. This report was generated from `{DATA_PATH.relative_to(PROJECT_ROOT).as_posix()}` by `src/inspect_data.py`. The source CSV is read for analysis and is not modified.

## Dataset dimensions

- **Rows:** {rows:,}
- **Columns:** {columns:,}

## Column descriptions

| Column | Description |
|---|---|
{chr(10).join(column_lines)}

## Data quality findings

- **Data types:** {', '.join(f'`{column}`: `{dtype}`' for column, dtype in data.dtypes.items())}
- **Empty or whitespace-only reviews:** {int(empty_reviews.sum()):,} (null review cells are counted as empty here)
- **Rows with at least one missing value:** {int(data.isna().any(axis=1).sum()):,}

## Missing value analysis

| Column | Missing values |
|---|---:|
{chr(10).join(f'| `{column}` | {int(count):,} |' for column, count in missing.items())}

## Duplicate analysis

There are **{duplicate_count:,} exact duplicate rows** (all columns match). Duplicate rows were counted and left in the source data.

## Sentiment distribution

| Sentiment | Count | Percentage |
|---|---:|---:|
{chr(10).join(distribution_lines)}

Percentages use all dataset rows as the denominator, including rows with a missing sentiment value if present.

## Review length analysis

Lengths are calculated from non-missing review cells; whitespace is preserved and words are counted by splitting on whitespace. Empty but non-null reviews are included.

| Measure | Characters | Words |
|---|---:|---:|
| Minimum | {statistic(character_lengths, 'min')} | {statistic(word_lengths, 'min')} |
| Maximum | {statistic(character_lengths, 'max')} | {statistic(word_lengths, 'max')} |
| Average | {statistic(character_lengths, 'mean')} | {statistic(word_lengths, 'mean')} |
| Median | — | {statistic(word_lengths, 'median')} |

## HTML tag findings

- Reviews containing an HTML tag: **{int(html_reviews.sum()):,}**
- Reviews containing an HTML break tag (`<br>`, `<br/>`, or spacing/case variants): **{int(break_reviews.sum()):,}**

## Sample review examples

### Positive reviews

{sample_section('positive')}

### Negative reviews

{sample_section('negative')}

## Initial observations and potential preprocessing requirements

- Review text can contain markup; consider removing or converting HTML tags during a later preprocessing stage.
- Check the reported missing and empty review counts before deciding how to handle incomplete records.
- Exact duplicates are reported for awareness and have not been removed.
- Review lengths vary; later analysis may benefit from examining unusually short or long reviews.
- Sentiment labels should be checked for spelling, capitalization, and unexpected values before modeling.

No text preprocessing or model training is performed by this inspection script.
"""


def main() -> int:
    """Load the CSV, print the requested inspection, and save the report."""
    if not DATA_PATH.is_file():
        print(
            f"Error: dataset file was not found at {DATA_PATH}. "
            "Check that the CSV is present at data/raw/IMDB Dataset.csv.",
            file=sys.stderr,
        )
        return 1

    try:
        data = pd.read_csv(DATA_PATH)
    except (OSError, pd.errors.ParserError, UnicodeError) as error:
        print(f"Error: could not read dataset file {DATA_PATH}: {error}", file=sys.stderr)
        return 1

    required_columns = {"review", "sentiment"}
    missing_columns = required_columns.difference(data.columns)
    if missing_columns:
        names = ", ".join(sorted(missing_columns))
        print(f"Error: dataset is missing required column(s): {names}", file=sys.stderr)
        return 1

    report = build_report(data)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")

    print(f"Dataset shape: {data.shape} (rows, columns)")
    print(f"Column names: {list(data.columns)}")
    print("Data types:")
    print(data.dtypes.to_string())
    print("\nFirst five records:")
    print(data.head().to_string(index=False))
    print("\nMissing values per column:")
    print(data.isna().sum().to_string())
    print(f"\nTotal exact duplicate rows: {int(data.duplicated().sum()):,}")
    print("\nSentiment distribution (counts and percentages):")
    counts = data["sentiment"].value_counts(dropna=False)
    percentages = data["sentiment"].value_counts(dropna=False, normalize=True).mul(100)
    for label, count in counts.items():
        print(f"  {label}: {count:,} ({percentages[label]:.2f}%)")

    reviews = data["review"].fillna("").astype(str)
    present_reviews = data["review"].notna()
    lengths = reviews.str.len()[present_reviews]
    words = reviews.str.split().str.len()[present_reviews]
    print("\nReview length statistics (non-missing reviews):")
    if lengths.empty:
        print("  No non-missing reviews to measure.")
    else:
        print(f"  Minimum characters: {int(lengths.min()):,}")
        print(f"  Maximum characters: {int(lengths.max()):,}")
        print(f"  Average characters: {lengths.mean():,.2f}")
        print(f"  Minimum words: {int(words.min()):,}")
        print(f"  Maximum words: {int(words.max()):,}")
        print(f"  Average words: {words.mean():,.2f}")
        print(f"  Median words: {words.median():,.2f}")
    print(f"\nReviews containing HTML tags: {int(reviews.str.contains(HTML_TAG_PATTERN).sum()):,}")
    print(f"Reviews containing HTML break tags: {int(reviews.str.contains(HTML_BREAK_PATTERN).sum()):,}")
    print(f"Empty or whitespace-only reviews: {int(reviews.str.strip().eq('').sum()):,}")
    print("\nThree example positive reviews:")
    print(report.split("### Positive reviews\n\n", 1)[1].split("\n\n### Negative reviews", 1)[0])
    print("\nThree example negative reviews:")
    print(report.split("### Negative reviews\n\n", 1)[1].split("\n\n## Initial observations", 1)[0])
    print(f"\nReport written to: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
