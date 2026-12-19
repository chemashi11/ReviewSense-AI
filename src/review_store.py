"""SQLite persistence for extracted and analyzed customer review records."""

from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import unicodedata

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "data" / "reviewsense_history.sqlite3"
DATABASE_COLUMNS = [
    "Record ID",
    "Original review",
    "Predicted sentiment",
    "Review date",
    "Analysis date",
    "Source filename",
    "Prediction confidence",
    "Positive probability",
    "Negative probability",
    "Status",
    "Recommendations",
]


class ReviewStoreError(RuntimeError):
    """Raised when review history cannot be read or written safely."""


def _database_path() -> Path:
    configured = os.environ.get("REVIEWSENSE_HISTORY_DB", "").strip()
    return Path(configured).expanduser() if configured else DEFAULT_DATABASE_PATH


@contextmanager
def _connect():
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    """Create the local database and indexes when needed."""
    try:
        with _connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS analyzed_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dedupe_key TEXT NOT NULL UNIQUE,
                    review_text TEXT NOT NULL,
                    predicted_sentiment TEXT NOT NULL,
                    review_date TEXT,
                    analyzed_at TEXT NOT NULL,
                    source_filename TEXT NOT NULL,
                    confidence REAL,
                    positive_probability REAL,
                    negative_probability REAL,
                    status TEXT,
                    recommendations TEXT
                )
                """
            )
            existing_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(analyzed_reviews)")
            }
            if "recommendations" not in existing_columns:
                connection.execute("ALTER TABLE analyzed_reviews ADD COLUMN recommendations TEXT")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_analyzed_reviews_review_date "
                "ON analyzed_reviews(review_date)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_analyzed_reviews_analyzed_at "
                "ON analyzed_reviews(analyzed_at)"
            )
    except sqlite3.Error as error:
        raise ReviewStoreError(
            "Review history could not be initialized. Check that the project data folder is writable."
        ) from error


def _optional_float(value) -> float | None:
    if value is None or pd.isna(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _date_value(value) -> str | None:
    if value is None or pd.isna(value):
        return None
    parsed = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(parsed):
        return None
    return parsed.isoformat()


def _dedupe_key(review: str, sentiment: str, review_date: str | None) -> str:
    normalized_review = " ".join(
        unicodedata.normalize("NFKC", review).casefold().split()
    )
    payload = "\x1f".join((normalized_review, sentiment.casefold(), review_date or ""))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def persist_analysis_results(results: pd.DataFrame) -> int:
    """Insert completed predictions, ignoring exact repeated review/date results."""
    if results is None or results.empty:
        return 0
    required = {"Original review", "Predicted sentiment"}
    if not required.issubset(results.columns):
        raise ValueError("Analysis results do not contain the required review and sentiment fields.")

    analyzed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    columns = {name: results.columns.get_loc(name) for name in results.columns}

    def records_to_insert():
        for record in results.itertuples(index=False, name=None):
            review_value = record[columns["Original review"]]
            sentiment_value = record[columns["Predicted sentiment"]]
            if review_value is None or pd.isna(review_value) or not str(review_value).strip():
                continue
            if sentiment_value is None or pd.isna(sentiment_value):
                continue

            review = str(review_value).strip()
            sentiment = str(sentiment_value).strip().title()
            review_date = _date_value(record[columns["Date"]]) if "Date" in columns else None
            source_value = record[columns["Source"]] if "Source" in columns else "Uploaded file"
            source_name = (
                "Uploaded file"
                if source_value is None or pd.isna(source_value) or not str(source_value).strip()
                else str(source_value)
            )
            status_value = record[columns["Status"]] if "Status" in columns else "Analyzed"
            status = (
                "Analyzed"
                if status_value is None or pd.isna(status_value) or not str(status_value).strip()
                else str(status_value)
            )
            yield (
                _dedupe_key(review, sentiment, review_date),
                review,
                sentiment,
                review_date,
                analyzed_at,
                source_name,
                _optional_float(record[columns["Prediction confidence"]])
                if "Prediction confidence" in columns else None,
                _optional_float(record[columns["Positive probability"]])
                if "Positive probability" in columns else None,
                _optional_float(record[columns["Negative probability"]])
                if "Negative probability" in columns else None,
                status,
                json.dumps(record[columns["Recommendations"]], ensure_ascii=False)
                if "Recommendations" in columns and isinstance(record[columns["Recommendations"]], (list, tuple))
                else None,
            )

    try:
        initialize_database()
        with _connect() as connection:
            before = connection.total_changes
            connection.executemany(
                """
                INSERT OR IGNORE INTO analyzed_reviews (
                    dedupe_key, review_text, predicted_sentiment, review_date,
                    analyzed_at, source_filename, confidence,
                    positive_probability, negative_probability, status, recommendations
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                records_to_insert(),
            )
            return connection.total_changes - before
    except sqlite3.Error as error:
        raise ReviewStoreError(
            "Analysis completed, but review history could not be saved. Check the project data folder permissions."
        ) from error


def get_saved_reviews() -> pd.DataFrame:
    """Load saved analyzed reviews in chronological and stable display order."""
    initialize_database()
    try:
        with _connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    id AS "Record ID",
                    review_text AS "Original review",
                    predicted_sentiment AS "Predicted sentiment",
                    review_date AS "Review date",
                    analyzed_at AS "Analysis date",
                    source_filename AS "Source filename",
                    confidence AS "Prediction confidence",
                    positive_probability AS "Positive probability",
                    negative_probability AS "Negative probability",
                    status AS "Status",
                    recommendations AS "Recommendations"
                FROM analyzed_reviews
                ORDER BY analyzed_at, id
                """
            ).fetchall()
    except sqlite3.Error as error:
        raise ReviewStoreError("Saved review history could not be loaded.") from error

    frame = pd.DataFrame([dict(row) for row in rows], columns=DATABASE_COLUMNS)
    frame["Recommendations"] = frame["Recommendations"].map(_decode_recommendations)
    for column in ("Review date", "Analysis date"):
        frame[column] = pd.to_datetime(frame[column], errors="coerce", utc=True).dt.tz_convert(None)
    return frame


def _decode_recommendations(value):
    if not value:
        return []
    try:
        decoded = json.loads(value)
        return decoded if isinstance(decoded, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def delete_review(record_id: int) -> bool:
    """Delete one saved review by its local record ID."""
    try:
        initialize_database()
        with _connect() as connection:
            cursor = connection.execute("DELETE FROM analyzed_reviews WHERE id = ?", (int(record_id),))
            return cursor.rowcount > 0
    except (sqlite3.Error, ValueError) as error:
        raise ReviewStoreError("This review could not be deleted from history.") from error


def clear_review_history() -> int:
    """Delete all stored review records and return the number removed."""
    try:
        initialize_database()
        with _connect() as connection:
            cursor = connection.execute("DELETE FROM analyzed_reviews")
            return cursor.rowcount
    except sqlite3.Error as error:
        raise ReviewStoreError("Review history could not be cleared.") from error
