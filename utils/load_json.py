import os

from utils.json_store import load_json_dict


# -----------------------------
# Load workouts.json
# -----------------------------
def load_workouts(path: str) -> dict:
    return load_json_dict(path)


# -----------------------------
# Load exercises.json
# -----------------------------
def load_exercises(path: str) -> dict:
    return load_json_dict(path)


# -----------------------------
# Load all phase JSON files
# -----------------------------
def load_phases(folder: str) -> dict:
    phases = {}
    for file in os.listdir(folder):
        if file.lower().endswith(".json"):
            phase_name = file.replace(".json", "")
            phases[phase_name] = load_json_dict(os.path.join(folder, file))
    return phases
