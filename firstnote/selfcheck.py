"""Self-check: the app tests itself and repairs what it safely can.

Runs a quick built-in test on start-up (and on demand with `firstnote selfcheck`):
  1. Makes a test tune, listens to it, and checks the notes come back right.
  2. Checks the comparison finds a copied tune and ignores a different one.
  3. Checks the library database, and rebuilds it if it is damaged.
  4. Checks the Studio can render, save and export a small song.
  5. Checks ffmpeg is available for MP3/M4A files.
Each problem found is reported with what was done about it.
"""

import os
import sqlite3

import numpy as np


def _tone_melody(pitches, sr=22050, dur=0.3):
    t = np.arange(int(sr * dur)) / sr
    env = np.minimum(1, np.minimum(t / 0.01, (dur - t) / 0.03))
    return np.concatenate([0.4 * np.sin(2 * np.pi * 440 * 2 ** ((p - 69) / 12) * t) * env for p in pitches])


def run(library_path=None):
    """Return a list of (ok, message) lines. ok is True, False (a fault), or None (just a note)."""
    from . import audio, compare
    from .analyze import extract_melody
    from .library import Library, data_dir

    report = []
    tune = [60, 62, 64, 65, 67, 65, 64, 62, 60, 67, 64, 72]
    try:
        got = [n.pitch for n in extract_melody(_tone_melody(tune), 22050)]
        ok = got == tune
        report.append((ok, "Listening: test tune heard correctly" if ok else f"Listening: expected {tune}, heard {got}"))
    except Exception as e:
        report.append((False, f"Listening failed: {e}"))

    try:
        from .notes import Note
        a = [Note(p, i * 0.3, 0.3) for i, p in enumerate(tune)]
        b = [Note(p + 5, i * 0.25, 0.25) for i, p in enumerate(tune)]  # new key, new tempo
        c = [Note(p, i * 0.3, 0.3) for i, p in enumerate([60, 72, 55, 70, 58, 69, 50, 77, 61, 64, 53, 66])]
        ok = compare.melody_similarity(a, b).score > 0.8 and compare.melody_similarity(a, c).score < 0.4
        report.append((ok, "Comparing: copies caught, different tunes ignored" if ok else "Comparing: scores out of range"))
    except Exception as e:
        report.append((False, f"Comparing failed: {e}"))

    try:
        import tempfile
        from . import studio
        song = studio.new_project()
        for i, pitch in enumerate(tune[:8]):
            studio.toggle_note(song.tracks[0], i * 2, pitch, 2)
        studio.toggle_drum(song.tracks[1], "kick", 0)
        with tempfile.TemporaryDirectory() as tmp:
            studio.save_project(song, os.path.join(tmp, "t.firstnote"))
            back = studio.load_project(os.path.join(tmp, "t.firstnote"))
            studio.to_midi(back, os.path.join(tmp, "t.mid"))
        ok = back.tracks[0].notes == song.tracks[0].notes and np.abs(studio.render_project(back)).max() > 0.1
        report.append((ok, "FirstNote Studio: a song plays, saves and exports correctly" if ok else "FirstNote Studio: the test song came back different"))
    except Exception as e:
        report.append((False, f"FirstNote Studio failed: {e}"))

    path = library_path or os.path.join(data_dir(), "library.sqlite")
    try:
        if os.path.exists(path):
            db = sqlite3.connect(path)
            try:
                res = db.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                db.close()  # always release the file: Windows can't move a file that is still open
            if res != "ok":
                raise sqlite3.DatabaseError(res)
        lib = Library(path)
        report.append((True, f"Library: OK ({lib.count()} songs)"))
        lib.close()
    except sqlite3.DatabaseError as e:
        backup = path + ".broken"
        os.replace(path, backup)
        Library(path).close()
        report.append((False, f"Library was damaged ({e}). Moved it to {backup} and started a fresh one; "
                              "re-add your folders to rebuild it."))

    if audio.ffmpeg_path():
        report.append((True, "ffmpeg found: MP3, M4A, FLAC and more are supported"))
    else:
        # None = a note, not a fault: the app works, just with fewer file types.
        report.append((None, "ffmpeg not found: only WAV, AIFF and MIDI will open. Install ffmpeg for MP3, M4A and more."))
    return report
