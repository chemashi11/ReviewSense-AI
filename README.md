# ReviewSense AI — Review Insight Analyzer

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![Project status](https://img.shields.io/badge/status-ongoing-orange)

**ReviewSense AI** is a local Streamlit application that classifies movie and TV audience reviews as positive or negative. Users can analyze a review, inspect confidence and class probabilities when available, and see review-grounded feedback suggestions. Uploaded review files can be processed in batches, and completed analyses can be revisited in local history.

> The classifier was trained on movie-review data. It has not been validated for restaurant, product, or other general business reviews.

## Project overview

Online reviews contain useful signals about how audiences respond to a story, performances, pacing, and other aspects of a film or show. Reading many reviews one at a time can make those patterns harder to see.

ReviewSense AI provides a simple interface for entering or uploading review text, viewing its predicted sentiment, and reviewing feedback themes linked to the wording. It is suitable for students learning about text classification, developers exploring a small Streamlit application, and people interested in audience-review analysis.

The application uses the saved project model and preprocessing pipeline. Its rule-based feedback service finds movie and TV review aspects in the submitted text and attaches evidence from that text to its suggestions. The suggestions are not produced by a separately trained recommendation model.

## Features

The current sidebar contains three pages:

- **Home** — Product overview, navigation actions, and summary cards when local review history is available.
- **Analyze Review** — Paste one review or upload a screenshot. Screenshot text is extracted automatically with OCR, then can be analyzed in the same result view.
- **Review History** — Search and filter saved analyses by sentiment, revisit the full review and recommendations, delete an individual record, or clear history after confirming.

The Analyze Review page also supports file-based analysis:

- Upload CSV, TXT, PDF, DOCX, PNG, JPG, and JPEG files; multiple files can be selected.
- CSV review-text columns are detected from names and sample values, with a manual selector when the guess is uncertain. An optional date column is retained when parseable.
- Preview extracted review data before analysis. Explicit numbered review labels can separate reviews in text documents; otherwise, a document is treated as one review unless the user opts to split blank-line-separated blocks.
- View positive and negative counts and percentages, a sentiment distribution chart, a searchable and sentiment-filterable results table, and download results as CSV.
- Review-based suggestions summarize strengths and concerns for individual reviews and identify recurring themes in multi-review results.
- Browse, drag and drop, and clipboard-paste images in the screenshot upload component, subject to browser support.
- Store analyzed review records in a local SQLite database. Repeated normalized review text with the same prediction and original review date is skipped.

Uploads have a configured limit of **500 MB per file**. Hosting services may enforce lower limits or memory constraints.

## Screenshots

The repository currently has evaluation charts, but no screenshots of the running application. Add genuine captures of the current interface in these slots when they are available:

- **Home** — Capture the landing page with its sidebar and feature cards.
- **Analyze Review** — Capture a review input and its sentiment result.
- **Review History** — Capture saved reviews and the history filters.

Replace these notes with actual screenshots before publishing them; no sample or placeholder images are included.

## Technology stack

| Technology | Use in this project |
|---|---|
| Python | Application, model pipeline, and file-processing code. |
| Streamlit | Web interface, page navigation, upload controls, and charts. |
| pandas | CSV reading, review records, and result tables. |
| scikit-learn | TF-IDF vectorization and Logistic Regression sentiment classification. |
| SciPy sparse matrices | Efficient storage and loading of training and test feature matrices. |
| joblib | Save and load the fitted model and vectorizer. |
| Pillow | Read and preprocess uploaded review images. |
| pytesseract and Tesseract OCR | Extract text from PNG/JPG/JPEG review screenshots. The Tesseract executable is a separate system installation. |
| pypdf and python-docx | Extract text from PDF and DOCX documents. |
| SQLite (sqlite3) | Persist analyzed reviews locally without storing the uploaded source files. |
| Matplotlib and Seaborn | Generate the saved model evaluation charts. |

## Machine-learning workflow

The training scripts implement this workflow:

```text
Dataset → Text preprocessing → TF-IDF features → Train/test split → Logistic Regression training → Held-out evaluation → Streamlit prediction results
```

1. **Dataset** — Read the review text and sentiment label columns.
2. **Text preprocessing** — Decode HTML entities, remove HTML tags, lowercase text, normalize whitespace, and handle invalid or duplicate records. Negation terms are preserved.
3. **TF-IDF feature extraction** — Convert text to numeric features using unigrams and bigrams. The vectorizer is fit on training text and only transforms test text.
4. **Train/test split** — Create a stratified 80/20 split with a fixed random state.
5. **Model training** — Fit a Logistic Regression classifier using training features and sentiment labels.
6. **Model evaluation** — Report held-out test results and save a confusion matrix and classification-metrics image.
7. **Prediction** — The app applies the existing preprocessing function, vectorizer, and saved model to submitted reviews. It displays the predicted sentiment and model probabilities when available.

The Streamlit application loads the saved artifacts; it does **not** retrain the model when it starts.

## Dataset

The project reports describe an `IMDB Dataset.csv` file with **50,000 movie reviews** and two columns: `review` and `sentiment`. The labels are balanced: **25,000 positive** and **25,000 negative**. The preprocessing report records 422 duplicate rows removed, leaving 49,578 rows before the stratified split (39,662 training rows and 9,916 test rows).

This is an entertainment-review dataset, not a general-domain review dataset. The app accepts movie and TV reviews, but the model's evaluation report does not establish separate performance on TV reviews.

The raw CSV is excluded from Git by the current ignore rules and is not present in the repository files inspected. The reports identify the input by filename but do not record the exact download source or license of this project copy. Do not redistribute a dataset copy without checking its source and terms. If using the Stanford Large Movie Review Dataset, see the [official dataset page](https://ai.stanford.edu/~amaas/data/sentiment/) and cite Maas et al., [“Learning Word Vectors for Sentiment Analysis” (ACL 2011)](https://aclanthology.org/P11-1015/).

## Model performance

The numbers below are from the project's [held-out evaluation report](reports/model_evaluation_report.md), which evaluates 9,916 test reviews. Precision, recall, and F1 are reported for the **positive class**.

| Model | Features | Test accuracy | Precision | Recall | F1-score |
|---|---|---:|---:|---:|---:|
| Logistic Regression | TF-IDF | 90.42% | 89.40% | 91.80% | 90.58% |

These are results on one held-out split of this dataset. They do not guarantee the same performance on new reviews, TV reviews, or reviews from other domains. Confidence and probability values shown in the app are model outputs, not guarantees that a prediction is correct.

## Project structure

```text
.
├── app.py
├── requirements.txt
├── .streamlit/
│   └── config.toml
├── src/
│   ├── dashboard_ui.py
│   ├── clipboard_upload.py
│   ├── components/
│   │   ├── clipboard_image.html
│   │   ├── clipboard_image.css
│   │   └── clipboard_image.mjs
│   ├── file_extraction.py
│   ├── recommendations.py
│   ├── review_store.py
│   ├── insights.py
│   ├── preprocess.py
│   ├── inspect_data.py
│   ├── feature_engineering.py
│   ├── train.py
│   └── evaluate.py
├── models/
│   ├── logistic_regression_model.joblib  # Required locally; ignored by Git
│   └── tfidf_vectorizer.joblib           # Required locally; ignored by Git
├── data/
│   ├── raw/                              # Source CSV is ignored by Git
│   └── processed/                        # Generated training files are ignored by Git
├── reports/
│   ├── model_evaluation_report.md
│   ├── model_training_report.md
│   ├── feature_engineering_report.md
│   ├── preprocessing_report.md
│   ├── data_understanding.md
│   ├── confusion_matrix.png
│   └── classification_metrics.png
└── tests/
    ├── test_streamlit_app.py
    ├── test_review_store.py
    ├── test_recommendations.py
    ├── test_insights.py
    ├── test_file_extraction.py
    ├── test_clipboard_upload.py
    └── test_clipboard_component.mjs
```

The model/vectorizer, source dataset, processed data, and local history database are excluded by `.gitignore`. On a fresh clone, the model artifacts must be supplied locally or generated from the dataset before starting the app. `src/insights.py` contains date aggregation helpers; there is currently no Review Explorer page in the application navigation.

## Installation and setup (Windows)

Open PowerShell and run:

```powershell
git clone https://github.com/chemashi11/ReviewSense-AI.git
cd ReviewSense-AI

py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Provide the saved model artifacts

Before running the app, make sure both files exist locally:

```text
models/logistic_regression_model.joblib
models/tfidf_vectorizer.joblib
```

They are ignored by Git, so a normal clone does not contain them. Obtain the artifacts from the project owner, or regenerate them using the workflow below. The source dataset is also ignored and must be placed at `data/raw/IMDB Dataset.csv`; it must have `review` and `sentiment` columns. No dataset download URL for the exact project CSV is recorded in the repository.

To rebuild the local artifacts from a compatible dataset, run these commands from the project root:

```powershell
python src/inspect_data.py
python src/preprocess.py
python src/feature_engineering.py
python src/train.py
python src/evaluate.py
```

This is the optional model-development workflow. Users with the two saved model files can skip it and run the app directly.

### OCR setup

Image OCR requires the Tesseract OCR application in addition to the Python `pytesseract` package. On Windows, the project checks common installation locations and supports a custom executable path through `REVIEWSENSE_TESSERACT_CMD`. For example, in the current PowerShell session:

```powershell
$env:REVIEWSENSE_TESSERACT_CMD = "C:\path\to\tesseract.exe"
```

Set the value to the actual path on your computer. Restart Streamlit after installing Tesseract or changing the environment variable. The app reports missing Tesseract or English language data as a readable OCR error. Text-based PDF extraction does not require OCR; scanned PDFs without selectable text may not yield review text.

## Run the application

With the virtual environment active and both model artifacts present, launch Streamlit from the repository root:

```powershell
streamlit run app.py
```

The app runs locally in your browser. Its uploads are processed on the machine hosting Streamlit. The local configuration allows files up to 500 MB, but hosting platforms may impose their own upload, request-size, storage, or memory limits.

## How to use ReviewSense AI

1. Open the local Streamlit address printed in the terminal.
2. Use the sidebar to choose **Home**, **Analyze Review**, or **Review History**.
3. In **Analyze Review**, paste a movie or TV review and select **Analyze review**, or choose **Upload screenshot** to extract text automatically with OCR.
4. To analyze files, use **Upload Movie and TV Reviews** on the Analyze Review page. Select one or more supported files, choose a CSV review-text column if prompted, then prepare and inspect the extracted preview before running analysis.
5. Review the sentiment result, probabilities when available, feedback points, and recommendations. File-based results include sentiment counts and percentages, a filterable table, a CSV download, and recurring review themes.
6. Open **Review History** to search and filter saved analyses, revisit recommendations, or delete records. History remains in the local SQLite database between application restarts.

## Limitations

- The classifier was trained and evaluated on movie-review data; performance on TV or other entertainment reviews has not been separately established.
- It is not validated for restaurants, products, customer service, or other non-entertainment domains.
- Sentiment classification can miss sarcasm, mixed opinions, references, and context.
- Confidence and probabilities are not guarantees of correctness.
- Rule-based feedback themes may miss implicit or unusual wording. Recommendations should be reviewed in the context of the original review.
- Screenshot OCR depends on image quality and a working Tesseract installation. PDF extraction uses selectable text; it does not OCR scanned PDF pages.
- Review history is stored locally on the machine running the application. Uploaded source files are not retained by the database.
- A 500 MB setting does not guarantee that every deployment can accept or process a file of that size; available memory and hosting limits still apply.

## Future improvements

Possible future work—not currently implemented—includes:

- Evaluate and train on additional review domains before supporting them.
- Improve analysis of sarcasm, mixed sentiment, and less explicit review language.
- Add richer review-history analytics and visual reporting.
- Expand OCR and document extraction for more layouts and scanned documents.
- Explore additional language support after collecting suitable labeled data.

## Author and project status

- **Author:** Chedima Imashi
- **Status:** Ongoing
- **Repository:** [github.com/chemashi11/ReviewSense-AI](https://github.com/chemashi11/ReviewSense-AI)
