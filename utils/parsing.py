# utils/parsing.py
"""Shared parsing helpers for specs stored in JSON and values stored in the CSV log."""

from __future__ import annotations

import ast
import json
from typing import Any, Callable, List, Tuple, TypeVar

T = TypeVar("T", int, float)

_DASHES = ("\u2013", "\u2014")


def normalize_dashes(text: str) -> str:
    """Turn en/em dashes into plain hyphens so ranges parse consistently."""
    for dash in _DASHES:
        text = text.replace(dash, "-")
    return text


def parse_range(spec: Any, cast: Callable[[str], T], default: Tuple[T, T]) -> Tuple[T, T]:
    """
    Parse a range spec such as "8-10", "6–7", 10 or None into a (low, high) tuple.

    Falls back to `default` for anything unparseable.
    """
    if isinstance(spec, bool):
        return default
    if isinstance(spec, (int, float)):
        return cast(str(spec)), cast(str(spec))
    if not isinstance(spec, str):
        return default

    s = normalize_dashes(spec)
    parts = [p.strip() for p in s.split("-", 1)] if "-" in s else [s.strip()]
    try:
        values = [cast(p) for p in parts]
    except Exception:
        return default
    if len(values) == 2:
        return values[0], values[1]
    return values[0], values[0]


def parse_int_range(spec: Any, default: Tuple[int, int] = (8, 12)) -> Tuple[int, int]:
    return parse_range(spec, lambda v: int(float(v)), default)


def parse_float_range(spec: Any, default: Tuple[float, float] = (7.0, 7.0)) -> Tuple[float, float]:
    return parse_range(spec, float, default)


def range_low_int(spec: Any, default: int = 0) -> int:
    """Low end of a range spec as an int (e.g. duration_min '30–45' -> 30)."""
    return parse_int_range(spec, default=(default, default))[0]


def safe_int(value: Any, default: int = 3) -> int:
    """Convert a value to int, tolerating None, '', 'nan', NaN floats and junk strings."""
    try:
        if value is None:
            return default
        if isinstance(value, float) and value != value:  # NaN
            return default
        if str(value).strip().lower() in ["", "nan", "none"]:
            return default
        return int(float(value))
    except Exception:
        return default


def parse_log_list(value: Any) -> List[Any]:
    """
    Parse a list column from the training log.

    Handles JSON lists (written by save_log_row), Python literal lists
    (written by older versions), empty strings and NaN. Always returns a list.
    """
    if isinstance(value, list):
        return value
    if not isinstance(value, str):
        return []

    s = value.strip()
    if not s:
        return []

    try:
        parsed = json.loads(s)
    except Exception:
        try:
            parsed = ast.literal_eval(s)
        except Exception:
            return []
    return parsed if isinstance(parsed, list) else []


def parse_log_dicts(value: Any) -> List[dict]:
    """Same as `parse_log_list` but keeps only dict entries."""
    return [e for e in parse_log_list(value) if isinstance(e, dict)]
