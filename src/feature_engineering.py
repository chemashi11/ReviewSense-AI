"""Split cleaned reviews and create training-only TF-IDF features.

Run from the project root with the project's Python environment:
    python src/feature_engineering.py
"""

from pathlib import Path
import sys

import joblib
import pandas as pd
from scipy.sparse import csr_matrix, save_npz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "reviews_cleaned.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "models"
REPORT_PATH = PROJECT_ROOT / "reports" / "feature_engineering_report.md"

REQUIRED_COLUMNS = {"review", "sentiment"}
RANDOM_STATE = 42
TEST_SIZE = 0.20
MAX_FEATURES = 50_000
MIN_DOCUMENT_FREQUENCY = 2
NGRAM_RANGE = (1, 2)


def load_cleaned_data(path: Path) -> pd.DataFrame:
    """Load the cleaned data and validate its columns and values."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Cleaned dataset was not found at {path}. Run src/preprocess.py first."
        )

    try:
        data = pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeError) as error:
        raise ValueError(f"Could not read cleaned dataset {path}: {error}") from error

    missing_columns = REQUIRED_COLUMNS.difference(data.columns)
    if missing_columns:
        names = ", ".join(sorted(missing_columns))
        raise ValueError(f"Cleaned dataset is missing required column(s): {names}")

    if data.empty:
        raise ValueError("Cleaned dataset contains no rows to vectorize.")
    if data["review"].isna().any() or data["review"].astype(str).str.strip().eq("").any():
        raise ValueError("Cleaned dataset contains missing or empty reviews.")
    if data["sentiment"].isna().any():
        raise ValueError("Cleaned dataset contains missing sentiment labels.")

    data = data[["review", "sentiment"]].copy()
    data["review"] = data["review"].astype(str)
    data["sentiment"] = data["sentiment"].astype(str)
    return data


def split_data(data: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Create a reproducible, stratified 80/20 train/test split."""
    X = data["review"]
    y = data["sentiment"]
    return train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )


def vectorize_reviews(
    training_reviews: pd.Series, testing_reviews: pd.Series
) -> tuple[TfidfVectorizer, csr_matrix, csr_matrix]:
    """Fit TF-IDF on training reviews only and transform both splits."""
    vectorizer = TfidfVectorizer(
        ngram_range=NGRAM_RANGE,
        max_features=MAX_FEATURES,
        min_df=MIN_DOCUMENT_FREQUENCY,
    )
    # Fitting on the training set only prevents test text from shaping the vocabulary.
    training_matrix = vectorizer.fit_transform(training_reviews)
    testing_matrix = vectorizer.transform(testing_reviews)
    return vectorizer, training_matrix, testing_matrix


def sentiment_distribution(labels: pd.Series) -> str:
    """Format counts and percentages for a set of labels."""
    counts = labels.value_counts(dropna=False)
    total = len(labels)
    return "\n".join(
        f"| {label} | {count:,} | {count / total * 100:.2f}% |"
        for label, count in counts.items()
    )


def build_report(
    dataset_size: int,
    training_labels: pd.Series,
    testing_labels: pd.Series,
    vectorizer: TfidfVectorizer,
    training_matrix: csr_matrix,
    testing_matrix: csr_matrix,
) -> str:
    """Create the feature engineering report from this run's values."""
    vocabulary_terms = vectorizer.get_feature_names_out()
    example_terms = ", ".join(f"`{term}`" for term in vocabulary_terms[:10])
    if not example_terms:
        example_terms = "No terms were learned."

    return f"""# ReviewSense AI — Feature Engineering Report

## Dataset and split sizes

- **Original cleaned dataset size:** {dataset_size:,} rows
- **Training rows:** {len(training_labels):,}
- **Testing rows:** {len(testing_labels):,}
- **Split:** {1 - TEST_SIZE:.0%} training / {TEST_SIZE:.0%} testing
- **Random state:** {RANDOM_STATE}

## Sentiment distribution

### Training set

| Sentiment | Count | Percentage |
|---|---:|---:|
{sentiment_distribution(training_labels)}

### Testing set

| Sentiment | Count | Percentage |
|---|---:|---:|
{sentiment_distribution(testing_labels)}

## TF-IDF configuration and results

- **Vectorizer:** `TfidfVectorizer`
- **N-gram range:** `{NGRAM_RANGE}` (unigrams and bigrams)
- **Maximum features:** {MAX_FEATURES:,}
- **Minimum document frequency:** {MIN_DOCUMENT_FREQUENCY}
- **Vocabulary size:** {len(vocabulary_terms):,}
- **Training matrix shape:** `{training_matrix.shape}`
- **Testing matrix shape:** `{testing_matrix.shape}`
- **Example vocabulary terms:** {example_terms}

## Leakage prevention

The data was split before vectorization. The TF-IDF vectorizer was fitted only on the training reviews with `fit_transform()`. The testing reviews were handled with `transform()` using that already-fitted vectorizer. This keeps information from the held-out test reviews from influencing which terms enter the vocabulary or the learned inverse document frequencies, so evaluation can better represent performance on unseen data.

## Generated files

- Training features: `data/processed/X_train_tfidf.npz`
- Testing features: `data/processed/X_test_tfidf.npz`
- Training labels: `data/processed/y_train.csv`
- Testing labels: `data/processed/y_test.csv`
- Fitted vectorizer: `models/tfidf_vectorizer.joblib`
"""


def save_outputs(
    vectorizer: TfidfVectorizer,
    training_matrix: csr_matrix,
    testing_matrix: csr_matrix,
    training_labels: pd.Series,
    testing_labels: pd.Series,
) -> None:
    """Write the fitted vectorizer, compressed sparse matrices, and labels."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    save_npz(PROCESSED_DIR / "X_train_tfidf.npz", training_matrix, compressed=True)
    save_npz(PROCESSED_DIR / "X_test_tfidf.npz", testing_matrix, compressed=True)
    training_labels.rename("sentiment").to_csv(
        PROCESSED_DIR / "y_train.csv", index=False
    )
    testing_labels.rename("sentiment").to_csv(
        PROCESSED_DIR / "y_test.csv", index=False
    )
    joblib.dump(vectorizer, MODEL_DIR / "tfidf_vectorizer.joblib")


def main() -> int:
    """Run feature engineering and save the report and all artifacts."""
    try:
        data = load_cleaned_data(INPUT_PATH)
        training_reviews, testing_reviews, training_labels, testing_labels = split_data(data)
        vectorizer, training_matrix, testing_matrix = vectorize_reviews(
            training_reviews, testing_reviews
        )
        save_outputs(
            vectorizer,
            training_matrix,
            testing_matrix,
            training_labels,
            testing_labels,
        )
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        report = build_report(
            dataset_size=len(data),
            training_labels=training_labels,
            testing_labels=testing_labels,
            vectorizer=vectorizer,
            training_matrix=training_matrix,
            testing_matrix=testing_matrix,
        )
        REPORT_PATH.write_text(report, encoding="utf-8")
    except (FileNotFoundError, ValueError) as error:
        # This also covers scikit-learn errors, such as an empty vocabulary.
        print(f"Error: feature engineering could not be completed: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error: could not save feature engineering outputs: {error}", file=sys.stderr)
        return 1

    print(f"Cleaned dataset rows: {len(data):,}")
    print(f"Training rows: {len(training_labels):,}")
    print(f"Testing rows: {len(testing_labels):,}")
    print(f"TF-IDF vocabulary size: {len(vectorizer.vocabulary_):,}")
    print(f"Training matrix shape: {training_matrix.shape}")
    print(f"Testing matrix shape: {testing_matrix.shape}")
    print(f"Report saved to: {REPORT_PATH}")
    print("Feature matrices, label files, and fitted vectorizer were saved successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
