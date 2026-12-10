# ReviewSense AI — Preprocessing Report

## Processing summary

- **Input dataset:** `data/raw/IMDB Dataset.csv`
- **Original dataset row count:** 50,000
- **Exact duplicate rows removed before normalization** (matching both `review` and `sentiment`): 418
- **Additional duplicate rows removed after normalization:** 4
- **Total duplicate rows removed:** 422
- **Missing or invalid records handled:** 0 (dropped because a review was missing/blank or its sentiment was missing/invalid)
- **Rows after cleaning:** 49,578
- **Final dataset dimensions:** 49,578 rows × 2 columns
- **HTML tags removed:** 200,453 tag occurrences from rows retained for cleaning

## Text normalization

For retained reviews, HTML entities were decoded to their readable characters, HTML tags were removed, text was converted to lowercase, and repeated whitespace was collapsed to single spaces. Important negation terms such as `not`, `never`, and `no` are preserved. Stopwords are not removed, and no stemming or lemmatization is applied.

## Raw and cleaned examples

### Example 1

- **Raw:** One of the other reviewers has mentioned that after watching just 1 Oz episode you'll be hooked. They are right, as this is exactly what happened with me.<br /><br />The first thing that struck me about Oz was its brutality and unflinching scenes of violence, which set in right from the word GO. Trust me, this is not a show for the faint hearted or timid. This show pulls no punches with regards to…
- **Cleaned:** one of the other reviewers has mentioned that after watching just 1 oz episode you'll be hooked. they are right, as this is exactly what happened with me. the first thing that struck me about oz was its brutality and unflinching scenes of violence, which set in right from the word go. trust me, this is not a show for the faint hearted or timid. this show pulls no punches with regards to drugs, sex…
### Example 2

- **Raw:** A wonderful little production. <br /><br />The filming technique is very unassuming- very old-time-BBC fashion and gives a comforting, and sometimes discomforting, sense of realism to the entire piece. <br /><br />The actors are extremely well chosen- Michael Sheen not only "has got all the polari" but he has all the voices down pat too! You can truly see the seamless editing guided by the referen…
- **Cleaned:** a wonderful little production. the filming technique is very unassuming- very old-time-bbc fashion and gives a comforting, and sometimes discomforting, sense of realism to the entire piece. the actors are extremely well chosen- michael sheen not only "has got all the polari" but he has all the voices down pat too! you can truly see the seamless editing guided by the references to williams' diary e…
### Example 3

- **Raw:** I thought this was a wonderful way to spend time on a too hot summer weekend, sitting in the air conditioned theater and watching a light-hearted comedy. The plot is simplistic, but the dialogue is witty and the characters are likable (even the well bread suspected serial killer). While some may be disappointed when they realize this is not Match Point 2: Risk Addiction, I thought it was proof tha…
- **Cleaned:** i thought this was a wonderful way to spend time on a too hot summer weekend, sitting in the air conditioned theater and watching a light-hearted comedy. the plot is simplistic, but the dialogue is witty and the characters are likable (even the well bread suspected serial killer). while some may be disappointed when they realize this is not match point 2: risk addiction, i thought it was proof tha…

Examples show the first valid, deduplicated reviews selected from the source. Long examples are shortened for readability.

## Final sentiment distribution

| Sentiment | Count | Percentage |
|---|---:|---:|
| positive | 24,882 | 50.19% |
| negative | 24,696 | 49.81% |

## Output and source file

- **Cleaned dataset:** `data/processed/reviews_cleaned.csv`
- **Original CSV modified:** No
- **Original file fingerprint unchanged:** Yes

The original CSV was read as input and was not written by this script.
