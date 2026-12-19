from __future__ import annotations

import os
from pathlib import Path
import tempfile
import tomllib
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


class StreamlitAppTests(unittest.TestCase):
    def setUp(self):
        self._previous_history_db = os.environ.get("REVIEWSENSE_HISTORY_DB")
        self._history_directory = tempfile.TemporaryDirectory()
        os.environ["REVIEWSENSE_HISTORY_DB"] = str(Path(self._history_directory.name) / "test_history.sqlite3")

    def tearDown(self):
        if self._previous_history_db is None:
            os.environ.pop("REVIEWSENSE_HISTORY_DB", None)
        else:
            os.environ["REVIEWSENSE_HISTORY_DB"] = self._previous_history_db
        self._history_directory.cleanup()

    def test_app_page_imports_resolve_to_dashboard_functions(self):
        from src import dashboard_ui

        expected_pages = (
            "render_home",
            "render_single_review",
            "render_batch_analysis",
            "render_review_history",
        )
        for name in expected_pages:
            self.assertTrue(callable(getattr(dashboard_ui, name, None)), name)

    def test_home_has_three_movie_review_pages(self):
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        self.assertFalse(app.exception)
        self.assertEqual(
            {button.key for button in app.sidebar.button},
            {"nav_active_home", "nav_analyze", "nav_history"},
        )
        self.assertTrue(any("movie and TV show reviews" in item.value for item in app.markdown if "<style>" not in item.value))
        self.assertTrue(any(button.label == "Analyze a review" for button in app.button))
        self.assertTrue(any(button.label == "Open review history" for button in app.button))
        self.assertFalse(any("Review Explorer" in button.label or "About Model" in button.label or "Batch Analysis" in button.label for button in app.sidebar.button))

    def test_pasted_movie_review_predicts_and_saves_recommendations(self):
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        app.sidebar.button(key="nav_analyze").click().run(timeout=60)
        app.text_area(key="single_review_input").set_value("The story was compelling, but the pacing was slow.").run(timeout=60)
        app.button(key="analyze_single").click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertTrue(any("OVERALL SENTIMENT" in item.value for item in app.markdown))
        self.assertTrue(any("Practical next steps" in item.value for item in app.markdown))
        self.assertTrue(any("Pacing" in item.value for item in app.markdown))
        from src.review_store import get_saved_reviews
        saved = get_saved_reviews()
        self.assertEqual(len(saved), 1)
        self.assertTrue(any(item["topic"] == "Pacing" for item in saved.loc[0, "Recommendations"]))

    def test_screenshot_upload_workflow_keeps_shared_review_input_only(self):
        from src.dashboard_ui import render_single_review
        import inspect
        source = inspect.getsource(render_single_review)
        self.assertIn("analyze_screenshot_review", source)
        self.assertIn("Upload screenshot", source)
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        app.sidebar.button(key="nav_analyze").click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertEqual(len(app.text_area), 1)
        self.assertEqual(app.text_area[0].key, "single_review_input")

    def test_csv_reviews_are_analyzed_and_saved(self):
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        app.sidebar.button(key="nav_analyze").click().run(timeout=60)
        app.file_uploader[0].upload(
            "movie_reviews.csv",
            b"Reviews,date\nThe story was compelling and the cast was excellent.,2026-11-02\nThe pacing was slow and the ending was weak.,2026-11-03\n",
        )
        app.run(timeout=60)
        app.button(key="prepare_batch").click().run(timeout=60)
        self.assertFalse(app.exception)
        app.button(key="analyze_batch").click().run(timeout=60)
        self.assertFalse(app.exception)
        from src.review_store import get_saved_reviews
        saved = get_saved_reviews()
        self.assertEqual(len(saved), 2)
        self.assertTrue(saved["Review date"].notna().all())

    def test_history_delete_and_empty_state(self):
        from src.review_store import persist_analysis_results
        persist_analysis_results(pd.DataFrame([{
            "Original review": "The cinematography was beautiful.",
            "Predicted sentiment": "Positive",
            "Recommendations": [{"topic": "Visuals and cinematography", "evidence": "cinematography was beautiful", "recommendation": "Maintain the visual craft."}],
        }]))
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        app.sidebar.button(key="nav_history").click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertTrue(any("Review feedback and recommendations" in item.value for item in app.markdown))
        self.assertTrue(any(button.key.startswith("delete_review_") for button in app.button))
        delete_button = next(button for button in app.button if button.key.startswith("delete_review_"))
        delete_button.click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertTrue(any("No reviews have been saved yet" in item.value for item in app.markdown))

    def test_clear_history_requires_confirmation(self):
        from src.review_store import get_saved_reviews, persist_analysis_results
        persist_analysis_results(pd.DataFrame([
            {"Original review": "The story was original.", "Predicted sentiment": "Positive"},
            {"Original review": "The pacing was slow.", "Predicted sentiment": "Negative"},
        ]))
        app = AppTest.from_file(APP_PATH).run(timeout=60)
        app.sidebar.button(key="nav_history").click().run(timeout=60)
        clear_button = app.button(key="clear_review_history")
        self.assertTrue(clear_button.disabled)
        app.checkbox(key="confirm_clear_history").check().run(timeout=60)
        app.button(key="clear_review_history").click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertTrue(get_saved_reviews().empty)

    def test_theme_remains_readable_and_upload_limit_is_preserved(self):
        config_path = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"
        with config_path.open("rb") as config_file:
            config = tomllib.load(config_file)
        theme = config["theme"]
        self.assertEqual(theme["base"], "light")
        self.assertEqual(theme["textColor"], "#172B3F")
        self.assertEqual(config["server"]["maxUploadSize"], 500)
        self.assertEqual(config["server"]["maxMessageSize"], 500)


if __name__ == "__main__":
    unittest.main()
