from __future__ import annotations

import unittest

from src.recommendations import aggregate_recommendations, analyze_review_feedback


class RecommendationTests(unittest.TestCase):
    def test_mixed_review_preserves_both_strength_and_complaint(self):
        review = "The story was compelling, but the pacing was slow and the dialogue felt weak."
        result = analyze_review_feedback(review, "negative")
        strength_text = " ".join(item["evidence"] for item in result["strengths"])
        concern_text = " ".join(item["evidence"] for item in result["concerns"])
        recommendation_text = " ".join(item["recommendation"] for item in result["recommendations"])
        self.assertIn("compelling", strength_text)
        self.assertIn("slow", concern_text)
        self.assertIn("story", recommendation_text.lower())
        self.assertIn("pacing", recommendation_text.lower())

    def test_unmapped_feedback_remains_anchored_to_customer_words(self):
        review = "The world building was confusing and the mythology was difficult to follow."
        result = analyze_review_feedback(review, "negative")
        self.assertTrue(any("world" in item["topic"].lower() for item in result["concerns"]))
        self.assertIn("world building", result["recommendations"][0]["evidence"].lower())

    def test_batch_recommendations_prioritize_recurring_concerns(self):
        rows = [
            {"review": "The pacing was very slow.", "sentiment": "negative"},
            {"review": "The episode dragged and pacing felt slow.", "sentiment": "negative"},
            {"review": "The cast were excellent.", "sentiment": "positive"},
        ]
        recommendations = aggregate_recommendations(rows)
        pacing = next(
            item for item in recommendations
            if item["topic"] == "Pacing" and item["sentiment"] == "negative"
        )
        self.assertEqual(pacing["support_count"], 2)
        self.assertEqual(recommendations[0]["sentiment"], "negative")
        self.assertEqual(len(pacing["evidence"]), 2)

    def test_positive_aspect_recommendations_are_based_on_actual_movie_feedback(self):
        result = analyze_review_feedback("The performances were moving and the characters felt real.", "positive")
        topics = {item["topic"] for item in result["strengths"]}
        self.assertIn("Acting and performance", topics)
        self.assertIn("Characters", topics)

    def test_unknown_sentiment_falls_back_to_valid_overall_class(self):
        result = analyze_review_feedback("The experience had several details.", "uncertain")
        self.assertEqual(result["sentiment"], "negative")


if __name__ == "__main__":
    unittest.main()
