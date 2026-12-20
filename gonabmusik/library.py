"""Your local reference library: a small database file on your own computer.

Add folders of songs (MIDI or audio) and the app remembers their melodies and
beats. Checks then search this library with no internet and no server.
"""

import json
import os
import sqlite3
import sys
from dataclasses import dataclass

from . import compare
from .audio import AUDIO_EXTENSIONS
from .midi import MIDI_EXTENSIONS, read_midi
from .notes import Note

# The Lakh MIDI "clean" set: ~17,000 popular songs named by artist and title (CC-BY 4.0).
OPEN_LIBRARY_URL = "http://hog.ee.columbia.edu/craffel/lmd/clean_midi.tar.gz"


def data_dir():
    """The normal per-user app data folder on each operating system."""
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    path = os.path.join(base, "GonabMusik")
    os.makedirs(path, exist_ok=True)
    return path


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    part TEXT,
    path TEXT,
    notes TEXT,         -- JSON [[pitch, start, duration], ...]
    pattern TEXT,       -- JSON 16 numbers, or NULL
    tempo REAL
);
CREATE TABLE IF NOT EXISTS grams (gram TEXT NOT NULL, item INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS grams_gram ON grams(gram);
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, mtime REAL);
"""


@dataclass
class Hit:
    title: str
    part: str
    path: str
    kind: str           # "melody" or "beat"
    score: float
    detail: str


class Library:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "library.sqlite")
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def count(self):
        return self.db.execute("SELECT COUNT(DISTINCT title) FROM items").fetchone()[0]

    # ----- adding -----

    def add(self, title, notes=None, part="", path="", pattern=None, tempo=None):
        cur = self.db.execute(
            "INSERT INTO items(title, part, path, notes, pattern, tempo) VALUES (?,?,?,?,?,?)",
            (title, part, path,
             json.dumps([[n.pitch, round(n.start, 3), round(n.duration, 3)] for n in notes]) if notes else None,
             json.dumps([round(float(x), 3) for x in pattern]) if pattern is not None else None,
             tempo),
        )
        if notes:
            self.db.executemany("INSERT INTO grams VALUES (?,?)",
                                [(g, cur.lastrowid) for g in compare.ngrams(notes)])
        return cur.lastrowid

    def add_folder(self, folder, progress=None):
        """Index every MIDI and audio file in a folder (and its subfolders).

        Files already indexed and unchanged are skipped, so re-running is fast.
        """
        added, failed = 0, []
        files = []
        for root, _, names in os.walk(folder):
            for name in names:
                ext = os.path.splitext(name)[1].lower()
                if ext in MIDI_EXTENSIONS or ext in AUDIO_EXTENSIONS:
                    files.append(os.path.join(root, name))
        for k, f in enumerate(sorted(files)):
            if progress:
                progress(k + 1, len(files), f)
            mtime = os.path.getmtime(f)
            row = self.db.execute("SELECT mtime FROM files WHERE path=?", (f,)).fetchone()
            if row and row[0] == mtime:
                continue
            try:
                self.add_file(f, folder)
                self.db.execute("INSERT OR REPLACE INTO files VALUES (?,?)", (f, mtime))
                added += 1
            except Exception as e:  # one bad file must not stop the whole import
                failed.append((f, str(e)))
            if k % 200 == 0:
                self.db.commit()
        self.db.commit()
        return added, failed

    def add_file(self, f, folder=None):
        self.db.execute("DELETE FROM grams WHERE item IN (SELECT id FROM items WHERE path=?)", (f,))
        self.db.execute("DELETE FROM items WHERE path=?", (f,))
        title = _title_for(f, folder)
        if os.path.splitext(f)[1].lower() in MIDI_EXTENSIONS:
            parts, rhythm = read_midi(f)
            for name, notes in parts:
                self.add(title, notes, part=name, path=f)
            if rhythm is not None:
                self.add(title, None, part="drums", path=f, pattern=rhythm.pattern, tempo=rhythm.tempo)
        else:
            from .analyze import analyze_file
            notes, rhythm = analyze_file(f)
            self.add(title, notes, part="audio", path=f, pattern=rhythm.pattern, tempo=rhythm.tempo)

    # ----- searching -----

    def search(self, notes=None, pattern=None, limit=10, candidates=60):
        hits = []
        if notes and len(notes) >= compare.MIN_PHRASE:
            grams = list(compare.ngrams(notes))
            ids = []
            for chunk in range(0, len(grams), 500):
                part = grams[chunk:chunk + 500]
                ids += self.db.execute(
                    f"SELECT item, COUNT(*) c FROM grams WHERE gram IN ({','.join('?' * len(part))}) "
                    "GROUP BY item ORDER BY c DESC LIMIT ?", (*part, candidates)).fetchall()
            ids = sorted(ids, key=lambda r: -r[1])[:candidates]
            for item, _ in ids:
                title, part, path, data = self.db.execute(
                    "SELECT title, part, path, notes FROM items WHERE id=?", (item,)).fetchone()
                ref = [Note(*n) for n in json.loads(data)]
                m = compare.melody_similarity(notes, ref)
                if m.score > 0:
                    t = ref[m.ref_start].start
                    hits.append(Hit(title, part, path, "melody", m.score,
                                    f"{m.length} notes alike, starting at note {m.query_start + 1} of yours "
                                    f"and around {int(t // 60)}:{int(t % 60):02d} in theirs"))
        if pattern is not None and any(pattern):
            for title, part, path, pat, tempo in self.db.execute(
                    "SELECT title, part, path, pattern, tempo FROM items WHERE pattern IS NOT NULL"):
                s = compare.rhythm_similarity(pattern, json.loads(pat))
                if s >= 0.85:
                    hits.append(Hit(title, part, path, "beat", s, f"same drum/rhythm pattern shape, {tempo:.0f} BPM"))
        # Best match per song and kind, highest first.
        best = {}
        for h in hits:
            key = (h.title, h.kind)
            if key not in best or h.score > best[key].score:
                best[key] = h
        out = sorted(best.values(), key=lambda h: -h.score)
        melodies = [h for h in out if h.kind == "melody"][:limit]
        beats = [h for h in out if h.kind == "beat"][:limit]
        return melodies + beats


def _title_for(path, folder):
    """Lakh files sit in <Artist>/<Song>.mid, so show 'Artist - Song'."""
    stem = os.path.splitext(os.path.basename(path))[0]
    parent = os.path.basename(os.path.dirname(path))
    if folder and os.path.abspath(os.path.dirname(path)) != os.path.abspath(folder):
        return f"{parent} - {stem}"
    return stem
