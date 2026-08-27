from datetime import date
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

from utils.parsing import parse_float_range, parse_int_range, parse_log_dicts


LOG_FILE = "training_log.csv"


# -----------------------------
# Log loading + parsing
# -----------------------------

def load_log() -> pd.DataFrame:
    """Load training_log.csv if it exists, else empty DataFrame."""
    try:
        df = pd.read_csv(LOG_FILE, parse_dates=["date"])
        df["date"] = df["date"].dt.date
    except FileNotFoundError:
        df = pd.DataFrame()
    return df


def _iter_strength_entries(df: pd.DataFrame) -> Iterator[Tuple[Any, Dict[str, Any]]]:
    """
    Yield (row_date, entry_dict) for each strength entry in the log.

    Expects a column 'strength_block' that is a serialized list of dicts:
    [
      {"exercise_id": "bench", "sets": 4, "reps": "8-10", "weight": 115, "rpe": 7},
      ...
    ]
    """
    if df.empty or "strength_block" not in df.columns:
        return

    for _, row in df.iterrows():
        for entry in parse_log_dicts(row.get("strength_block", "")):
            yield row["date"], entry


def get_last_strength_entry(
    df: pd.DataFrame,
    current_date: date,
    exercise_id: str,
) -> Optional[Dict[str, Any]]:
    """
    Return the most recent logged set for this exercise_id before current_date.
    """
    if df.empty:
        return None

    df_past = df[df["date"] < current_date]
    if df_past.empty:
        return None

    # Sort descending by date
    df_past = df_past.sort_values("date", ascending=False)

    for row_date, entry in _iter_strength_entries(df_past):
        if entry.get("exercise_id") == exercise_id:
            out = entry.copy()
            out["date"] = row_date
            return out

    return None


# -----------------------------
# Hypertrophy suggestion logic
# -----------------------------

def _parse_rep_range(rep_spec) -> Tuple[int, int]:
    """
    Parse reps spec from workouts.json.

    Examples:
      "8-10" -> (8, 10)
      "8–10" (en dash) -> (8, 10)
      10 -> (10, 10)
    """
    return parse_int_range(rep_spec, default=(8, 12))


def _parse_rpe(rpe_spec) -> Tuple[float, float]:
    """
    Parse RPE spec from workouts.json.

    Examples:
      "7" -> (7, 7)
      "6–7" -> (6, 7)
    """
    return parse_float_range(rpe_spec, default=(7.0, 7.0))


def _is_lower_body(exercise_id: str) -> bool:
    lower_keywords = ["deadlift", "rdl", "squat", "lunge", "split", "hip", "step"]
    return any(k in exercise_id.lower() for k in lower_keywords)


def _suggest_weight(
    exercise_id: str,
    target_rpe_low: float,
    target_rpe_high: float,
    last: Optional[Dict[str, Any]],
) -> Optional[float]:
    """
    Simple load progression logic:
      - if last RPE <= target_low - 1 → increase weight
      - if within target range → keep same
      - if last RPE > target_high → reduce weight a bit
    """
    if not last:
        # No history → let user pick; we don't guess blindly
        return None

    try:
        last_weight = float(last.get("weight", 0))
        last_rpe = float(last.get("rpe", 0))
    except Exception:
        return None

    if last_weight <= 0:
        return None

    # Choose increment size
    if _is_lower_body(exercise_id):
        small_inc = 5.0
        big_inc = 10.0
    else:
        small_inc = 2.5
        big_inc = 5.0

    # Very rough 5% unit for reductions
    red_factor = 0.95

    # Rules
    if last_rpe <= (target_rpe_low - 1):
        # Too easy → increase more aggressively for lower RPE
        if last_rpe <= (target_rpe_low - 2):
            return last_weight + big_inc
        return last_weight + small_inc

    if target_rpe_low <= last_rpe <= target_rpe_high:
        # Exactly where we want → keep weight
        return last_weight

    if last_rpe > target_rpe_high:
        # Too hard → reduce a bit
        return round(last_weight * red_factor, 1)

    # Fallback
    return last_weight


def _suggest_sets(
    base_sets: int,
    fatigue_score: Optional[float],
    last_rpe: Optional[float],
    primary: bool,
) -> int:
    """
    Adjust sets up or down based on fatigue and last RPE.

    fatigue_score: 1–5 (1 = wrecked, 5 = amazing) or None.
    primary: True for main lifts (bench, deadlift, etc.), False for accessories.
    """
    sets = base_sets

    if fatigue_score is None and last_rpe is None:
        return sets

    # If fatigue is low and last RPE was high → trim volume
    if (fatigue_score is not None and fatigue_score <= 2) or (
        last_rpe is not None and last_rpe >= 9
    ):
        return max(sets - 1, 1)

    # If fatigue is good and last RPE was easy → maybe add a set (mostly accessories)
    if (fatigue_score is not None and fatigue_score >= 4) and (
        last_rpe is not None and last_rpe <= 6
    ):
        if not primary:
            return sets + 1

    return sets


def _suggest_reps(rep_low: int, rep_high: int, last_rpe: Optional[float]) -> int:
    """
    If last session was easy → push toward upper end.
    If last session was very hard → lower end.
    Otherwise → middle.
    """
    if rep_low == rep_high:
        return rep_low

    if last_rpe is None:
        return rep_high  # default to higher reps for hypertrophy

    mid = (rep_low + rep_high) // 2

    if last_rpe <= 6:
        return rep_high
    if last_rpe >= 9:
        return rep_low
    return mid


# (block_key, is_primary, default reps spec, default rpe spec)
_BLOCK_SPECS: Tuple[Tuple[str, bool, str, str], ...] = (
    ("primary", True, "8-12", "7"),
    ("accessories", False, "10-15", "8"),
)


def _suggest_for_block(
    df_log: pd.DataFrame,
    selected_date: date,
    block: Dict[str, Any],
    primary: bool,
    reps_default: str,
    rpe_default: str,
    fatigue_score: Optional[float],
) -> Dict[str, Any]:
    """Build the suggestion dict for a single lift entry of a workout."""
    ex_id = block["exercise_id"]
    base_sets = int(block.get("sets", 3))
    rep_low, rep_high = _parse_rep_range(block.get("reps", reps_default))
    rpe_low, rpe_high = _parse_rpe(block.get("rpe", rpe_default))

    last = get_last_strength_entry(df_log, selected_date, ex_id)
    last_rpe = float(last.get("rpe")) if last and "rpe" in last else None

    if last:
        reason = (
            f"Last {ex_id} on {last['date']}: {last.get('weight')} x {last.get('reps')} @ RPE {last.get('rpe')}."
        )
    else:
        reason = f"No prior log for {ex_id}; using base sets/reps."

    return {
        "sets": _suggest_sets(base_sets, fatigue_score, last_rpe, primary=primary),
        "reps": _suggest_reps(rep_low, rep_high, last_rpe),
        "weight": _suggest_weight(ex_id, rpe_low, rpe_high, last),
        "target_rpe": block.get("rpe", rpe_default),
        "primary": primary,
        "reason": reason,
    }


def get_hypertrophy_suggestions(
    selected_date: date,
    workout_ids: List[str],
    workouts_flat: Dict[str, Dict[str, Any]],
    fatigue_score: Optional[float] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Main entrypoint.

    Returns:
      {
        "bench": {
           "sets": 4,
           "reps": 10,
           "weight": 120,
           "target_rpe": "7",
           "reason": "Last 115 x 10 @ RPE 6 → bump weight slightly."
        },
        ...
      }
    """
    df_log = load_log()
    suggestions: Dict[str, Dict[str, Any]] = {}

    for w_id in workout_ids:
        workout = workouts_flat.get(w_id)
        if not workout:
            continue

        for block_key, primary, reps_default, rpe_default in _BLOCK_SPECS:
            for block in workout.get(block_key, []) or []:
                ex_id = block["exercise_id"]
                suggestions[ex_id] = _suggest_for_block(
                    df_log,
                    selected_date,
                    block,
                    primary=primary,
                    reps_default=reps_default,
                    rpe_default=rpe_default,
                    fatigue_score=fatigue_score,
                )

    return suggestions
