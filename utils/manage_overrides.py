# utils/manage_overrides.py

import json
import os
from datetime import date, timedelta

OVERRIDES_PATH = "data/schedule_overrides.json"


# ---------------------------------------------------------
# Load + Save helpers
# ---------------------------------------------------------

def load_overrides() -> dict:
    """Load override map stored as { 'YYYY-MM-DD': { override data } }.

    Raises ValueError if the file exists but contains invalid JSON, so
    callers don't silently overwrite a corrupt file with an empty map.
    """
    if not os.path.exists(OVERRIDES_PATH):
        return {}
    with open(OVERRIDES_PATH, "r") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {OVERRIDES_PATH}: {e}") from e
    return data if isinstance(data, dict) else {}


def save_overrides(data: dict):
    """Write override dictionary back to disk."""
    with open(OVERRIDES_PATH, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------------------------------------
# Reset week
# ---------------------------------------------------------

def reset_week(start_date: date, end_date: date) -> int:
    """
    Remove ALL overrides between start_date → end_date, inclusive.
    Returns count of overrides removed.
    """
    overrides = load_overrides()
    to_delete = []

    cur = start_date
    while cur <= end_date:
        d_str = str(cur)
        if d_str in overrides:
            to_delete.append(d_str)
        cur += timedelta(days=1)

    for d in to_delete:
        del overrides[d]

    save_overrides(overrides)

    return len(to_delete)
