"""Read the melody out of a MuseScore file (.mscx), as used by the OpenScore collections.

We take the first staff that has notes (the singer in a song, the first violin in a quartet)
and its first voice, and turn each chord into its top note. Durations are counted in beats
(a quarter note = 1) and played at 120 BPM. Ties and grace notes are ignored: the goal is a
melody fingerprint, not a perfect score.
"""

import xml.etree.ElementTree as ET

from .notes import Note

BEATS = {"long": 16, "breve": 8, "whole": 4, "half": 2, "quarter": 1, "eighth": 0.5,
         "16th": 0.25, "32nd": 0.125, "64th": 0.0625, "128th": 0.03125}
SECONDS_PER_BEAT = 0.5  # 120 BPM


def read_mscx(data):
    """Return the notes of the main melody from the bytes (or text) of an .mscx file."""
    root = ET.fromstring(data)
    for staff in root.iter("Staff"):
        if staff.find("Measure") is None:
            continue  # the <Staff> descriptions in the part list have no measures
        notes = _staff_notes(staff)
        if len(notes) >= 6:
            return notes
    return []


def _staff_notes(staff):
    notes, beat = [], 0.0
    tuplets = []  # stack of (normal, actual) for open tuplets
    for measure in staff.iter("Measure"):
        voice = measure.find("voice")
        if voice is None:
            continue
        start = beat
        for el in voice:
            if el.tag == "Tuplet":
                tuplets.append((_num(el, "normalNotes", 1), _num(el, "actualNotes", 1)))
            elif el.tag == "endTuplet":
                if tuplets:
                    tuplets.pop()
            elif el.tag in ("Chord", "Rest"):
                dur = _duration(el, tuplets)
                if el.tag == "Chord" and not _is_grace(el):
                    pitches = [int(p.text) for p in el.iter("pitch") if p.text]
                    if pitches:
                        notes.append(Note(max(pitches), beat * SECONDS_PER_BEAT, dur * SECONDS_PER_BEAT))
                    beat += dur
                elif el.tag == "Rest":
                    beat += dur
        # A measure always ends on the bar line, even if rounding made us drift.
        length = _measure_length(voice)
        if length:
            beat = start + length
    return notes


def _num(el, tag, default):
    child = el.find(tag)
    try:
        return int(child.text)
    except (AttributeError, TypeError, ValueError):
        return default


def _is_grace(chord):
    return any(chord.find(t) is not None for t in ("acciaccatura", "appoggiatura", "grace4", "grace8", "grace16",
                                                    "grace32", "grace8after", "grace16after", "grace32after"))


def _duration(el, tuplets):
    kind = el.findtext("durationType", "quarter")
    if kind == "measure":  # a whole-measure rest says its length as a fraction, like 3/4
        return _fraction(el.findtext("duration", "4/4"))
    beats = BEATS.get(kind, 1.0)
    dots = _num(el, "dots", 0)
    beats *= 2 - 0.5 ** dots
    for normal, actual in tuplets:
        beats *= normal / actual
    return beats


def _fraction(text):
    try:
        top, bottom = text.split("/")
        return 4 * int(top) / int(bottom)
    except ValueError:
        return 4.0


def _measure_length(voice):
    """Only whole-measure rests tell us the bar length directly; otherwise we trust the notes."""
    for el in voice:
        if el.tag == "Rest" and el.findtext("durationType") == "measure":
            return _fraction(el.findtext("duration", "4/4"))
    return 0.0
