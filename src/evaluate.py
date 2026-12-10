"""Evaluate the saved sentiment model on the held-out test set.

Run from the project root with the project's Python environment:
    python src/evaluate.py
"""

from pathlib import Path
import re
import sys

import joblib
import matplotlib

# Save plots to image files without opening a desktop window.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy.sparse import load_npz
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "logistic_regression_model.joblib"
TEST_FEATURES_PATH = PROJECT_ROOT / "data" / "processed" / "X_test_tfidf.npz"
TEST_LABELS_PATH = PROJECT_ROOT / "data" / "processed" / "y_test.csv"
TRAINING_REPORT_PATH = PROJECT_ROOT / "reports" / "model_training_report.md"
REPORT_DIR = PROJECT_ROOT / "reports"
EVALUATION_REPORT_PATH = REPORT_DIR / "model_evaluation_report.md"
CONFUSION_PLOT_PATH = REPORT_DIR / "confusion_matrix.png"
METRICS_PLOT_PATH = REPORT_DIR / "classification_metrics.png"

LABEL_ORDER = ["negative", "positive"]
POSITIVE_LABEL = "positive"


def load_evaluation_inputs() -> tuple[object, pd.Series, object, float]:
    """Load the saved model and held-out test data, checking compatibility."""
    required_files = (MODEL_PATH, TEST_FEATURES_PATH, TEST_LABELS_PATH, TRAINING_REPORT_PATH)
    for path in required_files:
        if not path.is_file():
            raise FileNotFoundError(f"Required evaluation file was not found: {path}")

    try:
        model = joblib.load(MODEL_PATH)
        X_test = load_npz(TEST_FEATURES_PATH)
        labels_frame = pd.read_csv(TEST_LABELS_PATH)
        training_report = TRAINING_REPORT_PATH.read_text(encoding="utf-8")
    except (OSError, ValueError, pd.errors.ParserError) as error:
        raise ValueError(f"Could not load evaluation inputs: {error}") from error

    if "sentiment" not in labels_frame.columns:
        raise ValueError("Test labels file must contain a 'sentiment' column.")
    if X_test.shape[0] != len(labels_frame):
        raise ValueError(
            f"Test feature rows ({X_test.shape[0]}) do not match label rows "
            f"({len(labels_frame)})."
        )
    if X_test.shape[1] != model.n_features_in_:
        raise ValueError(
            f"Test features have {X_test.shape[1]} columns, but the model expects "
            f"{model.n_features_in_}."
        )

    y_test = labels_frame["sentiment"]
    if y_test.isna().any():
        raise ValueError("Test labels contain missing values.")
    unexpected_labels = set(y_test.unique()).difference(LABEL_ORDER)
    if unexpected_labels:
        raise ValueError(f"Unexpected test sentiment label(s): {sorted(unexpected_labels)}")

    # Reuse the actual training accuracy recorded in the Stage 5 report.
    match = re.search(r"\*\*Training accuracy:\*\*\s*([0-9.]+)", training_report)
    if not match:
        raise ValueError("Could not find training accuracy in the model training report.")
    training_accuracy = float(match.group(1))
    return model, X_test, y_test, training_accuracy


def calculate_metrics(y_true: pd.Series, y_pred: object) -> dict[str, object]:
    """Calculate all requested binary metrics and report details."""
    matrix = confusion_matrix(y_true, y_pred, labels=LABEL_ORDER)
    report_values = classification_report(
        y_true,
        y_pred,
        labels=LABEL_ORDER,
        target_names=LABEL_ORDER,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        labels=LABEL_ORDER,
        target_names=LABEL_ORDER,
        zero_division=0,
    )
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(
            y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0
        ),
        "recall": recall_score(y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0),
        "f1": f1_score(y_true, y_pred, pos_label=POSITIVE_LABEL, zero_division=0),
        "confusion_matrix": matrix,
        "classification_report": report_values,
        "classification_report_text": report_text,
    }


def save_visualizations(matrix: object, metrics: dict[str, object]) -> None:
    """Save a labelled confusion matrix and a positive-class metrics chart."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    figure, axis = plt.subplots(figsize=(7, 5))
    sns.heatmap(
        matrix,
        annot=True,
        fmt=",d",
        cmap="Blues",
        xticklabels=LABEL_ORDER,
        yticklabels=LABEL_ORDER,
        cbar=False,
        ax=axis,
    )
    axis.set_title("Confusion Matrix — Test Set")
    axis.set_xlabel("Predicted sentiment")
    axis.set_ylabel("Actual sentiment")
    figure.tight_layout()
    figure.savefig(CONFUSION_PLOT_PATH, dpi=150)
    plt.close(figure)

    metric_names = ["Accuracy", "Precision", "Recall", "F1-score"]
    metric_values = [
        float(metrics["accuracy"]),
        float(metrics["precision"]),
        float(metrics["recall"]),
        float(metrics["f1"]),
    ]
    figure, axis = plt.subplots(figsize=(8, 5))
    bars = sns.barplot(x=metric_names, y=metric_values, color="#4C78A8", ax=axis)
    axis.set_ylim(0, 1.05)
    axis.set_ylabel("Score")
    axis.set_xlabel("Metric")
    axis.set_title("Test Set Classification Metrics (positive class: positive)")
    for bar, value in zip(bars.patches, metric_values):
        axis.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.015,
            f"{value:.3f}",
            ha="center",
        )
    figure.tight_layout()
    figure.savefig(METRICS_PLOT_PATH, dpi=150)
    plt.close(figure)


def interpretation(accuracy: float, training_accuracy: float) -> str:
    """Describe the train/test accuracy gap without overclaiming."""
    gap = training_accuracy - accuracy
    if gap > 0.05:
        return (
            f"Training accuracy is higher than test accuracy by {gap * 100:.2f} "
            "percentage points, which can be a "
            "sign of overfitting. More validation would be needed to determine how "
            "well the model generalizes."
        )
    if gap < -0.05:
        return (
            f"Test accuracy is {-gap * 100:.2f} percentage points higher than the recorded "
            "training accuracy. "
            "This single split should still be treated as an estimate of generalization."
        )
    return (
        f"Training and test accuracy differ by {abs(gap) * 100:.2f} percentage points, "
        "so this split shows no "
        "large accuracy gap. A small gap does not rule out overfitting or replace "
        "evaluation on additional data."
    )


def build_report(
    model_name: str,
    dataset_size: int,
    metrics: dict[str, object],
    training_accuracy: float,
) -> str:
    """Create a Markdown report containing test metrics and interpretation."""
    matrix = metrics["confusion_matrix"]
    class_metrics = metrics["classification_report"]
    class_lines = "\n".join(
        f"| {label} | {class_metrics[label]['precision']:.4f} | "
        f"{class_metrics[label]['recall']:.4f} | {class_metrics[label]['f1-score']:.4f} | "
        f"{int(class_metrics[label]['support']):,} |"
        for label in LABEL_ORDER
    )
    class_lines += "\n" + "\n".join(
        f"| {label} | {class_metrics[label]['precision']:.4f} | "
        f"{class_metrics[label]['recall']:.4f} | {class_metrics[label]['f1-score']:.4f} | "
        f"{int(class_metrics[label]['support']):,} |"
        for label in ("macro avg", "weighted avg")
    )

    return f"""# ReviewSense AI - Model Evaluation Report

## Evaluation setup

- **Model:** {model_name}
- **Testing dataset size:** {dataset_size:,} reviews
- **Positive class:** `{POSITIVE_LABEL}`
- **Test data used only for evaluation:** Yes. It was not used for training or tuning.

## Test metrics

- **Accuracy:** {float(metrics['accuracy']):.4f} ({float(metrics['accuracy']):.2%})
- **Precision** (positive class): {float(metrics['precision']):.4f}
- **Recall** (positive class): {float(metrics['recall']):.4f}
- **F1-score** (positive class): {float(metrics['f1']):.4f}

## Confusion matrix

Rows are actual labels and columns are predicted labels, in the order `negative`, `positive`.

| Actual \\ Predicted | negative | positive |
|---|---:|---:|
| negative | {matrix[0, 0]:,} | {matrix[0, 1]:,} |
| positive | {matrix[1, 0]:,} | {matrix[1, 1]:,} |

## Per-class classification metrics

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
{class_lines}

## Interpretation and generalization

For the positive class, precision is the proportion of reviews predicted positive that are actually positive; recall is the proportion of actual positive reviews found by the model. The F1-score combines those two measures. The confusion matrix shows correct and incorrect predictions for each sentiment.

Training accuracy was **{training_accuracy:.2%}** and test accuracy is **{float(metrics['accuracy']):.2%}**, a difference of **{(training_accuracy - float(metrics['accuracy'])) * 100:.2f} percentage points** (training minus test). {interpretation(float(metrics['accuracy']), training_accuracy)} Test accuracy is a held-out estimate of generalization; this evaluation did not tune the model on the test set.

## Classification report

```text
{metrics['classification_report_text'].rstrip()}
```

## Visualizations

- Confusion matrix: `reports/confusion_matrix.png`
- Classification metrics: `reports/classification_metrics.png`
"""


def main() -> int:
    """Load the saved model and held-out data, evaluate, and save results."""
    try:
        model, X_test, y_test, training_accuracy = load_evaluation_inputs()
        # The test split is used here only for prediction and metric calculation.
        y_pred = model.predict(X_test)
        metrics = calculate_metrics(y_test, y_pred)
        save_visualizations(metrics["confusion_matrix"], metrics)
        report = build_report(
            model_name=type(model).__name__,
            dataset_size=len(y_test),
            metrics=metrics,
            training_accuracy=training_accuracy,
        )
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        EVALUATION_REPORT_PATH.write_text(report, encoding="utf-8")
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: evaluation could not be completed: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error: could not save evaluation outputs: {error}", file=sys.stderr)
        return 1

    print(f"Model loaded: {type(model).__name__}")
    print(f"Testing rows: {len(y_test):,}")
    print(f"Test matrix shape: {X_test.shape}")
    print(f"Test feature and label rows align: {X_test.shape[0] == len(y_test)}")
    print("Evaluation metrics (positive class: positive):")
    print(f"  Accuracy: {float(metrics['accuracy']):.4f}")
    print(f"  Precision: {float(metrics['precision']):.4f}")
    print(f"  Recall: {float(metrics['recall']):.4f}")
    print(f"  F1-score: {float(metrics['f1']):.4f}")
    print("Confusion matrix (labels: negative, positive):")
    print(metrics["confusion_matrix"])
    print("Classification report:")
    print(metrics["classification_report_text"])
    print(f"Confusion matrix plot saved to: {CONFUSION_PLOT_PATH}")
    print(f"Classification metrics plot saved to: {METRICS_PLOT_PATH}")
    print(f"Evaluation report saved to: {EVALUATION_REPORT_PATH}")
    print("Test data was used only for evaluation, not training or tuning.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
