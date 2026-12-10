"""Streamlit interface for single-review sentiment analysis."""

from pathlib import Path

import joblib
import streamlit as st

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


st.set_page_config(
    page_title="ReviewSense AI | Review Insight Analyzer",
    page_icon="💬",
    layout="centered",
)

st.title("ReviewSense AI")
st.subheader("Review Insight Analyzer")
st.write("Analyze customer reviews and understand sentiment using machine learning.")

try:
    model, vectorizer = load_artifacts()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()
except (OSError, ValueError, EOFError) as error:
    st.error(f"Could not load the saved model or TF-IDF vectorizer: {error}")
    st.stop()

st.divider()
st.header("Analyze a review")
review = st.text_area(
    "Customer review",
    placeholder="Paste a customer review here…",
    height=180,
    help="The review is cleaned using the same preprocessing used during model training.",
)

if st.button("Analyze Review", type="primary", use_container_width=True):
    if not review.strip():
        st.warning("Enter a review before selecting Analyze Review.")
    else:
        cleaned_review, _ = clean_review(review)
        if not cleaned_review:
            st.warning("No review text remains after cleaning. Please enter a readable review.")
        else:
            try:
                features = vectorizer.transform([cleaned_review])
                prediction = str(model.predict(features)[0]).strip().lower()
                probabilities = None
                if callable(getattr(model, "predict_proba", None)):
                    probabilities = model.predict_proba(features)[0]
            except (ValueError, AttributeError) as error:
                st.error(f"Could not analyze this review: {error}")
                st.stop()

            if prediction == "positive":
                st.success("### ✅ Positive sentiment")
            elif prediction == "negative":
                st.error("### ⚠️ Negative sentiment")
            else:
                st.info(f"### Predicted sentiment: {prediction.title()}")

            if probabilities is not None:
                classes = [str(label).strip().lower() for label in model.classes_]
                probability_by_class = dict(zip(classes, probabilities))
                confidence = float(max(probabilities))
                st.metric("Prediction confidence", f"{confidence:.1%}")

                if "positive" in probability_by_class and "negative" in probability_by_class:
                    positive_probability = float(probability_by_class["positive"])
                    negative_probability = float(probability_by_class["negative"])
                    positive_col, negative_col = st.columns(2)
                    positive_col.metric("Positive probability", f"{positive_probability:.1%}")
                    negative_col.metric("Negative probability", f"{negative_probability:.1%}")
                else:
                    st.caption("Class probabilities are available, but the saved model uses unexpected class labels.")
            else:
                st.caption("Confidence scores are unavailable for this saved model.")
