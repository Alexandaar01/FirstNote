import numpy as np

from firstnote import compare
from firstnote.compare import melody_similarity, rhythm_similarity, verdict
from firstnote.notes import Note, intervals, parsons, rhythm_ratios
from helpers import FRERE_JACQUES, ODE_TO_JOY, TWINKLE, as_notes


def test_intervals_and_parsons():
    n = as_notes([60, 62, 62, 59])
    assert intervals(n) == [2, 0, -3]
    assert parsons(n) == "URD"


def test_rhythm_ratios_ignore_tempo():
    assert rhythm_ratios(as_notes([1, 2, 3, 4], beat=0.2)) == rhythm_ratios(as_notes([1, 2, 3, 4], beat=0.5))


def test_identical_is_very_close():
    assert melody_similarity(as_notes(ODE_TO_JOY), as_notes(ODE_TO_JOY)).score > 0.95


def test_copy_in_other_key_and_tempo_is_caught():
    copy = as_notes([p - 7 for p in ODE_TO_JOY], beat=0.45)
    assert melody_similarity(copy, as_notes(ODE_TO_JOY)).score > 0.9


def test_borrowed_hook_inside_new_song_is_found():
    rng = np.random.default_rng(1)
    new_song = list(rng.integers(55, 75, 20)) + TWINKLE[:12] + list(rng.integers(55, 75, 20))
    m = melody_similarity(as_notes(new_song), as_notes(TWINKLE))
    assert m.score > 0.75
    assert m.query_start in (19, 20)  # where the hook starts in the new song


def test_small_changes_still_flagged():
    changed = list(ODE_TO_JOY)
    changed[5] += 1
    changed[12] -= 2
    assert melody_similarity(as_notes(changed), as_notes(ODE_TO_JOY)).score > 0.6


def test_different_tunes_are_not_flagged():
    assert melody_similarity(as_notes(ODE_TO_JOY), as_notes(FRERE_JACQUES)).score < 0.5
    assert melody_similarity(as_notes(TWINKLE), as_notes(FRERE_JACQUES)).score < 0.5


def test_random_melodies_score_low():
    rng = np.random.default_rng(7)
    scores = []
    for _ in range(30):
        a = as_notes(list(rng.integers(50, 80, 24)))
        b = as_notes(list(rng.integers(50, 80, 24)))
        scores.append(melody_similarity(a, b).score)
    assert max(scores) < 0.6


def test_too_short_melody_scores_zero():
    assert melody_similarity(as_notes([60, 62, 64]), as_notes(ODE_TO_JOY)).score == 0


def test_rhythm_similarity_ignores_bar_shift():
    four = [1, 0, 0, 0] * 4
    shifted = np.roll(four, 2)
    assert rhythm_similarity(four, shifted) == 1.0
    assert rhythm_similarity(four, [1] + [0] * 15) < 0.6


def test_verdict_wording():
    assert verdict(0.9).startswith("VERY CLOSE")
    assert verdict(0.1) == "DIFFERENT"


def test_uneven_rhythm_note_list():
    notes = [Note(60, 0, 0.1), Note(62, 0.1, 0.1), Note(64, 0.5, 0.1), Note(65, 0.6, 0.1), Note(67, 1.5, 0.1), Note(69, 1.6, 0.1)]
    assert melody_similarity(notes, notes).score > 0.3  # short, so modest score


def test_split_ngrams_let_a_tune_with_notes_left_out_be_found():
    """Every fourth note missing leaves no ordinary 4-step pattern; the 'a note was left out here' guesses must still share one."""
    from firstnote import notation
    from firstnote.notes import Note
    tune = notation.parse_melody("C4 D4 E4 C4 C4 D4 E4 C4 E4 F4 G4:2 E4 F4 G4:2 G4:0.5 A4:0.5 G4:0.5 F4:0.5 E4 C4", 120)
    kept = [n for i, n in enumerate(tune) if i % 4 != 1]
    query = [Note(n.pitch, k * 0.5, 0.4) for k, n in enumerate(kept)]
    assert not (compare.ngrams(query) & compare.ngrams(tune))                   # no exact 4-step pattern survives
    assert compare.split_ngrams(query) & compare.ngrams(tune)                   # but a guess does
    assert compare.split_ngrams(tune[:3]) == set()                              # too short to guess from
