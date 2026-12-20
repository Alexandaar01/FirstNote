import io
import json
import os
import tarfile

import pytest

from gonabmusik import audio, online, selfcheck, updater
from gonabmusik.checker import check, format_report
from gonabmusik.library import Library
from helpers import FRERE_JACQUES, ODE_TO_JOY, TWINKLE, write_midi, synth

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
               "assets": [{"name": f"GonabMusik-{updater.asset_suffix()}", "browser_download_url": "https://example.org/a"}]}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    monkeypatch.setattr(updater.urllib.request, "urlopen", lambda *a, **k: Resp(json.dumps(release).encode()))
    assert updater.check(current="0.1.0") == ("v9.0.0", "https://example.org/a")
    assert updater.check(current="9.0.0") is None


def test_download_refuses_unsafe_archive_paths(tmp_path, monkeypatch):
    src = tmp_path / "lib.tar.gz"
    with tarfile.open(src, "w:gz") as tar:
        for name in ("good/song.mid", "../evil.txt"):
            data = b"x"
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    class Resp(io.BytesIO):
        headers = {"Content-Length": str(src.stat().st_size)}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    monkeypatch.setattr(online.urllib.request, "urlopen", lambda *a, **k: Resp(src.read_bytes()))
    dest = tmp_path / "out"
    online.download_open_library(str(dest), "http://example.org/x.tar.gz")
    assert (dest / "good" / "song.mid").exists()
    assert not (tmp_path / "evil.txt").exists()


def test_selfcheck_all_ok(tmp_path):
    report = selfcheck.run(str(tmp_path / "x.sqlite"))
    assert all(ok for ok, m in report if "ffmpeg" not in m)
