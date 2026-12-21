import os

import numpy as np

from firstnote import effects, studio


def tone(seconds=1.0, f=220.0, sr=effects.SR):
    t = np.arange(int(seconds * sr)) / sr
    return (0.5 * np.sin(2 * np.pi * f * t) * np.exp(-3 * t)).astype(np.float32)


def test_settings_are_always_safe():
    fx = effects.clean_fx({"drive": 7, "reverb": -2, "delay_steps": 99.4, "junk": 1, "chorus": "x"})
    assert fx["drive"] == 1.0 and fx["reverb"] == 0.0 and fx["delay_steps"] == 16 and "junk" not in fx and fx["chorus"] == 0.0
    t = effects.clean_tune({"octave": 9, "cents": 500, "attack": 0, "tone": 3})
    assert t["octave"] == 3 and t["cents"] == 100 and t["attack"] == 0.2 and t["tone"] == 1.0
    assert effects.clean_fx(None) == effects.FX_DEFAULTS and effects.clean_tune("nope") == effects.TUNE_DEFAULTS


def test_no_settings_means_the_sound_is_untouched():
    y = tone()
    assert effects.apply(y, {}, 0.15) is y
    assert not effects.has_fx({}) and effects.tune_key({}) == () and effects.pitch_offset({}) == 0


def test_every_effect_changes_the_sound_and_stays_clean():
    y = tone()
    for fx in ({"drive": 0.8}, {"chorus": 0.8}, {"delay": 0.6, "delay_steps": 2}, {"reverb": 0.6, "room": 0.8}):
        out = effects.apply(y, fx, 0.15)
        assert np.isfinite(out).all() and np.abs(out).max() < 2.0, fx
        n = min(len(out), len(y))
        assert not np.allclose(out[:n], y[:n]), fx


def test_reverb_and_echo_ring_on_after_the_sound_stops():
    y = tone(0.3)
    wet = effects.apply(y, {"reverb": 0.8, "room": 0.9}, 0.15)
    assert len(wet) > len(y)
    tail = wet[len(y) + 2000:len(y) + 6000]
    assert np.abs(tail).max() > 0.001
    echoed = effects.apply(y, {"delay": 0.8, "delay_steps": 4, "feedback": 0.5}, 0.15)
    # the original is silent after 0.3 s, so anything heard at 0.5 s is an echo (the first echo lands at 4 steps = 0.6 s)
    sr = effects.SR
    assert np.abs(echoed[int(0.65 * sr):int(0.8 * sr)]).max() > 0.01
    assert np.abs(effects.apply(y, {}, 0.15)[int(0.65 * sr):]).max() < 1e-6 if len(y) > int(0.65 * sr) else True


def test_drive_keeps_loudness_about_the_same():
    y = tone()
    out = effects.drive(y, 1.0)
    assert 0.5 < np.abs(out).max() / np.abs(y).max() < 1.6


def test_track_tuning_moves_the_pitch_and_the_midi():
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
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "fx_tune_test.mid")
        studio.to_midi(p, path)
        notes = [m.note for tr in mido.MidiFile(path).tracks for m in tr if m.type == "note_on"]
        assert notes == [expect]
        os.remove(path)


def test_tuning_and_effects_are_saved_and_restored(tmp_path):
    p = studio.new_project()
    t = p.tracks[0]
    studio.toggle_note(t, 0, 60, 2)
    t.sound = "steel_guitar/Bright"
    t.tune = {"octave": -1, "cents": 25, "tone": 0.5}
    t.fx = {"reverb": 0.4, "delay": 0.3, "delay_steps": 6}
    p.tracks[1].fx = {"drive": 0.5}
    path = str(tmp_path / "s.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    assert q.tracks[0].tune == effects.clean_tune(t.tune) and q.tracks[0].fx == effects.clean_fx(t.fx)
    assert q.tracks[1].fx["drive"] == 0.5 and q.tracks[0].sound == "steel_guitar/Bright"
    copy = studio.copy_project(q)
    copy.tracks[0].fx["reverb"] = 0.0
    assert q.tracks[0].fx["reverb"] == 0.4                      # undo copies never share settings


def test_old_songs_without_settings_load_fine(tmp_path):
    p = studio.new_project()
    path = str(tmp_path / "old.firstnote")
    studio.save_project(p, path)
    q = studio.load_project(path)
    assert q.tracks[0].tune == {} and q.tracks[0].fx == {}


def test_the_level_curve_follows_the_loudness():
    sr = studio.SR
    y = np.concatenate([np.zeros(sr, np.float32), 0.5 * np.sin(np.arange(sr) * 0.1).astype(np.float32)])
    lv = studio.loudness_curve(y)
    assert lv[:20].max() < 0.01 and lv[-10:].min() > 0.7 and lv.max() <= 1.0
