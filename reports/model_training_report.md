# ReviewSense AI - Model Training Report

## Algorithm

Logistic Regression is a supervised linear classification algorithm. It learns weights for the TF-IDF features and uses them to estimate the sentiment class for each review.

## Training data

- **Training dataset size:** 39,662 rows
- **Number of features:** 50,000
- **Labels used:** negative, positive

## Installed model parameters

The table below is generated from `model.get_params()` on the saved model.

| Parameter | Value |
|---|---|
| `C` | `deprecated` |
| `alpha` | `1.0` |
| `class_weight` | `None` |
| `dual` | `deprecated` |
| `fit_intercept` | `True` |
| `intercept_scaling` | `deprecated` |
| `l1_ratio` | `0.0` |
| `max_iter` | `1000` |
| `random_state` | `42` |
| `solver` | `auto` |
| `tol` | `0.0001` |
| `verbose` | `0` |
| `warm_start` | `False` |

## Training result

- **Training execution status:** Completed successfully
- **Training accuracy:** 0.9426 (94.26%)
- **Accuracy note:** This is measured on the training data. It is not final performance on held-out test data.
- **Testing data used for fitting or tuning:** No
- **Model save location:** `models/logistic_regression_model.joblib`

The model was fitted using only `X_train_tfidf.npz` and `y_train.csv`. Testing data was not loaded or used for fitting, tuning, or reporting accuracy.
