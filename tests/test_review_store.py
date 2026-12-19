from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

from src.review_store import clear_review_history, delete_review, get_saved_reviews, persist_analysis_results


class ReviewStoreTests(unittest.TestCase):
    def test_persists_records_and_skips_repeated_batch_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(
            os.environ,
            {"REVIEWSENSE_HISTORY_DB": str(Path(temp_dir) / "reviews.sqlite3")},
        ):
            results = pd.DataFrame(
                [
                    {
                        "Original review": "  The delivery was very slow. ",
                        "Predicted sentiment": "Negative",
                        "Date": pd.Timestamp("2026-11-03", tz="UTC"),
                        "Source": "Consumer_Reviews.csv",
                        "Prediction confidence": 0.91,
                        "Positive probability": 0.09,
                        "Negative probability": 0.91,
                        "Status": "Analyzed",
                        "Recommendations": [{"topic": "Pacing", "evidence": "slow", "recommendation": "Review scene rhythm."}],
                    }
                ]
            )
            self.assertEqual(persist_analysis_results(results), 1)
            self.assertEqual(persist_analysis_results(results), 0)

            saved = get_saved_reviews()
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved.loc[0, "Original review"], "The delivery was very slow.")
            self.assertEqual(saved.loc[0, "Predicted sentiment"], "Negative")
            self.assertEqual(saved.loc[0, "Review date"], pd.Timestamp("2026-11-03"))
            self.assertTrue(pd.notna(saved.loc[0, "Analysis date"]))
            self.assertEqual(saved.loc[0, "Source filename"], "Consumer_Reviews.csv")
            self.assertAlmostEqual(saved.loc[0, "Prediction confidence"], 0.91)
            self.assertGreater(int(saved.loc[0, "Record ID"]), 0)
            self.assertEqual(saved.loc[0, "Recommendations"][0]["topic"], "Pacing")

            self.assertTrue(delete_review(int(saved.loc[0, "Record ID"])))
            self.assertTrue(get_saved_reviews().empty)

    def test_clear_history_removes_all_records(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(
            os.environ,
            {"REVIEWSENSE_HISTORY_DB": str(Path(temp_dir) / "reviews.sqlite3")},
        ):
            results = pd.DataFrame([
                {"Original review": "The story was engaging.", "Predicted sentiment": "Positive"},
                {"Original review": "The acting was weak.", "Predicted sentiment": "Negative"},
            ])
            self.assertEqual(persist_analysis_results(results), 2)
            self.assertEqual(clear_review_history(), 2)
            self.assertTrue(get_saved_reviews().empty)

    def test_undated_rows_are_saved_without_fabricating_review_dates(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(
            os.environ,
            {"REVIEWSENSE_HISTORY_DB": str(Path(temp_dir) / "reviews.sqlite3")},
        ):
            result = pd.DataFrame(
                [{
                    "Original review": "Friendly staff and quick service.",
                    "Predicted sentiment": "Positive",
                    "Date": pd.NaT,
                    "Source": "undated.csv",
                    "Prediction confidence": None,
                }]
            )
            self.assertEqual(persist_analysis_results(result), 1)
            saved = get_saved_reviews()
            self.assertTrue(pd.isna(saved.loc[0, "Review date"]))
            self.assertTrue(pd.notna(saved.loc[0, "Analysis date"]))


if __name__ == "__main__":
    unittest.main()
