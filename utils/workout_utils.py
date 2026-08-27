# utils/workout_utils.py
"""Shared helpers for working with workouts.json / exercises.json structures."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Iterator, List, Tuple

# Keys of the lift blocks inside a strength workout, in display order.
STRENGTH_BLOCK_KEYS: Tuple[Tuple[str, str], ...] = (
    ("Primary Lifts", "primary"),
    ("Accessories", "accessories"),
)

VARIANT_KEYS = ("full_gym", "hotel_gym", "no_equipment")


def dedupe_preserve_order(items: Iterable[str]) -> List[str]:
    seen = set()
    clean: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            clean.append(item)
    return clean


def flatten_workouts(workouts_raw: Any) -> Dict[str, Dict[str, Any]]:
    """
    Flatten the category → {workout_id: workout} structure of workouts.json
    into {"workout_A": {...}, "Z2_run": {...}, ...}.
    """
    workouts: Dict[str, Dict[str, Any]] = {}
    if not isinstance(workouts_raw, dict):
        return workouts
    for group in workouts_raw.values():
        if isinstance(group, dict):
            for wid, wdata in group.items():
                workouts[str(wid)] = wdata
    return workouts


def is_strength_workout(w: Dict[str, Any]) -> bool:
    return w.get("display_type") == "strength_block"


def is_cardio_workout(w: Dict[str, Any]) -> bool:
    dt = str(w.get("display_type", ""))
    if dt.startswith("cardio") or dt.startswith("swim") or dt == "brick_dual":
        return True
    return dt in ["recovery", "mobility"]


def iter_lifts(w: Dict[str, Any]) -> Iterator[Tuple[str, Dict[str, Any]]]:
    """Yield (block_key, lift) for every lift in a strength workout."""
    for _, block_key in STRENGTH_BLOCK_KEYS:
        for lift in w.get(block_key, []) or []:
            if isinstance(lift, dict):
                yield block_key, lift


def summarize_workout_line(w: Dict[str, Any], exercises: Dict[str, Dict[str, Any]]) -> str:
    """
    One clean line describing a workout, e.g.
    Bench Press · Romanian Deadlift · Incline Press · Laterals
    """
    if not w:
        return "[Missing]"

    names: List[str] = []
    if is_strength_workout(w):
        for _, lift in iter_lifts(w):
            ex_id = lift.get("exercise_id")
            if not ex_id:
                continue
            names.append(exercises.get(ex_id, {}).get("name", ex_id))
    else:
        # For cardio / other, just use the workout name + focus
        names = [v for v in [w.get("name", ""), w.get("focus", "")] if v]

    clean = dedupe_preserve_order(names)
    return " · ".join(clean) if clean else "[No exercise list]"


def get_variant_options(ex_id: str, ex_def: Dict[str, Any]) -> List[str]:
    """
    Build the list of variant labels for an exercise from exercises.json.
    Uses full_gym / hotel_gym / no_equipment plus the base name.
    """
    base_name = ex_def.get("name", ex_id)
    variants = [ex_def.get(key) for key in VARIANT_KEYS]
    variants.append(base_name)

    clean = dedupe_preserve_order([v for v in variants if v])
    return clean if clean else [base_name]


def strength_exercise_ids(exercises: Dict[str, Dict[str, Any]]) -> List[str]:
    """All strength-category exercises from exercises.json."""
    return [ex_id for ex_id, ex_def in exercises.items() if ex_def.get("category") == "strength"]


def cardio_workout_ids(workouts: Dict[str, Dict[str, Any]]) -> List[str]:
    """All cardio-type workouts from workouts.json."""
    return [wid for wid, w in workouts.items() if is_cardio_workout(w)]


def workout_ids_matching(
    workout_ids: Iterable[str],
    workouts: Dict[str, Dict[str, Any]],
    predicate,
) -> List[str]:
    """Keep the ids that exist in `workouts` and whose workout satisfies `predicate`."""
    return [wid for wid in workout_ids if wid in workouts and predicate(workouts[wid])]
