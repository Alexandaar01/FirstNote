"""Bad files and bugs should give a plain message, never a crash or a confusing report."""

import os

import numpy as np
import pytest

from firstnote import audio, cli
from firstnote.audio import AudioError
from firstnote.checker import check, check_notes, format_report
from firstnote.library import Library
from firstnote.notes import Note


def _lib(tmp_path):
    return Library(str(tmp_path / "lib.sqlite"))


@pytest.mark.parametrize("name,content", [
    ("junk.mid", os.urandom(300)),
    ("empty.mid", b""),
    ("cut.mid", b"MThd\x00\x00\x00\x06\x00\x01\x00\x01\x01\xe0MTrk\x00\x00\x01"),
])
def test_damaged_midi_gives_a_plain_message(tmp_path, name, content):
    path = tmp_path / name
    path.write_bytes(content)
    lib = _lib(tmp_path)
    with pytest.raises(AudioError, match="MIDI file FirstNote can read"):
        check(str(path), lib)
    lib.close()


def test_damaged_and_missing_audio_give_plain_messages(tmp_path, capsys):
    junk = tmp_path / "junk.wav"
    junk.write_bytes(os.urandom(2000))
    missing = str(tmp_path / "nope.wav")
    assert cli.main(["check", missing]) == 2
    assert "File not found" in capsys.readouterr().out
    if audio.ffmpeg_path():
        assert cli.main(["check", str(junk)]) == 2
        assert "couldn't read" in capsys.readouterr().out


@pytest.mark.parametrize("seconds", [0, 0.01, 3])
def test_silence_and_tiny_files_do_not_crash(tmp_path, seconds):
    from firstnote.analyze import extract_melody, extract_rhythm
    y = np.zeros(int(22050 * seconds), np.float32)
    assert extract_melody(y, 22050) == []
    extract_rhythm(y, 22050)


def test_too_few_notes_is_not_reported_as_different(tmp_path):
    lib = _lib(tmp_path)
    r = check_notes([Note(60, 0, 0.5), Note(62, 0.5, 0.5)], None, None, lib, "tiny")
    text = format_report(r)
    assert r["too_short"] and "NOT ENOUGH TO CHECK" in text and "DIFFERENT" not in text
    lib.close()


def test_empty_library_is_said_plainly(tmp_path):
    lib = _lib(tmp_path)
    notes = [Note(60 + (i * 7) % 12, i * 0.5, 0.5) for i in range(10)]
    text = format_report(check_notes(notes, None, None, lib))
    assert "library is empty" in text
    lib.close()
