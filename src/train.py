"""Train a Logistic Regression sentiment model from Stage 4 features.

Run from the project root with the project's Python environment:
    python src/train.py
"""

from pathlib import Path
import sys

import joblib
import pandas as pd
from scipy.sparse import load_npz
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "models"
TRAIN_FEATURES_PATH = PROCESSED_DIR / "X_train_tfidf.npz"
TRAIN_LABELS_PATH = PROCESSED_DIR / "y_train.csv"
MODEL_PATH = MODEL_DIR / "logistic_regression_model.joblib"
REPORT_PATH = PROJECT_ROOT / "reports" / "model_training_report.md"

MAX_ITERATIONS = 1000
RANDOM_STATE = 42


def load_training_data() -> tuple[object, pd.Series]:
    """Load only training features and labels, then check their dimensions."""
    for path in (TRAIN_FEATURES_PATH, TRAIN_LABELS_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Required training file was not found: {path}")

    try:
        training_features = load_npz(TRAIN_FEATURES_PATH)
        labels_frame = pd.read_csv(TRAIN_LABELS_PATH)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        raise ValueError(f"Could not load training inputs: {error}") from error

    if "sentiment" not in labels_frame.columns:
        raise ValueError("Training labels file must contain a 'sentiment' column.")
    if training_features.shape[0] != len(labels_frame):
        raise ValueError(
            "Training feature rows and training labels do not match: "
            f"{training_features.shape[0]} rows versus {len(labels_frame)} labels."
        )
    if training_features.shape[1] == 0:
        raise ValueError("Training feature matrix has no features.")

    training_labels = labels_frame["sentiment"]
    if training_labels.isna().any():
        raise ValueError("Training labels contain missing values.")
    if training_labels.nunique() < 2:
        raise ValueError("Training data must contain at least two sentiment classes.")

    return training_features, training_labels


def create_model() -> LogisticRegression:
    """Create the requested Logistic Regression classifier."""
    return LogisticRegression(
        max_iter=MAX_ITERATIONS,
        class_weight=None,
        random_state=RANDOM_STATE,
    )


def build_report(
    model: LogisticRegression,
    training_features: object,
    training_labels: pd.Series,
    training_accuracy: float,
) -> str:
    """Build a report that clearly labels accuracy as a training metric."""
    parameters = model.get_params()
    parameter_lines = "\n".join(
        f"| `{name}` | `{parameters[name]}` |"
        for name in sorted(parameters)
    )

    return f"""# ReviewSense AI - Model Training Report

## Algorithm

Logistic Regression is a supervised linear classification algorithm. It learns weights for the TF-IDF features and uses them to estimate the sentiment class for each review.

## Training data

- **Training dataset size:** {training_features.shape[0]:,} rows
- **Number of features:** {training_features.shape[1]:,}
- **Labels used:** {', '.join(sorted(training_labels.astype(str).unique()))}

## Installed model parameters

The table below is generated from `model.get_params()` on the saved model.

| Parameter | Value |
|---|---|
{parameter_lines}

## Training result

- **Training execution status:** Completed successfully
- **Training accuracy:** {training_accuracy:.4f} ({training_accuracy:.2%})
- **Accuracy note:** This is measured on the training data. It is not final performance on held-out test data.
- **Testing data used for fitting or tuning:** No
- **Model save location:** `{MODEL_PATH.relative_to(PROJECT_ROOT).as_posix()}`

The model was fitted using only `X_train_tfidf.npz` and `y_train.csv`. Testing data was not loaded or used for fitting, tuning, or reporting accuracy.
"""


def main() -> int:
    """Fit the model, save it without overwriting, and write its report."""
    if MODEL_PATH.exists():
        print(
            f"Error: model already exists at {MODEL_PATH}; refusing to overwrite it.",
            file=sys.stderr,
        )
        return 1

    try:
        training_features, training_labels = load_training_data()
        model = create_model()
        # The model sees only the training matrix and matching training labels.
        model.fit(training_features, training_labels)
        training_predictions = model.predict(training_features)
        training_accuracy = accuracy_score(training_labels, training_predictions)

        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        # Exclusive file creation is a second guard against accidentally replacing a model.
        with MODEL_PATH.open("xb") as model_file:
            joblib.dump(model, model_file)

        report = build_report(
            model=model,
            training_features=training_features,
            training_labels=training_labels,
            training_accuracy=training_accuracy,
        )
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report, encoding="utf-8")
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: model training could not be completed: {error}", file=sys.stderr)
        return 1
    except FileExistsError:
        print(
            f"Error: model already exists at {MODEL_PATH}; refusing to overwrite it.",
            file=sys.stderr,
        )
        return 1
    except OSError as error:
        print(f"Error: could not save the model or report: {error}", file=sys.stderr)
        return 1

    print("Training status: completed successfully")
    print(f"Training rows: {training_features.shape[0]:,}")
    print(f"Number of features: {training_features.shape[1]:,}")
    print(f"Training accuracy: {training_accuracy:.4f} ({training_accuracy:.2%})")
    print(f"Model saved to: {MODEL_PATH}")
    print(f"Training report saved to: {REPORT_PATH}")
    print("Testing data was not used for training or tuning.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
