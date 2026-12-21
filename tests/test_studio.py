import numpy as np
import pytest

from firstnote import studio
from firstnote.audio import AudioError
from firstnote.midi import read_midi
from firstnote.notes import Note


def song():
    p = studio.new_project()
    m = p.tracks[0]
    for i, pit in enumerate([60, 62, 64, 65, 67, 65, 64, 62]):
        studio.toggle_note(m, i * 2, pit, 2)
    d = p.tracks[1]
    for s in (0, 4, 8, 12):
        studio.toggle_drum(d, "kick", s)
    for s in (4, 12):
        studio.toggle_drum(d, "snare", s)
    return p


def test_new_project_is_empty_and_silent():
    p = studio.new_project()
    assert studio.is_empty(p)
    assert not np.any(studio.render_project(p))


def test_render_has_sound_and_right_length():
    p = song()
    y = studio.render_project(p)
    assert np.abs(y).max() > 0.5 and np.abs(y).max() <= 0.91
    assert abs(len(y) / studio.SR - (p.seconds + 0.5)) < 0.01


def test_toggle_note_adds_and_removes():
    p = studio.new_project()
    t = p.tracks[0]
    assert studio.toggle_note(t, 4, 60, 4) is True
    assert studio.toggle_note(t, 6, 60) is False  # clicking inside removes it
    assert t.notes == []


def test_new_note_does_not_run_into_next():
    t = studio.new_project().tracks[0]
    studio.toggle_note(t, 4, 60, 1)
    studio.toggle_note(t, 0, 60, 16)
    assert t.notes == [[0, 60, 4], [4, 60, 1]]


def test_mute_and_solo():
    p = song()
    p.tracks[1].mute = True
    assert [t.name for t in studio.audible(p)] == ["Melody"]
    p.tracks[1].mute = False
    p.tracks[1].solo = True
    assert [t.name for t in studio.audible(p)] == ["Drums"]
    p.tracks[0].mute = p.tracks[1].mute = True
    p.tracks[1].solo = False
    assert studio.audible(p) == []
    assert not np.any(studio.render_project(p))


def test_every_sound_and_drum_makes_sound():
    for s in studio.SOUNDS:
        assert np.abs(studio.synth_note(60, 0.3, s)).max() > 0.05
    for d in studio.DRUMS:
        assert np.abs(studio.synth_drum(d)).max() > 0.05


def test_set_bars_trims_and_grows():
    p = song()
    studio.set_bars(p, 1)
    assert all(s < 16 and s + ln <= 16 for s, _, ln in p.tracks[0].notes)
    assert len(p.tracks[1].pattern["kick"]) == 16
    studio.set_bars(p, 4)
    assert len(p.tracks[1].pattern["kick"]) == 64
    with pytest.raises(ValueError):
        studio.set_bars(p, 3)


def test_track_limits():
    p = studio.new_project()
    assert studio.add_track(p, "drums") is None  # only one drums track
    while studio.add_track(p) is not None:
        pass
    assert len(p.tracks) == studio.MAX_TRACKS


def test_midi_round_trip():
    import os, tempfile
    p = song()
    path = os.path.join(tempfile.mkdtemp(), "s.mid")
    studio.to_midi(p, path)
    parts, rhythm = read_midi(path)
    assert [n.pitch for n in parts[0][1]] == [60, 62, 64, 65, 67, 65, 64, 62]
    assert rhythm is not None and len(rhythm.onsets) == 4
    assert abs(parts[0][1][1].start - 2 * p.step_seconds) < 0.01


def test_project_save_and_load(tmp_path):
    p = song()
    rec = studio.add_track(p, "audio", audio=np.sin(np.arange(4000) / 10).astype(np.float32) * 0.5)
    rec.volume = 0.4
    path = str(tmp_path / "a.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    assert q.bpm == p.bpm and q.bars == p.bars and len(q.tracks) == 3
    assert q.tracks[0].notes == p.tracks[0].notes
    assert q.tracks[1].pattern["kick"] == p.tracks[1].pattern["kick"]
    assert q.tracks[2].volume == pytest.approx(0.4) and len(q.tracks[2].audio) == 4000


def test_bad_project_files_give_plain_errors(tmp_path):
    bad = tmp_path / "x.firstnote"
    bad.write_text("not a zip")
    with pytest.raises(AudioError):
        studio.load_project(str(bad))
    with pytest.raises(AudioError):
        studio.load_project(str(tmp_path / "missing.firstnote"))


def test_loading_ignores_nonsense_values(tmp_path):
    import json, zipfile
    path = str(tmp_path / "w.firstnote")
    doc = {"bpm": 9999, "bars": 7, "tracks": [{"kind": "melody", "sound": "evil", "volume": 5,
           "notes": [[0, 60, 4], [999, 60, 1], [2, 500, 1]]}]}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("project.json", json.dumps(doc))
    p = studio.load_project(path)
    assert p.bpm == 300 and p.bars == 2 and p.tracks[0].sound == "piano"
    assert p.tracks[0].volume == 1.0 and p.tracks[0].notes == [[0, 60, 4]]


def test_quantize_and_lead_notes():
    p = studio.new_project()
    step = p.step_seconds
    heard = [Note(60, 0.02, step * 1.9), Note(62, step * 2.1, step), Note(64, step * 2.1, step), Note(65, step * 40, step)]
    q = studio.quantize_notes(heard, p.bpm, p.bars)
    assert q == [[0, 60, 2], [2, 62, 1]]  # the duplicate step and the note past the end are dropped
    p.tracks[0].notes = q
    lead = studio.lead_notes(p)
    assert [n.pitch for n in lead] == [60, 62] and lead[1].start == pytest.approx(2 * step)


def test_drum_pattern_for_checker():
    p = song()
    pat = studio.drum_pattern(p)
    assert len(pat) == 16 and pat[0] == 0.5 and pat[4] == 1.0 and pat[1] == 0


def test_comp_takes_the_chosen_bar_from_each_take_and_crossfades():
    import numpy as np
    p = studio.Project(120, 4, [])
    bar = int(p.step_seconds * 16 * studio.SR)
    studio.add_track(p, "audio", "Take 1", audio=np.full(4 * bar, 0.5, np.float32))
    studio.add_track(p, "audio", "Take 2", audio=np.full(4 * bar, -0.5, np.float32))
    out = studio.comp(p, [0, 1, None, 0])
    assert len(out) == 4 * bar
    assert out[bar // 2] == 0.5 and out[bar + bar // 2] == -0.5 and out[3 * bar + bar // 2] == 0.5
    assert abs(out[2 * bar + bar // 2]) < 0.05                            # a bar with no pick is silent
    assert np.abs(np.diff(out)).max() < 0.01                              # no click where the takes meet
    t = studio.add_comp(p, [1, 1, 0, 0])
    assert t is not None and t.kind == "audio" and t.name == "Comp" and len(t.audio) == 4 * bar


def test_comp_refuses_a_take_that_is_not_a_recording():
    import pytest
    p = studio.Project(120, 2, [studio.Track("Melody 1", "melody")])
    with pytest.raises(ValueError):
        studio.comp(p, [0, 0])
