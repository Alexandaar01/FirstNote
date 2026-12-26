"""How well does "Check my song" find a copied tune? Makes changed copies of well-known public-domain tunes and counts what is found.

    python tools/accuracy.py            (prints a table; the numbers go in each release's notes)

A throw-away library is built from the tunes below plus random "other songs". Each tune is then changed in ordinary ways
(moved to another key, sped up and slowed down unevenly, a few wrong notes, a note dropped, only a snippet, extra passing notes)
and checked. "Found" means the right tune is the best match and the score is 0.6 (CLOSE) or more. We also check that unrelated
random melodies are NOT flagged. Only tunes typed into this file are used: no copyrighted songs.
"""

import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from firstnote import compare, notation  # noqa: E402
from firstnote.library import Library  # noqa: E402
from firstnote.notes import Note  # noqa: E402

FLAG = 0.6      # the score where the app says CLOSE

TUNES = {
    "Ode to Joy": "E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4:1.5 D4:0.5 D4:2 E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 D4:1.5 C4:0.5 C4:2",
    "Twinkle Twinkle": "C4 C4 G4 G4 A4 A4 G4:2 F4 F4 E4 E4 D4 D4 C4:2 G4 G4 F4 F4 E4 E4 D4:2 G4 G4 F4 F4 E4 E4 D4:2",
    "Frere Jacques": "C4 D4 E4 C4 C4 D4 E4 C4 E4 F4 G4:2 E4 F4 G4:2 G4:0.5 A4:0.5 G4:0.5 F4:0.5 E4 C4 G4:0.5 A4:0.5 G4:0.5 F4:0.5 E4 C4 C4 G3 C4:2 C4 G3 C4:2",
    "Mary Had a Little Lamb": "E4 D4 C4 D4 E4 E4 E4:2 D4 D4 D4:2 E4 G4 G4:2 E4 D4 C4 D4 E4 E4 E4 E4 D4 D4 E4 D4 C4:4",
    "Jingle Bells": "E4 E4 E4:2 E4 E4 E4:2 E4 G4 C4:1.5 D4:0.5 E4:4 F4 F4 F4:1.5 F4:0.5 F4 E4 E4 E4:0.5 E4:0.5 E4 D4 D4 E4 D4:2 G4:2",
    "Auld Lang Syne": "D4 G4:1.5 G4:0.5 G4 B4 A4:1.5 G4:0.5 A4 B4:1.5 A4:0.5 G4 G4 B4 D5:2 E5:1.5 D5:0.5 B4 B4 G4:1.5 A4:0.5 G4 A4 B4 G4 G4 E4 D4:2",
    "London Bridge": "G4:1.5 A4:0.5 G4 F4 E4 F4 G4:2 D4 E4 F4:2 E4 F4 G4:2 G4:1.5 A4:0.5 G4 F4 E4 F4 G4:2 D4 G4 E4 C4:3",
    "Yankee Doodle": "C4 C4 D4 E4 C4 E4 D4 G3 C4 C4 D4 E4 C4:2 B3:2 C4 C4 D4 E4 F4 E4 D4 C4 B3 G3 A3 B3 C4:2 C4:2",
    "Joy to the World": "C5:1.5 B4:0.5 A4:1.5 G4:0.5 F4:2 E4 D4 C4:3 G4 A4:3 A4 B4:3 B4 C5:3",
    "Silent Night": "G4:1.5 A4:0.5 G4 E4:3 G4:1.5 A4:0.5 G4 E4:3 D5:2 D5 B4:3 C5:2 C5 G4:3 A4:2 A4 C5:1.5 B4:0.5 A4 G4:1.5 A4:0.5 G4 E4:3",
    "Camptown Races": "G4 G4 E4 G4 A4 G4 E4 C4 D4 E4 E4 D4 C4 D4:2 G4 G4 E4 G4 A4 G4 E4 C4 D4 E4 D4 C4 C4:2",
    "Row Your Boat": "C4:1.5 C4:1.5 C4 D4:0.5 E4:1.5 E4 D4:0.5 E4 F4:0.5 G4:3 C5:0.5 C5:0.5 C5:0.5 G4:0.5 G4:0.5 G4:0.5 E4:0.5 E4:0.5 E4:0.5 C4:0.5 C4:0.5 C4:0.5 G4 F4:0.5 E4 D4:0.5 C4:3",
    "Brahms Lullaby": "E4 E4 G4:3 E4 E4 G4:3 E4 G4 C5 B4 A4 A4 G4:3 D4 E4 F4 D4 D4 E4 F4 D4 D4 F4 B4 A4 G4 B4 C5:3",
    "Greensleeves": "A3 C4:2 D4 E4:1.5 F4:0.5 E4 D4:2 B3 G3:1.5 A3:0.5 B3 C4:2 A3 A3:1.5 G#3:0.5 A3 B3:2 G#3 E3:2",
    "Fur Elise": "E5 D#5 E5 D#5 E5 B4 D5 C5 A4:3 C4 E4 A4 B4:3 E4 G#4 B4 C5:3 E4 E5 D#5 E5 D#5 E5 B4 D5 C5 A4:3 C4 E4 A4 B4:3 E4 C5 B4 A4:4",
    "Amazing Grace": "G3 C4:2 E4:0.5 C4:0.5 E4:2 D4 C4:2 A3 G3:2 G3 C4:2 E4:0.5 C4:0.5 E4:2 D4 G4:4",
}


def random_melody(rng, n=None):
    n = n or rng.randint(24, 40)
    t, p, out = 0.0, rng.randint(55, 70), []
    for _ in range(n):
        d = rng.choice([0.25, 0.5, 0.5, 1, 1, 2])
        out.append(Note(p, t, d * 0.5))
        t += d * 0.5
        p = max(40, min(90, p + rng.choice([-2, -1, 0, 0, 1, 2, 2, -4, 5, -3, 3, 7, -5])))
    return out


def _rebuild(pitches_dur):
    t, out = 0.0, []
    for p, d in pitches_dur:
        out.append(Note(p, t, d * 0.9))
        t += d
    return out


RELATION_EXPECT = {"moved up a fifth": "7 semitones higher", "moved down a sixth": "9 semitones lower",
                   "half the speed": "twice as slow", "a fourth lower and one and a half times as fast": "5 semitones lower"}


# Copies where saying nothing is fine, but anything the app does say must be true (the key changes only halfway, the speed drifts)
RELATION_IF_SAID = {"key change in the middle (second half a tone higher)": "2 semitones higher",
                    "slowing down all the way (each note 3% longer than the last)": "slow",
                    "twice as fast with one wrong note": "twice as fast",
                    "second half an octave higher": "octave higher",
                    "speeding up all the way (each note 3% shorter than the last)": "fast",
                    "moved down an octave with two notes left out": "1 octave lower",
                    "every note a quarter longer": "slow",
                    "every note a sixth longer then a short rest": "slow"}


def _rebuild_with_pause(base, at, beats):
    """Like _rebuild, but with `beats` of silence before note number `at`."""
    out, t = [], 0.0
    for i, (p, d) in enumerate(base):
        if i == at:
            t += beats
        out.append(Note(p, t, d * 0.9))
        t += d
    return out


def _rebuild_rests(base):
    """Like _rebuild, with half a beat of silence after every fourth note."""
    out, t = [], 0.0
    for i, (p, d) in enumerate(base):
        out.append(Note(p, t, d))
        t += d + (0.5 if i % 4 == 3 else 0.0)
    return out


def _rebuild_short(base):
    """Every note keeps its start but lasts only a third of its length."""
    out, t = [], 0.0
    for p, d in base:
        out.append(Note(p, t, d / 3))
        t += d
    return out


def _rebuild_harmony(base):
    """Like _rebuild, plus a second, higher note sounding together with every fourth note."""
    out, t = [], 0.0
    for i, (p, d) in enumerate(base):
        out.append(Note(p, t, d * 0.9))
        if i % 4 == 0:
            out.append(Note(p + 4, t, d * 0.9))
        t += d
    return sorted(out, key=lambda n: (n.start, n.pitch))


def variants(notes, rng):
    """Changed copies of a melody: {what was done: notes}."""
    base = [(n.pitch, n.duration / 0.9) for n in notes]
    out = {}
    out["moved up a fifth"] = _rebuild([(p + 7, d) for p, d in base])
    out["moved down a sixth"] = _rebuild([(p - 9, d) for p, d in base])
    out["played unevenly (timing off by up to 15%)"] = _rebuild([(p, d * rng.uniform(0.85, 1.15)) for p, d in base])
    wrong = list(base)
    for i in rng.sample(range(2, len(base) - 2), 2):
        wrong[i] = (wrong[i][0] + rng.choice([-3, -2, -1, 1, 2, 3]), wrong[i][1])
    out["two wrong notes"] = _rebuild(wrong)
    dropped = list(base)
    del dropped[rng.randint(3, len(base) - 4)]
    out["one note left out"] = _rebuild(dropped)
    a = len(base) // 5
    out["only the middle half"] = _rebuild(base[a:len(base) - a])
    extra = []
    for i, (p, d) in enumerate(base):
        if i % 6 == 3:
            extra.append((p + 2, d / 4))                     # a quick passing note before it
            extra.append((p, d * 3 / 4))
        else:
            extra.append((p, d))
    out["extra passing notes"] = _rebuild(extra)
    jumps = [(p + 12 if i in (4, 9, 14) else p, d) for i, (p, d) in enumerate(base)]
    out["three notes jumped an octave"] = _rebuild(jumps)
    # harder ones (added in 0.18.0)
    out["half the speed"] = _rebuild([(p, d * 2) for p, d in base])
    out["swing feel (every second note long, then short)"] = _rebuild(
        [(p, d * (1.33 if i % 2 == 0 else 0.67)) for i, (p, d) in enumerate(base)])
    other = random_melody(rng, 14)
    lead = [(n.pitch, n.duration / 0.9) for n in other]
    out["hidden inside a longer song (14 other notes before, 14 after)"] = _rebuild(lead + base + lead[::-1])
    four = list(base)
    for i in rng.sample(range(2, len(base) - 2), 4):
        four[i] = (four[i][0] + rng.choice([-4, -2, -1, 1, 2, 4]), four[i][1])
    out["four wrong notes"] = _rebuild(four)
    two = [x for i, x in enumerate(base) if i not in (rng.randint(3, len(base) // 2), rng.randint(len(base) // 2 + 1, len(base) - 4))]
    out["two notes left out"] = _rebuild(two)
    added = list(base)
    for i in sorted(rng.sample(range(3, len(base) - 3), 2), reverse=True):
        added.insert(i, (base[i][0] + rng.choice([-2, -1, 1, 2]), base[i][1] / 2))
        added[i + 1] = (added[i + 1][0], added[i + 1][1] / 2)
    out["two notes added"] = _rebuild(added)
    out["a quarter of the notes left out (stress test)"] = _rebuild([x for i, x in enumerate(base) if i % 4 != 1])
    # harder ones (added in 0.25.0)
    out["slowing down all the way (each note 3% longer than the last)"] = _rebuild([(p, d * (1.03 ** i)) for i, (p, d) in enumerate(base)])
    half = len(base) // 2
    out["key change in the middle (second half a tone higher)"] = _rebuild([(p + (2 if i >= half else 0), d) for i, (p, d) in enumerate(base)])
    out["every long note played as two repeated notes"] = _rebuild([x for p, d in base for x in (((p, d / 2), (p, d / 2)) if d >= 1.9 * min(dd for _, dd in base) else ((p, d),))])
    # harder ones (added in 0.26.0)
    out["only the first half of the tune"] = _rebuild(base[:len(base) // 2 + 1])
    out["only the last half of the tune"] = _rebuild(base[len(base) // 2 - 1:])
    out["a fourth lower and one and a half times as fast"] = _rebuild([(p - 5, d / 1.5) for p, d in base])
    out["every note ornamented with a quick note a step above"] = _rebuild([x for p, d in base for x in (((p + 2, d / 4), (p, d * 3 / 4)) if d >= 1.0 else ((p, d),))])
    # harder ones (added in 0.29.0)
    swapped = list(base)
    for i in rng.sample(range(2, len(base) - 3, 3), 2):
        swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
    out["two pairs of neighbouring notes swapped"] = _rebuild(swapped)
    mid = sorted(d for _, d in base)[len(base) // 2]
    out["same notes but every note the same length"] = _rebuild([(p, mid) for p, d in base])
    joined = list(base)
    for i in sorted(rng.sample(range(2, len(base) - 3, 3), 2), reverse=True):
        joined[i] = (joined[i][0], joined[i][1] + joined[i + 1][1])
        del joined[i + 1]
    out["two pairs of notes joined into one long note each"] = _rebuild(joined)
    # harder ones (added in 0.30.0)
    out["first note left out"] = _rebuild(base[1:])
    ending = list(base)
    for i in (-3, -2, -1):
        ending[i] = (ending[i][0] + rng.choice([-5, -3, 3, 5]), ending[i][1])
    out["a different ending (last three notes changed)"] = _rebuild(ending)
    fast = [(p, d / 2) for p, d in base]
    j = rng.randint(3, len(base) - 4)
    fast[j] = (fast[j][0] + rng.choice([-2, -1, 1, 2]), fast[j][1])
    out["twice as fast with one wrong note"] = _rebuild(fast)
    # harder ones (added in 0.31.0)
    out["every note played twice (stuttering)"] = _rebuild([x for p, d in base for x in ((p, d / 2), (p, d / 2))])
    out["first note held three times as long, last note cut short"] = _rebuild(
        [(p, d * (3 if i == 0 else 0.5 if i == len(base) - 1 else 1)) for i, (p, d) in enumerate(base)])
    out["major turned minor (every third and seventh note a semitone lower)"] = _rebuild(
        [(p - 1 if i % 7 in (2, 6) else p, d) for i, (p, d) in enumerate(base)])
    # harder ones (added in 0.32.0)
    gap = len(base) // 2
    out["a long pause in the middle (4 beats of silence)"] = _rebuild_with_pause(base, gap, 4.0)
    two = [x for i, x in enumerate(base) if i not in (rng.randint(3, len(base) // 2), rng.randint(len(base) // 2 + 1, len(base) - 4))]
    out["moved down an octave with two notes left out"] = _rebuild([(p - 12, d) for p, d in two])
    out["ending repeated three times (a tag ending)"] = _rebuild(base + base[-3:] * 3)
    # harder ones (added in 0.33.0)
    out["a lot of timing wobble (each note 30% longer or shorter)"] = _rebuild([(p, d * rng.uniform(0.7, 1.3)) for p, d in base])
    out["played short and detached (each note a third of its length, then a rest)"] = _rebuild_short(base)
    out["a harmony note added above every fourth note"] = _rebuild_harmony(base)
    # harder ones (added in 0.34.0)
    grace = []
    for i, (p, d) in enumerate(base):
        if i % 6 == 5 and d >= 0.5:
            grace.append((p + 2, 0.125))
            grace.append((p, d - 0.125))
        else:
            grace.append((p, d))
    out["a quick extra note (grace note) before every sixth note"] = _rebuild(grace)
    hop = rng.randint(2, len(base) - 3)
    out["one note an octave too high"] = _rebuild([(p + 12 if i == hop else p, d) for i, (p, d) in enumerate(base)])
    out["last quarter of the tune cut off"] = _rebuild(base[: max(6, len(base) * 3 // 4)])
    # harder ones (added in 0.35.0)
    out["every other note only half as long"] = _rebuild([(p, d / 2 if i % 2 else d) for i, (p, d) in enumerate(base)])
    out["two pick-up notes added before the start"] = _rebuild([(base[0][0], 0.5), (base[1][0], 0.5)] + base)
    swap = rng.randint(2, len(base) - 4)
    swapped = list(base)
    swapped[swap], swapped[swap + 1] = (swapped[swap + 1][0], swapped[swap][1]), (swapped[swap][0], swapped[swap + 1][1])
    out["two neighbouring notes played in the wrong order"] = _rebuild(swapped)
    # harder ones (added in 0.36.0)
    off = set(rng.sample(range(2, len(base) - 2), 3))
    out["three notes a semitone off"] = _rebuild([(p + rng.choice((-1, 1)) if i in off else p, d) for i, (p, d) in enumerate(base)])
    q = len(base) // 4
    out["only the middle half of the tune"] = _rebuild(base[q: len(base) - q]) if len(base) - 2 * q >= 6 else _rebuild(base)
    out["first two and last two notes cut off"] = _rebuild(base[2:-2])
    # harder ones (added in 0.37.0)
    out["a different last note (two semitones higher)"] = _rebuild(base[:-1] + [(base[-1][0] + 2, base[-1][1])])
    merged, k = [], 0
    while k < len(base):
        if k % 8 == 0 and k + 1 < len(base):                      # every eighth note swallows the next one (two notes become one long note)
            merged.append((base[k][0], base[k][1] + base[k + 1][1]))
            k += 2
        else:
            merged.append(base[k])
            k += 1
    out["every eighth note swallows the next one (two notes become one long note)"] = _rebuild(merged)
    cut = rng.randint(3, len(base) - 6)
    out["a short phrase played twice in a row"] = _rebuild(base[:cut + 3] + base[cut:cut + 3] + base[cut + 3:])
    # harder ones (added in 0.38.0)
    half = len(base) // 2
    out["second half an octave higher"] = _rebuild(base[:half] + [(p + 12, d) for p, d in base[half:]])
    out["speeding up all the way (each note 3% shorter than the last)"] = _rebuild([(p, d * 0.97 ** i) for i, (p, d) in enumerate(base)])
    out["the first note cut off"] = _rebuild(base[1:])
    # harder ones (added in 0.39.0)
    mid = len(base) // 2
    out["one note in the middle held twice as long"] = _rebuild([(p, d * 2 if i == mid else d) for i, (p, d) in enumerate(base)])
    out["a short rest after every fourth note"] = _rebuild_rests(base)
    gone = rng.randint(2, len(base) - 8)
    out["four notes in a row left out"] = _rebuild(base[:gone] + base[gone + 4:])
    # harder ones (added in 0.40.0)
    out["every fifth note an octave higher"] = _rebuild([(p + 12 if i % 5 == 4 else p, d) for i, (p, d) in enumerate(base)])
    out["last three notes dropped a third"] = _rebuild(base[:-3] + [(p - 4, d) for p, d in base[-3:]])
    out["every note a little shorter then a gap (staccato)"] = _rebuild_short(base)
    # harder ones (added in 0.41.0)
    out["the middle note a whole tone too high"] = _rebuild([(p + 2 if i == len(base) // 2 else p, d) for i, (p, d) in enumerate(base)])
    out["every note a quarter longer"] = _rebuild([(p, d * 1.25) for p, d in base])
    out["the last note held three times as long"] = _rebuild(base[:-1] + [(base[-1][0], base[-1][1] * 3)])
    # harder ones (added in 0.42.0)
    out["the first three notes an octave lower"] = _rebuild([(p - 12 if i < 3 else p, d) for i, (p, d) in enumerate(base)])
    out["one note in the middle repeated"] = _rebuild(base[:mid] + [base[mid]] + base[mid:])
    out["every sixth note a semitone sharp"] = _rebuild([(p + 1 if i % 6 == 5 else p, d) for i, (p, d) in enumerate(base)])
    # harder ones (added in 0.43.0)
    out["the first note an octave higher"] = _rebuild([(base[0][0] + 12, base[0][1])] + base[1:])
    out["the last two notes swapped"] = _rebuild(base[:-2] + [base[-1], base[-2]])
    out["every note a sixth longer then a short rest"] = _rebuild_rests([(p, d * 1.15) for p, d in base])
    # harder ones (added in 0.44.0)
    out["the second note a whole tone too low"] = _rebuild([(p - 2 if i == 1 else p, d) for i, (p, d) in enumerate(base)])
    out["the tune played twice in a row"] = _rebuild(base + base)
    out["every fourth note an octave lower"] = _rebuild([(p - 12 if i % 4 == 3 else p, d) for i, (p, d) in enumerate(base)])
    return out


def rewritten_on_other_notes(notes, rng):
    """The same rhythm, but every note changed (a tune re-written on other notes): what the rhythm-only search is for."""
    p, out = 60, []
    for n in notes:
        p = max(48, min(80, p + rng.choice([-4, -2, -1, 1, 2, 3, 5])))
        out.append(Note(p, n.start, n.duration))
    return out


def run(distractors=40, unrelated=30, seed=1):
    """Build the throw-away library, check every changed copy, and return the numbers."""
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as tmp:
        lib = Library(os.path.join(tmp, "accuracy.sqlite"))
        tunes = {name: notation.parse_melody(text, 120) for name, text in TUNES.items()}
        for name, notes in tunes.items():
            lib.add(name, notes)
        for i in range(distractors):
            lib.add(f"Other song {i + 1}", random_melody(rng))
        lib.db.commit()
        kinds, rows = {}, []
        hinted = found_total = 0
        related = [0, 0, 0]                       # found copies that were moved or sped up, and how often the change was described correctly
        for name, notes in tunes.items():
            for what, copy in variants(notes, rng).items():
                hits = [h for h in lib.search(copy) if h.kind == "melody"]
                top1 = bool(hits) and hits[0].title == name and hits[0].score >= FLAG
                top3 = any(h.title == name and h.score >= FLAG for h in hits[:3])
                hinted += top1 and bool(hits[0].hint)
                expect = RELATION_EXPECT.get(what)
                if expect and top1:
                    related[0] += 1
                    related[1] += expect in hits[0].relation
                elif top1 and hits[0].relation and not (what in RELATION_IF_SAID and RELATION_IF_SAID[what] in hits[0].relation):
                    related[2] += 1                           # said "another key" or "faster/slower" about a copy that kept its key and speed
                found_total += top1
                k = kinds.setdefault(what, [0, 0, 0])
                k[0] += 1
                k[1] += top1
                k[2] += top3
                rows.append((name, what, top1, top3))
        flagged = rhythm_flagged = 0
        for _ in range(unrelated):
            found = lib.search(random_melody(rng))
            hits = [h for h in found if h.kind == "melody"]
            flagged += bool(hits) and hits[0].score >= FLAG
            rhythm_flagged += any(h.kind == "rhythm" for h in found)
        from firstnote.notes import rhythm_ratios
        rhythm_found = rhythm_tried = rhythm_plain = 0
        for name, notes in tunes.items():
            if len(set(rhythm_ratios(notes))) < 4:
                rhythm_plain += 1                   # too even a rhythm for rhythm alone to mean anything
                continue
            rhythm_tried += 1
            found = lib.search(rewritten_on_other_notes(notes, rng))
            rhythm_found += any(h.kind == "rhythm" and h.title == name for h in found)
        lib.close()
    total = sum(k[0] for k in kinds.values())
    return {"tunes": len(tunes), "library": len(tunes) + distractors, "total": total,
            "found_first": sum(k[1] for k in kinds.values()), "found_top3": sum(k[2] for k in kinds.values()),
            "by_kind": kinds, "unrelated": unrelated, "rhythm_found": rhythm_found, "rhythm_tried": rhythm_tried,
            "related": related, "hinted": hinted, "found_total": found_total, "rhythm_plain": rhythm_plain, "rhythm_false": rhythm_flagged, "false_alarms": flagged, "missed": [(n, w) for n, w, t1, _t3 in rows if not t1]}


def report(r):
    lines = [f"Accuracy test: {r['tunes']} well-known public-domain tunes hidden among {r['library']} songs, "
             f"{r['total']} changed copies.",
             f"- Found as the best match: {r['found_first']} of {r['total']} ({r['found_first'] / r['total']:.0%})",
             f"- Found in the top 3: {r['found_top3']} of {r['total']} ({r['found_top3'] / r['total']:.0%})",
             f"- Unrelated random melodies wrongly flagged: {r['false_alarms']} of {r['unrelated']}",
             f"- Rhythm-only search (tune re-written on other notes, same rhythm): found {r['rhythm_found']} of {r['rhythm_tried']} tunes with a varied "
             f"rhythm ({r['rhythm_plain']} more are too plain for rhythm alone to prove anything); random melodies wrongly flagged: {r['rhythm_false']} of {r['unrelated']}",
             f"- Found copies that also say where to change them: {r['hinted']} of {r['found_total']}",
             f"- Moved-to-another-key and half-speed copies where the app says exactly how they differ (e.g. '7 semitones higher', 'twice as slow'): {r['related'][1]} of {r['related'][0]}; wrongly said about copies that kept their key and speed: {r['related'][2]}",
             "", "By kind of change:"]
    for what, (n, first, top3) in r["by_kind"].items():
        lines.append(f"- {what}: {first} of {n} found as the best match")
    return "\n".join(lines)


def big_library(others=3000, tries=200, seed=11):
    """How often is a brand-new random melody wrongly flagged when the library is big (3,000 other songs)? (added in 0.22.0)"""
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as tmp:
        lib = Library(os.path.join(tmp, "big.sqlite"))
        for name, text in TUNES.items():
            lib.add(name, notation.parse_melody(text, 120))
        for i in range(others):
            lib.add(f"Other song {i + 1}", random_melody(rng))
        lib.db.commit()
        flagged = 0
        for _ in range(tries):
            hits = [h for h in lib.search(random_melody(rng)) if h.kind == "melody"]
            flagged += bool(hits) and hits[0].score >= FLAG
        lib.close()
    return flagged, tries


if __name__ == "__main__":
    if "--big" in sys.argv:
        f, n = big_library()
        print(f"Big library (3,000 other songs): {f} of {n} brand-new random melodies wrongly flagged")
    else:
        print(report(run()))
