"""Editing tools for melody tracks: scales, chords, moving and copying notes, quantize, humanize,
a "give me an idea" melody maker, and importing a MIDI file into a song.

A note is [step, pitch, length] (plus a velocity 1..127 when it is not the usual 100). Steps count 16th notes
from the start of the song and may have decimals (for 32nd notes and triplets). All the functions here change
plain lists, so the screen code stays small and everything can be tested without a window.
"""

import random

from . import drums, studio
from .studio import _num, note_velocity

SCALES = {
    "Chromatic (all notes)": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "Major": [0, 2, 4, 5, 7, 9, 11],
    "Minor": [0, 2, 3, 5, 7, 8, 10],
    "Major pentatonic": [0, 2, 4, 7, 9],
    "Minor pentatonic": [0, 3, 5, 7, 10],
    "Blues": [0, 3, 5, 6, 7, 10],
    "Dorian": [0, 2, 3, 5, 7, 9, 10],
    "Mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "Harmonic minor": [0, 2, 3, 5, 7, 8, 11],
}
CHORDS = {"major": [0, 4, 7], "minor": [0, 3, 7], "7th": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "min7": [0, 3, 7, 10],
          "sus4": [0, 5, 7], "dim": [0, 3, 6], "aug": [0, 4, 8], "power": [0, 7, 12]}
SNAPS = {"1/4": 4.0, "1/8": 2.0, "1/16": 1.0, "1/32": 0.5, "1/8 triplet": 4 / 3, "1/16 triplet": 2 / 3}
KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MIN_LENGTH = 0.25


# ---------------------------------------------------------------- scales and chords

def in_scale(pitch, key, scale):
    return (pitch - key) % 12 in SCALES[scale]


def snap_to_scale(pitch, key, scale):
    """The nearest note that is in the scale (the lower one when two are equally near)."""
    for d in range(0, 7):
        for cand in (pitch - d, pitch + d):
            if 0 <= cand <= 127 and in_scale(cand, key, scale):
                return cand
    return pitch


def snap(value, grid):
    return _num(round(value / grid) * grid)


def chord_pitches(root, kind):
    return [root + i for i in CHORDS[kind] if root + i <= 127]


# ---------------------------------------------------------------- finding and editing notes

def note_at(notes, step, pitch):
    """The note that covers this spot (topmost match), or None."""
    for n in reversed(notes):
        if n[1] == pitch and n[0] - 1e-6 <= step < n[0] + n[2] - 1e-6:
            return n
    return None


def notes_in_box(notes, s0, s1, p0, p1):
    """Notes that touch the box between steps s0..s1 and pitches p0..p1 (either way round)."""
    s0, s1, p0, p1 = min(s0, s1), max(s0, s1), min(p0, p1), max(p0, p1)
    return [n for n in notes if p0 <= n[1] <= p1 and n[0] < s1 and n[0] + n[2] > s0]


def move(notes, dstep, dpitch, limit):
    """Move notes together. They stop at the edges of the song and of the keyboard instead of getting lost."""
    if not notes:
        return (0, 0)
    dstep = max(-min(n[0] for n in notes), min(dstep, limit - max(n[0] + n[2] for n in notes)))
    dpitch = max(-min(n[1] for n in notes), min(dpitch, 127 - max(n[1] for n in notes)))
    for n in notes:
        n[0] = _num(n[0] + dstep)
        n[1] += int(dpitch)
    return (dstep, int(dpitch))


def resize(notes, dlen, limit):
    """Make notes longer or shorter (never shorter than a 64th, never past the end of the song)."""
    for n in notes:
        n[2] = _num(max(MIN_LENGTH, min(n[2] + dlen, limit - n[0])))


def delete(track_notes, notes):
    for n in notes:
        for i, m in enumerate(track_notes):
            if m is n:
                del track_notes[i]
                break


def copy(notes):
    """A clipboard: the notes, with positions counted from the first one."""
    if not notes:
        return []
    first = min(n[0] for n in notes)
    return [[_num(n[0] - first)] + list(n[1:]) for n in notes]


def paste(track_notes, clip, at, limit):
    """Put clipboard notes at step `at`. Returns the new notes (the ones that fit before the end)."""
    new = []
    for c in clip:
        start = at + c[0]
        if start >= limit:
            continue
        n = [_num(start), c[1], _num(min(c[2], limit - start))] + list(c[3:])
        track_notes.append(n)
        new.append(n)
    track_notes.sort()
    return new


def duplicate(track_notes, notes, limit):
    """Copy the notes right after themselves (like Ctrl+D)."""
    if not notes:
        return []
    end = max(n[0] + n[2] for n in notes)
    start = min(n[0] for n in notes)
    return paste(track_notes, copy(notes), _num(end if end > start else start + 1), limit)


def transpose(notes, semitones):
    for n in notes:
        n[1] = max(0, min(127, n[1] + int(semitones)))


def set_velocity(notes, velocity):
    v = max(1, min(127, int(velocity)))
    for n in notes:
        del n[3:]
        if v != 100:
            n.append(v)


def quantize(notes, grid, strength=1.0):
    """Pull notes onto the grid. strength 1 snaps fully; 0.5 moves them halfway."""
    for n in notes:
        target = round(n[0] / grid) * grid
        n[0] = _num(n[0] + (target - n[0]) * strength)
        end = round((n[0] + n[2]) / grid) * grid
        n[2] = _num(max(grid if grid >= MIN_LENGTH else MIN_LENGTH, n[2] + (end - n[0] - n[2]) * strength))


def humanize(notes, seed, timing=0.12, power=10, limit=None):
    """Make it feel played by a person: tiny random changes in timing and loudness (the same every time for one seed)."""
    rng = random.Random(seed)
    for n in notes:
        n[0] = _num(max(0.0, n[0] + rng.uniform(-timing, timing)))
        if limit is not None:
            n[0] = _num(min(n[0], limit - MIN_LENGTH))
        set_velocity([n], note_velocity(n) + rng.randint(-power, power))


def stamp_chord(track_notes, step, root, kind, length, limit, key=0, scale="Chromatic (all notes)"):
    """Add a whole chord at once. Returns the new notes."""
    new = []
    for p in chord_pitches(root, kind):
        n = [_num(step), p, _num(min(length, limit - step))]
        track_notes.append(n)
        new.append(n)
    track_notes.sort()
    return new


# ---------------------------------------------------------------- "give me an idea"

RHYTHMS = [[4, 4, 4, 4], [4, 2, 2, 4, 4], [2, 2, 4, 2, 2, 4], [6, 2, 4, 4], [3, 1, 4, 4, 4], [4, 4, 2, 2, 4], [2, 2, 2, 2, 8], [8, 4, 4]]


def generate_melody(key, scale, bars, seed, tonic_octave=60):
    """A short tune in the chosen scale: a repeated rhythm idea, small steps, and a landing on the home note.

    It is made by simple rules, not copied from anything. Returns [[step, pitch, length], ...].
    """
    rng = random.Random(seed)
    degrees = SCALES[scale]
    base = tonic_octave + key if key < 6 else tonic_octave + key - 12
    pool = sorted(base + 12 * o + d for o in (-1, 0, 1) for d in degrees if 52 <= base + 12 * o + d <= 84)
    home = pool.index(base) if base in pool else len(pool) // 2
    rhythm_a, rhythm_b = rng.sample(RHYTHMS, 2)
    plan = [rhythm_a, rhythm_a, rhythm_b, rhythm_a]
    notes, idx, shape = [], home, None
    chord_idx = [home + k for k in (0, 2, 4) if home + k < len(pool)] or [home]
    for bar in range(bars):
        rhythm = plan[bar % 4]
        last_bar = bar == bars - 1
        pos = bar * 16
        steps = []
        for k, ln in enumerate(rhythm):
            final = k == len(rhythm) - 1
            if last_bar and final:
                idx = home                                     # end the tune on the home note
                ln = 16 - (pos - bar * 16) if ln < 4 else ln
            elif final:
                idx = min(chord_idx, key=lambda c: abs(c - idx)) # end each bar on a stable note
            elif shape and bar % 4 == 1 and k < len(shape):
                idx += shape[k]                                # the second bar echoes the first
            else:
                idx += rng.choices([-2, -1, 0, 1, 2], weights=[1, 4, 1, 4, 1])[0]
            idx = max(0, min(len(pool) - 1, idx))
            steps.append(idx)
            notes.append([pos, pool[idx], ln])
            pos += ln
        if bar % 4 == 0:
            shape = [b - a for a, b in zip(steps, steps[1:])]
    return notes


# ---------------------------------------------------------------- importing MIDI into a song

PROGRAM_GROUPS = [(8, "piano"), (16, "bell"), (24, "organ"), (32, "pluck"), (40, "pluck_bass"), (48, "strings"), (56, "strings"),
                  (64, "brass"), (72, "soft_lead"), (80, "flute"), (88, "square_lead"), (96, "warm_pad"), (104, "glass_pad"),
                  (112, "pluck"), (120, "bell"), (128, "soft_lead")]
GM_TO_PAD = {35: "kick2", 36: "kick", 37: "rim", 38: "snare", 39: "clap", 40: "snare", 41: "tom_lo", 42: "hat", 43: "tom_lo", 44: "hat2",
             45: "tom_mid", 46: "openhat", 47: "tom_mid", 48: "tom_hi", 49: "crash", 50: "tom_hi", 51: "ride", 53: "ride", 54: "shaker",
             55: "crash", 56: "cowbell", 57: "crash", 59: "ride", 69: "shaker", 70: "shaker", 75: "clave", 76: "clave", 77: "clave"}


def instrument_for_program(program, channel_bass=False):
    if 32 <= program < 40:
        return "synth_bass" if program in (38, 39) else "pluck_bass"
    return next(name for limit, name in PROGRAM_GROUPS if program < limit)


def import_midi(project, path):
    """Add the parts of a MIDI file to the song as new tracks (drums go to the drum track).

    Positions follow the music's beats (so it fits whatever tempo the song has). The song is made longer
    (up to 8 bars) when needed, and tracks beyond the limit are skipped. Returns a summary dict.
    """
    import mido
    from .audio import AudioError
    try:
        mid = mido.MidiFile(path, clip=True)
    except (OSError, EOFError, ValueError, KeyError, IndexError) as e:
        raise AudioError(f"{path.split('/')[-1].split(chr(92))[-1]} isn't a MIDI file FirstNote can read (it may be damaged or cut short).") from e
    tpb = mid.ticks_per_beat or 480
    per_channel, program, drum_hits, tempo = {}, {}, [], None
    for track in mid.tracks:
        tick, active = 0, {}
        for msg in track:
            tick += msg.time
            if msg.type == "set_tempo" and tempo is None:
                tempo = mido.tempo2bpm(msg.tempo)
            elif msg.type == "program_change" and msg.channel != 9:
                program.setdefault(msg.channel, msg.program)
            elif msg.type == "note_on" and msg.velocity > 0:
                if msg.channel == 9:
                    drum_hits.append((tick / tpb * 4, msg.note, msg.velocity))
                else:
                    active[(msg.channel, msg.note)] = (tick, msg.velocity)
            elif msg.type in ("note_off", "note_on") and msg.channel != 9:
                begun = active.pop((msg.channel, msg.note), None)
                if begun:
                    per_channel.setdefault(msg.channel, []).append(
                        [begun[0] / tpb * 4, msg.note, max(MIN_LENGTH, (tick - begun[0]) / tpb * 4), begun[1]])
    parts = {ch: sorted(ns) for ch, ns in per_channel.items() if ns}
    last = max([n[0] + n[2] for ns in parts.values() for n in ns] + [h[0] for h in drum_hits] + [1])
    bars = next((b for b in studio.BAR_CHOICES if b * 16 >= last), studio.BAR_CHOICES[-1])
    summary = {"tracks": 0, "notes": 0, "cut": last > studio.BAR_CHOICES[-1] * 16, "skipped": 0, "bpm": tempo}
    if studio.is_empty(project) and tempo:
        project.bpm = max(40.0, min(300.0, round(tempo)))
    if bars > project.bars:
        studio.set_bars(project, bars)
    limit = project.steps
    for ch, ns in sorted(parts.items()):
        t = studio.add_track(project, "melody", f"Imported {ch + 1}")
        if t is None:
            summary["skipped"] += 1
            continue
        t.sound = instrument_for_program(program.get(ch, 0))
        for n in ns:
            if n[0] < limit:
                note = [_num(round(n[0] * 4) / 4), n[1], _num(min(n[2], limit - n[0]))]
                v = max(1, min(127, n[3]))
                if v != 100:
                    note.append(v)
                t.notes.append(note)
        summary["tracks"] += 1
        summary["notes"] += len(t.notes)
    if drum_hits:
        t = next((x for x in project.tracks if x.kind == "drums"), None) or studio.add_track(project, "drums")
        if t is not None:
            for at, note, vel in drum_hits:
                pad, step = GM_TO_PAD.get(note), int(round(at))
                if pad and 0 <= step < limit:
                    t.pattern[pad][step] = 2 if vel >= 115 else 3 if vel < 60 else 1
                    summary["notes"] += 1
            summary["tracks"] += 1
        else:
            summary["skipped"] += 1
    return summary
