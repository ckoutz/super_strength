from datetime import date

import pandas as pd
import pytest

from utils import hypertrophy


def test_load_log_missing_and_parses_dates(tmp_path, monkeypatch):
    missing = tmp_path / "missing.csv"
    monkeypatch.setattr(hypertrophy, "LOG_FILE", str(missing))
    assert hypertrophy.load_log().empty

    csv = tmp_path / "log.csv"
    csv.write_text("date,strength_block\n2025-01-02,[]\n")
    monkeypatch.setattr(hypertrophy, "LOG_FILE", str(csv))
    loaded = hypertrophy.load_log()
    assert loaded.loc[0, "date"] == date(2025, 1, 2)
    assert isinstance(loaded.loc[0, "date"], date)


@pytest.mark.parametrize(
    "df",
    [
        pd.DataFrame(),
        pd.DataFrame({"date": [date(2025, 1, 1)]}),
    ],
)
def test_get_last_strength_entry_handles_empty_or_missing_column(df):
    assert hypertrophy.get_last_strength_entry(
        df, date(2025, 1, 10), "bench"
    ) is None


def test_get_last_strength_entry_skips_bad_blocks_and_entries():
    df = pd.DataFrame(
        {
            "date": [
                date(2025, 1, 1),
                date(2025, 1, 2),
                date(2025, 1, 3),
                date(2025, 1, 4),
                date(2025, 1, 5),
                date(2025, 1, 6),
            ],
            "strength_block": [
                None,
                " ",
                "not python",
                "{'exercise_id': 'bench'}",
                "[1, 'bad']",
                "[{'exercise_id': 'bench', 'weight': 100}]",
            ],
        }
    )
    result = hypertrophy.get_last_strength_entry(
        df, date(2025, 1, 10), "bench"
    )
    assert result == {
        "exercise_id": "bench",
        "weight": 100,
        "date": date(2025, 1, 6),
    }


def test_get_last_strength_entry_returns_latest_past_and_skips_current_future():
    df = pd.DataFrame(
        {
            "date": [date(2025, 1, 2), date(2025, 1, 5), date(2025, 1, 10)],
            "strength_block": [
                "[{'exercise_id': 'bench', 'weight': 90}]",
                "[{'exercise_id': 'bench', 'weight': 100}]",
                "[{'exercise_id': 'bench', 'weight': 200}]",
            ],
        }
    )
    result = hypertrophy.get_last_strength_entry(
        df, date(2025, 1, 10), "bench"
    )
    assert result["weight"] == 100
    assert result["date"] == date(2025, 1, 5)
    assert hypertrophy.get_last_strength_entry(
        df, date(2025, 1, 1), "bench"
    ) is None


@pytest.mark.parametrize(
    "value, expected",
    [
        (10, (10, 10)),
        ("8-10", (8, 10)),
        ("8–10", (8, 10)),
        ("10", (10, 10)),
        ("8-bad", (8, 12)),
        ("abc", (8, 12)),
        (None, (8, 12)),
    ],
)
def test_parse_rep_range(value, expected):
    assert hypertrophy._parse_rep_range(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (8, (8.0, 8.0)),
        ("6-7", (6.0, 7.0)),
        ("6–7", (6.0, 7.0)),
        ("7", (7.0, 7.0)),
        ("6-bad", (7.0, 7.0)),
        ("garbage", (7.0, 7.0)),
        (None, (7.0, 7.0)),
    ],
)
def test_parse_rpe(value, expected):
    assert hypertrophy._parse_rpe(value) == expected


@pytest.mark.parametrize(
    "exercise, rpe, expected",
    [
        ("bench", 5, 105),
        ("bench", 6, 102.5),
        ("bench", 7, 100),
        ("bench", 9, 95.0),
        ("deadlift", 5, 110),
        ("deadlift", 6, 105),
    ],
)
def test_suggest_weight_progression(exercise, rpe, expected):
    assert hypertrophy._suggest_weight(exercise, 7, 8, {"weight": 100, "rpe": rpe}) == expected


def test_suggest_weight_fallbacks():
    assert hypertrophy._suggest_weight("bench", 7, 8, None) is None
    assert hypertrophy._suggest_weight("bench", 7, 8, {"weight": "bad", "rpe": 7}) is None
    assert hypertrophy._suggest_weight("bench", 7, 8, {"weight": 0, "rpe": 7}) is None
    assert hypertrophy._suggest_weight("bench", 7, 8, {"weight": 100, "rpe": float("nan")}) == 100


@pytest.mark.parametrize(
    "fatigue,last_rpe,primary,expected",
    [
        (None, None, True, 3),
        (2, None, True, 2),
        (None, 9, True, 2),
        (4, 6, False, 4),
        (4, 6, True, 3),
        (3, 7, False, 3),
    ],
)
def test_suggest_sets(fatigue, last_rpe, primary, expected):
    assert hypertrophy._suggest_sets(3, fatigue, last_rpe, primary) == expected


def test_suggest_sets_floors_at_one():
    assert hypertrophy._suggest_sets(1, 1, None, primary=True) == 1


def test_suggest_reps():
    assert hypertrophy._suggest_reps(8, 8, 9) == 8
    assert hypertrophy._suggest_reps(8, 12, None) == 12
    assert hypertrophy._suggest_reps(8, 12, 6) == 12
    assert hypertrophy._suggest_reps(8, 12, 9) == 8
    assert hypertrophy._suggest_reps(8, 12, 7) == 10


def test_get_hypertrophy_suggestions_end_to_end(tmp_path, monkeypatch):
    log = tmp_path / "training.csv"
    log.write_text(
            "date,strength_block\n"
        "2025-01-01,\"[{'exercise_id': 'bench', 'sets': 3, 'reps': 8, 'weight': 100, 'rpe': 6}]\"\n"
        "2025-01-01,\"[{'exercise_id': 'curl', 'sets': 2, 'reps': 12, 'weight': 20, 'rpe': 8}]\"\n"
    )
    monkeypatch.setattr(hypertrophy, "LOG_FILE", str(log))
    workouts = {
        "strength": {
            "primary": [
                {"exercise_id": "bench", "sets": 4, "reps": "8-10", "rpe": "7-8"},
                {"exercise_id": "squat", "sets": 3, "reps": 5, "rpe": 7},
            ],
            "accessories": [
                {"exercise_id": "curl", "sets": 2, "reps": "10-12", "rpe": 8}
            ],
        }
    }
    result = hypertrophy.get_hypertrophy_suggestions(
        date(2025, 1, 2), ["unknown", "strength"], workouts, fatigue_score=4
    )
    assert set(result) == {"bench", "squat", "curl"}
    assert result["bench"]["primary"] is True
    assert result["bench"]["target_rpe"] == "7-8"
    assert "bench" in result["bench"]["reason"]
    assert result["bench"]["weight"] == 102.5
    assert result["squat"]["weight"] is None
    assert "No prior log for squat" in result["squat"]["reason"]
    assert result["curl"]["primary"] is False
    assert "Last curl" in result["curl"]["reason"]
