# ReviewSense AI — Feature Engineering Report

## Dataset and split sizes

- **Original cleaned dataset size:** 49,578 rows
- **Training rows:** 39,662
- **Testing rows:** 9,916
- **Split:** 80% training / 20% testing
- **Random state:** 42

## Sentiment distribution

### Training set

| Sentiment | Count | Percentage |
|---|---:|---:|
| positive | 19,905 | 50.19% |
| negative | 19,757 | 49.81% |

### Testing set

| Sentiment | Count | Percentage |
|---|---:|---:|
| positive | 4,977 | 50.19% |
| negative | 4,939 | 49.81% |

## TF-IDF configuration and results

- **Vectorizer:** `TfidfVectorizer`
- **N-gram range:** `(1, 2)` (unigrams and bigrams)
- **Maximum features:** 50,000
- **Minimum document frequency:** 2
- **Vocabulary size:** 50,000
- **Training matrix shape:** `(39662, 50000)`
- **Testing matrix shape:** `(9916, 50000)`
- **Example vocabulary terms:** `00`, `000`, `000 000`, `000 to`, `007`, `01`, `02`, `10`, `10 000`, `10 10`

## Leakage prevention

The data was split before vectorization. The TF-IDF vectorizer was fitted only on the training reviews with `fit_transform()`. The testing reviews were handled with `transform()` using that already-fitted vectorizer. This keeps information from the held-out test reviews from influencing which terms enter the vocabulary or the learned inverse document frequencies, so evaluation can better represent performance on unseen data.

## Generated files

- Training features: `data/processed/X_train_tfidf.npz`
- Testing features: `data/processed/X_test_tfidf.npz`
- Training labels: `data/processed/y_train.csv`
- Testing labels: `data/processed/y_test.csv`
- Fitted vectorizer: `models/tfidf_vectorizer.joblib`
