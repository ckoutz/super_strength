# utils/log_queries.py
"""Shared helpers for querying the training log."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd


def find_saved_entry(
    entries: List[Dict[str, Any]],
    field: str,
    value: str,
    origin: str,
) -> Optional[Dict[str, Any]]:
    """
    Find a previously logged entry whose `field` equals `value`.

    Prefers an entry with a matching `origin` ('primary', 'secondary', 'manual',
    'extra', 'scheduled'), then falls back to any entry with the same `field`.
    """
    if not entries:
        return None
    for entry in entries:
        if entry.get(field) == value and entry.get("origin") == origin:
            return entry
    for entry in entries:
        if entry.get(field) == value:
            return entry
    return None


def filter_date_range(df: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Rows whose 'date' falls in the inclusive range, sorted by date."""
    if df.empty or "date" not in df.columns:
        return df
    mask = (df["date"] >= start) & (df["date"] <= end)
    return df.loc[mask].sort_values("date")
