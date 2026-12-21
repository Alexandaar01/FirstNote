import numpy as np

from firstnote import effects, rack, studio


def test_tuning_settings_are_always_safe():
    t = effects.clean_tune({"octave": 9, "cents": 500, "attack": 0, "tone": 3})
    assert t["octave"] == 3 and t["cents"] == 100 and t["attack"] == 0.2 and t["tone"] == 1.0
    assert effects.clean_tune(None) == effects.TUNE_DEFAULTS and effects.clean_tune("nope") == effects.TUNE_DEFAULTS
    assert effects.tune_key({}) == () and effects.pitch_offset({}) == 0
    assert effects.pitch_offset({"octave": 1, "semitones": 2, "cents": 50}) == 14.5


def test_track_tuning_moves_the_pitch_and_the_midi(tmp_path):
    p = studio.new_project()
    t = p.tracks[0]
    studio.toggle_note(t, 0, 60, 4)
    plain = studio.render_track(p, t)
    t.tune = {"octave": 1}
    up = studio.render_track(p, t)
    assert not np.allclose(plain[:3000], up[:3000])
    import mido
    for tune, expect in (({}, 60), ({"octave": 1}, 72), ({"semitones": -2}, 58)):
        t.tune = tune
        path = str(tmp_path / "fx_tune_test.mid")
        studio.to_midi(p, path)
        notes = [m.note for tr in mido.MidiFile(path).tracks for m in tr if m.type == "note_on"]
        assert notes == [expect]


def test_tuning_and_rack_are_saved_and_restored(tmp_path):
    p = studio.new_project()
    t = p.tracks[0]
    studio.toggle_note(t, 0, 60, 2)
    t.sound = "steel_guitar/Bright"
    t.tune = {"octave": -1, "cents": 25, "tone": 0.5}
    t.rack = [rack.new_effect("reverb", "Warm room"), rack.new_effect("echo")]
    p.tracks[1].rack = [rack.new_effect("distortion", "Warm")]
    p.master = [rack.new_effect("limiter")]
    path = str(tmp_path / "s.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    assert q.tracks[0].tune == effects.clean_tune(t.tune) and q.tracks[0].rack == rack.clean_rack(t.rack)
    assert q.tracks[1].rack[0]["type"] == "distortion" and q.tracks[0].sound == "steel_guitar/Bright" and q.master[0]["type"] == "limiter"
    copy = studio.copy_project(q)
    copy.tracks[0].rack[0]["p"]["mix"] = 0.0
    copy.master[0]["on"] = False
    assert q.tracks[0].rack[0]["p"]["mix"] != 0.0 and q.master[0]["on"]          # undo copies never share settings


def test_old_songs_without_settings_load_fine(tmp_path):
    p = studio.new_project()
    path = str(tmp_path / "old.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    assert q.tracks[0].tune == {} and q.tracks[0].rack == [] and q.master == []


def test_songs_from_0_12_0_keep_their_four_simple_effects(tmp_path):
    import json
    import zipfile
    p = studio.new_project()
    studio.toggle_note(p.tracks[0], 0, 60, 2)
    path = str(tmp_path / "s.firstnote")
    studio.save_project(p, path)
    with zipfile.ZipFile(path) as z:
        doc = json.loads(z.read("project.json"))
    doc["tracks"][0]["fx"] = {"drive": 0.5, "chorus": 0.4, "delay": 0.3, "delay_steps": 6, "feedback": 0.4, "reverb": 0.5, "room": 0.7}
    old = str(tmp_path / "old.firstnote")
    with zipfile.ZipFile(old, "w") as z:
        z.writestr("project.json", json.dumps(doc))
    q = studio.load_project(old)
    assert [e["type"] for e in q.tracks[0].rack] == ["distortion", "chorus", "echo", "reverb"]
    assert q.tracks[0].rack[2]["p"]["time"] == 6 and abs(q.tracks[0].rack[3]["p"]["size"] - 0.7) < 1e-9
    assert np.isfinite(studio.render_project(q)).all()


def test_the_level_curve_follows_the_loudness():
    sr = studio.SR
    y = np.concatenate([np.zeros(sr, np.float32), 0.5 * np.sin(np.arange(sr) * 0.1).astype(np.float32)])
    lv = studio.loudness_curve(y)
    assert lv[:20].max() < 0.01 and lv[-10:].min() > 0.7 and lv.max() <= 1.0
