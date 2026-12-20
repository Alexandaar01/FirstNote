import struct

import numpy as np
import pytest

from firstnote import audio
from firstnote.checker import check_notes
from firstnote.library import Library
from firstnote.midi import read_midi
from firstnote.notation import NotationError, format_melody, parse_beat, parse_melody, render, save_midi
from helpers import ODE_TO_JOY, as_notes


def test_parse_names_sharps_flats_and_lengths():
    notes = parse_melody("C4 C#4 Db4:0.5 B3:2 R A4 | 72", bpm=60)
    assert [n.pitch for n in notes] == [60, 61, 61, 59, 69, 72]
    assert [n.start for n in notes] == [0, 1, 2, 2.5, 5.5, 6.5]  # the rest leaves a 1-beat gap
    assert notes[3].duration == 2


@pytest.mark.parametrize("bad", ["H4", "C", "C4:0", "C4:-1", "G#9", "hello"])
def test_bad_notes_give_a_clear_message(bad):
    with pytest.raises(NotationError):
        parse_melody(bad)


def test_text_roundtrip():
    text = "E4 E4 F4 G4:2 R D4:0.5 C4:1.5"
    assert format_melody(parse_melody(text, 100), 100) == text


def test_beat_pattern():
    p = parse_beat("x...x...x...x...")
    assert list(np.nonzero(p)[0]) == [0, 4, 8, 12]
    assert parse_beat("") is None and parse_beat("....") is None


def test_midi_save_and_load_roundtrip(tmp_path):
    f = str(tmp_path / "m.mid")
    notes = parse_melody("C4 D4 E4:0.5 F4:0.5 G4:2 A4 B4 C5", 90)
    save_midi(f, notes, 90, parse_beat("x.x.x.x.x.x.x.x."))
    parts, rhythm = read_midi(f)
    assert [n.pitch for n in parts[0][1]] == [n.pitch for n in notes]
    assert abs(rhythm.tempo - 90) < 0.5


def test_typed_melody_is_checked_like_a_file(tmp_path):
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.add("Beethoven - Ode to Joy", as_notes(ODE_TO_JOY))
    typed = " ".join(["E4", "E4", "F4", "G4", "G4", "F4", "E4", "D4", "C4", "C4", "D4", "E4", "E4:1.5", "D4:0.5", "D4:2"])
    r = check_notes(parse_melody(typed), None, 120, lib)
    assert r["hits"][0].title == "Beethoven - Ode to Joy" and r["hits"][0].score > 0.8


def test_rendered_wav_is_heard_back(tmp_path):
    from firstnote.analyze import extract_melody
    notes = parse_melody("C4 E4 G4 C5 B4 G4 E4 D4", 100)
    y = render(notes, 100)
    assert [n.pitch for n in extract_melody(y, 22050)] == [n.pitch for n in notes]


def _write_aiff(path, samples, rate=44100):
    """A minimal 16-bit mono AIFF, like GarageBand and Logic export."""
    data = (np.clip(samples, -1, 1) * 32767).astype(">i2").tobytes()
    exp, mant = 16383 + 15, rate << 48  # 80-bit float for 44100 (2^15 <= 44100 < 2^16)
    comm = struct.pack(">hIh", 1, len(samples), 16) + struct.pack(">HQ", exp, mant)
    ssnd = struct.pack(">II", 0, 0) + data
    body = b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm + b"SSND" + struct.pack(">I", len(ssnd)) + ssnd
    with open(path, "wb") as f:
        f.write(b"FORM" + struct.pack(">I", len(body)) + body)


def test_aiff_from_garageband_or_logic_opens_without_ffmpeg(tmp_path, monkeypatch):
    monkeypatch.setattr(audio, "ffmpeg_path", lambda: None)
    t = np.arange(44100) / 44100
    f = str(tmp_path / "bounce.aiff")
    _write_aiff(f, 0.5 * np.sin(2 * np.pi * 440 * t))
    y, sr = audio.load(f)
    assert sr == 22050 and abs(len(y) - 22050) < 2 and abs(np.abs(y).max() - 0.5) < 0.01


def test_transpose_keeps_lengths_rests_and_bars():
    from firstnote.notation import transpose_text
    assert transpose_text("C4 D4:0.5 | R:2 Bb3", 2) == "D4 E4:0.5 | R:2 C4"
    assert transpose_text("C4 E4", -12) == "C3 E3"
    with pytest.raises(NotationError):
        transpose_text("C0", -20)


def test_tap_tempo_and_summary():
    from firstnote.notation import describe_melody, tap_tempo
    assert tap_tempo([0, 0.5, 1.0, 1.5]) == 120
    assert tap_tempo([0]) is None
    assert tap_tempo([0, 5]) is None                       # too slow to be one beat
    assert describe_melody("C4 D4 E4 F4", 120) == "4 notes, about 2 seconds"
    assert describe_melody("", 120) == "No notes yet."
