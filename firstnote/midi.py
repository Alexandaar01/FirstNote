"""Read MIDI files.

Each instrument part becomes its own melody (using the top note when several
play at once). The drum part (channel 10) becomes a rhythm pattern.
"""

import os

import numpy as np

from .analyze import Rhythm, rhythm_pattern
from .notes import Note

MIDI_EXTENSIONS = {".mid", ".midi", ".kar"}


def read_midi(path=None, file=None):
    """Return (parts, rhythm) from a path or an open file. parts is a list of (name, notes)."""
    import mido  # imported here so audio-only use doesn't need it

    from .audio import AudioError

    try:
        mid = mido.MidiFile(path, file=file, clip=True)
    except (OSError, EOFError, ValueError, KeyError, IndexError) as e:
        name = os.path.basename(path) if path else "That file"
        raise AudioError(f"{name} isn't a MIDI file FirstNote can read (it may be damaged or cut short).") from e
    tempo = 500000
    tempo_bpm = None
    active = {}
    by_part = {}
    names = {}
    drum_onsets = []
    t = 0.0
    for msg in mid:  # iterating a MidiFile yields messages with times in seconds
        t += msg.time
        if msg.type == "set_tempo":
            tempo = msg.tempo
            tempo_bpm = tempo_bpm or mido.tempo2bpm(tempo)
        elif msg.type == "program_change":
            names.setdefault(msg.channel, f"channel {msg.channel + 1}")
        elif msg.type == "note_on" and msg.velocity > 0:
            if msg.channel == 9:
                drum_onsets.append(t)
            else:
                active[(msg.channel, msg.note)] = t
        elif msg.type in ("note_off", "note_on"):
            start = active.pop((msg.channel, msg.note), None)
            if start is not None:
                by_part.setdefault(msg.channel, []).append(Note(msg.note, start, max(0.0, t - start)))

    parts = []
    for ch, notes in sorted(by_part.items()):
        line = skyline(notes)
        if len(line) >= 6:
            parts.append((names.get(ch, f"channel {ch + 1}"), line))

    bpm = tempo_bpm or 120.0
    onsets = np.array(sorted(set(round(x, 3) for x in drum_onsets)))
    rhythm = Rhythm(bpm, onsets, rhythm_pattern(onsets, bpm)) if len(onsets) >= 4 else None
    return parts, rhythm


def skyline(notes, chord_window=0.03):
    """Keep only the highest note among notes that start together (the melody line)."""
    notes = sorted(notes, key=lambda n: (n.start, -n.pitch))
    out = []
    for n in notes:
        if out and n.start - out[-1].start < chord_window:
            continue
        out.append(n)
    return out


def read_all_notes(path):
    """Return (parts, bpm) with every note of every instrument part kept (chords too), for the Write notes page.

    parts is a list of (name, notes); the drum channel is left out."""
    import mido

    from .audio import AudioError

    try:
        mid = mido.MidiFile(path, clip=True)
    except (OSError, EOFError, ValueError, KeyError, IndexError) as e:
        raise AudioError(f"{os.path.basename(path)} isn't a MIDI file FirstNote can read (it may be damaged or cut short).") from e
    active, by_part, names, bpm, t = {}, {}, {}, None, 0.0
    for track in mid.tracks:
        for msg in track:
            if msg.type == "track_name" and msg.name.strip():
                names.setdefault(id(track), msg.name.strip())
    t = 0.0
    chan_name = {}
    for msg in mid:
        t += msg.time
        if msg.type == "set_tempo":
            bpm = bpm or mido.tempo2bpm(msg.tempo)
        elif msg.type == "note_on" and msg.velocity > 0 and msg.channel != 9:
            active[(msg.channel, msg.note)] = t
        elif msg.type in ("note_off", "note_on") and msg.channel != 9:
            start = active.pop((msg.channel, msg.note), None)
            if start is not None:
                by_part.setdefault(msg.channel, []).append(Note(msg.note, start, max(0.05, t - start)))
    for track in mid.tracks:                                   # a track's name, when it has one note channel
        chans = {m.channel for m in track if m.type in ("note_on", "note_off") and m.channel != 9}
        label = next((m.name.strip() for m in track if m.type == "track_name" and m.name.strip()), "")
        if len(chans) == 1 and label:
            chan_name[next(iter(chans))] = label
    parts = [(chan_name.get(ch, f"Part {i + 1}"), sorted(notes, key=lambda n: (n.start, n.pitch)))
             for i, (ch, notes) in enumerate(sorted(by_part.items())) if notes]
    return parts, bpm or 120.0
