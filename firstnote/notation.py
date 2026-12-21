"""Write melodies and beats by hand, as simple text.

Melody: notes separated by spaces. Each note is a name and octave, with an
optional length in beats after a colon (default 1 beat):

    C4 D4 E4:0.5 F#4:0.5 G4:2 R A3 Bb3:1.5

  - Sharps are '#', flats are 'b'.  Middle C is C4.
  - R is a rest (silence).  A plain number like 60 is a MIDI note number.
  - Bars '|' are allowed for readability and ignored.
  - A chord joins notes with '+' and plays them together: C4+E4+G4:2 (all share the length).

Beat: one bar of 16 steps, 'x' for a hit and '.' for silence:

    x...x...x...x...     (four on the floor)
"""

import re

import numpy as np

from .notes import Note

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_TOKEN = re.compile(r"^(?:(?P<name>[A-Ga-g])(?P<acc>#|b|♯|♭)?(?P<oct>-?\d)|(?P<num>\d{1,3})|(?P<rest>[Rr]))"
                    r"(?::(?P<len>\d*\.?\d+))?$")


class NotationError(ValueError):
    pass


def _pitch(m, token):
    """The MIDI pitch of one matched note token (not a rest)."""
    if m["num"]:
        pitch = int(m["num"])
    else:
        pitch = NAMES[m["name"].upper()] + 12 * (int(m["oct"]) + 1)
        pitch += {"#": 1, "♯": 1, "b": -1, "♭": -1}.get(m["acc"], 0)
    if not 0 <= pitch <= 127:
        raise NotationError(f"'{token}' is outside the range of notes.")
    return pitch


def _split(token):
    """'C4+E4+G4:2' -> (['C4', 'E4', 'G4'], '2'). A plain note gives a list of one."""
    body, _, length = token.partition(":")
    return body.split("+"), length


def parse_melody(text, bpm=120):
    """Turn melody text into a list of Notes (a chord gives several Notes with the same start)."""
    beat = 60.0 / bpm
    t, notes = 0.0, []
    for token in text.replace("|", " ").replace(",", " ").split():
        names, ln = _split(token)
        length = 1.0
        found = []
        for name in names:
            m = _TOKEN.match(name + (":" + ln if ln else ""))
            if not m or (m["rest"] and len(names) > 1):
                raise NotationError(f"Can't read '{token}'. Write notes like C4, F#4:0.5, Bb3:2, R for a rest, or C4+E4+G4 for a chord.")
            length = float(m["len"]) if m["len"] else 1.0
            if length <= 0:
                raise NotationError(f"'{token}' needs a length above 0.")
            if not m["rest"]:
                found.append(_pitch(m, token))
        for pitch in found:
            notes.append(Note(pitch, t, length * beat))
        t += length * beat
    return notes


# Chord shapes: semitones above the root.
CHORDS = {"major": (0, 4, 7), "minor": (0, 3, 7), "7th": (0, 4, 7, 10), "min7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "dim": (0, 3, 6), "power": (0, 7, 12)}


def chord_token(root, quality, length=None):
    """The text for a chord on a root pitch, e.g. chord_token(60, 'major') -> 'C4+E4+G4'."""
    pitches = [root + i for i in CHORDS[quality] if root + i <= 127]
    text = "+".join(note_name(p) for p in pitches)
    return text + (f":{length}" if length and length != "1" else "")


def transpose_text(text, semitones):
    """Move every note in the melody text up or down, keeping lengths, rests, chords and bar lines."""
    out = []
    for token in text.split():
        names, ln = _split(token)
        moved = []
        for name in names:
            m = _TOKEN.match(name)
            if not m or m["rest"]:
                moved.append(name)
                continue
            pitch = _pitch(m, token) + semitones
            if not 0 <= pitch <= 127:
                raise NotationError("That would move some notes outside the range of notes.")
            moved.append(note_name(pitch))
        out.append("+".join(moved) + (f":{ln}" if ln else ""))
    return " ".join(out)


def tap_tempo(times):
    """Tempo in beats per minute from the times (in seconds) of a few taps, or None if too few or too far apart."""
    times = [t for t in times if t >= 0]
    recent = times[-8:]
    if len(recent) < 2:
        return None
    gaps = [b - a for a, b in zip(recent, recent[1:])]
    if max(gaps) > 3:           # a long pause means the taps were not one steady beat
        return None
    bpm = 60.0 / (sum(gaps) / len(gaps))
    return round(min(400.0, max(20.0, bpm)))


def describe_melody(text, bpm=120):
    """A short live summary for the Write notes page, e.g. '12 notes, about 6 seconds'."""
    notes = parse_melody(text, bpm)
    if not notes:
        return "No notes yet."
    seconds = notes[-1].start + notes[-1].duration
    return f"{len(notes)} note{'s' if len(notes) != 1 else ''}, about {seconds:.0f} second{'s' if round(seconds) != 1 else ''}"


def note_name(pitch):
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{names[pitch % 12]}{pitch // 12 - 1}"


def format_melody(notes, bpm=120):
    """Turn Notes back into melody text (rests are added for gaps; notes that start together become a chord)."""
    beat = 60.0 / bpm
    out, t = [], 0.0
    groups = []
    for n in sorted(notes, key=lambda n: (round(n.start, 4), n.pitch)):
        if groups and abs(groups[-1][0].start - n.start) < 1e-3:
            groups[-1].append(n)
        else:
            groups.append([n])
    for g in groups:
        first = g[0]
        gap = round((first.start - t) / beat * 4) / 4
        if gap > 0:
            out.append("R" if gap == 1 else f"R:{gap:g}")
        length = max(0.25, round(min(n.duration for n in g) / beat * 4) / 4)
        name = "+".join(note_name(n.pitch) for n in g)
        out.append(name if length == 1 else f"{name}:{length:g}")
        t = first.start + length * beat
    return " ".join(out)


def parse_beat(text):
    """Turn 'x...x...' into a 16-step pattern (longer patterns fold into one bar)."""
    steps = [c for c in text if c in "xX.-oO"]
    if not steps:
        return None
    pattern = np.zeros(16)
    for i, c in enumerate(steps):
        if c in "xXoO":
            pattern[i % 16] += 1
    return pattern / pattern.max() if pattern.any() else None


def save_midi(path, notes, bpm=120, beat=None, bars=4):
    """Save a melody (and optional beat pattern) as a standard MIDI file."""
    import mido
    tpb = 480
    sec_to_ticks = tpb * bpm / 60.0
    mid = mido.MidiFile(ticks_per_beat=tpb)
    track = mido.MidiTrack()
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    events = []
    for n in notes:
        events.append((round(n.start * sec_to_ticks), 1, n.pitch))
        events.append((round((n.start + n.duration) * sec_to_ticks), 0, n.pitch))
    last = 0
    for tick, on, pitch in sorted(events):
        track.append(mido.Message("note_on" if on else "note_off", note=pitch, velocity=90 if on else 0,
                                  time=tick - last))
        last = tick
    mid.tracks.append(track)
    if beat is not None and np.any(beat):
        drums, last = mido.MidiTrack(), 0
        step = tpb // 4
        for bar in range(bars):
            for i, v in enumerate(beat):
                if v > 0:
                    tick = (bar * 16 + i) * step
                    drums.append(mido.Message("note_on", channel=9, note=36, velocity=100, time=tick - last))
                    drums.append(mido.Message("note_off", channel=9, note=36, velocity=0, time=step // 2))
                    last = tick + step // 2
        mid.tracks.append(drums)
    mid.save(path)


def render(notes, bpm=120, beat=None, sr=22050):
    """Turn notes (and an optional beat) into sound, for listening or a WAV for your DAW."""
    end = max((n.start + n.duration for n in notes), default=0.0)
    if beat is not None and np.any(beat):
        end = max(end, 4 * 60.0 / bpm * 4)  # at least 4 bars of beat
    y = np.zeros(int((end + 0.5) * sr), np.float32)
    for n in notes:
        t = np.arange(int(n.duration * sr)) / sr
        f = 440 * 2 ** ((n.pitch - 69) / 12)
        env = np.minimum(1, t / 0.01) * np.exp(-2.0 * t) * np.minimum(1, (n.duration - t) / 0.02)
        tone = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)
        i = int(n.start * sr)
        y[i:i + len(t)] += 0.25 * tone * env
    if beat is not None and np.any(beat):
        step = 60.0 / bpm / 4
        k = np.arange(int(0.25 * sr))
        kick = 0.5 * np.sin(2 * np.pi * 50 * k / sr * (1 + 2 * np.exp(-k / 400))) * np.exp(-k / 2500)
        for s in range(int(end / step)):
            if beat[s % 16] > 0:
                i = int(s * step * sr)
                m = min(len(kick), len(y) - i)
                y[i:i + m] += kick[:m]
    peak = np.abs(y).max()
    return y / peak * 0.9 if peak > 0 else y


def play(notes, bpm=120, beat=None):
    """Play notes through the speakers using the computer's built-in player."""
    play_samples(render(notes, bpm, beat))


_player = None   # the sound player this app started (so Stop only stops our own)


def play_samples(y, name="firstnote_preview.wav", stop_first=True):
    """Play sound samples through the speakers using the computer's built-in player."""
    import os
    import subprocess
    import sys
    import tempfile
    from .audio import save_wav
    global _player
    if stop_first:
        stop_playing()
    path = os.path.join(tempfile.gettempdir(), name)
    save_wav(path, y)
    if sys.platform == "darwin":
        _player = subprocess.Popen(["afplay", path])
    elif os.name == "nt":
        import winsound
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    else:
        for player in (["paplay", path], ["aplay", "-q", path], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]):
            try:
                _player = subprocess.Popen(player, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break
            except OSError:
                continue


def stop_playing():
    """Stop the sound this app is playing (only the player it started itself)."""
    import os
    global _player
    if os.name == "nt":
        try:
            import winsound
            winsound.PlaySound(None, winsound.SND_PURGE)
        except (ImportError, RuntimeError):
            pass
    if _player is not None:
        try:
            _player.terminate()
        except OSError:
            pass
        _player = None
