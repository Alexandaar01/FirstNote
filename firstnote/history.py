"""A short list of your past checks, kept in a small file on this computer (never sent anywhere).

Only the file's name and path, the date, the verdict and the closest song are stored. No audio.
"""

import csv
import io
import json
import os
import time

from .compare import verdict

MAX_ENTRIES = 200


def path():
    from .library import data_dir
    return os.path.join(data_dir(), "history.json")


def load(file=None):
    try:
        with open(file or path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def entry_from(r, when=None):
    """Make a history line from a result of checker.check_notes."""
    mel = [h for h in r["hits"] if h.kind == "melody"]
    best = max(mel, key=lambda h: h.score) if mel else None
    return {
        "when": when or time.strftime("%Y-%m-%d %H:%M"),
        "file": r["file"],
        "notes": len(r["notes"]),
        "verdict": "NOT ENOUGH TO CHECK" if r.get("too_short") else verdict(best.score if best else 0).split(" - ")[0],
        "score": round(best.score, 2) if best else 0.0,
        "closest": best.title if best else "",
    }


def add(entry, file=None):
    """Add a line at the top. The list is capped, so it can never grow big."""
    items = [entry] + load(file)
    items = items[:MAX_ENTRIES]
    try:
        with open(file or path(), "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1)
    except OSError:
        pass                       # the history is a nicety, never worth an error
    return items


def clear(file=None):
    try:
        os.remove(file or path())
    except OSError:
        pass


def to_csv(items):
    """The history as CSV text, to open in a spreadsheet."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["When", "File", "Notes heard", "Result", "Likeness", "Closest song"])
    for e in items:
        w.writerow([e["when"], e["file"], e["notes"], e["verdict"], f"{e['score']:.0%}", e["closest"]])
    return out.getvalue()
