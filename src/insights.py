"""Date-aware aggregation helpers for ReviewSense AI business insights."""

from __future__ import annotations

import pandas as pd


SENTIMENT_COLUMNS = ["Positive reviews", "Negative reviews"]


def parse_date_column(records: pd.DataFrame, column: str) -> pd.Series:
    """Parse date-like values safely into timezone-naive UTC timestamps."""
    if column not in records.columns:
        return pd.Series(pd.NaT, index=records.index, dtype="datetime64[ns]")
    return pd.to_datetime(
        records[column], errors="coerce", utc=True, format="mixed"
    ).dt.tz_convert(None)


def dated_records(records: pd.DataFrame) -> pd.DataFrame:
    """Return prediction rows that have a usable original review date."""
    if records.empty:
        return records.assign(_review_date=pd.Series(dtype="datetime64[ns]"))
    work = records.copy()
    work["_review_date"] = parse_date_column(work, "Review date")
    work["_sentiment"] = work["Predicted sentiment"].astype(str).str.casefold()
    return work[work["_review_date"].notna() & work["_sentiment"].isin({"positive", "negative"})].copy()


def aggregate_sentiment_trend(records: pd.DataFrame, period: str = "weekly") -> pd.DataFrame:
    """Group actual predictions by their original review day, week, or month."""
    if period not in {"daily", "weekly", "monthly"}:
        raise ValueError("Period must be 'daily', 'weekly', or 'monthly'.")
    work = dated_records(records)
    if work.empty:
        return pd.DataFrame(
            columns=[*SENTIMENT_COLUMNS, "Total reviews", "Positive %", "Negative %"],
            index=pd.DatetimeIndex([], name="Period"),
        )

    frequency = {"daily": "D", "weekly": "W-SUN", "monthly": "M"}[period]
    work["_period"] = work["_review_date"].dt.to_period(frequency)
    counts = work.groupby(["_period", "_sentiment"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=["positive", "negative"], fill_value=0)
    all_periods = pd.period_range(counts.index.min(), counts.index.max(), freq=frequency)
    counts = counts.reindex(all_periods, fill_value=0)
    counts.columns = SENTIMENT_COLUMNS
    counts.index = counts.index.to_timestamp(how="start")
    counts.index.name = "Period"
    counts["Total reviews"] = counts[SENTIMENT_COLUMNS].sum(axis=1)
    totals = counts["Total reviews"].replace(0, pd.NA)
    counts["Positive %"] = counts["Positive reviews"].div(totals).mul(100).fillna(0)
    counts["Negative %"] = counts["Negative reviews"].div(totals).mul(100).fillna(0)
    return counts


def compare_latest_period(
    all_records: pd.DataFrame,
    selected_records: pd.DataFrame,
    period: str = "weekly",
) -> dict[str, object] | None:
    """Compare the latest selected calendar period with its actual predecessor."""
    frequency = "W-SUN" if period == "weekly" else "M" if period == "monthly" else None
    if frequency is None:
        raise ValueError("Period must be 'weekly' or 'monthly'.")
    selected = dated_records(selected_records)
    all_dated = dated_records(all_records)
    if selected.empty:
        return None

    selected_periods = selected["_review_date"].dt.to_period(frequency)
    latest_period = selected_periods.max()
    current = selected[selected_periods.eq(latest_period)]
    all_periods = all_dated["_review_date"].dt.to_period(frequency)
    previous_period = latest_period - 1
    previous = all_dated[all_periods.eq(previous_period)]

    def summary(frame: pd.DataFrame) -> dict[str, float | int | None]:
        positive = int(frame["_sentiment"].eq("positive").sum())
        negative = int(frame["_sentiment"].eq("negative").sum())
        total = positive + negative
        return {
            "total": total,
            "positive": positive,
            "negative": negative,
            "positive_pct": positive / total * 100 if total else None,
            "negative_pct": negative / total * 100 if total else None,
        }

    return {
        "period": str(latest_period),
        "previous_period": str(previous_period),
        "current": summary(current),
        "previous": summary(previous),
        "has_previous": not previous.empty,
    }


def aggregate_analysis_activity(records: pd.DataFrame, period: str = "weekly") -> pd.DataFrame:
    """Count saved analyses by analysis timestamp, not by customer review date."""
    if period not in {"weekly", "monthly"}:
        raise ValueError("Period must be 'weekly' or 'monthly'.")
    if records.empty or "Analysis date" not in records.columns:
        return pd.DataFrame(columns=["Reviews analyzed"], index=pd.DatetimeIndex([], name="Period"))
    dates = parse_date_column(records, "Analysis date")
    dates = dates.dropna()
    if dates.empty:
        return pd.DataFrame(columns=["Reviews analyzed"], index=pd.DatetimeIndex([], name="Period"))
    frequency = "W-SUN" if period == "weekly" else "M"
    periods = dates.dt.to_period(frequency)
    counts = periods.value_counts().sort_index().rename("Reviews analyzed")
    all_periods = pd.period_range(counts.index.min(), counts.index.max(), freq=frequency)
    counts = counts.reindex(all_periods, fill_value=0)
    counts.index = counts.index.to_timestamp(how="start")
    counts.index.name = "Period"
    return counts.to_frame()
