# utils/json_store.py
"""Shared helpers for reading and writing the JSON files under data/."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from typing import Any, Dict, List

WEEK_OVERRIDES_PATH = os.path.join("data", "week_overrides.json")


def load_json_file(path: str, default: Any = None) -> Any:
    """Load JSON from `path`, returning `default` if it is missing or unreadable."""
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        return default


def load_json_dict(path: str) -> Dict[str, Any]:
    """Load a JSON object from `path`, returning {} for anything else."""
    data = load_json_file(path, default={})
    return data if isinstance(data, dict) else {}


def save_json_file(path: str, data: Any) -> None:
    """Write `data` as indented JSON, creating the parent folder if needed."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def week_monday(any_date: date) -> date:
    """Return Monday of the ISO week containing `any_date`."""
    return any_date - timedelta(days=any_date.weekday())


def load_week_overrides() -> Dict[str, Dict[str, List[str]]]:
    """
    Load dynamic weekly overrides written by the Weekly page.

    Structure:
    {
      "2025-12-08": {        # week_start (Monday)
        "0": ["workout_A"],
        "1": ["Z2_run"],
        ...
      },
      ...
    }

    Single-string values are normalized to one-element lists.
    """
    data = load_json_dict(WEEK_OVERRIDES_PATH)
    for week_start, mapping in data.items():
        if not isinstance(mapping, dict):
            continue
        for dow, value in mapping.items():
            if not isinstance(value, list):
                data[week_start][dow] = [value]
    return data


def save_week_overrides(data: Dict[str, Dict[str, List[str]]]) -> None:
    save_json_file(WEEK_OVERRIDES_PATH, data)
