"""The Write notes page: pieces made of parts, chords, any studio sound, and the trip to and from the Studio."""

import pytest

from firstnote import notation, studio, write_page
from firstnote.notation import NotationError


def test_chords_parse_play_together_and_survive_a_round_trip():
    notes = notation.parse_melody("C4 C4+E4+G4:2 R:0.5 D4", 120)
    assert [(n.pitch, round(n.start, 2), round(n.duration, 2)) for n in notes] == [
        (60, 0.0, 0.5), (60, 0.5, 1.0), (64, 0.5, 1.0), (67, 0.5, 1.0), (62, 1.75, 0.5)]
    assert notation.format_melody(notes, 120) == "C4 C4+E4+G4:2 R:0.5 D4"
    assert notation.transpose_text("C4+E4+G4:2 R D4:0.5", 2) == "D4+F#4+A4:2 R E4:0.5"
    assert notation.chord_token(60, "minor", "2") == "C4+D#4+G4:2"
    assert notation.describe_melody("C4+E4+G4:4", 120).startswith("3 notes")
    with pytest.raises(NotationError):
        notation.parse_melody("C4+X9", 120)
    with pytest.raises(NotationError):
        notation.parse_melody("R+C4", 120)


def piece():
    lead = write_page.Part("notes", "Lead", "flute", "C4 D4 E4 G4")
    bass = write_page.Part("notes", "Bass", "synth_bass", "C2:2 G2:2")
    kit = write_page.Part("drums")
    studio.apply_drum_preset(kit.track, "Backbeat", 16)
    return [lead, bass, kit]


def test_a_piece_becomes_a_studio_song_with_each_sound_and_the_drums_repeated():
    p = write_page.to_project(piece(), "120")
    assert [t.kind for t in p.tracks] == ["melody", "melody", "drums"]
    assert [t.sound for t in p.tracks][:2] == ["flute", "synth_bass"]
    assert p.bpm == 120 and p.bars == 1
    assert p.tracks[0].notes == [[0, 60, 4], [4, 62, 4], [8, 64, 4], [12, 67, 4]]
    assert len(p.tracks[2].pattern["kick"]) == 16
    long = [write_page.Part("notes", "Long", "piano", " ".join(["C4"] * 20) + " C4:12"), piece()[2]]
    p = write_page.to_project(long, "120")                 # 32 beats = 8 bars
    assert p.bars == 8 and len(p.tracks[1].pattern["snare"]) == 128 and p.tracks[1].pattern["snare"][4] == 1


def test_a_piece_that_is_too_long_or_has_a_bad_tempo_says_so_plainly():
    too_long = [write_page.Part("notes", "Long", "piano", " ".join(["C4"] * 140))]
    with pytest.raises(NotationError, match="up to 32 bars"):
        write_page.to_project(too_long, "120")
    with pytest.raises(NotationError, match="40 to 300"):
        write_page.to_project(piece(), "500")
    with pytest.raises(NotationError):
        write_page.to_project(piece(), "fast")


def test_studio_songs_come_back_as_pieces_with_chords_sounds_and_drums():
    p = write_page.to_project(piece(), "120")
    p.tracks[0].notes = [[0, 60, 8], [0, 64, 8], [0, 67, 8], [8, 62, 8]]
    parts, bpm, skipped = write_page.from_project(p)
    assert bpm == "120" and skipped == 0
    assert [x.kind for x in parts] == ["notes", "notes", "drums"]
    assert parts[0].sound == "flute" and parts[0].text == "C4+E4+G4:2 D4:2"
    assert parts[2].track.pattern["kick"][0] == 1
    again = write_page.to_project(parts, bpm)               # the round trip keeps the notes
    assert again.tracks[1].notes == p.tracks[1].notes


def test_the_piece_renders_with_every_part_and_checks_use_the_lead_and_the_beat():
    y = write_page.render_piece(piece(), "120")
    assert len(y) > 22050 and abs(y).max() > 0.1
    parts = piece()
    assert write_page.lead(parts).name == "Lead"
    beat = write_page.beat_of(parts)
    assert beat is not None and len(beat) == 16 and beat.max() == 1
    assert write_page.beat_of(parts[:2]) is None
