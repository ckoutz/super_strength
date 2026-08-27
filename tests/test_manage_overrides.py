import json
from datetime import date

from utils import manage_overrides


def test_load_overrides_fallbacks_and_valid_dict(tmp_path, monkeypatch):
    path = tmp_path / "overrides.json"
    monkeypatch.setattr(manage_overrides, "OVERRIDES_PATH", str(path))
    assert manage_overrides.load_overrides() == {}
    path.write_text("{bad")
    assert manage_overrides.load_overrides() == {}
    path.write_text(json.dumps(["not", "a", "dict"]))
    assert manage_overrides.load_overrides() == {}
    value = {"2025-01-01": {"workout": "x"}}
    path.write_text(json.dumps(value))
    assert manage_overrides.load_overrides() == value


def test_save_overrides_round_trips(tmp_path, monkeypatch):
    monkeypatch.setattr(manage_overrides, "OVERRIDES_PATH", str(tmp_path / "o.json"))
    value = {"2025-01-01": {"workout": "x"}}
    manage_overrides.save_overrides(value)
    assert manage_overrides.load_overrides() == value


def test_reset_week_removes_only_inclusive_range(tmp_path, monkeypatch):
    path = tmp_path / "o.json"
    monkeypatch.setattr(manage_overrides, "OVERRIDES_PATH", str(path))
    value = {
        "2025-01-05": {"x": 1},
        "2025-01-06": {"x": 2},
        "2025-01-08": {"x": 3},
        "2025-01-10": {"x": 4},
    }
    manage_overrides.save_overrides(value)
    assert manage_overrides.reset_week(date(2025, 1, 6), date(2025, 1, 8)) == 2
    assert manage_overrides.load_overrides() == {
        "2025-01-05": {"x": 1},
        "2025-01-10": {"x": 4},
    }
    assert manage_overrides.reset_week(date(2025, 2, 1), date(2025, 2, 2)) == 0
