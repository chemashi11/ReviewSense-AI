# ReviewSense AI - Model Evaluation Report

## Evaluation setup

- **Model:** LogisticRegression
- **Testing dataset size:** 9,916 reviews
- **Positive class:** `positive`
- **Test data used only for evaluation:** Yes. It was not used for training or tuning.

## Test metrics

- **Accuracy:** 0.9042 (90.42%)
- **Precision** (positive class): 0.8940
- **Recall** (positive class): 0.9180
- **F1-score** (positive class): 0.9058

## Confusion matrix

Rows are actual labels and columns are predicted labels, in the order `negative`, `positive`.

| Actual \ Predicted | negative | positive |
|---|---:|---:|
| negative | 4,397 | 542 |
| positive | 408 | 4,569 |

## Per-class classification metrics

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| negative | 0.9151 | 0.8903 | 0.9025 | 4,939 |
| positive | 0.8940 | 0.9180 | 0.9058 | 4,977 |
| macro avg | 0.9045 | 0.9041 | 0.9042 | 9,916 |
| weighted avg | 0.9045 | 0.9042 | 0.9042 | 9,916 |

## Interpretation and generalization

For the positive class, precision is the proportion of reviews predicted positive that are actually positive; recall is the proportion of actual positive reviews found by the model. The F1-score combines those two measures. The confusion matrix shows correct and incorrect predictions for each sentiment.

Training accuracy was **94.26%** and test accuracy is **90.42%**, a difference of **3.84 percentage points** (training minus test). Training and test accuracy differ by 3.84 percentage points, so this split shows no large accuracy gap. A small gap does not rule out overfitting or replace evaluation on additional data. Test accuracy is a held-out estimate of generalization; this evaluation did not tune the model on the test set.

## Classification report

```text
              precision    recall  f1-score   support

    negative       0.92      0.89      0.90      4939
    positive       0.89      0.92      0.91      4977

    accuracy                           0.90      9916
   macro avg       0.90      0.90      0.90      9916
weighted avg       0.90      0.90      0.90      9916
```

## Visualizations

- Confusion matrix: `reports/confusion_matrix.png`
- Classification metrics: `reports/classification_metrics.png`
