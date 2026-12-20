"""Repair FirstNote's own data without uninstalling it.

Your settings, history and song library live in their own folder (see library.data_dir), separate from the
app, so updating or reinstalling never touches them. This module checks that data and fixes what is damaged.
It never deletes songs you added: a damaged file is moved aside (name ends in .broken), not thrown away.
"""

import glob
import json
import os
import sqlite3
import tempfile

from . import history, settings
from .library import Library, data_dir


def _move_aside(path):
    backup = path + ".broken"
    os.replace(path, backup)
    return backup


def _json_ok(path, kind):
    """True if the file is missing or holds readable JSON of the right kind (a dict or a list)."""
    if not os.path.exists(path):
        return True
    try:
        with open(path, encoding="utf-8") as f:
            return isinstance(json.load(f), kind)
    except (OSError, ValueError):
        return False


def _leftovers():
    """Half-finished downloads and temporary files left by an interrupted update or song download."""
    found = glob.glob(os.path.join(data_dir(), "*.tmp")) + glob.glob(os.path.join(data_dir(), "*.part"))
    found += glob.glob(os.path.join(tempfile.gettempdir(), "FirstNote-*.zip"))
    found += glob.glob(os.path.join(tempfile.gettempdir(), "FirstNote-*.tar.gz"))
    return found


def library_problem(path):
    """None if the library file is healthy, else a short description."""
    if not os.path.exists(path):
        return None
    try:
        db = sqlite3.connect(path)
        try:
            res = db.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            db.close()
        if res != "ok":
            return res
        lib = Library(path)
        lib.close()
    except sqlite3.Error as e:
        return str(e)
    return None


def diagnose(library_path=None):
    """List (ok, message) lines about the app's own data, without changing anything."""
    lib_path = library_path or os.path.join(data_dir(), "library.sqlite")
    report = []
    for path, kind, name in ((settings.path(), dict, "Settings file"), (history.path(), list, "History file")):
        ok = _json_ok(path, kind)
        report.append((ok, f"{name}: " + ("OK" if ok else "damaged, needs repair")))
    problem = library_problem(lib_path)
    report.append((problem is None, "Song library: " + ("OK" if problem is None else f"damaged ({problem}), needs repair")))
    left = _leftovers()
    report.append((not left, f"{len(left)} leftover temporary file(s) to clean up" if left else "No leftover temporary files"))
    return report


def repair(library_path=None):
    """Fix everything diagnose() finds. Returns plain-language lines about what was done."""
    lib_path = library_path or os.path.join(data_dir(), "library.sqlite")
    done = []
    for path, kind, name in ((settings.path(), dict, "settings"), (history.path(), list, "history")):
        if not _json_ok(path, kind):
            done.append(f"The {name} file was damaged. Moved it to {_move_aside(path)} and started fresh.")
    problem = library_problem(lib_path)
    if problem:
        done.append(f"The song library was damaged ({problem}). Moved it to {_move_aside(lib_path)} and started a "
                    "fresh one. Add your song collections again on the Song library page.")
        Library(lib_path).close()
    elif os.path.exists(lib_path):
        lib = Library(lib_path)
        try:
            n = lib.rebuild_index()
        finally:
            lib.close()
        done.append(f"Rebuilt the search index for {n} songs. Your songs were not changed.")
    left = _leftovers()
    for f in left:
        try:
            os.remove(f)
        except OSError:
            pass
    if left:
        done.append(f"Removed {len(left)} leftover temporary file(s).")
    return done


def reset_settings():
    """Put every setting back to its default. The song library and history are not touched."""
    path = settings.path()
    if os.path.exists(path):
        os.replace(path, path + ".old")
    return "Settings are back to their defaults. (The old file was kept as settings.json.old.)"
