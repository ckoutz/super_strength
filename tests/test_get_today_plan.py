import json
from datetime import date

from utils import get_today_plan as plan


PHASE = {
    "start": "2025-01-06",
    "end": "2025-01-31",
    "days": {"0": "base", "5": ["ALT_SATURDAY", "other"]},
    "weeks": {"1": {"0": "static"}},
}


def test_find_active_phase_hits_boundaries_and_misses():
    phases = {"P": PHASE}
    assert plan.find_active_phase(date(2025, 1, 6), phases) == ("P", PHASE)
    assert plan.find_active_phase(date(2025, 1, 31), phases) == ("P", PHASE)
    assert plan.find_active_phase(date(2025, 2, 1), phases) == (None, None)


def test_get_week_number_is_one_indexed():
    assert plan.get_week_number(date(2025, 1, 6), PHASE) == 1
    assert plan.get_week_number(date(2025, 1, 12), PHASE) == 1
    assert plan.get_week_number(date(2025, 1, 13), PHASE) == 2


def test_get_base_workouts_for_day_normalizes_values():
    assert plan.get_base_workouts_for_day(date(2025, 1, 6), PHASE) == ["base"]
    assert plan.get_base_workouts_for_day(date(2025, 1, 11), PHASE) == [
        "ALT_SATURDAY",
        "other",
    ]
    assert plan.get_base_workouts_for_day(
        date(2025, 1, 7), {"days": {}}
    ) == []


def test_apply_static_overrides_fallbacks_and_hit():
    selected = date(2025, 1, 6)
    base = ["base"]
    assert plan.apply_week_overrides_static(selected, {"start": PHASE["start"]}, base) == base
    assert plan.apply_week_overrides_static(selected, {"start": PHASE["start"], "weeks": {}}, base) == base
    assert plan.apply_week_overrides_static(
        selected, {**PHASE, "weeks": {"2": {"0": "other"}}}, base
    ) == base
    assert plan.apply_week_overrides_static(
        selected, {**PHASE, "weeks": {"1": {"1": "other"}}}, base
    ) == base
    assert plan.apply_week_overrides_static(selected, PHASE, base) == ["static"]


def test_resolve_alt_saturday():
    saturday_odd = date(2025, 1, 11)
    saturday_even = date(2025, 1, 18)
    assert plan.resolve_alt_saturday(saturday_odd, ["x"], PHASE) == ["x"]
    assert plan.resolve_alt_saturday(date(2025, 1, 6), ["ALT_SATURDAY"], PHASE) == [
        "ALT_SATURDAY"
    ]
    assert plan.resolve_alt_saturday(
        saturday_odd, ["x", "ALT_SATURDAY", "y"], PHASE
    ) == ["x", "workout_A", "y"]
    assert plan.resolve_alt_saturday(saturday_even, ["ALT_SATURDAY"], PHASE) == [
        "workout_B"
    ]


def test_load_week_overrides_fallbacks_and_list_coercion(tmp_path, monkeypatch):
    path = tmp_path / "week.json"
    monkeypatch.setattr(plan, "WEEK_OVERRIDES_PATH", str(path))
    assert plan._load_week_overrides() == {}
    path.write_text("{bad")
    assert plan._load_week_overrides() == {}
    path.write_text(json.dumps({"2025-01-06": {"0": "replacement"}, "bad": "scalar"}))
    assert plan._load_week_overrides() == {
        "2025-01-06": {"0": ["replacement"]},
        "bad": "scalar",
    }


def test_apply_dynamic_overrides_fallbacks_and_hit(tmp_path, monkeypatch):
    path = tmp_path / "week.json"
    monkeypatch.setattr(plan, "WEEK_OVERRIDES_PATH", str(path))
    selected = date(2025, 1, 7)
    assert plan.apply_dynamic_week_overrides(selected, ["base"]) == ["base"]
    path.write_text(json.dumps({"2025-01-13": {"1": "other"}}))
    assert plan.apply_dynamic_week_overrides(selected, ["base"]) == ["base"]
    path.write_text(json.dumps({"2025-01-06": {"0": ["monday"]}}))
    assert plan.apply_dynamic_week_overrides(selected, ["base"]) == ["base"]
    path.write_text(json.dumps({"2025-01-06": {"1": "dynamic"}}))
    assert plan.apply_dynamic_week_overrides(selected, ["base"]) == ["dynamic"]


def test_get_today_plan_shapes_and_dynamic_override_wins(tmp_path, monkeypatch):
    path = tmp_path / "week.json"
    monkeypatch.setattr(plan, "WEEK_OVERRIDES_PATH", str(path))
    phases = {"P": {**PHASE, "weeks": {}}}
    assert plan.get_today_plan(date(2025, 2, 1), phases) == ("Off-plan", None, [])
    phases_empty = {"P": {**PHASE, "days": {}}}
    assert plan.get_today_plan(date(2025, 1, 7), phases_empty) == ("P", None, [])
    one_phase = {"P": {**PHASE, "days": {"1": "one"}, "weeks": {}}}
    assert plan.get_today_plan(date(2025, 1, 7), one_phase) == ("P", "one", [])
    two_phase = {"P": {**PHASE, "weeks": {}}}
    assert plan.get_today_plan(date(2025, 1, 11), two_phase) == (
        "P",
        "workout_A",
        ["other"],
    )
    path.write_text(json.dumps({"2025-01-06": {"0": "dynamic"}}))
    assert plan.get_today_plan(date(2025, 1, 6), phases) == ("P", "dynamic", [])
