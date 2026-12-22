"""Measure how similar two melodies or two beats are.

Melodies are compared by their note steps (intervals) and rhythm, so a copy
is still caught after it is moved to another key or tempo. We look for the
best-matching stretch (local alignment), because borrowing usually means a
hook or phrase, not a whole song.
"""

from dataclasses import dataclass

import numpy as np

from .notes import Note, intervals, rhythm_ratios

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


FULL_LENGTH = 11   # a match of this many steps (plus 2 notes) counts at full strength; shorter ones are scaled down
MERGE = 0.75   # score when a left-out (or added) note leaves the surrounding steps adding up to the same total


def _merge_scores(qi, ri):
    """Scores for a note that was left out or added.

    ma[i, j]: your step i equals their steps j-1 and j added together (you left a note out).
    mb[i, j]: your steps i-1 and i added together equal their step j (you added a note).
    Without this, one left-out note looks like a wrong step and a skipped one, and a tune with every fourth note missing
    scored far too low."""
    q, r = np.asarray(qi), np.asarray(ri)
    n, m = len(q), len(r)
    ma = np.full((n, m), -np.inf)
    mb = np.full((n, m), -np.inf)
    if m >= 2:
        pair = r[:-1] + r[1:]
        ma[:, 1:] = np.where((q[:, None] == pair[None, :]) & (q[:, None] != 0), MERGE, -np.inf)
    if n >= 2:
        pair = q[:-1] + q[1:]
        mb[1:, :] = np.where((pair[:, None] == r[None, :]) & (r[None, :] != 0), MERGE, -np.inf)
    return ma, mb


def _align(S, gap=GAP, merges=None):
    """Smith-Waterman local alignment over a table of step scores S (rows: your steps, columns: theirs).

    Each row of the table is worked out in one numpy step (the gap along the row is a running maximum),
    which is much faster than looping over every cell. `merges` is the pair of tables from _merge_scores
    (a note left out, a note added). Returns (best score, row, column, steps in the best stretch)."""
    n, m = S.shape
    cols = np.arange(m)
    prev_h = np.zeros(m + 1)
    prev_l = np.zeros(m + 1, dtype=int)
    prev2_h, prev2_l = prev_h.copy(), prev_l.copy()
    best = (0.0, 0, 0)
    best_steps = 0
    for i in range(1, n + 1):
        diag = prev_h[:-1] + S[i - 1]
        up = prev_h[1:] - gap
        base = np.maximum(np.maximum(diag, up), 0.0)
        base_l = np.where(base <= 0, 0, np.where(base == diag, prev_l[:-1] + 1, prev_l[1:]))
        if merges is not None:
            ma, mb = merges
            if m >= 2:                                       # their two steps j-1, j matched by your one step i
                cand = np.full(m, -np.inf)
                cand[1:] = prev_h[:m - 1] + ma[i - 1][1:]
                better = cand > base
                base = np.where(better, cand, base)
                base_l = np.where(better, np.concatenate(([0], prev_l[:m - 1] + 1)), base_l)
            if i >= 2:                                       # your steps i-1, i matched by their one step j
                cand = prev2_h[:m] + mb[i - 1]
                better = cand > base
                base = np.where(better, cand, base)
                base_l = np.where(better, prev2_l[:m] + 1, base_l)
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
        prev2_h, prev2_l = prev_h, prev_l
        prev_h = np.concatenate(([0.0], row))
        prev_l = np.concatenate(([0], row_l))
    return best[0], best[1], best[2], best_steps


def melody_similarity(query, ref):
    """Smith-Waterman local alignment over intervals. Returns a MelodyMatch."""
    qi, ri = intervals(query), intervals(ref)
    qr, rr = rhythm_ratios(query), rhythm_ratios(ref)
    n, m = len(qi), len(ri)
    if n < MIN_PHRASE - 1 or m < MIN_PHRASE - 1:
        return MelodyMatch(0.0, 0, 0, 0)
    h, i, j, steps = _align(_step_scores(qi, ri, qr, rr), merges=_merge_scores(qi, ri))
    if steps < MIN_PHRASE - 1:
        return MelodyMatch(0.0, 0, 0, 0)
    # Perfect score per step is 2.5. A longer identical stretch is stronger evidence:
    # short runs like part of a scale turn up everywhere, so the score grows with
    # length and only reaches full strength at 12 notes (a typical hook).
    purity = min(1.0, h / (2.5 * steps))
    length_factor = min(1.0, (steps + 1 - 3) / FULL_LENGTH)
    return MelodyMatch(round(float(purity * length_factor), 3), steps + 1, i - steps, j - steps)


def relation(query, ref, match):
    """In plain words how your melody differs from the song it matched: moved to another key, played faster or slower.

    Only said when the matched stretch STARTS with at least five steps that are exactly the same as the song's, because only then are
    the notes paired up for certain (after a left-out or added note the pairing is a guess, and a wrong claim is worse than none).
    Returns "" when it is the same key and speed, or when it cannot be said for certain."""
    qi, ri = intervals(query), intervals(ref)
    a, b = match.query_start, match.ref_start
    run = 0
    while run < 12 and a + run < len(qi) and b + run < len(ri) and qi[a + run] == ri[b + run]:
        run += 1
    if run < 5:
        return ""
    qs, rs = query[a:a + run + 1], ref[b:b + run + 1]
    gaps = [(qs[k + 1].start - qs[k].start) / (rs[k + 1].start - rs[k].start) for k in range(len(qs) - 1) if rs[k + 1].start - rs[k].start > 1e-6]
    if gaps and (min(gaps) <= 0 or max(gaps) / min(gaps) > 1.5):        # the notes are not paired one to one (some are split or joined): do not guess
        return ""
    shift = qs[0].pitch - rs[0].pitch
    parts = []
    if shift:
        octaves, rest = divmod(abs(shift), 12)
        way = "higher" if shift > 0 else "lower"
        if rest == 0:
            parts.append(f"{octaves} octave{'s' if octaves != 1 else ''} {way}")
        else:
            parts.append(f"{abs(shift)} semitones {way}" if abs(shift) != 1 else f"1 semitone {way}")
    span_q, span_r = qs[-1].start - qs[0].start, rs[-1].start - rs[0].start
    if span_q > 0 and span_r > 0:
        ratio = span_q / span_r
        if ratio > 1.3:
            parts.append("twice as slow" if 1.75 <= ratio <= 2.4 else f"about {ratio:.1f} times as slow")
        elif ratio < 0.77:
            parts.append("twice as fast" if 0.42 <= ratio <= 0.57 else f"about {1 / ratio:.1f} times as fast")
    return ("Compared with the song, yours is " + " and ".join(parts) + ".") if parts else ""


def merge_repeats(notes):
    """Join each run of the same note played again and again right after itself into one longer note (a held note and the same note
    struck twice sound much alike in a melody). Returns (the new notes, for each new note the 0-based position of its first old note)."""
    out, origin = [], []
    for k, n in enumerate(notes):
        if out and out[-1].pitch == n.pitch and n.start - (out[-1].start + out[-1].duration) <= 0.5 * out[-1].duration + 1e-6:
            out[-1] = Note(n.pitch, out[-1].start, max(out[-1].duration, n.start + n.duration - out[-1].start))
        else:
            out.append(Note(n.pitch, n.start, n.duration))
            origin.append(k)
    return out, origin


def change_hint(query, ref, match):
    """Where to change a close match: the longest stretch where your note steps are exactly the same as theirs, and the one note in
    the middle of it that would break the stretch up. Returns a plain sentence, or "" when there is no long exact stretch."""
    qi, ri = intervals(query), intervals(ref)
    a, b = match.query_start, match.ref_start
    best_start, best_len, run_start, run = 0, 0, 0, 0
    for k in range(max(0, match.length - 1)):
        if a + k < len(qi) and b + k < len(ri) and qi[a + k] == ri[b + k]:
            if run == 0:
                run_start = k
            run += 1
            if run > best_len:
                best_start, best_len = run_start, run
        else:
            run = 0
    if best_len < 4:                                  # no long exact stretch: point at the stretch that matched, with softer advice
        if match.length < 5:
            return ""
        first, last = match.query_start + 1, match.query_start + match.length
        return (f"Your notes {first} to {last} follow the song's shape closely, although few steps are exactly the same. "
                f"Changing several notes in that stretch (around note {(first + last) // 2}) and its rhythm would make it more your own.")
    first = a + best_start + 1                       # the first note of the run (1-based), and the last: a run of n steps spans n + 1 notes
    last = first + best_len
    middle = (first + last) // 2
    return (f"Your notes {first} to {last} step up and down exactly as the song's do. "
            f"Changing note {middle} (up or down a step) or its length would break that stretch.")


RHYTHM_MIN_NOTES = 10       # a rhythm alone says little, so it has to run longer than a melody to count
RHYTHM_SHOW = 0.7          # only strong rhythm matches are shown (weaker ones are mostly coincidence)
RHYTHM_CAP = 0.85           # and it is never reported as "identical": the notes themselves differ


def rhythm_only_similarity(query, ref):
    """How alike the RHYTHM of two melodies is, ignoring which notes are played (a tune re-written on other notes keeps its rhythm).

    Uses the same local alignment, but over the long/short pattern of the notes only. Plain even rhythms (all notes the same length)
    turn up in thousands of songs, so a stretch only counts in proportion to how varied its rhythm is. Returns a MelodyMatch."""
    qr, rr = np.asarray(rhythm_ratios(query)), np.asarray(rhythm_ratios(ref))
    if len(qr) < RHYTHM_MIN_NOTES - 2 or len(rr) < RHYTHM_MIN_NOTES - 2:
        return MelodyMatch(0.0, 0, 0, 0)
    a, b = qr[:, None], rr[None, :]
    S = np.where(a == b, 2.0, np.where(np.abs(a - b) == 1, 0.25, MISMATCH))
    h, i, j, steps = _align(S)
    if steps + 2 < RHYTHM_MIN_NOTES:
        return MelodyMatch(0.0, 0, 0, 0)
    stretch = qr[i - steps:i]
    variety = min(1.0, (len(set(stretch.tolist())) - 1) / 3)        # 1 kind of step = plain even rhythm = no evidence
    changes = float(np.mean(stretch != 0))                          # share of steps where the pattern actually changes
    purity = min(1.0, h / (2.0 * steps))
    length_factor = min(1.0, (steps + 2 - 6) / 14)                  # full strength at 20 notes
    score = purity * length_factor * variety * min(1.0, changes * 2.5)
    return MelodyMatch(round(float(min(RHYTHM_CAP, score)), 3), steps + 2, i - steps, j - steps)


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


def split_ngrams(notes, n=4):
    """Candidate-finding for a tune with notes LEFT OUT. Where a note was left out, two of the original's steps became one bigger step.
    This guesses every way that step could be split in two and returns the n-grams around it, so the original can still be found
    in the library even when no ordinary n-gram survives (for example when every fourth note is missing)."""
    iv = intervals(notes)
    out = set()
    for k, big in enumerate(iv):
        if abs(big) < 2:
            continue
        for a in range(max(-12, big - 12), min(12, big + 12) + 1):
            b = big - a
            if a == 0 or b == 0:
                continue
            seq = iv[:k] + [a, b] + iv[k + 1:]
            for w in range(max(0, k - n + 1), min(k + 1, len(seq) - n) + 1):     # windows that contain both halves of the split
                out.add(",".join(map(str, seq[w:w + n])))
    return out


def folded_ngrams(notes, n=4):
    """Like ngrams, but big steps are brought back by an octave first, so a copy with a note jumped up or down an octave still finds
    its original among the candidates (the final score treats whole-octave differences as nearly the same)."""
    iv = [i - 12 * (1 if i > 0 else -1) if abs(i) >= 8 else i for i in intervals(notes)]
    return {",".join(map(str, iv[k:k + n])) for k in range(len(iv) - n + 1)}


def rhythm_ngrams(notes, n=8):
    """Long/short patterns of 8 steps, used by the library to find candidates for the rhythm-only search.

    Patterns where the rhythm never really changes are left out: they are in nearly every song."""
    r = rhythm_ratios(notes)
    out = set()
    for k in range(len(r) - n + 1):
        gram = r[k:k + n]
        if len(set(gram)) >= 3 and sum(1 for x in gram if x != 0) >= 3:
            out.add(",".join(map(str, gram)))
    return out
