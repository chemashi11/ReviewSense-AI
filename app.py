"""ReviewSense AI Streamlit entry point and prediction services."""

from pathlib import Path
import importlib

import joblib
import pandas as pd
import streamlit as st

import src.dashboard_ui as dashboard_ui

# Streamlit reruns apps in a long-lived process. Refresh the dashboard module
# if a previously loaded copy is missing a page added on disk.
_REQUIRED_DASHBOARD_EXPORTS = (
    "apply_styles",
    "render_batch_analysis",
    "render_home",
    "render_review_history",
    "render_sidebar",
    "render_single_review",
    "render_topbar",
)
if any(not callable(getattr(dashboard_ui, name, None)) for name in _REQUIRED_DASHBOARD_EXPORTS):
    dashboard_ui = importlib.reload(dashboard_ui)
from src.file_extraction import extract_uploaded_files
from src.preprocess import clean_review


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_ROOT / "models" / "logistic_regression_model.joblib"
VECTORIZER_PATH = PROJECT_ROOT / "models" / "tfidf_vectorizer.joblib"


@st.cache_resource
def load_artifacts():
    """Load the saved model and fitted vectorizer once per app process."""
    missing_files = [path for path in (MODEL_PATH, VECTORIZER_PATH) if not path.is_file()]
    if missing_files:
        missing = "\n".join(f"- {path}" for path in missing_files)
        raise FileNotFoundError(f"Required model file(s) are missing:\n{missing}")
    return joblib.load(MODEL_PATH), joblib.load(VECTORIZER_PATH)


def predict_cleaned_reviews(cleaned_reviews, model, vectorizer):
    """Run shared inference on reviews already cleaned by clean_review()."""
    if not cleaned_reviews:
        return []

    features = vectorizer.transform(cleaned_reviews)
    predictions = model.predict(features)
    probabilities = None
    class_positions = {}
    if callable(getattr(model, "predict_proba", None)):
        probabilities = model.predict_proba(features)
        classes = [str(label).strip().lower() for label in model.classes_]
        class_positions = {label: index for index, label in enumerate(classes)}

    prediction_results = []
    for index, prediction in enumerate(predictions):
        result = {
            "sentiment": str(prediction).strip().lower(),
            "confidence": None,
            "positive_probability": None,
            "negative_probability": None,
        }
        if probabilities is not None:
            probability_row = probabilities[index]
            result["confidence"] = float(max(probability_row))
            for label in ("positive", "negative"):
                if label in class_positions:
                    result[f"{label}_probability"] = float(
                        probability_row[class_positions[label]]
                    )
        prediction_results.append(result)
    return prediction_results


def predict_single_review(review_text: str, model, vectorizer) -> dict:
    """Clean and predict one review with the existing training cleaner."""
    if not review_text.strip():
        raise ValueError("Add review text to run an analysis.")
    cleaned_review, _ = clean_review(review_text)
    if not cleaned_review:
        raise ValueError("No review text remains after cleaning. Please enter a readable review.")
    return predict_cleaned_reviews([cleaned_review], model, vectorizer)[0]


@st.cache_data(show_spinner="Analyzing uploaded reviews…")
def analyze_review_records(records: list[dict]) -> tuple[pd.DataFrame, int, int]:
    """Predict extracted review records while retaining optional dates and source names."""
    if not records:
        raise ValueError("No review rows were found in the selected files.")

    model, vectorizer = load_artifacts()
    results = []
    cleaned_reviews = []
    prediction_indices = []

    for record in records:
        original_review = record.get("review")
        date_value = record.get("date")
        parsed_date = (
            pd.to_datetime(date_value, errors="coerce", utc=True)
            if date_value is not None and not pd.isna(date_value)
            else pd.NaT
        )
        source_value = record.get("source")
        source_name = (
            "Uploaded file"
            if source_value is None or pd.isna(source_value)
            else str(source_value)
        )
        row = {
            "Original review": original_review,
            "Predicted sentiment": None,
            "Prediction confidence": None,
            "Positive probability": None,
            "Negative probability": None,
            "Status": "Skipped: missing or blank review",
            "Date": parsed_date,
            "Source": source_name,
        }
        if original_review is None or pd.isna(original_review) or not str(original_review).strip():
            results.append(row)
            continue

        cleaned_review, _ = clean_review(str(original_review))
        if not cleaned_review:
            row["Status"] = "Unable to predict: review is empty after cleaning"
            results.append(row)
            continue

        row["Status"] = "Analyzed"
        results.append(row)
        prediction_indices.append(len(results) - 1)
        cleaned_reviews.append(cleaned_review)

    predictions = predict_cleaned_reviews(cleaned_reviews, model, vectorizer)
    for result_index, prediction in zip(prediction_indices, predictions):
        row = results[result_index]
        row["Predicted sentiment"] = prediction["sentiment"].title()
        row["Prediction confidence"] = prediction["confidence"]
        row["Positive probability"] = prediction["positive_probability"]
        row["Negative probability"] = prediction["negative_probability"]
        if prediction["confidence"] is None:
            row["Status"] = "Analyzed; confidence unavailable"

    result_frame = pd.DataFrame(results)
    successful_count = sum(row["Predicted sentiment"] is not None for row in results)
    skipped_count = len(results) - successful_count
    return result_frame, successful_count, skipped_count


def analyze_csv(file_content: bytes, review_column: str | None = None) -> tuple[pd.DataFrame, int, int]:
    """Use the shared CSV extractor, optional review-column choice, and inference path."""
    options = {"CSV upload.csv": review_column} if review_column else None
    extraction = extract_uploaded_files(
        [("CSV upload.csv", file_content)],
        csv_review_columns=options,
    )
    if extraction.errors:
        raise ValueError(" ".join(extraction.errors))
    if not extraction.reviews:
        raise ValueError("The CSV did not contain readable review rows.")
    return analyze_review_records(extraction.reviews)

st.set_page_config(
    page_title="ReviewSense AI | Review History",
    page_icon="R",
    layout="wide",
    initial_sidebar_state="expanded",
)

dashboard_ui.apply_styles()

try:
    model, vectorizer = load_artifacts()
except FileNotFoundError as error:
    st.error("Review analysis is not ready. The required analysis files are missing.")
    st.stop()
except (OSError, ValueError, EOFError) as error:
    st.error("Review analysis could not be started. Please check the saved analysis files.")
    st.stop()

active_page = dashboard_ui.render_sidebar()
page_titles = {
    "home": "Home",
    "analyze": "Analyze Review",
    "history": "Review History",
}
dashboard_ui.render_topbar(page_titles[active_page])

if active_page == "home":
    dashboard_ui.render_home()
elif active_page == "analyze":
    dashboard_ui.render_single_review(
        lambda review: predict_single_review(review, model, vectorizer),
        extract_uploaded_files,
    )
    dashboard_ui.render_batch_analysis(analyze_review_records, extract_uploaded_files)
elif active_page == "history":
    dashboard_ui.render_review_history()
