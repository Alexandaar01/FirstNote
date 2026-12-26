"""App settings, kept in a small file in your app data folder.

Every setting that would use the internet is OFF until you turn it on.
"""

import json
import os

DEFAULTS = {
    "check_updates_on_start": False,   # opt-in: asks GitHub if a new version exists
    "update_library_weekly": False,    # opt-in: refresh installed song sources about once a week
    "theme": "dark",                   # "dark", "studio" (graphite grey), "midnight" (deep navy) or "light"
    "look": 15,                        # which design the saved colours were picked for (15 = the 0.15 look)
    "palette": "signal",               # colour scheme: a name from PALETTES, or "custom"
    "custom_accent": "#2ee6a8",        # the two colours used when palette is "custom"
    "custom_accent2": "#5b8cff",
    "learn": {},                       # ear-training scores (how many answers were right), kept on this computer
    "learn_kind": "interval",
    "learn_level": 1,
    "recent": [],                      # files you checked lately (names only stay on this computer)
    "studio_recent": [],               # songs you opened or saved in the Studio lately (names only stay on this computer)
}

MAX_RECENT = 8

# name: (label, main colour, second colour). "signal" is the look from 0.15.0; "violet" is the original FirstNote look.
PALETTES = {
    "signal": ("Signal", "#2ee6a8", "#5b8cff"),
    "ember": ("Ember", "#ff6b4a", "#ffc24a"),
    "ultra": ("Ultra", "#a06bff", "#ff5fa8"),
    "violet": ("Violet", "#7c6cff", "#22c1c3"),
    "ocean": ("Ocean", "#2f80ed", "#00c9a7"),
    "sunset": ("Sunset", "#ff6a88", "#ffb347"),
    "forest": ("Forest", "#2e9e5b", "#a8d65c"),
    "rose": ("Rose", "#e84393", "#a29bfe"),
    "graphite": ("Graphite", "#5f6f86", "#9fb0c8"),
}


def is_colour(text):
    """True for a '#rrggbb' colour."""
    return isinstance(text, str) and len(text) == 7 and text[0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in text[1:])


def palette_colors(values):
    """The (main, second) colours the user chose, falling back to the original look if the file is odd."""
    name = values.get("palette", "signal")
    if name == "custom" and is_colour(values.get("custom_accent")) and is_colour(values.get("custom_accent2")):
        return values["custom_accent"], values["custom_accent2"]
    return PALETTES.get(name, PALETTES["signal"])[1:]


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
            saved = json.load(f)
        if saved.get("look", 0) < 15:             # settings from before the new look: the old default colours move to Signal once
            if saved.get("palette", "violet") == "violet":
                saved["palette"] = "signal"
            saved["look"] = 15
        return {**DEFAULTS, **saved}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(values, file=None):
    with open(file or path(), "w", encoding="utf-8") as f:
        json.dump({**DEFAULTS, **values}, f, indent=2)
