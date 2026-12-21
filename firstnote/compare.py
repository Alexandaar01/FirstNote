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
MISMATCH, GAP, NEAR = -1.0, 1.5, 0.5   # score for a wrong step, a skipped note, and a nearly-right step (forgiving, since listening makes small slips)


@dataclass
class MelodyMatch:
    score: float        # 0..1, how alike the best matching phrase is
    length: int         # number of notes in that phrase
    query_start: int    # index of the first matching note in your melody
    ref_start: int      # index of the first matching note in the other melody


def _step_scores(qi, ri, qr, rr):
    """Score every pair of steps at once (rows: your steps, columns: theirs).

    Same interval and rhythm scores best; same direction and nearly the same size scores a little; so does the same
    step with a note moved up or down whole octaves (a copy played with an octave jump in it).
    """
    a, b = np.asarray(qi)[:, None], np.asarray(ri)[None, :]
    near = ((np.abs(a - b) == 1) | ((a != 0) & (b != 0) & (np.sign(a) == np.sign(b)) & (np.abs(a - b) <= 2))
            | ((a != b) & (np.abs(a - b) % 12 == 0)))
    s = np.where(a == b, 2.0, np.where(near, NEAR, MISMATCH))
    # Rhythm bonus (or penalty) only where both melodies have a rhythm value at that step.
    n, m = len(qi), len(ri)
    ra = np.full(n, 9)
    ra[1:1 + len(qr)] = qr
    rb = np.full(m, 9)
    rb[1:1 + len(rr)] = rr
    both = (ra[:, None] != 9) & (rb[None, :] != 9)
    s += np.where(s > 0, np.where(both, np.where(ra[:, None] == rb[None, :], 0.5, -0.25), 0.0), 0.0)
    return s


def melody_similarity(query, ref):
    """Smith-Waterman local alignment over intervals. Returns a MelodyMatch.

    Each row of the table is worked out in one numpy step (the gap along the row is a running maximum),
    which is much faster than looping over every cell.
    """
    qi, ri = intervals(query), intervals(ref)
    qr, rr = rhythm_ratios(query), rhythm_ratios(ref)
    n, m = len(qi), len(ri)
    if n < MIN_PHRASE - 1 or m < MIN_PHRASE - 1:
        return MelodyMatch(0.0, 0, 0, 0)
    gap = GAP
    S = _step_scores(qi, ri, qr, rr)
    cols = np.arange(m)
    prev_h = np.zeros(m + 1)
    prev_l = np.zeros(m + 1, dtype=int)
    best = (0.0, 0, 0)
    best_steps = 0
    for i in range(1, n + 1):
        diag = prev_h[:-1] + S[i - 1]
        up = prev_h[1:] - gap
        base = np.maximum(np.maximum(diag, up), 0.0)
        base_l = np.where(base <= 0, 0, np.where(base == diag, prev_l[:-1] + 1, prev_l[1:]))
        # Moving along the row costs `gap` per step, so row[j] = max over k<=j of base[k] - gap * (j - k).
        lifted = base + gap * cols
        running = np.maximum.accumulate(lifted)
        origin = np.maximum.accumulate(np.where(lifted >= running, cols, 0))
        row = running - gap * cols
        row_l = base_l[origin]
        top = int(row.argmax())
        if row[top] > best[0]:
            best = (float(row[top]), i, top + 1)
            best_steps = int(row_l[top])
        prev_h = np.concatenate(([0.0], row))
        prev_l = np.concatenate(([0], row_l))
    h, i, j = best
    steps = best_steps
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


def folded_ngrams(notes, n=4):
    """Like ngrams, but big steps are brought back by an octave first, so a copy with a note jumped up or down an octave still finds
    its original among the candidates (the final score treats whole-octave differences as nearly the same)."""
    iv = [i - 12 * (1 if i > 0 else -1) if abs(i) >= 8 else i for i in intervals(notes)]
    return {",".join(map(str, iv[k:k + n])) for k in range(len(iv) - n + 1)}
