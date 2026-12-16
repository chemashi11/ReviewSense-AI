# ReviewSense AI

ReviewSense AI is a sentiment analysis project for movie reviews. It cleans review text, converts it to TF-IDF features, trains a Logistic Regression classifier, and provides a Streamlit dashboard for analyzing individual reviews or CSV batches.

## Features

- Predicts **positive** or **negative** sentiment for a single review.
- Analyzes a CSV file containing a `review` column and provides downloadable results.
- Displays model performance metrics and visualizations in the dashboard.
- Includes scripts to inspect the dataset, preprocess text, build features, train the model, and evaluate it.

## Project structure

```text
.
├── app.py                         # Streamlit application entry point
├── requirements.txt               # Python dependencies
├── data/
│   ├── raw/                       # Place the source dataset here
│   └── processed/                 # Generated cleaned data and features
├── models/                        # Generated model and TF-IDF vectorizer
├── reports/                       # Pipeline reports and evaluation plots
└── src/
    ├── inspect_data.py            # Dataset inspection and report
    ├── preprocess.py              # Review cleaning and preprocessing
    ├── feature_engineering.py     # Train/test split and TF-IDF features
    ├── train.py                   # Logistic Regression training
    ├── evaluate.py                # Held-out evaluation and plots
    └── dashboard_ui.py            # Streamlit dashboard components
```

## Setup

Use Python 3.10 or newer. From the project root, create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install packages:

```bash
python -m pip install -r requirements.txt
```

## Dataset

Put the IMDB reviews CSV at:

```text
data/raw/IMDB Dataset.csv
```

The dataset must contain `review` and `sentiment` columns. Sentiment labels should be `positive` or `negative`. Raw and processed dataset files are excluded from version control; the `data/raw/` and `data/processed/` directories contain `.gitkeep` placeholders in a fresh checkout.

## Run the pipeline

Run each step from the project root, in order:

```bash
python src/inspect_data.py
python src/preprocess.py
python src/feature_engineering.py
python src/train.py
python src/evaluate.py
```

The scripts create reports under `reports/`, cleaned data and train/test features under `data/processed/`, and model artifacts under `models/`. Feature engineering uses an 80/20 stratified train/test split and fits the TF-IDF vectorizer on training reviews only. Evaluation uses the held-out test split.

## Launch the dashboard

After the pipeline has generated both model artifacts, start the app from the project root:

```bash
streamlit run app.py
```

The app requires these files:

```text
models/logistic_regression_model.joblib
models/tfidf_vectorizer.joblib
```

In the dashboard, choose **Analyze Review** to enter one review or **Batch Analysis** to upload a CSV with a `review` column. Blank rows and rows that become empty after cleaning are skipped and reported in the results. The **Insights** and **About Model** pages show evaluation information when the report is available.

## Current model results

The evaluation report in this repository records the following results on 9,916 held-out reviews:

| Metric | Score |
|---|---:|
| Accuracy | 90.42% |
| Positive-class precision | 0.8940 |
| Positive-class recall | 0.9180 |
| Positive-class F1-score | 0.9058 |

These are results from the recorded split, not a guarantee of performance on other review data. See [the model evaluation report](reports/model_evaluation_report.md) and [the training report](reports/model_training_report.md) for details.

## Reports

- [Dataset understanding](reports/data_understanding.md)
- [Preprocessing](reports/preprocessing_report.md)
- [Feature engineering](reports/feature_engineering_report.md)
- [Model training](reports/model_training_report.md)
- [Model evaluation](reports/model_evaluation_report.md)
- [Confusion matrix](reports/confusion_matrix.png)
- [Classification metrics chart](reports/classification_metrics.png)
