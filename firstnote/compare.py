"""Measure how similar two melodies or two beats are.

Melodies are compared by their note steps (intervals) and rhythm, so a copy
is still caught after it is moved to another key or tempo. We look for the
best-matching stretch (local alignment), because borrowing usually means a
hook or phrase, not a whole song.
"""

from dataclasses import dataclass

import numpy as np

from .notes import intervals, rhythm_ratios

MIN_PHRASE = 5  # matches shorter than this many steps are too common to mean much


@dataclass
class MelodyMatch:
    score: float        # 0..1, how alike the best matching phrase is
    length: int         # number of notes in that phrase
    query_start: int    # index of the first matching note in your melody
    ref_start: int      # index of the first matching note in the other melody


def _step_score(a, b, ra, rb):
    """Score one pair of steps: same interval and rhythm is best."""
    if a == b:
        s = 2.0
    elif abs(a - b) == 1 or (a and b and np.sign(a) == np.sign(b) and abs(a - b) <= 2):
        s = 0.5  # same direction, nearly same size
    else:
        return -1.5
    if ra is not None and rb is not None:
        s += 0.5 if ra == rb else -0.25
    return s


def melody_similarity(query, ref):
    """Smith-Waterman local alignment over intervals. Returns a MelodyMatch."""
    qi, ri = intervals(query), intervals(ref)
    qr, rr = rhythm_ratios(query), rhythm_ratios(ref)
    n, m = len(qi), len(ri)
    if n < MIN_PHRASE - 1 or m < MIN_PHRASE - 1:
        return MelodyMatch(0.0, 0, 0, 0)
    gap = -2.0
    H = np.zeros((n + 1, m + 1))
    L = np.zeros((n + 1, m + 1), dtype=int)  # matched steps along the best path
    best = (0.0, 0, 0)
    for i in range(1, n + 1):
        ra = qr[i - 2] if 2 <= i <= len(qr) + 1 else None
        for j in range(1, m + 1):
            rb = rr[j - 2] if 2 <= j <= len(rr) + 1 else None
            diag = H[i - 1, j - 1] + _step_score(qi[i - 1], ri[j - 1], ra, rb)
            up, left = H[i - 1, j] + gap, H[i, j - 1] + gap
            h = max(0.0, diag, up, left)
            H[i, j] = h
            if h == 0:
                L[i, j] = 0
            elif h == diag:
                L[i, j] = L[i - 1, j - 1] + 1
            elif h == up:
                L[i, j] = L[i - 1, j]
            else:
                L[i, j] = L[i, j - 1]
            if h > best[0]:
                best = (h, i, j)
    h, i, j = best
    steps = int(L[i, j])
    if steps < MIN_PHRASE - 1:
        return MelodyMatch(0.0, 0, 0, 0)
    # Perfect score per step is 2.5. A longer identical stretch is stronger evidence:
    # short runs like part of a scale turn up everywhere, so the score grows with
    # length and only reaches full strength at 12 notes (a typical hook).
    purity = min(1.0, h / (2.5 * steps))
    length_factor = min(1.0, (steps + 1 - 3) / 9)
    return MelodyMatch(round(float(purity * length_factor), 3), steps + 1, i - steps, j - steps)


def rhythm_similarity(pattern_a, pattern_b):
    """Cosine similarity of two 16-step patterns, trying every shift of the bar."""
    a, b = np.asarray(pattern_a, float), np.asarray(pattern_b, float)
    if not a.any() or not b.any():
        return 0.0
    best = 0.0
    for shift in range(len(b)):
        rb = np.roll(b, shift)
        best = max(best, float(a @ rb / (np.linalg.norm(a) * np.linalg.norm(rb))))
    return round(best, 3)


def verdict(score):
    if score >= 0.8:
        return "VERY CLOSE - likely recognisable, change this part"
    if score >= 0.6:
        return "CLOSE - worth reworking"
    if score >= 0.4:
        return "SOME LIKENESS - common phrase, probably fine"
    return "DIFFERENT"


def ngrams(notes, n=4):
    """Interval n-grams, used by the library to find candidates fast."""
    iv = intervals(notes)
    return {",".join(map(str, iv[k:k + n])) for k in range(len(iv) - n + 1)}
