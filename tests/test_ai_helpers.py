from utils.ai_helpers import suggest_weight


def test_suggest_weight_uses_latest_truthy_history():
    history = [
        {"exercise_id": "bench", "weight": 90},
        {"exercise_id": "bench", "weight": 0},
        {"exercise_id": "bench", "weight": 100},
    ]
    assert suggest_weight("bench", history, "7") == 100


def test_suggest_weight_defaults_and_unknown():
    assert suggest_weight("bench", [], "7") == "95"
    assert suggest_weight("bench", [{"exercise_id": "row", "weight": 40}], "7") == "95"
    assert suggest_weight("not-real", [], "7") == "0"
