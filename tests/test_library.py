import io
import json
import os
import tarfile

import numpy as np
import pytest

from firstnote import audio, online, selfcheck, updater
from firstnote.checker import check, format_report
from firstnote.library import Library
from helpers import FRERE_JACQUES, ODE_TO_JOY, TWINKLE, as_notes, synth, write_midi

FOUR_ON_FLOOR = [1, 0, 0, 0] * 4


@pytest.fixture
def lib(tmp_path):
    songs = tmp_path / "songs" / "Beethoven"
    songs.mkdir(parents=True)
    write_midi(str(songs / "Ode to Joy.mid"), [ODE_TO_JOY, [p - 12 for p in ODE_TO_JOY[::2]]], drums=FOUR_ON_FLOOR)
    write_midi(str(songs / "Frere Jacques.mid"), [FRERE_JACQUES])
    (songs / "broken.mid").write_bytes(b"not a midi file")
    lib = Library(str(tmp_path / "lib.sqlite"))
    added, failed = lib.add_folder(str(tmp_path / "songs"))
    assert added == 2 and len(failed) == 1  # a bad file is skipped, not fatal
    yield lib
    lib.close()


def test_library_finds_sung_copy(lib, tmp_path):
    # Your "new" melody: Ode to Joy hummed in another key and tempo.
    f = tmp_path / "mine.wav"
    audio.save_wav(str(f), synth([p + 3 for p in ODE_TO_JOY], beat=0.35, noise=0.01))
    r = check(str(f), lib)
    top = [h for h in r["hits"] if h.kind == "melody"][0]
    assert top.title == "Beethoven - Ode to Joy" and top.score > 0.8
    assert "VERY CLOSE" in format_report(r)


def test_original_tune_is_clear(lib, tmp_path):
    f = tmp_path / "mine.wav"
    audio.save_wav(str(f), synth(TWINKLE))
    r = check(str(f), lib)
    assert max((h.score for h in r["hits"] if h.kind == "melody"), default=0) < 0.6
    assert r["musipedia"].startswith("https://www.musipedia.org/contour/")


def test_midi_beat_match(lib, tmp_path):
    f = tmp_path / "beat.mid"
    write_midi(str(f), [TWINKLE], drums=FOUR_ON_FLOOR, bpm=90)
    r = check(str(f), lib)
    assert any(h.kind == "beat" and "Ode to Joy" in h.title for h in r["hits"])


def test_reindex_skips_unchanged_files(lib, tmp_path):
    added, _ = lib.add_folder(str(tmp_path / "songs"))
    assert added == 0
    assert lib.count() == 2


def test_selfcheck_repairs_broken_library(tmp_path):
    path = tmp_path / "lib.sqlite"
    path.write_bytes(b"this is not a database" * 100)
    report = selfcheck.run(str(path))
    assert any("damaged" in m for ok, m in report if not ok)
    assert Library(str(path)).count() == 0  # fresh, working library
    assert (tmp_path / "lib.sqlite.broken").exists()


def test_update_check(monkeypatch):
    release = {"tag_name": "v9.0.0", "html_url": "https://example.org/r",
               "assets": [{"name": f"FirstNote-{updater.asset_suffix()}", "browser_download_url": "https://example.org/a"}]}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    monkeypatch.setattr(updater.urllib.request, "urlopen", lambda *a, **k: Resp(json.dumps(release).encode()))
    assert updater.check(current="0.1.0") == ("v9.0.0", "https://example.org/a")
    assert updater.check(current="9.0.0") is None


def test_download_indexes_archive_without_unpacking(tmp_path, monkeypatch):
    from firstnote import sources
    songs = tmp_path / "src"
    songs.mkdir()
    write_midi(str(songs / "song.mid"), [ODE_TO_JOY])
    src = tmp_path / "lib.tar.gz"
    with tarfile.open(src, "w:gz") as tar:
        tar.add(songs / "song.mid", arcname="Beethoven/Ode to Joy.mid")
        info = tarfile.TarInfo("Broken/bad.mid")
        info.size = 3
        tar.addfile(info, io.BytesIO(b"bad"))

    class Resp(io.BytesIO):
        headers = {"Content-Length": str(src.stat().st_size)}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    monkeypatch.setattr(sources, "_open", lambda *a, **k: Resp(src.read_bytes()))
    monkeypatch.setattr(sources.tempfile, "tempdir", str(tmp_path / "tmp"))
    (tmp_path / "tmp").mkdir()
    lib = Library(str(tmp_path / "l.sqlite"))
    added, failed = sources.install("lakh-clean", lib)
    assert added == 1 and len(failed) == 1       # the bad file is skipped
    assert list((tmp_path / "tmp").iterdir()) == []  # download deleted afterwards
    assert lib.source_state("lakh-clean")[0] == 1
    assert lib.search(as_notes(ODE_TO_JOY))[0].title == "Beethoven - Ode to Joy"
    assert sources.install("lakh-clean", lib) == (0, [])  # a fixed collection is not fetched twice


def test_storage_is_compact(tmp_path):
    lib = Library(str(tmp_path / "l.sqlite"))
    for k in range(200):  # 200 songs of 300 notes each
        lib.add(f"song {k}", as_notes(list(np.random.default_rng(k).integers(50, 80, 300))))
    lib.compact()
    assert lib.size_mb() < 3.5  # about 15 KB per song


def test_selfcheck_all_ok(tmp_path):
    report = selfcheck.run(str(tmp_path / "x.sqlite"))
    assert all(ok for ok, m in report if "ffmpeg" not in m)


def test_library_finds_copy_inside_full_song(lib, tmp_path):
    from helpers import full_mix
    f = tmp_path / "beat.wav"
    audio.save_wav(str(f), full_mix([p + 2 for p in ODE_TO_JOY], beat=0.28))
    r = check(str(f), lib)
    top = [h for h in r["hits"] if h.kind == "melody"][0]
    assert top.title == "Beethoven - Ode to Joy" and top.score > 0.8


def test_failed_library_open_releases_the_file(tmp_path, monkeypatch):
    """On Windows a file that is still open can't be moved aside, so it must be closed."""
    import sqlite3
    opened = []
    real = sqlite3.connect
    monkeypatch.setattr("firstnote.library.sqlite3.connect", lambda *a, **k: opened.append(real(*a, **k)) or opened[-1])
    bad = tmp_path / "bad.sqlite"
    bad.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError):
        Library(str(bad))
    with pytest.raises(sqlite3.ProgrammingError):
        opened[0].execute("select 1")  # closed


def test_missing_ffmpeg_is_a_note_not_a_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(audio, "ffmpeg_path", lambda: None)
    report = selfcheck.run(str(tmp_path / "x.sqlite"))
    assert [ok for ok, m in report if "ffmpeg" in m] == [None]
    assert all(ok is not False for ok, _ in report)


def test_selfcheck_leaves_no_file_open(tmp_path, monkeypatch):
    import sqlite3
    opened = []
    real = sqlite3.connect
    monkeypatch.setattr("firstnote.selfcheck.sqlite3.connect", lambda *a, **k: opened.append(real(*a, **k)) or opened[-1])
    bad = tmp_path / "bad.sqlite"
    bad.write_bytes(b"not a database" * 100)
    selfcheck.run(str(bad))
    for conn in opened:
        with pytest.raises(sqlite3.ProgrammingError):
            conn.execute("select 1")


def test_two_parts_of_the_app_can_create_the_library_at_the_same_moment(tmp_path):
    import threading
    path = str(tmp_path / "new.sqlite")
    errors = []

    def open_it():
        try:
            Library(path).close()
        except Exception as e:       # pragma: no cover - only runs when the bug is back
            errors.append(e)

    threads = [threading.Thread(target=open_it) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_plain_language_explanation_matches_the_result(tmp_path):
    from firstnote.checker import check_notes, explain
    lib = Library(str(tmp_path / "x.sqlite"))
    notes = as_notes(ODE_TO_JOY)
    assert "empty" in explain(check_notes(notes, None, 120, lib))
    lib.add("Ode to Joy", notes)
    same = check_notes(notes, None, 120, lib)
    assert "Ode to Joy" in explain(same) and "very close" in explain(same)
    other = check_notes(as_notes(FRERE_JACQUES), None, 120, lib)
    assert "very close" not in explain(other)
    lib.close()


def test_recent_files_list_has_no_repeats_and_a_limit():
    from firstnote import settings
    v = {"recent": []}
    for i in range(12):
        settings.add_recent(v, f"/f{i}.wav")
    settings.add_recent(v, "/f5.wav")
    assert v["recent"][0] == "/f5.wav" and len(v["recent"]) == settings.MAX_RECENT
    assert len(set(v["recent"])) == len(v["recent"])


def test_library_finds_a_tune_with_a_quarter_of_its_notes_left_out(tmp_path):
    import random
    from firstnote import notation
    from firstnote.notes import Note
    tune = notation.parse_melody("C4 D4 E4 C4 C4 D4 E4 C4 E4 F4 G4:2 E4 F4 G4:2 G4:0.5 A4:0.5 G4:0.5 F4:0.5 E4 C4 G4:0.5 A4:0.5 G4:0.5 F4:0.5 E4 C4", 120)
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.add("Frere", tune)
    rng = random.Random(5)
    for i in range(30):
        t, p, notes = 0.0, rng.randint(55, 70), []
        for _ in range(30):
            notes.append(Note(p, t, 0.25))
            t += 0.25
            p = max(40, min(90, p + rng.choice([-2, -1, 0, 1, 2, -4, 5, -3, 3, 7, -5])))
        lib.add(f"Other {i}", notes)
    lib.db.commit()
    kept = [n for i, n in enumerate(tune) if i % 4 != 1]
    query = [Note(n.pitch, k * 0.5, 0.4) for k, n in enumerate(kept)]
    hits = [h for h in lib.search(query) if h.kind == "melody"]
    assert hits and hits[0].title == "Frere" and hits[0].score >= 0.6
    lib.close()


def test_a_song_with_repeated_notes_is_also_found_by_its_held_note_shape(tmp_path):
    from firstnote.library import Library
    from firstnote.notes import Note
    half = [(60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4), (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4)]
    tune = half + [(67, 2), (67, 2), (65, 2), (65, 2), (64, 2), (64, 2), (62, 4)] * 2 + half
    song = [Note(p, i * 2.0, d) for i, (p, d) in enumerate(tune)]
    stuttered = []
    for n in song:                                      # each note struck twice as fast
        stuttered += [Note(n.pitch, n.start, n.duration / 2), Note(n.pitch, n.start + n.duration / 2, n.duration / 2)]
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.add("Twinkle-like", song)
    lib.db.commit()
    hits = [h for h in lib.search(stuttered) if h.kind == "melody"]
    assert hits and hits[0].title == "Twinkle-like" and hits[0].score >= 0.6
