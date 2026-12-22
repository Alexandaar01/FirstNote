"""Ear-training questions are made fairly, play real sound, and the score is kept."""

import random

import numpy as np

from firstnote import learn


def test_interval_questions_are_right_and_fair():
    rng = random.Random(1)
    seen = set()
    for level in (1, 2, 3):
        for _ in range(200):
            q = learn.question("interval", level, rng)
            assert q["answer"] in q["choices"] and len(set(q["choices"])) == len(q["choices"])
            (_, a, _), (_, b, _) = q["notes"]
            assert abs(b - a) == dict(learn.INTERVALS)[q["answer"]]
            assert 40 <= min(a, b) and max(a, b) <= 90
            seen.add(q["answer"])
        assert level != 1 or seen <= set(learn.INTERVAL_LEVELS[1])
    assert seen == set(dict(learn.INTERVALS))                      # the hard level asks about all twelve


def test_chord_questions_have_the_right_notes():
    rng = random.Random(2)
    for level in (1, 2, 3):
        for _ in range(100):
            q = learn.question("chord", level, rng)
            together = sorted(n[1] for n in q["notes"] if n[0] == 0.0)
            assert [p - together[0] for p in together] == list(learn.CHORDS[q["answer"]])
            assert q["answer"] in learn.CHORD_LEVELS[level]
            later = [n[1] for n in q["notes"] if n[0] > 0]
            assert sorted(later) == together                       # then the same notes one at a time


def test_higher_or_lower_gets_harder():
    rng = random.Random(3)
    gaps = {}
    for level in (1, 2, 3):
        for _ in range(50):
            q = learn.question("higher", level, rng)
            (_, a, _), (_, b, _) = q["notes"]
            assert (b > a) == (q["answer"] == "Higher")
            gaps[level] = abs(b - a)
    assert gaps[1] > gaps[2] > gaps[3] > 0


def test_questions_render_to_real_sound():
    for kind in learn.EXERCISES:
        y = learn.render(learn.question(kind, 2, random.Random(4)))
        assert y.dtype == np.float32 and len(y) > 22050 and float(np.abs(y).max()) > 0.05


def test_score_is_kept_and_suggests_a_level():
    prefs = {}
    for ok in (True, True, False, True):
        learn.record_answer(prefs, "interval", 1, ok)
    s = learn.get_score(prefs, "interval", 1)
    assert (s["asked"], s["right"], s["streak"], s["best"]) == (4, 3, 1, 2)
    assert learn.get_score(prefs, "chord", 2) == learn.new_score()
    assert learn.get_score({"learn": "broken"}, "interval", 1) == learn.new_score()
    assert learn.suggest_level({"asked": 5, "right": 5, "streak": 5, "best": 5}) == 0       # too few answers to say
    assert learn.suggest_level({"asked": 20, "right": 18, "streak": 3, "best": 9}) == 1
    assert learn.suggest_level({"asked": 20, "right": 6, "streak": 0, "best": 2}) == -1
    assert learn.suggest_level({"asked": 20, "right": 14, "streak": 1, "best": 4}) == 0
