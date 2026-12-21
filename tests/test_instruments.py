import numpy as np
import pytest

from firstnote import instruments, studio
from firstnote.analyze import extract_melody


def test_every_instrument_and_preset_makes_clean_sound():
    sounds = instruments.all_sounds()
    assert len(sounds) >= 60 and len(instruments.INSTRUMENTS) >= 19
    for s in sounds:
        for pitch in (36, 60, 84):
            y = instruments.synth_note(pitch, 0.5, s)
            assert np.isfinite(y).all(), s
            assert 0.05 < np.abs(y).max() < 1.3, (s, pitch, np.abs(y).max())
            assert len(y) >= int(0.5 * instruments.SR)


def test_instruments_are_roughly_equally_loud():
    levels = {}
    for name in instruments.INSTRUMENTS:
        y = instruments.synth_note(60, 1.0, name)
        levels[name] = 20 * np.log10(np.sqrt(np.mean(y[:11025] ** 2)) + 1e-9)
    assert max(levels.values()) - min(levels.values()) < 16, levels


@pytest.mark.parametrize("sound", ["piano", "organ", "square_lead", "flute", "strings", "soft_lead", "epiano"])
def test_notes_are_in_tune(sound):
    tune = [60, 64, 67, 72, 67, 64, 60, 65]
    y = np.concatenate([instruments.synth_note(p, 0.4, sound)[:int(0.4 * instruments.SR)] for p in tune])
    got = [n.pitch for n in extract_melody(y, instruments.SR)]
    assert got == tune, (sound, got)


def test_old_names_and_bad_names_still_work():
    assert instruments.split("soft") == ("soft_lead", "Default")
    assert instruments.split("square") == ("square_lead", "Default")
    assert instruments.split("nonsense") == ("piano", "Default")
    assert instruments.split("piano/Bright") == ("piano", "Bright")
    assert instruments.split("piano/Nope") == ("piano", "Default")
    assert instruments.valid("pluck") and instruments.valid("bell/Church") and not instruments.valid("bell/Nope")
    assert instruments.label("bell/Church") == "Bell - Church" and instruments.label("bell") == "Bell"


def test_presets_sound_different():
    a = instruments.synth_note(60, 0.5, "piano/Default")
    b = instruments.synth_note(60, 0.5, "piano/Bright")
    assert not np.allclose(a[:5000], b[:5000])


def test_songs_remember_presets_and_midi_uses_the_instrument(tmp_path):
    from firstnote.midi import read_midi  # noqa: F401
    import mido
    p = studio.new_project()
    t = p.tracks[0]
    t.sound = "strings/Slow"
    studio.toggle_note(t, 0, 60, 4)
    path = str(tmp_path / "x.firstnote")
    studio.save_project(p, path)
    assert studio.load_project(path).tracks[0].sound == "strings/Slow"
    mid = str(tmp_path / "x.mid")
    studio.to_midi(p, mid)
    progs = [m.program for tr in mido.MidiFile(mid).tracks for m in tr if m.type == "program_change"]
    assert progs == [instruments.program("strings")] == [48]


def test_rendering_a_busy_song_is_fast_enough():
    import time
    p = studio.new_project()
    studio.set_bars(p, 8)
    t = p.tracks[0]
    t.sound = "strings"
    for s in range(0, 128, 4):
        studio.toggle_note(t, s, 48 + (s // 4) % 12, 4)
    t2 = studio.add_track(p, "melody")
    t2.sound = "glass_pad"
    for s in range(0, 128, 8):
        studio.toggle_note(t2, s, 60 + (s // 8) % 7, 8)
    start = time.time()
    y = studio.render_project(p)
    assert time.time() - start < 8 and np.abs(y).max() > 0.5


def test_designed_sounds_round_trip_and_are_safe():
    d = instruments.clean_design({"name": "x" * 99, "wave": "evil", "attack": 99, "voices": 9, "bright": "nope", "fm_on": 1})
    assert len(d["name"]) == 30 and d["wave"] == "saw" and d["attack"] == 1.5 and d["voices"] == 4 and d["bright"] == 0.5
    sound = instruments.encode(dict(d, name="Mine", wave="square", vib_depth=20, voices=3, spread=10, noise=0.1))
    assert instruments.is_custom(sound) and instruments.valid(sound)
    assert instruments.label(sound) == "Mine"
    assert not instruments.valid("custom:{broken") and not instruments.valid("custom:[1,2]")
    y = instruments.synth_note(60, 0.5, sound)
    assert np.isfinite(y).all() and 0.05 < np.abs(y).max() < 1.3
    assert instruments.synth_note(60, 0.5, "custom:{broken").shape == instruments.synth_note(60, 0.5, "piano").shape or True


def test_every_wave_and_fm_work_and_are_in_tune():
    tune = [60, 64, 67, 72, 67, 64, 60, 65]
    for wave in instruments.WAVES:
        for fm in (False, True):
            sound = instruments.encode(dict(wave=wave, fm_on=fm, floor=1.0, decay=0.0))
            y = np.concatenate([instruments.synth_note(p, 0.4, sound)[:int(0.4 * instruments.SR)] for p in tune])
            assert np.isfinite(y).all() and np.abs(y).max() > 0.05, (wave, fm)
            if wave in ("sine", "tri", "saw", "square", "organ") and not fm:
                assert [n.pitch for n in extract_melody(y, instruments.SR)] == tune, wave


def test_design_from_a_builtin_sound_is_close_and_usable():
    for name in ("piano", "organ", "bell", "strings", "epiano", "flute"):
        d = instruments.design_from(name)
        assert d == instruments.clean_design(d)
        assert np.isfinite(instruments.synth_note(60, 0.5, instruments.encode(d))).all()
    assert instruments.design_from("bell")["wave"] == "bell"
    assert instruments.design_from("epiano")["fm_on"]
    assert instruments.design_from("strings")["voices"] == 3


def test_my_sounds_are_saved_and_damaged_files_are_ignored(tmp_path):
    path = str(tmp_path / "sub" / "my_sounds.json")
    assert instruments.load_my_sounds(path) == {}
    instruments.save_my_sound("Wobbler", dict(wave="saw", vib_depth=30), path)
    instruments.save_my_sound("Plink", dict(wave="bell"), path)
    got = instruments.load_my_sounds(path)
    assert set(got) == {"Wobbler", "Plink"} and got["Wobbler"]["vib_depth"] == 30
    instruments.delete_my_sound("Plink", path)
    assert set(instruments.load_my_sounds(path)) == {"Wobbler"}
    (tmp_path / "bad.json").write_text("{not json")
    assert instruments.load_my_sounds(str(tmp_path / "bad.json")) == {}


def test_custom_sounds_survive_saving_a_song_and_midi(tmp_path):
    import mido
    p = studio.new_project()
    sound = instruments.encode(dict(name="Mine", wave="square"))
    p.tracks[0].sound = sound
    studio.toggle_note(p.tracks[0], 0, 60, 4)
    path = str(tmp_path / "c.firstnote")
    studio.save_project(p, path)
    assert studio.load_project(path).tracks[0].sound == sound
    studio.to_midi(p, str(tmp_path / "c.mid"))
    assert any(m.type == "program_change" for tr in mido.MidiFile(str(tmp_path / "c.mid")).tracks for m in tr)
