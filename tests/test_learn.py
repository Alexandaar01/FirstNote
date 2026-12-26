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


def test_scale_questions_play_the_right_scale():
    import random
    from firstnote import learn
    for level in (1, 2, 3):
        rng = random.Random(level)
        for _ in range(30):
            q = learn.scale_question(rng, level)
            assert q["answer"] in q["choices"] and q["choices"] == learn.SCALE_LEVELS[level]
            pitches = [n[1] for n in q["notes"]]
            root = pitches[0]
            assert tuple(p - root for p in pitches) == learn.SCALES[q["answer"]] and len(pitches) == 8


def test_changed_note_questions_change_exactly_one_note_and_get_harder():
    import random
    from firstnote import learn
    gaps = {}
    for level in (1, 2, 3):
        rng = random.Random(10 + level)
        seen = set()
        for _ in range(60):
            q = learn.changed_question(rng, level)
            first, second = q["notes"][:4], q["notes"][4:]
            diff = [i for i in range(4) if first[i][1] != second[i][1]]
            assert len(diff) == 1 and q["answer"] == f"Note {diff[0] + 1}"
            seen.add(abs(first[diff[0]][1] - second[diff[0]][1]))
            assert q["choices"] == ["Note 1", "Note 2", "Note 3", "Note 4"]
        gaps[level] = seen
    assert gaps[3] == {1} and gaps[2] == {2} and min(gaps[1]) >= 3                # the change shrinks with the level
    assert learn.render(learn.question("changed", 2, random.Random(1))).size > 0


def test_cheat_sheet_has_a_clue_for_every_answer_and_never_names_the_right_one():
    from firstnote import learn
    for kind, levels in (("interval", learn.INTERVAL_LEVELS), ("chord", learn.CHORD_LEVELS), ("scale", learn.SCALE_LEVELS)):
        for level, names in levels.items():
            lines = learn.cheat_sheet(kind, level)
            assert [l.split(":")[0] for l in lines] == names and all(len(l.split(": ", 1)[1]) > 8 for l in lines)
    assert len(learn.cheat_sheet("higher")) == 2 and len(learn.cheat_sheet("changed")) == 4
    assert set(learn.CLUES["interval"]) == {n for n, _ in learn.INTERVALS}


def test_tempo_questions_change_only_the_speed_and_get_harder():
    import random
    for level, ratio in ((1, 1.5), (2, 1.25), (3, 1.1)):
        rng = random.Random(level)
        for _ in range(20):
            q = learn.tempo_question(rng, level)
            a, b = q["notes"][:4], q["notes"][4:]
            assert [n[1] for n in a] == [n[1] for n in b]                      # the same notes both times
            gap_a, gap_b = a[1][0] - a[0][0], b[1][0] - b[0][0]
            assert abs(max(gap_a, gap_b) / min(gap_a, gap_b) - ratio) < 1e-9
            assert q["answer"] == ("Faster" if gap_b < gap_a else "Slower") and q["choices"] == ["Faster", "Slower"]
    assert learn.render(learn.question("tempo", 2, random.Random(1))).size > 0
    assert len(learn.cheat_sheet("tempo")) == 2 and "tempo" in learn.EXERCISES
