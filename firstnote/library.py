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
import time
from dataclasses import dataclass

from . import compare
from .audio import AUDIO_EXTENSIONS
from .midi import MIDI_EXTENSIONS, read_midi
from .notes import Note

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
-- the same idea for the long/short pattern of the notes only (the rhythm-only search, added in 0.16.0)
CREATE TABLE IF NOT EXISTS rgrams (gram INTEGER, item INTEGER, PRIMARY KEY (gram, item)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, mtime REAL) WITHOUT ROWID;
-- one row per installed song source (see sources.py): when it was updated and where to resume
CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, updated REAL, cursor TEXT) WITHOUT ROWID;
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


def rgram_key(gram):
    """Turn a rhythm pattern like '0,1,-1,0,2,0,0,-2' (values -2..2) into one integer."""
    key = 0
    for x in gram.split(","):
        key = key * 5 + max(-2, min(2, int(x))) + 2
    return key


@dataclass
class Hit:
    title: str
    part: str
    path: str
    kind: str           # "melody", "rhythm" (same long/short pattern, other notes) or "beat"
    score: float
    detail: str
    query_start: int = 0   # first note of YOUR melody that matched, and how many notes (for the match timeline)
    query_len: int = 0
    hint: str = ""         # for a close melody match: where to change it (see compare.change_hint)
    relation: str = ""     # how it differs from the song: another key, faster or slower (see compare.relation)


class Library:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "library.sqlite")
        self.db = self._open()
        # Version 0.1 named the free song set's entries "archive:..."; give them their source name.
        if self.db.execute("SELECT 1 FROM files WHERE path LIKE 'archive:%' LIMIT 1").fetchone():
            self.db.execute("UPDATE items SET path = 'lakh-clean:' || substr(path, 9) WHERE path LIKE 'archive:%'")
            self.db.execute("UPDATE files SET path = 'lakh-clean:' || substr(path, 9) WHERE path LIKE 'archive:%'")
            self.db.commit()  # never leave a write lock open: other parts of the app open the file too

    def _open(self):
        """Open the file and make sure the tables exist.

        Another part of the app (the start-up self-check, for example) may be creating the very same new
        file at that moment. SQLite then briefly reports it as locked or unreadable, so wait a moment and retry.
        """
        for attempt in range(20):
            db = sqlite3.connect(self.path, timeout=10)
            try:
                db.executescript(SCHEMA)
                return db
            except sqlite3.OperationalError:
                db.close()  # Windows won't let the self-check move a file that is still open
                if attempt == 19:
                    raise
                time.sleep(0.1)
            except sqlite3.Error:
                db.close()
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

    def rebuild_index(self):
        """Rebuild the search index from the stored songs. Nothing you added is lost; a damaged index is fixed."""
        self.db.execute("DELETE FROM grams")
        self.db.execute("DELETE FROM rgrams")
        rows = self.db.execute("SELECT id, notes FROM items WHERE notes IS NOT NULL").fetchall()
        for item, blob in rows:
            notes = unpack_notes(blob)
            self.db.executemany("INSERT OR IGNORE INTO grams VALUES (?,?)",
                                [(gram_key(g), item) for g in compare.ngrams(notes[:MAX_NOTES_PER_PART])])
            self.db.executemany("INSERT OR IGNORE INTO rgrams VALUES (?,?)",
                                [(rgram_key(g), item) for g in compare.rhythm_ngrams(notes[:MAX_NOTES_PER_PART])])
        self.compact()
        return len(rows)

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
            part_notes = notes[:MAX_NOTES_PER_PART]
            grams = compare.ngrams(part_notes)
            merged, _ = compare.merge_repeats(part_notes)
            if len(merged) < len(part_notes):                    # a song with repeated notes is also findable by its "held note" shape
                grams = grams | compare.ngrams(merged)
            self.db.executemany("INSERT OR IGNORE INTO grams VALUES (?,?)", [(gram_key(g), cur.lastrowid) for g in grams])
            self.db.executemany("INSERT OR IGNORE INTO rgrams VALUES (?,?)",
                                [(rgram_key(g), cur.lastrowid) for g in compare.rhythm_ngrams(notes[:MAX_NOTES_PER_PART])])
        return cur.lastrowid

    def needs_rhythm_index(self):
        """True when songs were added before the rhythm-only search existed: Rebuild library index (Settings) adds them to it."""
        has_items = self.db.execute("SELECT 1 FROM items WHERE notes IS NOT NULL LIMIT 1").fetchone()
        return bool(has_items) and not self.db.execute("SELECT 1 FROM rgrams LIMIT 1").fetchone()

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

    def add_archive(self, archive, progress=None, prefix="lakh-clean", cancel=None):
        """Index MIDI files straight out of a .tar.gz without unpacking it to disk."""
        added, failed = 0, []
        with tarfile.open(archive, "r:gz") as tar:
            k = 0
            for m in tar:
                if cancel and cancel():
                    break
                if not m.isfile() or os.path.splitext(m.name)[1].lower() not in MIDI_EXTENSIONS:
                    continue
                k += 1
                if progress:
                    progress(k, 0, m.name)
                try:
                    ok = self.index(f"{prefix}:{m.name}", _title_for(m.name, ""),
                                    lambda m=m: read_midi(file=tar.extractfile(m)))
                    added += ok
                except Exception as e:
                    failed.append((m.name, str(e)))
                if k % 200 == 0:
                    self.db.commit()
        self.compact()
        return added, failed

    def add_scores_zip(self, archive, prefix, progress=None, cancel=None):
        """Index the MuseScore (.mscx) files inside a .zip, such as a GitHub download of OpenScore."""
        import zipfile
        from .mscx import read_mscx
        added, failed = 0, []
        with zipfile.ZipFile(archive) as z:
            names = [n for n in z.namelist() if n.endswith(".mscx")]
            for k, name in enumerate(names, 1):
                if cancel and cancel():
                    break
                if progress:
                    progress(k, len(names), name)
                parts = name.split("/")[2:]  # drop "<repo>-main/scores/"
                title = f"{parts[0].replace('_', ' ')} - {parts[-2].replace('_', ' ')}" if len(parts) >= 3 else parts[-1]
                try:
                    added += self.index(f"{prefix}:{name}", title,
                                        lambda n=name: ([("melody", read_mscx(z.read(n)))], None))
                except Exception as e:
                    failed.append((name, str(e)))
                if k % 200 == 0:
                    self.db.commit()
        self.compact()
        return added, failed

    def index(self, key, title, read):
        """Add one song. `read` is called only if the song isn't already in the library.
        Returns 1 if added, 0 if it was already there or had no usable melody."""
        if self.db.execute("SELECT 1 FROM files WHERE path=?", (key,)).fetchone():
            return 0
        parsed = read()
        self._forget(key)
        self._add_midi(title, key, parsed)
        self.db.execute("INSERT OR REPLACE INTO files VALUES (?,?)", (key, 0))
        return 1 if parsed[0] or parsed[1] is not None else 0

    # ----- song sources -----

    def source_state(self, source_id):
        """(songs, updated, cursor) for an installed song source, or None if it isn't installed."""
        row = self.db.execute("SELECT updated, cursor FROM sources WHERE id=?", (source_id,)).fetchone()
        if row is None:
            return None
        songs = self.db.execute("SELECT COUNT(DISTINCT title) FROM items WHERE path LIKE ?",
                                (source_id + ":%",)).fetchone()[0]
        return songs, row[0], row[1]

    def set_source(self, source_id, cursor=""):
        import time
        self.db.execute("INSERT OR REPLACE INTO sources VALUES (?,?,?)", (source_id, time.time(), cursor))
        self.db.commit()

    def remove_source(self, source_id):
        like = source_id + ":%"
        self.db.execute("DELETE FROM grams WHERE item IN (SELECT id FROM items WHERE path LIKE ?)", (like,))
        self.db.execute("DELETE FROM items WHERE path LIKE ?", (like,))
        self.db.execute("DELETE FROM files WHERE path LIKE ?", (like,))
        self.db.execute("DELETE FROM sources WHERE id=?", (source_id,))
        self.compact()

    def find_titles(self, text, limit=200):
        """Library search: songs whose title or artist contains every word typed. Returns [(title, source)]."""
        words = text.split()
        if not words:
            return []
        where = " AND ".join("title LIKE ?" for _ in words)
        rows = self.db.execute(f"SELECT DISTINCT title, path FROM items WHERE {where} ORDER BY title LIMIT ?",
                               [f"%{w}%" for w in words] + [limit * 3]).fetchall()
        seen, out = set(), []
        for title, path in rows:
            if title not in seen:
                seen.add(title)
                out.append((title, path.split(":", 1)[0] if ":" in path[:20] else "your files"))
        return out[:limit]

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

    def _candidates(self, grams, candidates):
        """The songs that share the most n-grams with the query (ids, best first)."""
        counts = {}
        for chunk in range(0, len(grams), 500):
            part = grams[chunk:chunk + 500]
            for item, c in self.db.execute(
                    f"SELECT item, COUNT(*) FROM grams WHERE gram IN ({','.join('?' * len(part))}) GROUP BY item",
                    part):
                counts[item] = counts.get(item, 0) + c
        return sorted(counts, key=lambda i: -counts[i])[:candidates]

    def _melody_hits(self, notes, items, hits, seen):
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            title, part, path, data = self.db.execute(
                "SELECT title, part, path, notes FROM items WHERE id=?", (item,)).fetchone()
            ref = unpack_notes(data)
            m = compare.melody_similarity(notes, ref)
            if m.score > 0:
                t = ref[m.ref_start].start
                hits.append(Hit(title, part, path, "melody", m.score,
                                f"{m.length} notes alike, starting at note {m.query_start + 1} of yours "
                                f"and around {int(t // 60)}:{int(t % 60):02d} in theirs", m.query_start, m.length,
                                compare.change_hint(notes, ref, m) if m.score >= 0.6 else "",
                                compare.relation(notes, ref, m) if m.score >= 0.6 else ""))

    def _repeat_hits(self, notes, candidates, hits, seen):
        """A last look when nothing close was found: a held note and the same note struck again and again sound alike, so join every run
        of repeated notes in your tune and in each song (the song's repeated notes are joined the same way) and compare those."""
        merged, origin = compare.merge_repeats(notes)
        if len(merged) == len(notes) or len(merged) < compare.MIN_PHRASE:
            return
        grams = [gram_key(g) for g in compare.ngrams(merged) | compare.folded_ngrams(merged)]
        for item in self._candidates(grams, candidates):
            title, part, path, data = self.db.execute("SELECT title, part, path, notes FROM items WHERE id=?", (item,)).fetchone()
            ref, _ = compare.merge_repeats(unpack_notes(data))
            m = compare.melody_similarity(merged, ref)
            if m.score < 0.6:
                continue
            first = origin[m.query_start]
            last = origin[min(m.query_start + m.length, len(origin)) - 1] if m.length else first
            t = ref[m.ref_start].start
            hint = (f"Your notes {first + 1} to {last + 1} follow the song's shape closely once repeated notes are counted as one held note. "
                    f"Changing several notes in that stretch and its rhythm would make it more your own.")
            hits.append(Hit(title, part, path, "melody", m.score,
                            f"{m.length} notes alike (repeated notes counted as one), starting at note {first + 1} of yours "
                            f"and around {int(t // 60)}:{int(t % 60):02d} in theirs", first, m.length, hint,
                            compare.relation(merged, ref, m)))

    def search(self, notes=None, pattern=None, limit=10, candidates=60):
        hits = []
        if notes and len(notes) >= compare.MIN_PHRASE:
            grams = [gram_key(g) for g in compare.ngrams(notes) | compare.folded_ngrams(notes)]
            seen = set()
            self._melody_hits(notes, self._candidates(grams, candidates), hits, seen)
            if not any(h.score >= 0.6 for h in hits):
                # Nothing close was found by exact n-grams. A tune with many notes left out has none that match exactly,
                # so look again with the "a note was left out here" guesses (only done when the first look found nothing).
                rescue = [gram_key(g) for g in compare.split_ngrams(notes)]
                if rescue:
                    self._melody_hits(notes, self._candidates(rescue, candidates), hits, seen)
            if not any(h.score >= 0.6 for h in hits):
                self._repeat_hits(notes, candidates, hits, seen)
            hits += self._rhythm_hits(notes, candidates)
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
        close = {h.title for h in melodies if h.score >= 0.4}              # the same song again is not news
        rhythms = [h for h in out if h.kind == "rhythm" and h.title not in close][:3]
        return melodies + rhythms + beats

    def _rhythm_hits(self, notes, candidates):
        """Songs that use the same long/short pattern as your melody (even with different notes)."""
        grams = [rgram_key(g) for g in compare.rhythm_ngrams(notes)]
        if not grams:
            return []
        counts = {}
        for chunk in range(0, len(grams), 500):
            part = grams[chunk:chunk + 500]
            for item, c in self.db.execute(
                    f"SELECT item, COUNT(*) FROM rgrams WHERE gram IN ({','.join('?' * len(part))}) GROUP BY item", part):
                counts[item] = counts.get(item, 0) + c
        hits = []
        for item in sorted(counts, key=lambda i: -counts[i])[:candidates]:
            title, part, path, data = self.db.execute("SELECT title, part, path, notes FROM items WHERE id=?", (item,)).fetchone()
            ref = unpack_notes(data)
            m = compare.rhythm_only_similarity(notes, ref)
            if m.score >= compare.RHYTHM_SHOW:
                hits.append(Hit(title, part, path, "rhythm", m.score,
                                f"the same long and short notes for {m.length} notes (starting at note {m.query_start + 1} of yours), "
                                "but played on different notes", m.query_start, m.length))
        return hits


def _title_for(path, folder):
    """Lakh files sit in <Artist>/<Song>.mid, so show 'Artist - Song'."""
    stem = os.path.splitext(os.path.basename(path))[0]
    parent = os.path.basename(os.path.dirname(path))
    if parent and (folder is None or os.path.abspath(os.path.dirname(path)) != os.path.abspath(folder)):
        return f"{parent} - {stem}"
    return stem
