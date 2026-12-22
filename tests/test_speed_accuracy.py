"""0.3.0: the faster comparison must give the same answers as the simple version, and still find noisy copies."""

import random
import time

import numpy as np

from firstnote import analyze, compare
from firstnote.library import Library
from firstnote.notes import Note, intervals, rhythm_ratios
from helpers import ODE_TO_JOY, SR, full_mix


def _random_melody(rng, n):
    t, p, out = 0.0, 60, []
    for _ in range(n):
        d = rng.choice([0.25, 0.5, 0.5, 1, 1, 2])
        out.append(Note(p, t, d))
        t += d
        p = max(40, min(90, p + rng.choice([-2, -1, 0, 0, 1, 2, 2, -4, 5, -3, 3])))
    return out


def _slow_similarity(query, ref):
    """The plain cell-by-cell version of the comparison, kept here to check the fast one against."""
    qi, ri = intervals(query), intervals(ref)
    qr, rr = rhythm_ratios(query), rhythm_ratios(ref)
    n, m = len(qi), len(ri)
    H = np.zeros((n + 1, m + 1))
    L = np.zeros((n + 1, m + 1), dtype=int)
    best = (0.0, 0, 0)
    for i in range(1, n + 1):
        ra = qr[i - 2] if 2 <= i <= len(qr) + 1 else None
        for j in range(1, m + 1):
            rb = rr[j - 2] if 2 <= j <= len(rr) + 1 else None
            a, b = qi[i - 1], ri[j - 1]
            if a == b:
                s = 2.0
            elif abs(a - b) == 1 or (a and b and np.sign(a) == np.sign(b) and abs(a - b) <= 2) or abs(a - b) % 12 == 0:
                s = compare.NEAR
            else:
                s = compare.MISMATCH
            if s > 0 and ra is not None and rb is not None:
                s += 0.5 if ra == rb else -0.25
            diag = H[i - 1, j - 1] + s
            up, left = H[i - 1, j] - compare.GAP, H[i, j - 1] - compare.GAP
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
    return best[0], int(L[best[1], best[2]]), best[1], best[2]


def test_fast_comparison_matches_simple_version(monkeypatch):
    monkeypatch.setattr(compare, "_merge_scores", lambda q, r: None)       # the simple version has no left-out-note move
    rng = random.Random(1)
    for k in range(40):
        a = _random_melody(rng, rng.randint(6, 30))
        b = _random_melody(rng, rng.randint(6, 40))
        if k % 2:
            b = b[:4] + [Note(x.pitch + 7, x.start + 50, x.duration) for x in a[2:]] + b[4:]
        h, steps, i, j = _slow_similarity(a, b)
        got = compare.melody_similarity(a, b)
        if steps < compare.MIN_PHRASE - 1:
            assert got.score == 0
            continue
        purity = min(1.0, h / (2.5 * steps))
        want = round(float(purity * min(1.0, (steps + 1 - 3) / compare.FULL_LENGTH)), 3)
        assert (got.score, got.length, got.query_start, got.ref_start) == (want, steps + 1, i - steps, j - steps)


def test_long_comparison_is_quick():
    rng = random.Random(3)
    a, b = _random_melody(rng, 150), _random_melody(rng, 800)
    start = time.time()
    for _ in range(10):
        compare.melody_similarity(a, b)
    assert time.time() - start < 2.0     # the old version took about 0.1 s for each one


def test_listening_to_a_full_mix_is_faster_than_real_time():
    y = full_mix((ODE_TO_JOY * 2)[:30], beat=0.4).astype(np.float32)
    start = time.time()
    analyze.salience_track(y, SR)
    assert time.time() - start < len(y) / SR      # at least as fast as the music plays


def test_finds_a_copy_with_some_wrong_notes(tmp_path):
    rng = random.Random(5)
    lib = Library(str(tmp_path / "lib.db"))
    songs = [_random_melody(rng, rng.randint(60, 200)) for _ in range(150)]
    for i, s in enumerate(songs):
        lib.add(f"song{i}", s)
    found = 0
    for _ in range(20):
        i = rng.randrange(len(songs))
        a = rng.randrange(0, len(songs[i]) - 40)
        noisy = []
        for n in songs[i][a:a + 40]:
            if rng.random() < 0.1:
                continue                                   # a missed note
            p = n.pitch + (rng.choice([-2, -1, 1, 2]) if rng.random() < 0.1 else 0)   # a slightly wrong note
            noisy.append(Note(p, n.start, n.duration))
        found += any(h.title == f"song{i}" for h in lib.search(noisy)[:3])
    lib.close()
    assert found >= 16     # at least 80% of copies with 10% slips are still found
