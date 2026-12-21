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
