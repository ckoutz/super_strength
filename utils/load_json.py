import json
import os


def _load_json_file(path: str):
    """Load a JSON file, raising an error that names the offending file."""
    with open(path, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {path}: {e}") from e


# -----------------------------
# Load workouts.json
# -----------------------------
def load_workouts(path: str) -> dict:
    return _load_json_file(path)


# -----------------------------
# Load exercises.json
# -----------------------------
def load_exercises(path: str) -> dict:
    return _load_json_file(path)


# -----------------------------
# Load all phase JSON files
# -----------------------------
def load_phases(folder: str) -> dict:
    phases = {}
    for file in os.listdir(folder):
        if file.lower().endswith(".json"):
            phase_name = file.replace(".json", "")
            phases[phase_name] = _load_json_file(os.path.join(folder, file))
    return phases
