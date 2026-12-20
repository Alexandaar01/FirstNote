"""Your local reference library: one small database file on your own computer.

Add folders of songs (MIDI or audio) and the app remembers only their melody
and beat "fingerprints", never copies of the songs. Checks then search this
library with no internet and no server.

Storage is kept small on purpose:
  - notes are packed as 7 bytes each (not text),
  - search keys are single integers in a table with no extra row ids,
  - the free song download is read straight from the archive and then deleted,
    so the MIDI files themselves are never kept on disk.
"""

import os
import sqlite3
import struct
import sys
import tarfile
from dataclasses import dataclass

from . import compare
from .audio import AUDIO_EXTENSIONS
from .midi import MIDI_EXTENSIONS, read_midi
from .notes import Note

# The Lakh MIDI "clean" set: ~17,000 popular songs named by artist and title (CC-BY 4.0).
OPEN_LIBRARY_URL = "http://hog.ee.columbia.edu/craffel/lmd/clean_midi.tar.gz"

MAX_NOTES_PER_PART = 800   # longer parts are trimmed; hooks repeat, so this loses little
MAX_PARTS_PER_SONG = 3     # keep only the most melody-like parts of each MIDI song


def data_dir():
    """The normal per-user app data folder on each operating system."""
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    path = os.path.join(base, "FirstNote")
    os.makedirs(path, exist_ok=True)
    return path


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    part TEXT,
    path TEXT,
    notes BLOB,         -- packed notes, see pack_notes
    pattern BLOB,       -- 16 bytes, one per step (0..255), or NULL
    tempo REAL
);
CREATE TABLE IF NOT EXISTS grams (gram INTEGER, item INTEGER, PRIMARY KEY (gram, item)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, mtime REAL) WITHOUT ROWID;
"""

_NOTE = struct.Struct("<BIH")  # pitch, start in ms, duration in ms


def pack_notes(notes):
    return b"".join(_NOTE.pack(n.pitch, int(n.start * 1000), min(int(n.duration * 1000), 65535))
                    for n in notes[:MAX_NOTES_PER_PART])


def unpack_notes(blob):
    return [Note(p, s / 1000, d / 1000) for p, s, d in _NOTE.iter_unpack(blob)]


def pack_pattern(pattern):
    return bytes(int(round(min(1.0, max(0.0, float(x))) * 255)) for x in pattern)


def unpack_pattern(blob):
    return [b / 255 for b in blob]


def gram_key(gram):
    """Turn an interval n-gram like '2,2,-4,0' into one small integer."""
    key = 0
    for x in gram.split(","):
        key = key * 49 + max(-24, min(24, int(x))) + 24
    return key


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
        try:
            self.db.executescript(SCHEMA)
        except sqlite3.Error:
            self.db.close()  # Windows won't let the self-check move a file that is still open
            raise

    def close(self):
        self.db.close()

    def count(self):
        return self.db.execute("SELECT COUNT(DISTINCT title) FROM items").fetchone()[0]

    def size_mb(self):
        return os.path.getsize(self.path) / 1e6 if os.path.exists(self.path) else 0.0

    def compact(self):
        """Give unused space in the database file back to the computer."""
        self.db.commit()
        self.db.execute("VACUUM")

    # ----- adding -----

    def add(self, title, notes=None, part="", path="", pattern=None, tempo=None):
        cur = self.db.execute(
            "INSERT INTO items(title, part, path, notes, pattern, tempo) VALUES (?,?,?,?,?,?)",
            (title, part, path,
             pack_notes(notes) if notes else None,
             pack_pattern(pattern) if pattern is not None else None,
             tempo),
        )
        if notes:
            self.db.executemany("INSERT OR IGNORE INTO grams VALUES (?,?)",
                                [(gram_key(g), cur.lastrowid) for g in compare.ngrams(notes[:MAX_NOTES_PER_PART])])
        return cur.lastrowid

    def add_folder(self, folder, progress=None):
        """Index every MIDI and audio file in a folder (and its subfolders).

        The songs stay where they are; only their fingerprints are stored.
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
        self._forget(f)
        title = _title_for(f, folder)
        if os.path.splitext(f)[1].lower() in MIDI_EXTENSIONS:
            self._add_midi(title, f, read_midi(f))
        else:
            from .analyze import analyze_file
            notes, rhythm = analyze_file(f)
            self.add(title, notes, part="audio", path=f, pattern=rhythm.pattern, tempo=rhythm.tempo)

    def add_archive(self, archive, progress=None):
        """Index MIDI files straight out of a .tar.gz without unpacking it to disk."""
        added, failed = 0, []
        with tarfile.open(archive, "r:gz") as tar:
            k = 0
            for m in tar:
                if not m.isfile() or os.path.splitext(m.name)[1].lower() not in MIDI_EXTENSIONS:
                    continue
                k += 1
                if progress:
                    progress(k, 0, m.name)
                key = "archive:" + m.name
                if self.db.execute("SELECT 1 FROM files WHERE path=?", (key,)).fetchone():
                    continue
                try:
                    parsed = read_midi(file=tar.extractfile(m))
                    self._forget(key)
                    self._add_midi(_title_for(m.name, ""), key, parsed)
                    self.db.execute("INSERT OR REPLACE INTO files VALUES (?,?)", (key, 0))
                    added += 1
                except Exception as e:
                    failed.append((m.name, str(e)))
                if k % 200 == 0:
                    self.db.commit()
        self.compact()
        return added, failed

    def _add_midi(self, title, path, parsed):
        parts, rhythm = parsed
        # Melodies usually sit in the singing range; bass lines and pads are skipped to save space.
        def melodic(part):
            notes = part[1]
            return sum(55 <= n.pitch <= 84 for n in notes) / len(notes) * min(len(notes), 200)
        for name, notes in sorted(parts, key=melodic, reverse=True)[:MAX_PARTS_PER_SONG]:
            self.add(title, notes, part=name, path=path)
        if rhythm is not None:
            self.add(title, None, part="drums", path=path, pattern=rhythm.pattern, tempo=rhythm.tempo)

    def _forget(self, path):
        self.db.execute("DELETE FROM grams WHERE item IN (SELECT id FROM items WHERE path=?)", (path,))
        self.db.execute("DELETE FROM items WHERE path=?", (path,))

    # ----- searching -----

    def search(self, notes=None, pattern=None, limit=10, candidates=60):
        hits = []
        if notes and len(notes) >= compare.MIN_PHRASE:
            grams = [gram_key(g) for g in compare.ngrams(notes)]
            counts = {}
            for chunk in range(0, len(grams), 500):
                part = grams[chunk:chunk + 500]
                for item, c in self.db.execute(
                        f"SELECT item, COUNT(*) FROM grams WHERE gram IN ({','.join('?' * len(part))}) GROUP BY item",
                        part):
                    counts[item] = counts.get(item, 0) + c
            for item in sorted(counts, key=lambda i: -counts[i])[:candidates]:
                title, part, path, data = self.db.execute(
                    "SELECT title, part, path, notes FROM items WHERE id=?", (item,)).fetchone()
                ref = unpack_notes(data)
                m = compare.melody_similarity(notes, ref)
                if m.score > 0:
                    t = ref[m.ref_start].start
                    hits.append(Hit(title, part, path, "melody", m.score,
                                    f"{m.length} notes alike, starting at note {m.query_start + 1} of yours "
                                    f"and around {int(t // 60)}:{int(t % 60):02d} in theirs"))
        if pattern is not None and any(pattern):
            for title, part, path, pat, tempo in self.db.execute(
                    "SELECT title, part, path, pattern, tempo FROM items WHERE pattern IS NOT NULL"):
                s = compare.rhythm_similarity(pattern, unpack_pattern(pat))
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
    if parent and (folder is None or os.path.abspath(os.path.dirname(path)) != os.path.abspath(folder)):
        return f"{parent} - {stem}"
    return stem
