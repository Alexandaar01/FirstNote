"""Ear training: short questions that make your ear sharper, with no internet and nothing recorded.

This file only makes the questions and keeps the score; learn_page.py shows them. Each question is a plain dictionary:
    {"kind": "interval", "prompt": "...", "notes": [[start_seconds, pitch, seconds], ...], "choices": ["Major third", ...], "answer": "Major third"}
so it is easy to test and to read.
"""

import random

import numpy as np

SR = 22050

INTERVALS = [("Minor second", 1), ("Major second", 2), ("Minor third", 3), ("Major third", 4), ("Perfect fourth", 5), ("Tritone", 6),
             ("Perfect fifth", 7), ("Minor sixth", 8), ("Major sixth", 9), ("Minor seventh", 10), ("Major seventh", 11), ("Octave", 12)]
INTERVAL_LEVELS = {1: ["Minor third", "Major third", "Perfect fifth", "Octave"],
                   2: ["Major second", "Minor third", "Major third", "Perfect fourth", "Perfect fifth", "Major sixth", "Octave"],
                   3: [name for name, _ in INTERVALS]}

CHORDS = {"Major": (0, 4, 7), "Minor": (0, 3, 7), "Diminished": (0, 3, 6), "Augmented": (0, 4, 8), "Dominant 7th": (0, 4, 7, 10),
          "Major 7th": (0, 4, 7, 11), "Minor 7th": (0, 3, 7, 10)}
CHORD_LEVELS = {1: ["Major", "Minor"], 2: ["Major", "Minor", "Diminished", "Augmented"], 3: list(CHORDS)}

SCALES = {"Major": (0, 2, 4, 5, 7, 9, 11, 12), "Natural minor": (0, 2, 3, 5, 7, 8, 10, 12), "Harmonic minor": (0, 2, 3, 5, 7, 8, 11, 12),
          "Dorian": (0, 2, 3, 5, 7, 9, 10, 12), "Mixolydian": (0, 2, 4, 5, 7, 9, 10, 12), "Lydian": (0, 2, 4, 6, 7, 9, 11, 12),
          "Phrygian": (0, 1, 3, 5, 7, 8, 10, 12)}
SCALE_LEVELS = {1: ["Major", "Natural minor"], 2: ["Major", "Natural minor", "Harmonic minor", "Dorian", "Mixolydian"], 3: list(SCALES)}

LEVEL_NAMES = {1: "Easy", 2: "Medium", 3: "Hard"}
EXERCISES = {"interval": "Intervals", "chord": "Chords", "higher": "Higher or lower", "scale": "Scales", "changed": "Changed note", "tempo": "Tempo"}


def _root(rng):
    return rng.randint(55, 67)


def interval_question(rng, level=1):
    """Two notes, one after the other (going up or down). Which interval is it?"""
    names = INTERVAL_LEVELS[level]
    answer = rng.choice(names)
    semis = dict(INTERVALS)[answer]
    root = _root(rng)
    up = rng.random() < 0.7 if level > 1 else True
    second = root + semis if up else root - semis
    return {"kind": "interval", "prompt": "Which interval did you hear?" + ("" if up else " (this one goes down)"),
            "notes": [[0.0, root, 0.9], [1.0, second, 0.9]], "choices": names, "answer": answer}


def chord_question(rng, level=1):
    """A chord, played together and then one note at a time. Which kind of chord is it?"""
    names = CHORD_LEVELS[level]
    answer = rng.choice(names)
    root = _root(rng)
    pitches = [root + s for s in CHORDS[answer]]
    notes = [[0.0, p, 1.6] for p in pitches] + [[2.0 + 0.45 * i, p, 0.6] for i, p in enumerate(pitches)]
    return {"kind": "chord", "prompt": "What kind of chord is it? (heard together, then one note at a time)",
            "notes": notes, "choices": names, "answer": answer}


def higher_question(rng, level=1):
    """Two notes: is the second higher or lower? The gap shrinks with the level (a whole tone, a semitone, then a quarter of a semitone)."""
    gap = {1: 2.0, 2: 1.0, 3: 0.4}[level]
    root = _root(rng)
    higher = rng.random() < 0.5
    second = root + gap if higher else root - gap
    return {"kind": "higher", "prompt": "Was the second note higher or lower than the first?",
            "notes": [[0.0, root, 0.9], [1.0, second, 0.9]], "choices": ["Higher", "Lower"], "answer": "Higher" if higher else "Lower"}


def scale_question(rng, level=1):
    """A scale played up from a note, eight notes. Which kind of scale is it?"""
    names = SCALE_LEVELS[level]
    answer = rng.choice(names)
    root = _root(rng)
    notes = [[0.45 * i, root + step, 0.5] for i, step in enumerate(SCALES[answer])]
    return {"kind": "scale", "prompt": "Which scale did you hear? (eight notes, going up)", "notes": notes, "choices": names, "answer": answer}


def changed_question(rng, level=1):
    """A short four-note tune played twice; the second time one note is different. Which note (1 to 4) changed?
    The change is big on the easy level (three to five semitones) and a single semitone on the hard one."""
    root = _root(rng)
    first = [root + rng.choice((0, 2, 4, 5, 7, 9)) for _ in range(4)]
    spot = rng.randrange(4)
    gap = {1: rng.choice((3, 4, 5)), 2: 2, 3: 1}[level]
    second = list(first)
    second[spot] += gap if rng.random() < 0.5 else -gap
    notes = [[0.5 * i, p, 0.45] for i, p in enumerate(first)] + [[2.6 + 0.5 * i, p, 0.45] for i, p in enumerate(second)]
    return {"kind": "changed", "prompt": "The tune plays twice, and one note is different the second time. Which note changed?",
            "notes": notes, "choices": ["Note 1", "Note 2", "Note 3", "Note 4"], "answer": f"Note {spot + 1}"}


def tempo_question(rng, level=1):
    """The same four-note pattern twice, the second time faster or slower. The speed change shrinks with the level (half as fast again,
    a quarter, then a tenth)."""
    ratio = {1: 1.5, 2: 1.25, 3: 1.1}[level]
    faster = rng.random() < 0.5
    root = _root(rng)
    pitches = [root + rng.choice((0, 2, 4, 5, 7)) for _ in range(4)]
    gap1 = 0.5
    gap2 = gap1 / ratio if faster else gap1 * ratio
    notes = [[gap1 * i, p, 0.3] for i, p in enumerate(pitches)]
    start2 = gap1 * 3 + 1.2
    notes += [[start2 + gap2 * i, p, 0.3] for i, p in enumerate(pitches)]
    return {"kind": "tempo", "prompt": "The same pattern plays twice. Was the second time faster or slower?",
            "notes": notes, "choices": ["Faster", "Slower"], "answer": "Faster" if faster else "Slower"}


MAKERS = {"tempo": tempo_question, "interval": interval_question, "chord": chord_question, "higher": higher_question, "scale": scale_question, "changed": changed_question}


CLUES = {
    "interval": {"Minor second": "tense, two keys side by side (the shark theme from Jaws)", "Major second": "a small step up, like the first two different notes of Happy Birthday",
                 "Minor third": "sad and small (the start of Greensleeves)", "Major third": "bright and open (When the Saints Go Marching In)",
                 "Perfect fourth": "solid, like a fanfare (Here Comes the Bride)", "Tritone": "unsettled, wants to go somewhere (The Simpsons theme)",
                 "Perfect fifth": "empty and strong (Twinkle, Twinkle, Little Star)", "Minor sixth": "yearning, a wide sad leap", "Major sixth": "warm and sweet (My Bonnie Lies over the Ocean)",
                 "Minor seventh": "bluesy and open (Somewhere, from West Side Story)", "Major seventh": "very tense, almost an octave", "Octave": "the same note, higher (Somewhere Over the Rainbow)"},
    "chord": {"Major": "bright and happy", "Minor": "darker and sadder", "Diminished": "tense, like a creaking door", "Augmented": "dreamy and unsettled",
              "Dominant 7th": "bluesy, wants to go home", "Major 7th": "smooth and jazzy", "Minor 7th": "mellow and cool"},
    "scale": {"Major": "bright and happy", "Natural minor": "sad and serious", "Harmonic minor": "exotic: a big gap near the top",
              "Dorian": "minor, but with a lift near the top", "Mixolydian": "major with a bluesy, relaxed ending", "Lydian": "dreamy, floating, a bright fourth note",
              "Phrygian": "dark and Spanish, the second note is very close to the first"},
    "higher": {"Higher": "the second note is above the first", "Lower": "the second note is below the first"},
    "tempo": {"Faster": "the notes of the second pattern come closer together", "Slower": "the notes of the second pattern are further apart"},
    "changed": {"Note 1": "the first note of the tune", "Note 2": "the second note", "Note 3": "the third note", "Note 4": "the last note"},
}


def cheat_sheet(kind, level=1):
    """One plain line for every possible answer at this level, saying what it sounds like (it never says which answer is right)."""
    names = {"interval": INTERVAL_LEVELS, "chord": CHORD_LEVELS, "scale": SCALE_LEVELS}.get(kind, {}).get(level)
    if names is None:
        names = list(CLUES[kind])
    return [f"{name}: {CLUES[kind][name]}" for name in names]


def question(kind, level=1, rng=None):
    return MAKERS[kind](rng or random.Random(), level)


def render(q, sound="piano"):
    """The question as sound (float32 samples at 22050 Hz)."""
    from . import studio
    end = max(s + d for s, _, d in q["notes"]) + 0.6
    y = np.zeros(int(end * SR), np.float32)
    for start, pitch, length in q["notes"]:
        snd = studio.synth_note(pitch, length, sound, SR)
        i = int(start * SR)
        m = min(len(snd), len(y) - i)
        if m > 0:
            y[i:i + m] += 0.35 * snd[:m]
    return y


# ---------------------------------------------------------------- the score (kept in the app's settings file on this computer)

def new_score():
    return {"asked": 0, "right": 0, "streak": 0, "best": 0}


def record_answer(prefs, kind, level, correct):
    """Add one answer to the saved score for this exercise and level. Returns the score dictionary."""
    book = prefs.setdefault("learn", {})
    score = book.setdefault(f"{kind}:{level}", new_score())
    score["asked"] += 1
    if correct:
        score["right"] += 1
        score["streak"] += 1
        score["best"] = max(score["best"], score["streak"])
    else:
        score["streak"] = 0
    return score


def get_score(prefs, kind, level):
    book = prefs.get("learn", {}) if isinstance(prefs.get("learn"), dict) else {}
    s = book.get(f"{kind}:{level}")
    return dict(new_score(), **s) if isinstance(s, dict) else new_score()


def suggest_level(score):
    """After at least 10 answers: 85% right means try the next level; under 50% means go easier. Returns +1, -1 or 0."""
    if score["asked"] < 10:
        return 0
    rate = score["right"] / score["asked"]
    return 1 if rate >= 0.85 else -1 if rate < 0.5 else 0
