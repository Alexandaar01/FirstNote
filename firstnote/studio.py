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
from .notes import Note

SR = SAMPLE_RATE
MAX_TRACKS = 6
BAR_CHOICES = (1, 2, 4, 8)
SOUNDS = ("piano", "soft", "square", "saw", "pluck")
DRUMS = ("kick", "snare", "hat", "clap")
GM_DRUM = {"kick": 36, "snare": 38, "hat": 42, "clap": 39}
GM_PROGRAM = {"piano": 0, "soft": 88, "square": 80, "saw": 81, "pluck": 45}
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


@dataclass
class Project:
    bpm: float = 100.0
    bars: int = 2
    tracks: list = field(default_factory=list)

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
        t = Track(name or f"Melody {n}", "melody", SOUNDS[(n - 1) % len(SOUNDS)])
    p.tracks.append(t)
    return t


def set_bars(p, bars):
    """Change the song length. Shorter songs lose notes past the end; longer ones get empty bars."""
    bars = int(bars)
    if bars not in BAR_CHOICES:
        raise ValueError(f"bars must be one of {BAR_CHOICES}")
    p.bars = bars
    n = p.steps
    for t in p.tracks:
        if t.kind == "melody":
            t.notes = [[s, pit, min(ln, n - s)] for s, pit, ln in t.notes if s < n]
        elif t.kind == "drums":
            t.pattern = {d: (list(t.pattern.get(d, []))[:n] + [0] * n)[:n] for d in DRUMS}


def toggle_note(t, step, pitch, length=1):
    """Click on a grid cell: remove the note that covers it, or add a note starting there."""
    for n in t.notes:
        if n[1] == pitch and n[0] <= step < n[0] + n[2]:
            t.notes.remove(n)
            return False
    # don't let the new note run into the next one on the same pitch
    stop = min([n[0] for n in t.notes if n[1] == pitch and n[0] > step] + [step + length])
    t.notes.append([step, pitch, max(1, stop - step)])
    t.notes.sort()
    return True


DRUM_PRESETS = {
    "Four on the floor": {"kick": "x...x...x...x...", "hat": "..x...x...x...x.", "clap": "....x.......x..."},
    "Backbeat": {"kick": "x.......x.x.....", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.x."},
    "Hip hop": {"kick": "x..x..x.....x...", "snare": "....x.......x...", "hat": "x.x.x.x.x.x.x.xx"},
    "Half time": {"kick": "x...............", "snare": "........x.......", "hat": "x.x.x.x.x.x.x.x."},
}


def apply_drum_preset(t, name, steps):
    """Fill the drums track with a ready-made pattern, repeated for every bar."""
    rows = DRUM_PRESETS[name]
    t.pattern = {d: [1 if rows.get(d, "." * 16)[i % 16] == "x" else 0 for i in range(steps)] for d in DRUMS}


def copy_project(p):
    """A copy for undo: lists are copied, recordings are shared (they never change)."""
    return Project(p.bpm, p.bars, [Track(t.name, t.kind, t.sound, t.volume, t.mute, t.solo,
                                         [list(n) for n in t.notes], {k: list(v) for k, v in t.pattern.items()}, t.audio)
                                   for t in p.tracks])


def toggle_drum(t, drum, step):
    row = t.pattern[drum]
    row[step] = 0 if row[step] else 1
    return bool(row[step])


# ---------------------------------------------------------------- sounds

def _midi_hz(pitch):
    return 440.0 * 2 ** ((pitch - 69) / 12)


def synth_note(pitch, seconds, sound="piano", sr=SR):
    """One note as float32 samples."""
    n = max(1, int(seconds * sr))
    t = np.arange(n) / sr
    f = _midi_hz(pitch)
    ph = 2 * np.pi * f * t
    if sound == "square":
        tone = np.sign(np.sin(ph)) * 0.5
        env = np.exp(-0.8 * t)
    elif sound == "saw":
        tone = (2 * ((f * t) % 1.0) - 1) * 0.5
        env = np.exp(-0.8 * t)
    elif sound == "soft":
        tone = np.sin(ph) + 0.2 * np.sin(2 * ph)
        env = np.minimum(1, t / 0.04)
    elif sound == "pluck":
        tone = sum(np.sin(k * ph) / k for k in range(1, 7)) * 0.5
        env = np.exp(-6.0 * t)
    else:  # piano-ish
        tone = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
        env = np.exp(-2.0 * t)
    attack = np.minimum(1, t / 0.008)
    release = np.minimum(1, np.maximum(0, (seconds - t)) / 0.03)
    return (tone * env * attack * release).astype(np.float32)


_drum_cache = {}


def synth_drum(name, sr=SR):
    """One drum hit as float32 samples (made once, then reused)."""
    key = (name, sr)
    if key in _drum_cache:
        return _drum_cache[key]
    rng = np.random.RandomState(7)
    if name == "kick":
        k = np.arange(int(0.3 * sr))
        y = np.sin(2 * np.pi * 50 * k / sr * (1 + 2 * np.exp(-k / 400))) * np.exp(-k / 3000)
    elif name == "snare":
        k = np.arange(int(0.2 * sr))
        y = 0.6 * rng.uniform(-1, 1, len(k)) * np.exp(-k / 1800) + 0.4 * np.sin(2 * np.pi * 190 * k / sr) * np.exp(-k / 1200)
    elif name == "hat":
        k = np.arange(int(0.07 * sr))
        noise = rng.uniform(-1, 1, len(k))
        y = 0.5 * np.diff(noise, prepend=0) * np.exp(-k / 500)  # differencing keeps the bright part
    else:  # clap: a few quick noise bursts
        k = np.arange(int(0.18 * sr))
        y = rng.uniform(-1, 1, len(k)) * np.exp(-k / 1500)
        for off in (0, 330, 660):
            y[off:off + 120] *= 2.0
        y *= 0.5
    y = y.astype(np.float32)
    _drum_cache[key] = y
    return y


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
    if t.kind == "melody":
        for s, pitch, ln in t.notes:
            snd = synth_note(pitch, ln * step, t.sound, sr)
            i = int(s * step * sr)
            m = min(len(snd), len(y) - i)
            if m > 0:
                y[i:i + m] += 0.3 * snd[:m]
    elif t.kind == "drums":
        for d, row in t.pattern.items():
            if d not in DRUMS:
                continue
            hit = synth_drum(d, sr)
            for s, on in enumerate(row[:p.steps]):
                if on:
                    i = int(s * step * sr)
                    m = min(len(hit), len(y) - i)
                    if m > 0:
                        y[i:i + m] += 0.5 * hit[:m]
    elif t.kind == "audio" and t.audio is not None:
        a = np.asarray(t.audio, np.float32)
        if len(a) > len(y):
            y = np.pad(y, (0, len(a) - len(y)))
        y[:len(a)] += a
    return y * float(t.volume)


def render_project(p, sr=SR, tail=0.5):
    """Mix every audible track into one float32 array (normalised so it never clips)."""
    parts = [render_track(p, t, sr) for t in audible(p)]
    n = max([len(x) for x in parts] + [int(p.seconds * sr)]) + int(tail * sr)
    y = np.zeros(n, np.float32)
    for x in parts:
        y[:len(x)] += x
    peak = float(np.abs(y).max())
    return y / peak * 0.9 if peak > 0 else y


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
    return [Note(pitch, step * s, ln * s) for step, pitch, ln in sorted(t.notes)]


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
    save_wav(path, render_project(p, sr), sr)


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
            for s, pitch, ln in t.notes:
                events.append((s * step, 1, pitch))
                events.append(((s + ln) * step, 0, pitch))
            tr = mido.MidiTrack()
            tr.append(mido.MetaMessage("track_name", name=t.name[:40]))
            tr.append(mido.Message("program_change", channel=ch, program=GM_PROGRAM.get(t.sound, 0), time=0))
            last = 0
            for tick, on, pitch in sorted(events):  # note-offs sort before note-ons at the same time
                tr.append(mido.Message("note_on" if on else "note_off", channel=ch, note=int(pitch),
                                       velocity=int(40 + 70 * t.volume) if on else 0, time=tick - last))
                last = tick
            mid.tracks.append(tr)
        elif t.kind == "drums" and any(any(r) for r in t.pattern.values()):
            events = []
            for d, row in t.pattern.items():
                for s, on in enumerate(row[:p.steps]):
                    if on and d in GM_DRUM:
                        events.append((s * step, 1, GM_DRUM[d]))
                        events.append((s * step + step // 2, 0, GM_DRUM[d]))
            tr = mido.MidiTrack()
            tr.append(mido.MetaMessage("track_name", name="Drums"))
            last = 0
            for tick, on, pitch in sorted(events):
                tr.append(mido.Message("note_on" if on else "note_off", channel=9, note=pitch,
                                       velocity=100 if on else 0, time=tick - last))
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


def save_project(p, path):
    """Write the song as one .firstnote file (zip: project.json + audio/N.wav)."""
    tracks, blobs = [], {}
    for i, t in enumerate(p.tracks):
        d = {"name": t.name, "kind": t.kind, "sound": t.sound, "volume": t.volume,
             "mute": t.mute, "solo": t.solo, "notes": t.notes, "pattern": t.pattern}
        if t.kind == "audio" and t.audio is not None:
            d["audio"] = f"audio/{i}.wav"
            blobs[d["audio"]] = _wav_bytes(t.audio)
        tracks.append(d)
    doc = {"format": FORMAT, "app": "FirstNote", "bpm": p.bpm, "bars": p.bars, "tracks": tracks}
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(doc, indent=1))
        for name, data in blobs.items():
            z.writestr(name, data)
    os.replace(tmp, path)


def _clean_track(d, steps):
    kind = d.get("kind") if d.get("kind") in ("melody", "drums", "audio") else "melody"
    t = Track(str(d.get("name", "Track"))[:40], kind, d.get("sound") if d.get("sound") in SOUNDS else "piano",
              min(1.0, max(0.0, float(d.get("volume", 0.8)))), bool(d.get("mute")), bool(d.get("solo")))
    if kind == "melody":
        for s, pit, ln in d.get("notes", []):
            s, pit, ln = int(s), int(pit), int(ln)
            if 0 <= s < steps and 0 <= pit <= 127 and ln >= 1:
                t.notes.append([s, pit, min(ln, steps - s)])
    elif kind == "drums":
        pat = d.get("pattern", {})
        t.pattern = {k: ([1 if x else 0 for x in pat.get(k, [])] + [0] * steps)[:steps] for k in DRUMS}
    return t


def load_project(path):
    """Read a .firstnote file. Raises AudioError with a plain message if it can't be read."""
    name = os.path.basename(path)
    try:
        with zipfile.ZipFile(path) as z:
            doc = json.loads(z.read("project.json").decode("utf-8"))
            bars = int(doc.get("bars", 2))
            p = Project(bpm=min(300.0, max(40.0, float(doc.get("bpm", 100)))), bars=bars if bars in BAR_CHOICES else 2)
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
