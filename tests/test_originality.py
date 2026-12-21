"""The originality check: the accuracy harness, and checking a whole Studio project."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import accuracy  # noqa: E402

from firstnote import checker, compare, notation, studio  # noqa: E402
from firstnote.library import Library  # noqa: E402


def test_changed_copies_of_known_tunes_are_found_and_random_melodies_are_not_flagged():
    for seed in (1, 2):
        r = accuracy.run(seed=seed)
        assert r["found_first"] / r["total"] >= 0.97, (seed, r["missed"])
        assert r["false_alarms"] <= 1
    text = accuracy.report(r)
    assert "Found as the best match" in text and "three notes jumped an octave" in text


def test_octave_jumps_still_count_as_the_same_step():
    a = notation.parse_melody(accuracy.TUNES["Ode to Joy"], 120)
    b = [notation.Note(n.pitch + (12 if i == 5 else 0), n.start, n.duration) for i, n in enumerate(a)]      # one note an octave up
    assert compare.melody_similarity(b, a).score >= 0.6
    assert compare.ngrams(a) & compare.folded_ngrams(b)                         # the candidate search still finds the original


def test_check_project_checks_each_melody_track_and_the_whole_song(tmp_path):
    lib = Library(str(tmp_path / "lib.sqlite"))
    ode = accuracy.TUNES["Ode to Joy"]
    lib.add("Ode to Joy", notation.parse_melody(ode, 120))
    lib.db.commit()
    p = studio.new_project()
    p.bars, p.bpm = 8, 120
    for i, n in enumerate(notation.parse_melody(ode, 120)):
        studio.toggle_note(p.tracks[0], i * 4, n.pitch, 3)
    p.tracks.insert(1, studio.Track("Quiet line", "melody", "piano", notes=[[0, 60, 4], [4, 62, 4]]))
    res = checker.check_project(p, lib)
    lib.close()
    assert [name for name, _r in res["tracks"]] == ["Melody"]                   # the two-note line is too short to check
    best = max((h.score for h in res["tracks"][0][1]["hits"] if h.kind == "melody"), default=0)
    assert best >= 0.8 and res["overall"]["hits"][0].title == "Ode to Joy"


def test_old_default_colours_move_to_the_new_look_once(tmp_path):
    import json
    from firstnote import settings
    f = str(tmp_path / "s.json")
    json.dump({"palette": "violet"}, open(f, "w"))
    assert settings.load(f)["palette"] == "signal"
    settings.save({"palette": "violet", "look": 15}, f)          # chosen on purpose after the new look: stays
    assert settings.load(f)["palette"] == "violet"
    json.dump({"palette": "ocean"}, open(f, "w"))
    assert settings.load(f)["palette"] == "ocean"
