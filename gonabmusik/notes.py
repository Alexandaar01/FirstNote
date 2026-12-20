"""The shared data type: a list of notes.

Every input (audio, MIDI) becomes a list of Note objects, and every
comparison works on those lists. Keeping one simple type keeps the code simple.
"""

from dataclasses import dataclass


@dataclass
class Note:
    pitch: int      # MIDI note number, 60 = middle C
    start: float    # seconds
    duration: float # seconds


def intervals(notes):
    """Steps between neighbouring notes, in semitones.

    Using steps instead of absolute pitches means a melody matches even when
    it is played in a different key.
    """
    return [b.pitch - a.pitch for a, b in zip(notes, notes[1:])]


def rhythm_ratios(notes):
    """How long each gap between note starts is, compared to the one before.

    Using ratios means a melody matches even at a different tempo.
    Values are rounded into a few buckets so small timing wobbles don't matter.
    """
    iois = [b.start - a.start for a, b in zip(notes, notes[1:])]
    out = []
    for a, b in zip(iois, iois[1:]):
        if a <= 0:
            out.append(0)
            continue
        r = b / a
        if r < 0.4:
            out.append(-2)
        elif r < 0.8:
            out.append(-1)
        elif r < 1.25:
            out.append(0)
        elif r < 2.5:
            out.append(1)
        else:
            out.append(2)
    return out


def parsons(notes):
    """Parsons code (U = up, D = down, R = repeat), the format Musipedia uses."""
    return "".join("U" if i > 0 else "D" if i < 0 else "R" for i in intervals(notes))
