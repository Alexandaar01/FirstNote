"""The Studio engine: a small multi-track song maker, with no screen code in it.

A song (Project) has a tempo, a number of bars and up to MAX_TRACKS tracks:
  - melody tracks: notes placed on a grid of 16th-note steps, played by a built-in sound
  - a drums track: kick, snare, hat and clap patterns on the same grid
  - audio tracks: a recording you made yourself (kept in memory; saved only inside your project file)

Everything is made with numpy (no sample packs, no plug-ins), so there is nothing to license
and nothing to download. The song can be played, exported as a WAV (mixdown) or a MIDI file,
and saved as one `.firstnote` file (a zip with a JSON description and the audio).
"""

import io
import json
import os
import wave
import zipfile
from dataclasses import dataclass, field

import numpy as np

from .audio import SAMPLE_RATE, AudioError
from . import drums, effects, instruments, rack
from .notes import Note

SR = SAMPLE_RATE
MAX_TRACKS = 6
BAR_CHOICES = (1, 2, 4, 8, 16, 32)     # 32 bars is a whole verse and chorus at a normal tempo
MAX_SECTIONS = 32
SECTION_NAMES = ("Intro", "Verse", "Pre-chorus", "Chorus", "Bridge", "Solo", "Outro")
SOUNDS = tuple(instruments.INSTRUMENTS)
DRUMS = drums.DRUMS
GM_DRUM = drums.GM_DRUM
VEL_GAIN = {0: 0.0, 1: 1.0, 2: 1.35, 3: 0.45}     # how loud a step is: off, normal, accent, ghost
VEL_MIDI = {1: 100, 2: 127, 3: 50}
PAD_DEFAULT = {"vol": 1.0, "pitch": 0, "chance": 1.0}
EXTENSION = ".firstnote"
FORMAT = 1


@dataclass
class Track:
    name: str
    kind: str = "melody"            # "melody", "drums" or "audio"
    sound: str = "piano"
    volume: float = 0.8             # 0..1
    mute: bool = False
    solo: bool = False
    notes: list = field(default_factory=list)      # melody: [step, pitch, length_in_steps]
    pattern: dict = field(default_factory=dict)    # drums: {"kick": [0/1 per step], ...}
    audio: object = None                            # audio: numpy samples at SR
    kit: str = "Classic"                            # drums: which kit of sounds
    pads: dict = field(default_factory=dict)        # drums: {"snare": {"vol": 1.0, "pitch": 0, "chance": 1.0}}
    tune: dict = field(default_factory=dict)        # melody: octave, semitones, cents, attack, release, tone (see effects.py)
    rack: list = field(default_factory=list)        # the plugin rack: effects that run in order (see rack.py)
    pan: float = 0.0                                # -1 (left) .. 0 (centre) .. +1 (right)
    auto: list = field(default_factory=list)        # volume lane: [[step, level 0..1], ...] sorted by step (empty = no automation)
    color: int = -1                                 # the colour the user picked (a place in the palette), or -1 for the usual one by position


@dataclass
class Project:
    bpm: float = 100.0
    bars: int = 2
    tracks: list = field(default_factory=list)
    swing: float = 0.0              # 0..0.5: how late every second 16th note lands (0.33 is a triplet feel)
    master: list = field(default_factory=list)      # effects on the whole song (a rack)
    lyrics: str = ""                # a notepad for words, kept inside the song file
    sections: list = field(default_factory=list)    # named parts of the song: [[bar, "Verse"], ...] sorted by bar (bar 0 is the first)
    fade: int = 0                   # 0 = no fade, else the song fades out over its last 1 or 2 bars

    @property
    def steps(self):
        return self.bars * 16

    @property
    def step_seconds(self):
        return 60.0 / self.bpm / 4

    @property
    def seconds(self):
        return self.steps * self.step_seconds


def new_project():
    """A fresh song: one melody track and one drums track, empty."""
    p = Project()
    p.tracks = [Track("Melody", "melody", "piano"), drums_track(p.steps)]
    return p


def drums_track(steps):
    return Track("Drums", "drums", pattern={d: [0] * steps for d in DRUMS})


def add_track(p, kind="melody", name=None, audio=None):
    """Add a track and return it, or None if the song is full (or already has a drums track)."""
    if len(p.tracks) >= MAX_TRACKS:
        return None
    if kind == "drums":
        if any(t.kind == "drums" for t in p.tracks):
            return None
        t = drums_track(p.steps)
    elif kind == "audio":
        t = Track(name or "Recording", "audio", audio=audio)
    else:
        n = sum(1 for t in p.tracks if t.kind == "melody") + 1
        t = Track(name or f"Melody {n}", "melody", ("piano", "synth_bass", "strings", "square_lead", "bell", "pluck")[(n - 1) % 6])
    p.tracks.append(t)
    return t


def comp(p, picks, sr=SR):
    """Build one recording from several takes. `picks` has one entry per bar: the index of the audio track to use for that bar,
    or None for silence. Where two neighbouring bars use different takes the takes are crossfaded over about 20 ms so there is no click."""
    bar = int(round(p.step_seconds * 16 * sr))
    n = len(picks)
    out = np.zeros(n * bar, np.float32)
    f = max(2, int(0.02 * sr))
    for i, k in enumerate(picks):
        if k is None:
            continue
        t = p.tracks[k]
        if t.kind != "audio" or t.audio is None:
            raise ValueError("A take must be an audio track with a recording in it.")
        a = np.asarray(t.audio, np.float32)
        lo, hi = i * bar, (i + 1) * bar
        seg_lo, seg_hi = max(lo - f // 2, 0), min(hi + f // 2, n * bar)
        seg = np.zeros(seg_hi - seg_lo, np.float32)
        have = a[seg_lo:seg_hi]
        seg[:len(have)] = have
        w = np.ones(len(seg), np.float32)
        if i > 0 and picks[i - 1] != k and lo - seg_lo > 0:
            w[:f] = np.linspace(0, 1, f)
        elif i > 0 and picks[i - 1] != k:
            w[:f // 2] = np.linspace(0.5, 1, f // 2)
        if i < n - 1 and picks[i + 1] != k and seg_hi > hi:
            w[-f:] = np.minimum(w[-f:], np.linspace(1, 0, f))
        out[seg_lo:seg_hi] += seg * w
    return out


def add_comp(p, picks, name="Comp"):
    """Add the comped recording as a new audio track and return it (None when the song is full)."""
    audio = comp(p, picks)
    return add_track(p, "audio", name, audio=audio)


def set_bars(p, bars):
    """Change the song length. Shorter songs lose notes past the end; longer ones get empty bars."""
    bars = int(bars)
    if bars not in BAR_CHOICES:
        raise ValueError(f"bars must be one of {BAR_CHOICES}")
    p.bars = bars
    p.sections = [x for x in p.sections if x[0] < bars]
    n = p.steps
    for t in p.tracks:
        if t.kind == "melody":
            t.notes = [[x[0], x[1], min(x[2], n - x[0])] + list(x[3:]) for x in t.notes if x[0] < n]
        elif t.kind == "drums":
            t.pattern = {d: (list(t.pattern.get(d, []))[:n] + [0] * n)[:n] for d in DRUMS}


def double_song(p):
    """Make the song twice as long by playing it again straight after itself (notes, drum patterns and parts; recordings stay where they are).
    Returns the new number of bars, or 0 when the song is already as long as it can get (or is empty)."""
    longer = [b for b in BAR_CHOICES if b >= p.bars * 2]
    if p.bars * 2 > BAR_CHOICES[-1] or not longer or is_empty(p):
        return 0
    old = p.bars
    parts = [list(x) for x in p.sections]
    set_bars(p, longer[0])
    copy_bars(p, 0, old, old)
    p.sections = parts + [[x[0] + old] + list(x[1:]) for x in parts]
    return p.bars


def copy_bars(p, first, count, dest):
    """Copy `count` bars of every note and drum track, starting at bar `first`, over the bars from `dest` on (what was there is replaced).
    Stops at the end of the song. Recordings and volume lanes are left alone. Returns how many bars were copied."""
    first, count, dest = int(first), int(count), int(dest)
    count = min(count, p.bars - dest, p.bars - first)
    if first < 0 or dest < 0 or count <= 0 or dest == first:
        return 0
    a0, d0, n = first * 16, dest * 16, count * 16
    for t in p.tracks:
        if t.kind == "melody":
            source = [list(x) for x in t.notes if a0 <= x[0] < a0 + n]                 # taken before anything is replaced
            t.notes = [x for x in t.notes if not d0 <= x[0] < d0 + n]
            for x in source:
                x[0] = _num(x[0] - a0 + d0)
                if x[0] + x[2] > d0 + n:
                    x[2] = _num(d0 + n - x[0])
                t.notes.append(x)
            t.notes.sort()
        elif t.kind == "drums":
            for d, row in t.pattern.items():
                row = list(row)
                row[d0:d0 + n] = row[a0:a0 + n]
                t.pattern[d] = row
    return count


def bar_density(p, bar):
    """How busy each note or drum track is in a bar (hits or notes starting in it), for the overview strip: [(track index, count)]."""
    out = []
    lo, hi = bar * 16, bar * 16 + 16
    for i, t in enumerate(p.tracks):
        if t.kind == "melody":
            out.append((i, sum(1 for x in t.notes if lo <= x[0] < hi)))
        elif t.kind == "drums":
            out.append((i, sum(1 for row in t.pattern.values() for v in row[lo:hi] if v)))
    return out


def section_set(p, bar, name):
    """Name the part of the song that starts at a bar (Intro, Verse, Chorus...). A bar holds one name; a new name replaces the old one."""
    bar = int(bar)
    name = " ".join(str(name).split())[:20]
    if not 0 <= bar < p.bars or not name:
        raise ValueError("pick a bar inside the song and give the part a name")
    rest = [x for x in p.sections if x[0] != bar]
    if len(rest) >= MAX_SECTIONS:
        raise ValueError(f"a song can have up to {MAX_SECTIONS} named parts")
    p.sections = sorted(rest + [[bar, name]])


def section_remove(p, bar):
    p.sections = [x for x in p.sections if x[0] != int(bar)]


def section_at(p, bar):
    """The part of the song a bar belongs to (the last name at or before it), or None."""
    name = None
    for b, n in p.sections:
        if b <= bar:
            name = n
    return name


def clean_sections(raw, bars):
    out = {}
    if isinstance(raw, list):
        for x in raw[:MAX_SECTIONS]:
            try:
                b, n = int(x[0]), " ".join(str(x[1]).split())[:20]
            except (TypeError, ValueError, IndexError):
                continue
            if 0 <= b < bars and n:
                out[b] = n
    return [[b, out[b]] for b in sorted(out)]


def toggle_note(t, step, pitch, length=1):
    """Click on a grid cell: remove the note that covers it, or add a note starting there."""
    for n in t.notes:
        if n[1] == pitch and n[0] - 1e-6 <= step < n[0] + n[2] - 1e-6:
            t.notes.remove(n)
            return False
    # don't let the new note run into the next one on the same pitch
    stop = min([n[0] for n in t.notes if n[1] == pitch and n[0] > step] + [step + length])
    t.notes.append([_num(step), pitch, _num(max(0.25, stop - step))])
    t.notes.sort()
    return True


def _num(x):
    """Positions and lengths are whole numbers when they can be (cleaner files), else rounded decimals."""
    x = round(float(x), 4)
    return int(x) if x == int(x) else x


def note_velocity(n):
    """How hard a note is played (1..127). Notes without a stored value use 100."""
    return n[3] if len(n) > 3 else 100


def set_note_velocity(n, velocity):
    """Set how hard one note is played (1..127). A note at the usual 100 stores nothing extra, so old files stay the same."""
    v = max(1, min(127, int(round(velocity))))
    del n[3:]
    if v != 100:
        n.append(v)


def accent_beats(t, strong=112, weak=78):
    """Play the notes the way a person feels the beat: louder on each beat (every 4th step), softer in between."""
    for n in t.notes:
        set_note_velocity(n, strong if abs(n[0] % 4) < 1e-6 else weak)


def even_out_notes(t):
    """Give every note the usual loudness again."""
    for n in t.notes:
        set_note_velocity(n, 100)


def vary_velocity(t, seed=None, power=14):
    """Make the loudness of each note a little different (up or down by at most `power`), so it sounds played, not clicked in."""
    import random
    rng = random.Random(seed)
    for n in t.notes:
        set_note_velocity(n, note_velocity(n) + rng.randint(-power, power))


# One bar per pad: x = normal hit, X = accent (louder), o = ghost note (soft), . = silence.
DRUM_PRESETS = {
    "Four on the floor": {"kick": "x...x...x...x...", "hat": "..x...x...x...x.", "clap": "....x.......x..."},
    "Backbeat": {"kick": "x.......x.x.....", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x."},
    "Hip hop": {"kick": "X..x..x.....x...", "snare": "....X.......X...", "hat": "x.o.x.o.x.o.x.xo"},
    "Half time": {"kick": "x...............", "snare": "........x.......", "hat": "x.x.x.x.x.x.x.x."},
    "Trap": {"kick": "x.....x...x.....", "snare": "........x.......", "clap": "........x.......",
             "hat": "xoxoxoxoxoxxxoxo", "openhat": "..............x."},
    "House": {"kick": "x...x...x...x...", "clap": "....x.......x...", "openhat": "..x...x...x...x.", "hat": "x.x.x.x.x.x.x.x.",
              "shaker": "oxoxoxoxoxoxoxox"},
    "Breakbeat": {"kick": "x.....x...x....x", "snare": "....x..o.o..x...", "hat": "x.x.x.x.x.x.x.x.", "ride": "..............x."},
    "Funk": {"kick": "x..x..x...x...x.", "snare": "....X..o.o..X..o", "hat": "xxoxxxoxxxoxxxox", "openhat": "......x.......x."},
    "Disco": {"kick": "x...x...x...x...", "snare": "....x.......x...", "openhat": "..x...x...x...x.", "hat": "x.x.x.x.x.x.x.x.",
              "cowbell": "x..x..x..x..x..."},
    "Dembow": {"kick": "x..x..x.x..x..x.", "snare": "...x..x....x..x.", "hat": "x.x.x.x.x.x.x.x.", "rim": "...x..x....x..x."},
    # ---- added in 0.23.0
    "Rock": {"kick": "x.....x.x.......", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x.", "openhat": "..............x."},
    "Drum and bass": {"kick": "x.........x.....", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x.", "ride": "..x.....x...x..."},
    "Reggae one drop": {"kick": "........x.......", "rim": "........x.......", "hat": "x.x.x.x.x.x.x.x.", "shaker": "..x...x...x...x."},
    "Bossa nova": {"kick": "x..x..x...x..x..", "rim": "x..x..x...x..x..", "hat": "x.x.x.x.x.x.x.x."},
    "Soft ballad": {"kick": "x.......x.x.....", "snare": "........x.......", "hat": "x...x...x...x...", "shaker": "x.x.x.x.x.x.x.x."},
    "Afrobeat": {"kick": "x.....x...x.....", "snare": "....x..x.x..x...", "hat": "xxxxxxxxxxxxxxxx", "cowbell": "x..x..x...x.x..."},
    # ---- added in 0.36.0
    "Shuffle": {"kick": "x.....x...x.....", "snare": "....x.......x...", "hat": "x.xx.xx.xx.xx.xx"},
    "Garage": {"kick": "x.......x..x....", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x.", "openhat": "..x.......x....."},
    "Punk": {"kick": "x.x.x.x.x.x.x.x.", "snare": "....x.......x...", "hat": "xxxxxxxxxxxxxxxx", "crash": "x..............."},
    "Motown": {"kick": "x.....x.x.......", "snare": "....x.......x...", "shaker": "x.x.x.x.x.x.x.x.", "hat": "x.x.x.x.x.x.x.x."},
    "Second line": {"kick": "x..x..x.x.x.....", "snare": "..x.x.x.xx.x..x.", "hat": "x.x.x.x.x.x.x.x."},
    "Samba": {"kick": "x..x..x.x..x..x.", "snare": "..o.x.o...o.x.o.", "hat": "x.x.x.x.x.x.x.x.", "cowbell": "x..x..x...x.x..."},
}
_STEP_CHAR = {"x": 1, "X": 2, "o": 3}


def apply_drum_preset(t, name, steps):
    """Fill the drums track with a ready-made pattern, repeated for every bar."""
    rows = DRUM_PRESETS[name]
    t.pattern = {d: [_STEP_CHAR.get(rows.get(d, "." * 16)[i % 16], 0) for i in range(steps)] for d in DRUMS}


def pad_setting(t, pad, key):
    return t.pads.get(pad, {}).get(key, PAD_DEFAULT[key])


def set_pad(t, pad, **values):
    """Change a pad's volume (0..1.5), pitch (-12..12 semitones) or chance (0..1). Defaults are not stored."""
    limits = {"vol": (0.0, 1.5), "pitch": (-12, 12), "chance": (0.0, 1.0)}
    cur = dict(t.pads.get(pad, {}))
    for k, v in values.items():
        lo, hi = limits[k]
        v = min(hi, max(lo, v))
        cur[k] = int(round(v)) if k == "pitch" else round(float(v), 3)
        if cur[k] == PAD_DEFAULT[k]:
            cur.pop(k)
    if cur:
        t.pads[pad] = cur
    else:
        t.pads.pop(pad, None)


def fires(pad, step, chance):
    """Whether a hit with this 'chance' plays. It is the same every time you play or export, never random on the day."""
    if chance >= 1.0:
        return True
    import zlib
    return zlib.crc32(f"{pad}:{step}".encode()) % 1000 < chance * 1000


def swung(step, swing):
    """Where a grid position really lands: every second 16th note is pushed later by the swing amount."""
    return step + swing if abs(step - round(step)) < 1e-9 and round(step) % 2 == 1 else step


def copy_project(p):
    """A copy for undo: lists are copied, recordings are shared (they never change)."""
    return Project(p.bpm, p.bars, [Track(t.name, t.kind, t.sound, t.volume, t.mute, t.solo,
                                         [list(n) for n in t.notes], {k: list(v) for k, v in t.pattern.items()}, t.audio,
                                         t.kit, {k: dict(v) for k, v in t.pads.items()}, dict(t.tune), copy_rack(t.rack), t.pan, [list(x) for x in t.auto], t.color)
                                   for t in p.tracks], p.swing, copy_rack(p.master), p.lyrics, [list(x) for x in p.sections], p.fade)


# ---- things the right-click menus do (all return plain results; the page handles undo and redraw) ----

def duplicate_track(p, k):
    """Put a copy of track k right after it. Returns the new track, or None if the song is full or it is the drums track."""
    t = p.tracks[k]
    if len(p.tracks) >= MAX_TRACKS or t.kind == "drums":
        return None
    new = copy_project(Project(p.bpm, p.bars, [t])).tracks[0]
    new.name = f"{t.name} copy"
    p.tracks.insert(k + 1, new)
    return new


def move_track(p, k, delta):
    """Move track k up (-1) or down (+1) in the list. Returns its new index (or k if it cannot move)."""
    j = k + delta
    if not 0 <= j < len(p.tracks):
        return k
    p.tracks[k], p.tracks[j] = p.tracks[j], p.tracks[k]
    return j


def transpose_notes(t, semitones, only=None):
    """Move notes up or down (all of the track's, or just the one in `only`). Stays inside the 0..127 MIDI range; returns how many moved."""
    moved = 0
    for n in ([only] if only is not None else t.notes):
        if 0 <= n[1] + semitones <= 127:
            n[1] += semitones
            moved += 1
    return moved


def humanize_notes(t, amount=0.2, seed=None, steps=None):
    """Nudge every note's start a little off the grid (up to `amount` of a step) so it sounds played, not clicked in."""
    import random
    rng = random.Random(seed)
    for n in t.notes:
        n[0] = _num(max(0.0, min((steps or 10 ** 6) - n[2], n[0] + rng.uniform(-amount, amount))))
    t.notes.sort()


CHORDS = {"major": (0, 4, 7), "minor": (0, 3, 7), "7th": (0, 4, 7, 10), "major 7th": (0, 4, 7, 11), "sus4": (0, 5, 7)}


# Shapes the chord namer knows: name -> the semitones above the root (the bass note does not matter, so inversions are found too).
CHORD_SHAPES = {"major": (0, 4, 7), "minor": (0, 3, 7), "7th": (0, 4, 7, 10), "major 7th": (0, 4, 7, 11), "minor 7th": (0, 3, 7, 10),
                "sus4": (0, 5, 7), "sus2": (0, 2, 7), "diminished": (0, 3, 6), "augmented": (0, 4, 8), "6th": (0, 4, 7, 9), "minor 6th": (0, 3, 7, 9)}


def chord_name(pitches):
    """The name of the chord that some pitches make, like 'C major' or 'A minor 7th', or None when they are not a chord the app knows
    (needs three different notes; octaves and the order of the notes do not matter)."""
    classes = sorted({p % 12 for p in pitches})
    if len(classes) < 3:
        return None
    best = None
    for root in classes:
        shape = tuple(sorted((c - root) % 12 for c in classes))
        for name, intervals in CHORD_SHAPES.items():
            if shape == intervals:
                score = (len(intervals), root == min(pitches) % 12)       # prefer the reading whose root is the lowest note
                if best is None or score[1] > best[0][1]:
                    best = (score, f"{NOTE_NAMES[root]} {name}")
    return best[1] if best else None


def song_facts(p):
    """One plain sentence about the song: length in bars and seconds, tempo, tracks, notes and the best guess of the key."""
    seconds = p.steps * 60.0 / p.bpm / 4
    melody = [t for t in p.tracks if t.kind == "melody"]
    notes = sum(len(t.notes) for t in melody)
    hits = sum(1 for t in p.tracks if t.kind == "drums" for row in t.pattern.values() for v in row if v)
    text = f"{p.bars} bar{'s' if p.bars != 1 else ''} at {p.bpm:g} beats a minute is {seconds:.0f} seconds; {len(p.tracks)} tracks, {notes} notes, {hits} drum hits"
    busiest = max(melody, key=lambda t: len(t.notes), default=None)
    guess = guess_key(busiest) if busiest is not None and busiest.notes else None
    if guess:
        text += f"; the key looks like {NOTE_NAMES[guess[0]]} {'minor' if guess[1] else 'major'} (best guess)"
    return text + "."


def add_chord(t, step, root, kind="major", length=4, steps=None):
    """Put a chord on a melody track: notes starting together at `step` on top of the `root` pitch. Notes that would land on a note that is
    already there (or past the end of the song) are skipped. Returns how many notes were added."""
    added = 0
    for k in CHORDS[kind]:
        pitch = root + k
        if not 0 <= pitch <= 127 or any(n[1] == pitch and n[0] - 1e-6 <= step < n[0] + n[2] - 1e-6 for n in t.notes):
            continue
        ln = length if steps is None else min(length, steps - step)
        if ln <= 0:
            continue
        toggle_note(t, step, pitch, ln)
        added += 1
    return added


def arpeggiate(t, steps, style="up"):
    """Turn each chord (three or more notes that start together) into an arpeggio: its notes one after another, filling the chord's length.
    style is "up" (low to high), "down" (high to low) or "updown" (up, then back down without playing the top and bottom twice).
    Returns how many chords were changed."""
    groups = {}
    for n in t.notes:
        groups.setdefault(n[0], []).append(n)
    changed = 0
    for start, g in sorted(groups.items()):
        if len(g) < 3:
            continue
        g.sort(key=lambda n: n[1])
        length = g[0][2]
        order = list(g)
        if style == "down":
            order.reverse()
        elif style == "updown":
            order = g + g[-2:0:-1]
        each = max(0.25, length / len(order))
        for k, n in enumerate(order):
            if n in g and any(n is m for m in order[:k]):                  # a note that comes round again is a copy
                n = list(n)
                t.notes.append(n)
            n[0] = _num(min(steps - 0.25, start + k * each))
            n[2] = _num(each)
        changed += 1
    t.notes.sort()
    return changed


def echo_picked(t, sel, steps, times=2, gap=2):
    """After each picked note, add `times` softer copies `gap` steps apart (like an echo). Returns how many notes were added."""
    added = 0
    have = {(n[0], n[1]) for n in t.notes}
    for n in list(picked_notes(t, sel)):
        spacing = max(gap, n[2])
        for k in range(1, times + 1):
            at = _num(n[0] + k * spacing)
            if at >= steps or (at, n[1]) in have:
                continue
            t.notes.append([at, n[1], _num(n[2]), max(10, int(note_velocity(n) * 0.6 ** k))])
            have.add((at, n[1]))
            added += 1
    t.notes.sort()
    return added


def stretch_picked(t, sel, factor, steps):
    """Make the picked notes longer (factor above 1) or shorter (below 1), at least a quarter step and never past the end of the song.
    Returns how many notes changed."""
    changed = 0
    for n in picked_notes(t, sel):
        new = _num(max(0.25, min(n[2] * factor, steps - n[0])))
        if new != n[2]:
            n[2] = new
            changed += 1
    return changed


def transpose_song(p, semitones):
    """Move every melody track of the song up or down. Returns how many tracks moved (notes stay between pitch 0 and 127)."""
    moved = 0
    for t in p.tracks:
        if t.kind == "melody" and t.notes:
            transpose_notes(t, semitones)
            moved += 1
    return moved


def shift_pattern(t, by):
    """Move every drum hit `by` steps later (negative: earlier); hits that fall off one end come round to the other end of the song."""
    for d, row in t.pattern.items():
        if row:
            k = by % len(row)
            row[:] = row[-k:] + row[:-k] if k else row


def ghost_hits(t, seed=None, chance=0.2):
    """Add quiet ghost hits (the 'ghost' strength, 3) on the closed hi-hat in some empty steps, so a plain beat feels played. Returns how many."""
    import random
    rng = random.Random(seed)
    row = t.pattern.get("hat")
    if not row:
        return 0
    added = 0
    for k in range(len(row)):
        if row[k] == 0 and k % 2 == 1 and rng.random() < chance:
            row[k] = 3
            added += 1
    return added


def busier_beat(t, seed=None):
    """Make a drum beat busier: quiet hi-hat hits in every empty step of the hi-hat row, and one extra soft kick on an off-beat before each snare.
    Returns how many hits were added."""
    import random
    rng = random.Random(seed)
    added = 0
    hat = t.pattern.get("hat")
    if hat:
        for k in range(len(hat)):
            if hat[k] == 0:
                hat[k] = 3
                added += 1
    kick, snare = t.pattern.get("kick"), t.pattern.get("snare")
    if kick and snare:
        for k in range(2, len(snare)):
            if snare[k] and kick[k - 2] == 0 and rng.random() < 0.5:
                kick[k - 2] = 3
                added += 1
    return added


def sparser_beat(t):
    """Make a drum beat sparser: take out all the quiet (ghost) hits and every second hi-hat hit that is not on the beat. Returns how many were removed."""
    removed = 0
    for row in t.pattern.values():
        for k, v in enumerate(row):
            if v == 3:
                row[k] = 0
                removed += 1
    hat = t.pattern.get("hat")
    if hat:
        for k in range(len(hat)):
            if hat[k] and k % 4 in (1, 3):
                hat[k] = 0
                removed += 1
    return removed


def join_touching(t):
    """Join notes of the same pitch where one ends exactly where the next begins into one longer note (the first one's loudness stays).
    Returns how many notes were joined into another."""
    joined = 0
    by_pitch = {}
    for n in sorted(t.notes, key=lambda n: (n[1], n[0])):
        by_pitch.setdefault(n[1], []).append(n)
    keep = []
    for notes in by_pitch.values():
        cur = notes[0]
        keep.append(cur)
        for n in notes[1:]:
            if abs(cur[0] + cur[2] - n[0]) < 1e-6:
                cur[2] = _num(cur[2] + n[2])
                joined += 1
            else:
                cur = n
                keep.append(cur)
    t.notes[:] = sorted(keep)
    return joined


def reverse_notes(t, steps):
    """Play the melody backwards: every note moves to the mirror place inside the song (`steps` long), keeping its pitch and length."""
    for n in t.notes:
        n[0] = _num(max(0.0, steps - n[0] - n[2]))
    t.notes.sort()


def rotate_notes(t, by, steps):
    """Slide every note `by` steps later (earlier when negative) and wrap what falls off the end round to the start, so the tune
    keeps all its notes and loops the same way. `steps` is the song's length in steps."""
    if not steps:
        return
    for n in t.notes:
        n[0] = _num((n[0] + by) % steps)
        n[2] = _num(min(n[2], steps - n[0]))
    t.notes.sort()


def invert_notes(t):
    """Turn the melody upside down: every pitch moves to the same distance on the other side of the track's middle (its lowest and
    highest note swap places). Returns how many notes changed pitch."""
    if not t.notes:
        return 0
    mid = (min(n[1] for n in t.notes) + max(n[1] for n in t.notes)) / 2.0
    changed = 0
    for n in t.notes:
        new = int(round(2 * mid - n[1]))
        changed += new != n[1]
        n[1] = max(0, min(127, new))
    t.notes.sort()
    return changed


def audio_fit_to_song(p, t, sr=SR):
    """Stretch (or squeeze) a recording, keeping its pitch, so it lasts exactly as long as the song. Returns the factor used."""
    total = p.bars * 16 * p.step_seconds
    now = len(t.audio) / sr if t.audio is not None else 0.0
    if now < 0.2 or total <= 0:
        return 1.0
    factor = min(max(total / now, 0.25), 4.0)
    t.audio = stretch_samples(t.audio, factor, sr)
    return factor


def articulate_notes(t, how, steps):
    """Change how connected the notes are. "legato": each note lasts until the next one starts (the last one keeps its length).
    "staccato": each note becomes half as long (never shorter than a quarter of a step)."""
    notes = sorted(t.notes)
    for k, n in enumerate(notes):
        if how == "staccato":
            n[2] = _num(max(0.25, n[2] / 2))
        else:
            later = [m[0] for m in notes[k + 1:] if m[0] > n[0]]
            end = later[0] if later else n[0] + n[2]
            n[2] = _num(max(n[2], min(end, steps) - n[0]))


def harmony_notes(t, key=None):
    """Notes for a second voice a third above `t` (notes copied as [start, pitch, length]). With a key (root, 0 major / 1 minor) the notes stay in
    that scale (two scale steps up); without one they move up four semitones, a major third."""
    out = []
    for n in t.notes:
        pitch = n[1]
        if key is not None:
            scale = SCALE_STEPS[key[1]]
            rel = (pitch - key[0]) % 12
            if rel in scale:
                k = scale.index(rel) + 2
                pitch = pitch - rel + scale[k % 7] + 12 * (k // 7)
            else:
                pitch += 4
        else:
            pitch += 4
        out.append([n[0], max(0, min(127, pitch)), n[2]] + list(n[3:]))
    return out


def drum_fill(t, bar, steps):
    """Replace the last four steps of one bar of a drums track with a short roll round the toms (a fill), and put a crash on the next bar's
    first step when the song goes on. Returns how many hits were put in (0 if the bar is past the end)."""
    first = bar * 16 + 12
    if t.kind != "drums" or first + 4 > steps:
        return 0
    for row in t.pattern.values():
        row[first:first + 4] = [0, 0, 0, 0]
    hits = [("snare", 12, 3), ("tom_hi", 13, 1), ("tom_mid", 14, 1), ("tom_lo", 15, 2)]
    for pad, at, v in hits:
        if pad in t.pattern:
            t.pattern[pad][bar * 16 + at] = v
    n = len(hits)
    if "crash" in t.pattern and first + 4 < steps:
        t.pattern["crash"][first + 4] = 2
        n += 1
    return n


def fill_every(t, steps, every=4):
    """A fill at the end of every `every`th bar (the 4th, 8th, ...). Returns the number of fills."""
    count = 0
    for bar in range(every - 1, steps // 16, every):
        count += bool(drum_fill(t, bar, steps))
    return count


def bass_line(src, steps):
    """A bass line for a melody track: in every bar that has notes, the lowest note of the bar, played low (below the 53rd key), struck on the
    first and the third beat. Returns notes as [start, pitch, length]."""
    out = []
    for bar in range(steps // 16):
        got = [n for n in src.notes if bar * 16 <= n[0] < bar * 16 + 16]
        if not got:
            continue
        pitch = min(n[1] for n in got)
        while pitch > 52:
            pitch -= 12
        while pitch < 28:
            pitch += 12
        out += [[bar * 16, pitch, 6], [bar * 16 + 8, pitch, 6]]
    return out


def make_idea(rng, key, steps):
    """A new melody idea in a scale (key is (root, 0 major / 1 minor), or None for C major): it mostly moves by a step, sometimes jumps a third,
    uses short and long notes that start on the beat grid, and ends on the root. Every call with a different random state gives a different tune.
    Returns notes as [start, pitch, length]."""
    root, mode = key if key is not None else (0, 0)
    scale = SCALE_STEPS[mode]
    base = 60 + root if root < 6 else 48 + root               # keep the tune between about C4 and B5

    def pitch_of(degree):
        return base + 12 * (degree // 7) + scale[degree % 7]

    degree, at, out = 0, 0, []
    while at < steps:
        length = rng.choice([1, 2, 2, 2, 4, 4, 8] if at % 4 == 0 else [1, 1, 2])
        length = min(length, steps - at)
        if steps - at <= 4:                                    # the last note: the root, held
            out.append([at, pitch_of(0), steps - at])
            break
        out.append([at, pitch_of(degree), length])
        degree = max(-2, min(9, degree + rng.choice([-2, -1, -1, 0, 1, 1, 1, 2])))
        at += length
    return out


def strum_notes(t, spread=0.5):
    """Make every chord (notes that start together) start a little apart, lowest note first, each later note `spread` steps after the one
    before; every note still ends where it did. Returns how many notes moved."""
    by_start = {}
    for n in t.notes:
        by_start.setdefault(n[0], []).append(n)
    moved = 0
    for start, group in by_start.items():
        if len(group) < 2:
            continue
        for k, n in enumerate(sorted(group, key=lambda x: x[1])):
            shift = min(k * spread, max(0.0, n[2] - 0.25))
            if shift > 0:
                n[0], n[2] = _num(n[0] + shift), _num(n[2] - shift)
                moved += 1
    t.notes.sort()
    return moved


def ramp_picked(t, sel, start_velocity, end_velocity):
    """Give the picked notes a loudness that rises (or falls) steadily from the first to the last. Returns how many notes changed."""
    got = sorted(picked_notes(t, sel), key=lambda n: n[0])
    for k, n in enumerate(got):
        frac = k / (len(got) - 1) if len(got) > 1 else 0.0
        set_note_velocity(n, round(start_velocity + (end_velocity - start_velocity) * frac))
    return len(got)


def quantize_track(t):
    """Snap every note's start to the nearest grid step (the opposite of humanize)."""
    for n in t.notes:
        n[0] = _num(round(n[0]))
    t.notes.sort()


# ---- picking notes, then copy / cut / paste / move them (a pick is a set of (step, pitch) pairs) ----

def picked_notes(t, sel):
    """The notes of a melody track that are in the pick."""
    return [n for n in t.notes if (n[0], n[1]) in sel]


def pick_where(t, first=None, last=None):
    """Pick every note, or the ones that start from step `first` up to (not including) step `last`."""
    return {(n[0], n[1]) for n in t.notes if (first is None or n[0] >= first) and (last is None or n[0] < last)}


def pick_some(t, what):
    """Pick a share of the notes: "high" (the upper half by pitch), "low" (the lower half), "beats" (notes that start on a beat) or
    "alternate" (every second note in time order). Returns the picked set."""
    notes = sorted(t.notes)
    if not notes:
        return set()
    if what in ("high", "low"):
        mid = (min(n[1] for n in notes) + max(n[1] for n in notes)) / 2.0
        return {(n[0], n[1]) for n in notes if (n[1] > mid if what == "high" else n[1] < mid)}
    if what == "beats":
        return {(n[0], n[1]) for n in notes if n[0] % 4 == 0}
    if what == "alternate":
        return {(n[0], n[1]) for i, n in enumerate(notes) if i % 2 == 0}
    return set()


def copy_notes(t, sel):
    """What a copy remembers: the picked notes, with their steps counted from the first one."""
    got = picked_notes(t, sel)
    if not got:
        return []
    start = min(n[0] for n in got)
    return [[_num(n[0] - start)] + list(n[1:]) for n in got]


def paste_notes(t, clip, step, steps):
    """Put copied notes in at `step`. A note that would start in the same place as one already there replaces it, and notes
    past the end of the song are left out. Returns the new pick."""
    new = set()
    for c in clip:
        s = _num(step + c[0])
        if s >= steps:
            continue
        t.notes[:] = [n for n in t.notes if not (n[0] == s and n[1] == c[1])]
        n = [s, c[1], _num(min(c[2], steps - s))] + list(c[3:])
        t.notes.append(n)
        new.add((s, c[1]))
    t.notes.sort()
    return new


def delete_picked(t, sel):
    """Remove the picked notes. Returns how many went."""
    before = len(t.notes)
    t.notes[:] = [n for n in t.notes if (n[0], n[1]) not in sel]
    return before - len(t.notes)


def move_picked(t, sel, dstep, dpitch, steps):
    """Move the picked notes by whole steps and semitones (all of them or none, if one would leave the song or the keyboard).
    Returns the new pick."""
    got = picked_notes(t, sel)
    for n in got:
        if not 0 <= n[0] + dstep < steps or not 0 <= n[1] + dpitch <= 127:
            return set(sel)
    moved = {(n[0] + dstep, n[1] + dpitch) for n in got}
    for n in got:
        n[0], n[1] = _num(n[0] + dstep), n[1] + dpitch
        n[2] = _num(min(n[2], steps - n[0]))
    t.notes.sort()
    return {(_num(a), b) for a, b in moved}


def pick_box(t, first_step, last_step, low_pitch, high_pitch):
    """Pick the notes that touch a box (a rectangle drawn over the roll): steps first..last, pitches low..high."""
    return {(n[0], n[1]) for n in t.notes
            if low_pitch <= n[1] <= high_pitch and n[0] < last_step and n[0] + n[2] > first_step}


def duplicate_picked(t, sel, steps):
    """Copy the picked notes right after themselves (rounded up to a whole beat). Returns the new pick, or the old one if there is no room."""
    got = picked_notes(t, sel)
    if not got:
        return set(sel)
    start = min(n[0] for n in got)
    span = max(n[0] + n[2] for n in got) - start
    span = max(4, -(-span // 4) * 4)                       # a whole number of beats, at least one
    new = paste_notes(t, copy_notes(t, sel), start + span, steps)
    return new or set(sel)


def double_octave(t, sel, shift):
    """Add a copy of every picked note `shift` semitones away (12 = an octave above, -12 = below), skipping places that are off the keyboard
    or already hold a note. Returns the pick (the old notes and the new ones) and how many were added."""
    new, added = set(sel), 0
    have = {(n[0], n[1]) for n in t.notes}
    for n in picked_notes(t, sel):
        pitch = n[1] + shift
        if 0 <= pitch <= 127 and (n[0], pitch) not in have:
            t.notes.append([n[0], pitch] + list(n[2:]))
            have.add((n[0], pitch))
            new.add((n[0], pitch))
            added += 1
    t.notes.sort()
    return new, added


def split_picked(t, sel):
    """Cut every picked note of two steps or more into two notes of half the length (a long note becomes a repeated one).
    Returns the new pick and how many notes were cut."""
    new, cut = set(), 0
    for n in picked_notes(t, sel):
        if n[2] >= 2:
            half = _num(n[2] / 2)
            t.notes.append([_num(n[0] + half), n[1], half] + list(n[3:]))
            n[2] = half
            new.add((_num(n[0] + half), n[1]))
            cut += 1
        new.add((n[0], n[1]))
    t.notes.sort()
    return new, cut


def clear_bar(t, bar):
    """Take out the notes that start in one bar (16 steps) of a melody track. Returns how many."""
    before = len(t.notes)
    t.notes[:] = [n for n in t.notes if not bar * 16 <= n[0] < bar * 16 + 16]
    return before - len(t.notes)


def note_label(pitch):
    """A pitch as a name with its octave, like C4 for middle C."""
    return f"{NOTE_NAMES[pitch % 12]}{pitch // 12 - 1}"


def snap_to_scale(pitch, scale):
    """The nearest pitch that is in the scale (scale is (root, 0 major or 1 minor)); a pitch already in it stays. Ties go down."""
    if scale is None:
        return pitch
    ok = SCALE_STEPS[scale[1]]
    for d in (0, -1, 1, -2, 2):
        if (pitch + d - scale[0]) % 12 in ok:
            return pitch + d
    return pitch


def note_at(t, step, pitch):
    """The note that covers a grid cell, or None."""
    for n in t.notes:
        if n[1] == pitch and n[0] - 1e-6 <= step < n[0] + n[2] - 1e-6:
            return n
    return None


def audio_normalize(t, peak_db=-1.0):
    """Make a recording as loud as it can be without clipping (peak at peak_db). Returns the gain used in dB (0 for silence)."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    top = float(np.abs(y).max()) if len(y) else 0.0
    if top < 1e-6:
        return 0.0
    gain = 10 ** (peak_db / 20) / top
    t.audio = (y * gain).astype(np.float32)
    return 20 * float(np.log10(gain))


def audio_gain(t, db):
    """Make a recording louder or quieter by `db` decibels (clipped at full scale so it can never overload)."""
    import numpy as np
    t.audio = np.clip(np.asarray(t.audio, np.float64) * 10 ** (db / 20), -1.0, 1.0).astype(np.float32)


def audio_split(p, k, at=None, sr=SR):
    """Cut a recording track in two at `at` seconds (default: the middle). The second part becomes a new track right after it,
    with quiet in front so it still starts at the same place in the song. Returns the new track, or None if it can't be split."""
    import numpy as np
    t = p.tracks[k]
    if t.kind != "audio" or t.audio is None or len(p.tracks) >= MAX_TRACKS:
        return None
    y = np.asarray(t.audio, np.float32)
    cut = int((len(y) / sr / 2 if at is None else at) * sr)
    if not 0.2 * sr < cut < len(y) - 0.2 * sr:
        return None
    new = copy_project(Project(p.bpm, p.bars, [t])).tracks[0]
    new.name = f"{t.name} part 2"
    new.audio = np.concatenate([np.zeros(cut, np.float32), y[cut:]])
    t.audio = y[:cut].copy()
    p.tracks.insert(k + 1, new)
    return new


def freeze_track(p, k, sr=SR):
    """Turn a melody or drums track into a recording of how it sounds now, on a new track right after it, and mute the original (its notes
    stay, so Undo or un-muting brings everything back). Returns the new track, or None if it can't be done."""
    t = p.tracks[k]
    if t.kind not in ("melody", "drums") or len(p.tracks) >= MAX_TRACKS or (t.kind == "melody" and not t.notes):
        return None
    y = render_track(p, t, sr)
    if not len(y) or not float(abs(y).max()) > 0:
        return None
    new = Track(f"{t.name} (frozen)", "audio", audio=y.astype(np.float32))
    new.volume, new.pan = t.volume, t.pan
    t.mute = True
    p.tracks.insert(k + 1, new)
    return new


def audio_loop(p, t, sr=SR):
    """Repeat a recording until it fills the whole song. Returns how many times it now plays (1 when it already fills the song)."""
    import numpy as np
    y = np.asarray(t.audio, np.float32)
    total = int(p.bars * 16 * p.step_seconds * sr)
    if len(y) < sr * 0.2 or len(y) >= total:
        return 1
    times = -(-total // len(y))
    t.audio = np.tile(y, times)[:total]
    return times


def audio_reverse(t):
    import numpy as np
    t.audio = np.ascontiguousarray(np.asarray(t.audio)[::-1])


def audio_speed(t, factor):
    """Play the recording faster (factor above 1) or slower (below 1), like a tape: the pitch changes with the speed. Returns the new length in seconds."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    factor = min(max(float(factor), 0.25), 4.0)
    n = max(1, int(len(y) / factor))
    if len(y) < 2:
        return len(y) / SR
    t.audio = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
    return n / SR


def stretch_samples(y, factor, sr=SR):
    """Change the length of a sound by `factor` (2.0 = twice as long) WITHOUT changing its pitch.

    Overlap-add: short windows are taken from the sound at a steady pace and laid down again at another pace; each window is slid a few
    milliseconds to where it lines up best with what is already there (so waves join without a click). Simple, offline and good enough for
    speech and single instruments."""
    import numpy as np
    y = np.asarray(y, np.float64)
    factor = min(max(float(factor), 0.25), 4.0)
    win = int(0.04 * sr)
    if len(y) < win * 4 or abs(factor - 1.0) < 1e-3:
        return y.astype(np.float32) if abs(factor - 1.0) < 1e-3 else np.interp(np.linspace(0, len(y) - 1, max(1, int(len(y) * factor))), np.arange(len(y)), y).astype(np.float32)
    hop_out = win // 2
    hop_in = hop_out / factor
    seek = int(0.01 * sr)
    window = np.hanning(win)
    n_out = int(len(y) * factor)
    out = np.zeros(n_out + 2 * win)
    norm = np.zeros(n_out + 2 * win)
    pos_out, k, prev = 0, 0, None
    while pos_out + win < n_out + win and k < 100000:
        centre = int(k * hop_in)
        best = centre
        if prev is not None and centre + win + seek < len(y):
            ref = y[prev + hop_out:prev + hop_out + win] if prev + hop_out + win <= len(y) else None
            if ref is not None and len(ref) == win:
                lo, hi = max(0, centre - seek), min(len(y) - win, centre + seek)
                if hi > lo:
                    starts = np.arange(lo, hi, 4)
                    scores = [float(np.dot(y[st:st + win:4], ref[::4])) for st in starts]
                    best = int(starts[int(np.argmax(scores))])
        seg = y[best:best + win]
        if len(seg) < win:
            break
        out[pos_out:pos_out + win] += seg * window
        norm[pos_out:pos_out + win] += window
        prev = best
        pos_out += hop_out
        k += 1
    norm[norm < 1e-3] = 1.0
    return (out / norm)[:n_out].astype(np.float32)


def audio_time_stretch(t, factor):
    """Make a recording `factor` times as long, keeping its pitch. Returns the new length in seconds."""
    t.audio = stretch_samples(t.audio, factor)
    return len(t.audio) / SR


def audio_pitch_shift(t, semitones):
    """Move a recording's pitch up or down by whole or part semitones, keeping its length."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    if not len(y) or abs(semitones) < 1e-6:
        return len(y) / SR
    ratio = 2.0 ** (semitones / 12.0)
    stretched = stretch_samples(y, ratio)                       # longer by `ratio` at the same pitch...
    n = len(y)
    t.audio = np.interp(np.linspace(0, len(stretched) - 1, n), np.arange(len(stretched)), stretched).astype(np.float32)   # ...played back faster, so higher
    return n / SR


def audio_remove_offset(t):
    """Take away a steady shift of the whole recording above or below zero (it wastes loudness and makes clicks). Returns the shift that was taken off."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    if not len(y):
        return 0.0
    shift = float(y.mean())
    t.audio = (y - shift).astype(np.float32)
    return shift


def audio_fade(t, fade_in=0.05, fade_out=0.15, sr=SR):
    """A short fade at the start and a longer one at the end (stops clicks and abrupt endings)."""
    import numpy as np
    y = np.asarray(t.audio, np.float64).copy()
    a, b = min(len(y), int(fade_in * sr)), min(len(y), int(fade_out * sr))
    if a:
        y[:a] *= np.linspace(0, 1, a)
    if b:
        y[len(y) - b:] *= np.linspace(1, 0, b)
    t.audio = y.astype(np.float32)


def audio_trim_silence(t, threshold_db=-50.0, sr=SR):
    """Cut quiet stretches off the start and end of a recording. Returns how many seconds were removed."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    loud = np.flatnonzero(np.abs(y) > 10 ** (threshold_db / 20))
    if not len(loud):
        return 0.0
    pad = int(0.02 * sr)
    lo, hi = max(0, loud[0] - pad), min(len(y), loud[-1] + pad)
    t.audio = y[lo:hi].astype(np.float32)
    return (len(y) - (hi - lo)) / sr


def _quiet_mask(y, threshold_db, sr, window=0.02):
    """True for every sample that sits in a stretch whose loudness (over `window` seconds) is under the threshold."""
    import numpy as np
    w = max(1, int(window * sr))
    power = np.convolve(np.asarray(y, np.float64) ** 2, np.ones(w) / w, mode="same")
    return power < 10 ** (threshold_db / 10)


def audio_shorten_gaps(t, threshold_db=-45.0, longest=0.6, keep=0.25, sr=SR):
    """Make every long quiet stretch in the middle of a recording shorter (a pause longer than `longest` seconds is cut down to
    `keep` seconds). Returns how many seconds were removed."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    if len(y) < sr:
        return 0.0
    quiet = _quiet_mask(y, threshold_db, sr)
    edges = np.flatnonzero(np.diff(np.concatenate(([0], quiet.astype(np.int8), [0]))))
    cut = np.zeros(len(y), bool)
    for a, b in zip(edges[::2], edges[1::2]):
        if a > 0 and b < len(y) and (b - a) > longest * sr:        # only pauses between sounds, never the start or the end
            fade = int(keep * sr / 2)
            cut[a + fade:b - fade] = True
    if not cut.any():
        return 0.0
    t.audio = y[~cut].astype(np.float32)
    return int(cut.sum()) / sr


def audio_gate(t, threshold_db=-45.0, sr=SR):
    """A noise gate: stretches quieter than the threshold are faded to silence (and back up when the sound returns), which hides a
    steady hiss between phrases. Returns the share of the recording that was silenced (0 to 1)."""
    import numpy as np
    y = np.asarray(t.audio, np.float64)
    if not len(y):
        return 0.0
    quiet = _quiet_mask(y, threshold_db, sr)
    ramp = max(1, int(0.015 * sr))
    gain = np.convolve(np.where(quiet, 0.0, 1.0), np.ones(ramp) / ramp, mode="same")     # soft edges, so the gate never clicks
    t.audio = (y * np.clip(gain, 0.0, 1.0)).astype(np.float32)
    return float(quiet.mean())


def copy_rack(r):
    return [{"type": e["type"], "on": e["on"], "p": dict(e["p"])} for e in r]


def toggle_drum(t, drum, step, value=1):
    """Click a step: put `value` there (1 normal, 2 accent, 3 ghost), or clear it if it already has that value."""
    row = t.pattern[drum]
    row[step] = 0 if row[step] == value else value
    return bool(row[step])


# ---------------------------------------------------------------- sounds

def synth_note(pitch, seconds, sound="piano", sr=SR, tune=None):
    """One note as float32 samples (see instruments.py). `tune` is a track's tuning settings (effects.TUNE_DEFAULTS)."""
    return instruments.synth_note(round(float(pitch) + effects.pitch_offset(tune), 3), round(float(seconds), 4), sound, sr,
                                  effects.tune_key(tune))


def synth_drum(name, kit="Classic", sr=SR):
    """One drum hit as float32 samples (see drums.py)."""
    return drums.synth(name, kit, sr)


# ---------------------------------------------------------------- mixing

def audible(p):
    """The tracks that should be heard: solo wins over mute."""
    solos = [t for t in p.tracks if t.solo]
    pool = solos if solos else [t for t in p.tracks if not t.mute]
    return pool


def render_track(p, t, sr=SR):
    """One track as samples as long as the song (audio tracks may run longer)."""
    total = int(p.seconds * sr)
    y = np.zeros(total, np.float32)
    step = p.step_seconds
    sw = p.swing
    if t.kind == "melody":
        for n in t.notes:
            st, pitch, ln = n[0], n[1], n[2]
            start, end = swung(st, sw), swung(st + ln, sw)
            snd = synth_note(pitch, max(0.25, end - start) * step, t.sound, sr, t.tune)
            i = int(start * step * sr)
            m = min(len(snd), len(y) - i)
            if m > 0:
                y[i:i + m] += 0.3 * (note_velocity(n) / 100.0) * snd[:m]
    elif t.kind == "drums":
        for d, row in t.pattern.items():
            if d not in DRUMS or not any(row):
                continue
            vol, semis, chance = (pad_setting(t, d, k) for k in ("vol", "pitch", "chance"))
            hit = drums.pitched(d, t.kit, semis, sr)
            for st, on in enumerate(row[:p.steps]):
                if on and fires(d, st, chance):
                    i = int(swung(st, sw) * step * sr)
                    m = min(len(hit), len(y) - i)
                    if m > 0:
                        y[i:i + m] += 0.5 * vol * VEL_GAIN.get(int(on), 1.0) * hit[:m]
    elif t.kind == "audio" and t.audio is not None:
        a = np.asarray(t.audio, np.float32)
        if len(a) > len(y):
            y = np.pad(y, (0, len(a) - len(y)))
        y[:len(a)] += a
    if rack.active(t.rack):
        y = rack.apply(y, t.rack, step, sr)
    if t.auto:
        y = y * auto_gain(t, len(y), step, sr)
    return y * float(t.volume)


def render_project(p, sr=SR, tail=0.5, stems=None):
    """Mix every audible track into one float32 array (normalised so it never clips).

    Pass a list as `stems` to also get each track's own sound back as (track, samples) pairs (the mixer's meters use them)."""
    parts = [render_track(p, t, sr) for t in audible(p)]
    n = max([len(x) for x in parts] + [int(p.seconds * sr)]) + int(tail * sr)
    y = np.zeros(n, np.float32)
    for x in parts:
        y[:len(x)] += x
    if rack.active(p.master):
        y = rack.apply(y, p.master, p.step_seconds, sr)
    peak = float(np.abs(y).max())
    if stems is not None:                                     # each track at the same level it has in the finished mix
        gain = 0.9 / peak if peak > 0 else 1.0
        stems.extend((t, x * gain) for t, x in zip(audible(p), parts))
    return y / peak * 0.9 if peak > 0 else y


MAX_AUTO = 64
MAX_LYRICS = 20000


def clean_auto(points, steps):
    """A volume lane made safe: numbers only, inside the song, sorted, no two points closer than a quarter of a step."""
    out = []
    for pt in points if isinstance(points, (list, tuple)) else []:
        try:
            step, level = float(pt[0]), float(pt[1])
        except (TypeError, ValueError, IndexError):
            continue
        if not (0 <= step <= steps and level == level):
            continue
        out.append([round(step, 3), round(min(1.0, max(0.0, level)), 3)])
    out.sort()
    keep = []
    for pt in out:
        if keep and pt[0] - keep[-1][0] < 0.25:
            keep[-1] = pt
        else:
            keep.append(pt)
    return keep[:MAX_AUTO]


def auto_set(t, step, level, steps):
    """Add a volume point (or move the one that is already there). Returns its index."""
    level = round(min(1.0, max(0.0, level)), 3)
    step = round(min(float(steps), max(0.0, step)), 3)
    for i, pt in enumerate(t.auto):
        if abs(pt[0] - step) < 0.25:
            t.auto[i] = [pt[0], level]
            return i
    if len(t.auto) >= MAX_AUTO:
        return None
    t.auto.append([step, level])
    t.auto.sort()
    return next(i for i, pt in enumerate(t.auto) if pt[0] == step)


def auto_gain(t, n, step_seconds, sr=SR):
    """The volume lane as a gain for each of n samples (1.0 before and after it means 'as set by the fader' where there are no points)."""
    import numpy as np
    xs = np.array([pt[0] for pt in t.auto]) * step_seconds
    ys = np.array([pt[1] for pt in t.auto])
    return np.interp(np.arange(n) / sr, xs, ys).astype(np.float32)           # holds the first and last value outside the points


def auto_fade(t, steps, bar, fade_in=True):
    """A ready-made volume lane: fade in over the first bar or fade out over the last one (bar = steps in one bar)."""
    if fade_in:
        t.auto = [[0.0, 0.0], [float(bar), 1.0]]
    else:
        t.auto = [[float(steps - bar), 1.0], [float(steps), 0.0]]


def pan_gains(pan):
    """(left, right) gains for a pan position from -1 to +1. Equal loudness all the way across, 3 dB down in the middle (the usual pan law)."""
    angle = (min(1.0, max(-1.0, float(pan))) + 1.0) * np.pi / 4
    return float(np.cos(angle)), float(np.sin(angle))


def render_stereo(p, sr=SR, tail=0.5, stems=None):
    """Mix every audible track into a stereo float32 array of shape (n, 2), each track placed by its pan (normalised so it never clips).

    The song's master effects run on each side. When nothing is panned both sides are the same and they run once."""
    pool = audible(p)
    parts = [render_track(p, t, sr) for t in pool]
    n = max([len(x) for x in parts] + [int(p.seconds * sr)]) + int(tail * sr)
    left, right = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for t, x in zip(pool, parts):
        gl, gr = pan_gains(t.pan)
        left[:len(x)] += gl * x
        right[:len(x)] += gr * x
    if rack.active(p.master):
        same = np.array_equal(left, right)
        left = rack.apply(left, p.master, p.step_seconds, sr)
        right = left if same else rack.apply(right, p.master, p.step_seconds, sr)
    peak = float(max(np.abs(left).max(), np.abs(right).max()))
    out = np.stack([left, right], axis=1)
    if stems is not None:
        gain = 0.9 / peak if peak > 0 else 1.0
        stems.extend((t, x * gain) for t, x in zip(pool, parts))
    out = out / peak * 0.9 if peak > 0 else out
    if p.fade:
        out = out * fade_curve(p, len(out), sr)[:, None]
    return out


def fade_curve(p, n, sr=SR):
    """Volume (1 down to 0) for each of n samples: the song fades out over its last 1 or 2 bars, and the tail after it is silent."""
    curve = np.ones(n, np.float32)
    end = min(n, int(p.seconds * sr))
    length = min(end, int(p.fade * 16 * p.step_seconds * sr))
    if length > 0:
        curve[end - length:end] = np.linspace(1.0, 0.0, length, dtype=np.float32)
        curve[end:] = 0.0
    return curve


def export_stems(p, folder, sr=SR):
    """Save every audible track as its own mono WAV file in `folder` (with its effects and volume, at the levels it has in the mix).
    Returns the list of file paths. Names come from the track names, made safe and never repeated."""
    import re
    from . import audio as _audio
    stems, paths, used = [], [], set()
    render_stereo(p, sr, stems=stems)
    for k, (t, x) in enumerate(stems):
        base = re.sub(r"[^A-Za-z0-9 _-]+", "", t.name).strip() or f"Track {k + 1}"
        name, n = base, 2
        while name.lower() in used:
            name, n = f"{base} {n}", n + 1
        used.add(name.lower())
        path = os.path.join(folder, f"{name}.wav")
        _audio.save_wav(path, x, sr)
        paths.append(path)
    return paths


def tap_tempo(taps, now):
    """Tap the tempo: add the time of a tap (seconds) to `taps` and say the beats per minute they suggest, or None while there are too few.
    A pause of more than two seconds starts over; the last eight taps count."""
    if taps and now - taps[-1] > 2.0:
        taps.clear()
    taps.append(now)
    del taps[:-8]
    if len(taps) < 3:
        return None
    gaps = [b - a for a, b in zip(taps, taps[1:])]
    return int(round(max(40, min(300, 60.0 / (sum(gaps) / len(gaps))))))


SCALE_STEPS = {0: (0, 2, 4, 5, 7, 9, 11), 1: (0, 2, 3, 5, 7, 8, 10)}      # major and natural minor
NOTE_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def guess_key(t):
    """The most likely key of a melody track from its notes (longer notes count more): (root 0-11, 0 major / 1 minor), or None.
    A song in C major and one in A minor use the same notes, so the guess can land on the relative key."""
    if t.kind != "melody" or len(t.notes) < 6:
        return None
    from .vocal import _MAJOR, _MINOR
    hist = np.zeros(12)
    for n in t.notes:
        hist[n[1] % 12] += n[2]
    if hist.std() == 0:
        return None
    best = (-2.0, 0, 0)
    for mode, profile in ((0, _MAJOR), (1, _MINOR)):
        for key in range(12):
            r = float(np.corrcoef(hist, np.roll(profile, key))[0, 1])
            if r > best[0]:
                best = (r, key, mode)
    return best[1], best[2]


LEVEL_HOP = 0.04      # seconds between meter readings


def loudness_curve(y, sr=SR):
    """How loud the mix is every 40 ms, from 0 (silent) to 1 (as loud as it gets), for the level meter."""
    hop = int(LEVEL_HOP * sr)
    n = len(y) // hop
    if n == 0:
        return np.zeros(1)
    rms = np.sqrt(np.mean(y[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9
    return np.clip((20 * np.log10(rms) + 48) / 42.0, 0.0, 1.0)       # -48 dB is empty, -6 dB is full


def is_empty(p):
    for t in p.tracks:
        if t.kind == "melody" and t.notes:
            return False
        if t.kind == "drums" and any(any(r) for r in t.pattern.values()):
            return False
        if t.kind == "audio" and t.audio is not None and len(t.audio):
            return False
    return True


# ---------------------------------------------------------------- notes in and out

def to_notes(t, p):
    """A melody track as Notes in seconds (what the checker and the MIDI writer use)."""
    s = p.step_seconds
    return [Note(n[1], n[0] * s, n[2] * s) for n in sorted(t.notes)]


def lead_track(p):
    """The melody track to check: the one with the most notes (the first, if tied)."""
    return max((t for t in p.tracks if t.kind == "melody" and t.notes), key=lambda t: len(t.notes), default=None)


def lead_notes(p):
    """The notes to check against the library: one note at a time, highest-first when notes overlap."""
    t = lead_track(p)
    if t is None:
        return []
    notes = to_notes(t, p)
    out = []
    for n in sorted(notes, key=lambda n: (n.start, -n.pitch)):
        if out and n.start < out[-1].start + 1e-6:
            continue
        out.append(n)
    return out


def drum_pattern(p):
    """The first bar of the drums as a 16-step pattern (kick, snare, hat, clap merged), or None."""
    t = next((t for t in p.tracks if t.kind == "drums"), None)
    if t is None:
        return None
    pat = np.zeros(16)
    for row in t.pattern.values():
        for i, on in enumerate(row[:p.steps]):
            if on:
                pat[i % 16] += 1
    return pat / pat.max() if pat.any() else None


def quantize_notes(notes, bpm, bars):
    """Snap heard notes onto the 16th-note grid: [[step, pitch, length_in_steps], ...] (one note per step)."""
    step = 60.0 / bpm / 4
    limit = bars * 16
    out, taken = [], set()
    for n in sorted(notes, key=lambda n: n.start):
        s = int(round(n.start / step))
        if s >= limit or s in taken:
            continue
        ln = max(1, int(round(n.duration / step)))
        out.append([s, int(n.pitch), min(ln, limit - s)])
        taken.add(s)
    # keep a note from running into the next one
    for a, b in zip(out, out[1:]):
        a[2] = max(1, min(a[2], b[0] - a[0]))
    return out


# ---------------------------------------------------------------- files out

def export_wav(p, path, sr=SR):
    from .audio import save_wav
    save_wav(path, render_stereo(p, sr), sr)


def to_midi(p, path):
    """Save a standard multi-track MIDI file: one track per melody, drums on channel 10."""
    import mido
    tpb = 480
    step = tpb // 4
    mid = mido.MidiFile(ticks_per_beat=tpb)
    head = mido.MidiTrack()
    head.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(p.bpm)))
    head.append(mido.MetaMessage("track_name", name="FirstNote song"))
    mid.tracks.append(head)
    channel = 0
    for t in audible(p):
        if t.kind == "melody" and t.notes:
            if channel == 9:
                channel += 1
            ch = min(channel, 15)
            channel += 1
            events = []
            for n in t.notes:
                st, pitch, ln = n[0], n[1], n[2]
                pitch = max(0, min(127, pitch + int(effects.clean_tune(t.tune)["octave"]) * 12 + int(effects.clean_tune(t.tune)["semitones"])))
                events.append((round(swung(st, p.swing) * step), 1, pitch, max(1, min(127, round(note_velocity(n) * (0.55 + 0.45 * t.volume))))))
                events.append((round(swung(st + ln, p.swing) * step), 0, pitch, 0))
            tr = mido.MidiTrack()
            tr.append(mido.MetaMessage("track_name", name=t.name[:40]))
            tr.append(mido.Message("program_change", channel=ch, program=instruments.program(t.sound), time=0))
            last = 0
            for tick, on, pitch, vel in sorted(events):  # note-offs sort before note-ons at the same time
                tr.append(mido.Message("note_on" if on else "note_off", channel=ch, note=int(pitch), velocity=vel, time=tick - last))
                last = tick
            mid.tracks.append(tr)
        elif t.kind == "drums" and any(any(r) for r in t.pattern.values()):
            events = []
            for d, row in t.pattern.items():
                vol, chance = pad_setting(t, d, "vol"), pad_setting(t, d, "chance")
                for st, on in enumerate(row[:p.steps]):
                    if on and d in GM_DRUM and fires(d, st, chance):
                        at = round(swung(st, p.swing) * step)
                        vel = max(1, min(127, int(VEL_MIDI.get(int(on), 100) * min(vol, 1.27))))
                        events.append((at, 1, GM_DRUM[d], vel))
                        events.append((at + step // 2, 0, GM_DRUM[d], 0))
            tr = mido.MidiTrack()
            tr.append(mido.MetaMessage("track_name", name="Drums"))
            last = 0
            for tick, on, pitch, vel in sorted(events):
                tr.append(mido.Message("note_on" if on else "note_off", channel=9, note=pitch,
                                       velocity=vel, time=tick - last))
                last = tick
            mid.tracks.append(tr)
    mid.save(path)


# ---------------------------------------------------------------- project files

def _wav_bytes(samples):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def autosave_path():
    """Where the song that is being worked on is copied every so often, so a crash or a power cut does not lose it."""
    from .library import data_dir
    return os.path.join(data_dir(), "studio-autosave" + EXTENSION)


def write_autosave(p):
    """Save a copy of the song to the autosave file. Returns True when it was written (a problem with the disk is never worth an error)."""
    try:
        save_project(p, autosave_path())
        return True
    except (OSError, ValueError):
        return False


def autosave_time():
    """When the autosave file was written (seconds since 1970), or None when there is none."""
    try:
        return os.path.getmtime(autosave_path())
    except OSError:
        return None


def clear_autosave():
    try:
        os.remove(autosave_path())
    except OSError:
        pass


def save_project(p, path):
    """Write the song as one .firstnote file (zip: project.json + audio/N.wav)."""
    tracks, blobs = [], {}
    for i, t in enumerate(p.tracks):
        d = {"name": t.name, "kind": t.kind, "sound": t.sound, "volume": t.volume,
             "mute": t.mute, "solo": t.solo, "notes": t.notes, "pattern": t.pattern, "kit": t.kit, "pads": t.pads}
        if t.tune:
            d["tune"] = effects.clean_tune(t.tune)
        if t.rack:
            d["rack"] = rack.clean_rack(t.rack)
        if t.pan:
            d["pan"] = round(float(t.pan), 3)
        if t.auto:
            d["auto"] = clean_auto(t.auto, p.steps)
        if t.color >= 0:
            d["color"] = int(t.color)
        if t.kind == "audio" and t.audio is not None:
            d["audio"] = f"audio/{i}.wav"
            blobs[d["audio"]] = _wav_bytes(t.audio)
        tracks.append(d)
    doc = {"format": FORMAT, "app": "FirstNote", "bpm": p.bpm, "bars": p.bars, "swing": p.swing, "tracks": tracks}
    if p.master:
        doc["master"] = rack.clean_rack(p.master)
    if p.lyrics:
        doc["lyrics"] = p.lyrics[:MAX_LYRICS]
    if p.sections:
        doc["sections"] = [list(x) for x in p.sections]
    if p.fade:
        doc["fade"] = int(p.fade)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(doc, indent=1))
        for name, data in blobs.items():
            z.writestr(name, data)
    os.replace(tmp, path)


def _clean_track(d, steps):
    kind = d.get("kind") if d.get("kind") in ("melody", "drums", "audio") else "melody"
    t = Track(str(d.get("name", "Track"))[:40], kind, d.get("sound") if instruments.valid(d.get("sound")) else "piano",
              min(1.0, max(0.0, float(d.get("volume", 0.8)))), bool(d.get("mute")), bool(d.get("solo")))
    t.auto = clean_auto(d.get("auto"), steps)
    try:
        t.color = int(d.get("color", -1))
    except (TypeError, ValueError):
        t.color = -1
    if not -1 <= t.color < 10:
        t.color = -1
    try:
        t.pan = min(1.0, max(-1.0, float(d.get("pan", 0.0))))
    except (TypeError, ValueError):
        t.pan = 0.0
    if isinstance(d.get("tune"), dict) and kind == "melody":
        t.tune = effects.clean_tune(d["tune"])
    if isinstance(d.get("rack"), list):
        t.rack = rack.clean_rack(d["rack"])
    elif isinstance(d.get("fx"), dict):                 # a song from 0.12.0
        t.rack = rack.rack_from_old_fx(d["fx"])
    if kind == "melody":
        for n in d.get("notes", []):
            s, pit, ln = float(n[0]), int(n[1]), float(n[2])
            if 0 <= s < steps and 0 <= pit <= 127 and ln >= 0.25:
                note = [_num(s), pit, _num(min(ln, steps - s))]
                if len(n) > 3 and 1 <= int(n[3]) <= 127 and int(n[3]) != 100:
                    note.append(int(n[3]))
                t.notes.append(note)
    elif kind == "drums":
        pat = d.get("pattern", {})
        t.pattern = {k: ([min(3, max(0, int(x))) for x in pat.get(k, [])] + [0] * steps)[:steps] for k in DRUMS}
        t.kit = d.get("kit") if d.get("kit") in drums.KITS else "Classic"
        for pad, vals in (d.get("pads") or {}).items():
            if pad in DRUMS and isinstance(vals, dict):
                set_pad(t, pad, **{k: float(v) for k, v in vals.items() if k in PAD_DEFAULT})
    return t


def load_project(path):
    """Read a .firstnote file. Raises AudioError with a plain message if it can't be read."""
    name = os.path.basename(path)
    try:
        with zipfile.ZipFile(path) as z:
            doc = json.loads(z.read("project.json").decode("utf-8"))
            bars = int(doc.get("bars", 2))
            p = Project(bpm=min(300.0, max(40.0, float(doc.get("bpm", 100)))), bars=bars if bars in BAR_CHOICES else 2,
                        swing=min(0.5, max(0.0, float(doc.get("swing", 0.0)))))
            p.master = rack.clean_rack(doc.get("master"))
            p.lyrics = str(doc.get("lyrics", ""))[:MAX_LYRICS] if isinstance(doc.get("lyrics", ""), str) else ""
            p.sections = clean_sections(doc.get("sections"), p.bars)
            p.fade = doc.get("fade") if doc.get("fade") in (1, 2) else 0
            for d in doc.get("tracks", [])[:MAX_TRACKS]:
                t = _clean_track(d, p.steps)
                if t.kind == "audio" and d.get("audio") in z.namelist():
                    with wave.open(io.BytesIO(z.read(d["audio"]))) as w:
                        if w.getnframes() > SR * 300:
                            raise ValueError("recording too long")
                        raw = np.frombuffer(w.readframes(w.getnframes()), "<i2")
                    t.audio = raw.astype(np.float32) / 32767
                p.tracks.append(t)
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile, wave.Error, json.JSONDecodeError) as e:
        raise AudioError(f"{name} isn't a FirstNote song file that can be opened (it may be damaged or from something else).") from e
    if not p.tracks:
        p.tracks = new_project().tracks
    return p
