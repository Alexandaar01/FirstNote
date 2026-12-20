"""App settings, kept in a small file in your app data folder.

Every setting that would use the internet is OFF until you turn it on.
"""

import json
import os

DEFAULTS = {
    "check_updates_on_start": False,   # opt-in: asks GitHub if a new version exists
    "update_library_weekly": False,    # opt-in: refresh installed song sources about once a week
    "theme": "dark",                   # "dark" or "light"
    "recent": [],                      # files you checked lately (names only stay on this computer)
}

MAX_RECENT = 8


def add_recent(values, file):
    """Put a file at the top of the recent list (no repeats, newest first, at most MAX_RECENT)."""
    values["recent"] = ([file] + [f for f in values.get("recent", []) if f != file])[:MAX_RECENT]
    return values["recent"]


def path():
    from .library import data_dir
    return os.path.join(data_dir(), "settings.json")


def load(file=None):
    try:
        with open(file or path(), encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(values, file=None):
    with open(file or path(), "w", encoding="utf-8") as f:
        json.dump({**DEFAULTS, **values}, f, indent=2)
