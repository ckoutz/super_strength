import json
from datetime import date

import pandas as pd

from utils import save_log


def test_json_safe_passthrough_and_stringifies_odd_objects():
    for value in ({"a": 1}, "text", 3):
        assert save_log.json_safe(value) is value
    assert save_log.json_safe(date(2025, 1, 1)) == "2025-01-01"


def test_save_log_row_creates_json_csv_and_overwrites_date(tmp_path, monkeypatch):
    path = tmp_path / "training.csv"
    monkeypatch.setattr(save_log, "LOG_PATH", str(path))
    save_log.save_log_row(
        {"date": "2025-01-01", "strength_block": [{"exercise_id": "bench"}], "meta": {"x": 1}}
    )
    saved = pd.read_csv(path)
    assert len(saved) == 1
    assert json.loads(saved.loc[0, "strength_block"]) == [{"exercise_id": "bench"}]
    assert json.loads(saved.loc[0, "meta"]) == {"x": 1}

    save_log.save_log_row(
        {"date": "2025-01-01", "strength_block": [{"exercise_id": "squat"}], "meta": {"x": 2}}
    )
    save_log.save_log_row({"date": "2025-01-02", "strength_block": []})
    saved = pd.read_csv(path)
    assert len(saved) == 2
    assert list(saved["date"]) == ["2025-01-01", "2025-01-02"]
    row = saved[saved["date"] == "2025-01-01"].iloc[0]
    assert json.loads(row["strength_block"]) == [{"exercise_id": "squat"}]
    assert json.loads(row["meta"]) == {"x": 2}
