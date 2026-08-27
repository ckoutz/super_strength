import json

from utils.load_json import load_exercises, load_phases, load_workouts


def test_load_workouts_and_exercises(tmp_path):
    workouts = tmp_path / "workouts.json"
    exercises = tmp_path / "exercises.json"
    workouts.write_text(json.dumps({"w": {"primary": []}}))
    exercises.write_text(json.dumps({"bench": {"name": "Bench"}}))
    assert load_workouts(str(workouts)) == {"w": {"primary": []}}
    assert load_exercises(str(exercises)) == {"bench": {"name": "Bench"}}


def test_load_phases_reads_only_json_and_uses_stems(tmp_path):
    (tmp_path / "phase_a.json").write_text(json.dumps({"start": "2025-01-01"}))
    (tmp_path / "phase_b.json").write_text(json.dumps({"start": "2025-02-01"}))
    (tmp_path / "notes.txt").write_text("ignore me")
    assert load_phases(str(tmp_path)) == {
        "phase_a": {"start": "2025-01-01"},
        "phase_b": {"start": "2025-02-01"},
    }
