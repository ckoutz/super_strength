# utils/manage_overrides.py

from datetime import date, timedelta

from utils.json_store import load_json_dict, save_json_file

OVERRIDES_PATH = "data/schedule_overrides.json"


# ---------------------------------------------------------
# Load + Save helpers
# ---------------------------------------------------------

def load_overrides() -> dict:
    """Load override map stored as { 'YYYY-MM-DD': { override data } }."""
    return load_json_dict(OVERRIDES_PATH)


def save_overrides(data: dict):
    """Write override dictionary back to disk."""
    save_json_file(OVERRIDES_PATH, data)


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
