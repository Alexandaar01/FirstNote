import numpy as np
import pytest

from firstnote import drums, studio
from firstnote.midi import read_midi


def test_sixteen_pads_five_kits_all_make_clean_sound():
    assert len(drums.DRUMS) == 16 and len(drums.KIT_NAMES) == 5
    for kit in drums.KIT_NAMES:
        for pad in drums.DRUMS:
            y = drums.synth(pad, kit)
            assert np.isfinite(y).all() and 0.5 < np.abs(y).max() <= 0.86, (kit, pad)
            assert 100 < len(y) < 60000, (kit, pad, len(y))


def test_kits_sound_different_and_808_kick_is_longer():
    assert not np.allclose(drums.synth("kick", "Classic")[:2000], drums.synth("kick", "Punchy")[:2000])
    assert len(drums.synth("kick", "808")) > len(drums.synth("kick", "Classic")) > len(drums.synth("kick", "Punchy"))


def test_pitch_changes_the_length():
    assert len(drums.pitched("snare", "Classic", 12)) < len(drums.pitched("snare", "Classic", 0)) < len(drums.pitched("snare", "Classic", -12))


def test_every_preset_fills_pads_and_uses_accent_and_ghost():
    t = studio.new_project().tracks[1]
    for name in studio.DRUM_PRESETS:
        studio.apply_drum_preset(t, name, 32)
        assert sum(sum(1 for v in row if v) for row in t.pattern.values()) >= 8, name
        assert all(len(row) == 32 for row in t.pattern.values())
        assert all(set(row) <= {0, 1, 2, 3} for row in t.pattern.values())
    studio.apply_drum_preset(t, "Hip hop", 16)
    assert 2 in t.pattern["kick"] and 3 in t.pattern["hat"]


def test_click_strengths():
    t = studio.new_project().tracks[1]
    assert studio.toggle_drum(t, "kick", 0, 2) and t.pattern["kick"][0] == 2
    assert studio.toggle_drum(t, "kick", 0, 3) and t.pattern["kick"][0] == 3      # a different strength replaces it
    assert not studio.toggle_drum(t, "kick", 0, 3) and t.pattern["kick"][0] == 0   # the same strength clears it


def level_at(p, step):
    y = studio.render_project(p)
    i = int(step * p.step_seconds * studio.SR)
    return np.abs(y[i:i + 600]).max()


def one_hit(strength, pad="snare", **pads):
    p = studio.new_project()
    p.tracks[0].mute = True
    t = p.tracks[1]
    t.pattern[pad][0] = strength
    if pads:
        studio.set_pad(t, pad, **pads)
    return p


def test_accent_is_louder_than_normal_than_ghost():
    # one hit alone is normalised, so compare through a song that has a loud reference hit
    def loud(strength):
        p = studio.new_project()
        p.tracks[0].mute = True
        t = p.tracks[1]
        t.pattern["kick"][8] = 1
        t.pattern["snare"][0] = strength
        y = studio.render_project(p)
        return np.abs(y[:600]).max() / np.abs(y[int(8 * p.step_seconds * studio.SR):][:600]).max()
    assert loud(2) > loud(1) > loud(3) > 0


def test_pad_volume_and_chance_and_defaults_are_not_stored():
    t = studio.new_project().tracks[1]
    studio.set_pad(t, "snare", vol=0.5, pitch=3, chance=0.5)
    assert t.pads["snare"] == {"vol": 0.5, "pitch": 3, "chance": 0.5}
    studio.set_pad(t, "snare", vol=1.0, pitch=0, chance=1.0)
    assert "snare" not in t.pads
    studio.set_pad(t, "snare", vol=99, pitch=99, chance=-4)
    assert t.pads["snare"] == {"vol": 1.5, "pitch": 12, "chance": 0.0}


def test_chance_is_repeatable_and_roughly_right():
    hits = [studio.fires("hat", s, 0.5) for s in range(400)]
    assert hits == [studio.fires("hat", s, 0.5) for s in range(400)]
    assert 150 < sum(hits) < 250
    assert all(studio.fires("hat", s, 1.0) for s in range(50)) and not any(studio.fires("hat", s, 0.0) for s in range(50))


def test_swing_moves_every_second_sixteenth_in_sound_and_midi(tmp_path):
    p = studio.new_project()
    p.tracks[0].mute = True
    studio.toggle_drum(p.tracks[1], "kick", 1)
    p.swing = 0.0
    straight = studio.render_project(p)
    p.swing = 0.33
    swung = studio.render_project(p)
    first = lambda y: int(np.argmax(np.abs(y) > 0.1))
    assert first(swung) - first(straight) == pytest.approx(0.33 * p.step_seconds * studio.SR, abs=4)
    mid = str(tmp_path / "s.mid")
    studio.to_midi(p, mid)
    import mido
    tick = 0
    for m in mido.MidiFile(mid).tracks[1]:
        tick += m.time
        if m.type == "note_on":
            break
    assert tick == round(1.33 * 120)
    assert studio.swung(2, 0.4) == 2 and studio.swung(3, 0.4) == 3.4


def test_melody_swing_keeps_note_lengths_sensible():
    p = studio.new_project()
    p.swing = 0.4
    studio.toggle_note(p.tracks[0], 0, 60, 1)     # starts on the beat, ends on an odd step: a little longer
    studio.toggle_note(p.tracks[0], 1, 62, 1)     # starts late, ends on the beat: a little shorter
    y = studio.render_project(p)
    assert np.isfinite(y).all() and np.abs(y).max() > 0.5


def test_drum_midi_uses_gm_notes_velocities_and_chance(tmp_path):
    p = studio.new_project()
    t = p.tracks[1]
    t.pattern["kick"][0] = 2
    t.pattern["cowbell"][4] = 3
    t.pattern["clave"][8] = 1
    studio.set_pad(t, "hat", chance=0.0)
    t.pattern["hat"][2] = 1
    mid = str(tmp_path / "d.mid")
    studio.to_midi(p, mid)
    import mido
    notes = {m.note: m.velocity for tr in mido.MidiFile(mid).tracks for m in tr if m.type == "note_on" and m.channel == 9 and m.velocity}
    assert notes == {36: 127, 56: 50, 75: 100}     # the hat that can never fire is not exported


def test_songs_remember_kit_pads_swing_and_strengths(tmp_path):
    p = studio.new_project()
    t = p.tracks[1]
    t.kit = "Lo-fi"
    studio.apply_drum_preset(t, "Hip hop", 32)
    studio.set_pad(t, "snare", vol=0.7, pitch=-2, chance=0.8)
    p.swing = 0.25
    path = str(tmp_path / "k.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    u = q.tracks[1]
    assert u.kit == "Lo-fi" and u.pads == t.pads and q.swing == 0.25 and u.pattern == t.pattern
    assert 2 in u.pattern["kick"] and 3 in u.pattern["hat"]


def test_old_songs_with_four_pads_still_open(tmp_path):
    import json
    import zipfile
    path = str(tmp_path / "old.firstnote")
    doc = {"bpm": 100, "bars": 1, "tracks": [{"kind": "drums", "pattern": {"kick": [1] + [0] * 15, "snare": [0] * 4 + [1] + [0] * 11,
                                                                       "hat": [1, 0] * 8, "clap": [0] * 16}}]}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("project.json", json.dumps(doc))
    p = studio.load_project(path)
    t = p.tracks[0]
    assert set(t.pattern) == set(studio.DRUMS) and t.pattern["kick"][0] == 1 and sum(t.pattern["hat"]) == 8 and t.kit == "Classic"
    assert np.abs(studio.render_project(p)).max() > 0.5
