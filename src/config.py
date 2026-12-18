"""
config.py - Reads the folder locations from config.yaml

Purpose:
    Every script gets its folders from here instead of having them typed into
    the code. To run the tests on a different set of photos (for example the
    real Ammolite photos, once they are available), change config.yaml only.

How it works:
    - Reads config.yaml if it exists, otherwise config.example.yaml.
    - Only simple "name: value" lines are read, so no extra package is needed.
    - Any setting that is missing falls back to the default below.
    - Folders are relative to where you run the script from (the project folder).
"""

from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent

# Used when a setting is missing from the config file
DEFAULTS = {
    "synthetic_dir": "data/synthetic",            # synthetic gems made by generate_synthetic.py
    "two_angle_dir": "data/two_angle",            # angle A / angle B photos made by generate_two_angle.py
    "real_photos_dir": "data/controlled/ammolite",  # real Ammolite photos (never committed)
    "results_dir": "results",                     # where scores, charts and test photos are saved
}


def read_settings():
    """Read the "name: value" lines from config.yaml (or config.example.yaml)."""
    settings = dict(DEFAULTS)
    path = PROJECT / "config.yaml"
    if not path.exists():
        path = PROJECT / "config.example.yaml"
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.split("#")[0].strip()      # skip comments
            if ":" in line:
                name, value = line.split(":", 1)
                if value.strip():
                    settings[name.strip()] = value.strip().strip("'\"")
    return settings


SETTINGS = read_settings()


def folder(name):
    """The folder for one setting, e.g. folder("results_dir")."""
    return Path(SETTINGS[name]).expanduser()
