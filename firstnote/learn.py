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

LEVEL_NAMES = {1: "Easy", 2: "Medium", 3: "Hard"}
EXERCISES = {"interval": "Intervals", "chord": "Chords", "higher": "Higher or lower"}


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


MAKERS = {"interval": interval_question, "chord": chord_question, "higher": higher_question}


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
