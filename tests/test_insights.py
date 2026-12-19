from __future__ import annotations

import unittest

import pandas as pd

from src.insights import (
    aggregate_analysis_activity,
    aggregate_sentiment_trend,
    compare_latest_period,
    dated_records,
)


def sample_history() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Original review": "Great staff and quick service.", "Predicted sentiment": "Positive", "Review date": "2026-10-20", "Analysis date": "2026-12-18T10:00:00Z"},
            {"Original review": "Slow delivery and cold food.", "Predicted sentiment": "Negative", "Review date": "10/22/2026", "Analysis date": "2026-12-18T10:00:00Z"},
            {"Original review": "Helpful staff.", "Predicted sentiment": "Positive", "Review date": "November 2, 2026", "Analysis date": "2026-12-18T10:01:00Z"},
            {"Original review": "The delivery arrived late.", "Predicted sentiment": "Negative", "Review date": "not a date", "Analysis date": "2026-12-18T10:02:00Z"},
            {"Original review": "No original date.", "Predicted sentiment": "Negative", "Review date": None, "Analysis date": "2026-12-18T10:03:00Z"},
        ]
    )


class InsightsAggregationTests(unittest.TestCase):
    def test_invalid_and_missing_review_dates_are_excluded_safely(self):
        dated = dated_records(sample_history())
        self.assertEqual(len(dated), 3)
        self.assertTrue(dated["_review_date"].notna().all())

    def test_weekly_aggregation_uses_original_review_dates(self):
        trend = aggregate_sentiment_trend(sample_history(), "weekly")
        self.assertEqual(int(trend["Positive reviews"].sum()), 2)
        self.assertEqual(int(trend["Negative reviews"].sum()), 1)
        self.assertEqual(len(trend), 3)
        self.assertEqual(trend.index[0], pd.Timestamp("2026-10-19"))

    def test_daily_aggregation_uses_each_actual_review_date(self):
        trend = aggregate_sentiment_trend(sample_history(), "daily")
        self.assertEqual(int(trend["Total reviews"].sum()), 3)
        self.assertEqual(int(trend.loc[pd.Timestamp("2026-10-20"), "Positive reviews"]), 1)
        self.assertEqual(int(trend.loc[pd.Timestamp("2026-10-22"), "Negative reviews"]), 1)

    def test_monthly_aggregation_and_comparison(self):
        history = sample_history()
        trend = aggregate_sentiment_trend(history, "monthly")
        self.assertEqual(list(trend["Total reviews"]), [2, 1])
        dated = dated_records(history)
        latest = dated[dated["_review_date"].dt.month.eq(11)]
        comparison = compare_latest_period(history, latest, "monthly")
        self.assertEqual(comparison["current"]["total"], 1)
        self.assertEqual(comparison["previous"]["total"], 2)
        self.assertTrue(comparison["has_previous"])

    def test_empty_and_undated_data_have_no_customer_trend(self):
        empty = pd.DataFrame(columns=["Predicted sentiment", "Review date", "Analysis date"])
        self.assertTrue(aggregate_sentiment_trend(empty, "weekly").empty)
        undated = sample_history().assign(**{"Review date": None})
        self.assertTrue(aggregate_sentiment_trend(undated, "monthly").empty)

    def test_analysis_activity_uses_analysis_timestamps_separately(self):
        activity = aggregate_analysis_activity(sample_history(), "monthly")
        self.assertEqual(int(activity["Reviews analyzed"].sum()), 5)
        self.assertEqual(activity.index[0], pd.Timestamp("2026-12-01"))


if __name__ == "__main__":
    unittest.main()
