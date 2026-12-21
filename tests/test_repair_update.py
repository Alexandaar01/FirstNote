"""Repair damaged app data, and install an update over the old app without touching your data."""

import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import tarfile
import zipfile

import pytest

from firstnote import history, repair, settings, updater
from firstnote.library import Library, data_dir
from helpers import ODE_TO_JOY, as_notes


@pytest.fixture(autouse=True)
def own_data_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "data"))
    monkeypatch.setenv("HOME", str(tmp_path))


def test_healthy_data_needs_no_repair():
    Library().close()
    assert all(ok for ok, _ in repair.diagnose())


def test_damaged_files_are_moved_aside_not_deleted():
    Library().close()
    open(settings.path(), "w").write("{broken")
    open(history.path(), "w").write("[1,")
    assert not all(ok for ok, _ in repair.diagnose())
    said = repair.repair()
    assert any("settings" in line for line in said) and any("history" in line for line in said)
    assert os.path.exists(settings.path() + ".broken") and os.path.exists(history.path() + ".broken")
    assert settings.load()["theme"] == "dark" and history.load() == []
    assert all(ok for ok, _ in repair.diagnose())


def test_damaged_library_is_replaced_and_old_copy_kept():
    path = os.path.join(data_dir(), "library.sqlite")
    open(path, "wb").write(b"this is not a database" * 50)
    assert repair.library_problem(path)
    said = repair.repair()
    assert any("song library was damaged" in line for line in said)
    assert os.path.exists(path + ".broken") and repair.library_problem(path) is None


def test_rebuilding_the_index_keeps_every_song_and_search_still_works():
    lib = Library()
    lib.add("Ode", as_notes(ODE_TO_JOY))
    lib.db.execute("DELETE FROM grams")                      # a damaged index
    lib.db.commit()
    assert lib.search(as_notes(ODE_TO_JOY)) == []
    assert lib.rebuild_index() == 1
    assert lib.count() == 1 and lib.search(as_notes(ODE_TO_JOY))[0].title == "Ode"
    lib.close()


def test_reset_settings_keeps_the_library_and_history():
    lib = Library()
    lib.add("Ode", as_notes(ODE_TO_JOY))
    lib.db.commit()
    lib.close()
    history.add({"when": "now", "file": "a.wav", "notes": 5, "verdict": "DIFFERENT", "score": 0, "closest": ""})
    settings.save({"theme": "light"})
    repair.reset_settings()
    assert settings.load()["theme"] == "dark"
    assert Library().count() == 1 and len(history.load()) == 1


def test_leftover_download_files_are_cleaned_up():
    junk = os.path.join(data_dir(), "half.part")
    open(junk, "w").write("x")
    assert not all(ok for ok, _ in repair.diagnose())
    repair.repair()
    assert not os.path.exists(junk)


# ---------- updating in place ----------

def test_app_location_for_each_system():
    assert updater.app_location("/Applications/FirstNote Studio.app/Contents/MacOS/FirstNote Studio", "darwin") == "/Applications/FirstNote Studio.app"
    assert updater.app_location("/opt/FirstNote-Studio", "linux") == "/opt/FirstNote-Studio"
    assert updater.app_location("/not/a/bundle/FirstNote-Studio", "darwin") is None
    assert updater.app_location() is None                     # running from source: not an installed app


def test_download_must_match_its_checksum(tmp_path):
    f = tmp_path / "FirstNote-linux.tar.gz"
    f.write_bytes(b"hello")
    good = hashlib.sha256(b"hello").hexdigest()
    assert updater.verify(str(f), f"{good}  FirstNote-linux.tar.gz\nabc  other.zip\n")
    assert not updater.verify(str(f), f"{'0' * 64}  FirstNote-linux.tar.gz\n")
    assert not updater.verify(str(f), "")


def test_unpack_refuses_files_that_climb_out_of_the_folder(tmp_path):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("../evil.txt", "x")
    with pytest.raises(ValueError):
        updater.unpack(str(z), str(tmp_path / "out"))


def test_unpack_linux_archive(tmp_path):
    (tmp_path / "FirstNote-Studio").write_text("new")
    t = tmp_path / "FirstNote-Studio-linux.tar.gz"
    with tarfile.open(t, "w:gz") as tf:
        tf.add(tmp_path / "FirstNote-Studio", arcname="FirstNote-Studio")
    new = updater.unpack(str(t), str(tmp_path / "out"))
    assert open(new).read() == "new"


@pytest.mark.skipif(sys.platform == "win32", reason="runs the Mac/Linux swap script")
def test_swap_script_replaces_the_app_and_restarts_it(tmp_path):
    target, new, marker = tmp_path / "FirstNote", tmp_path / "new", tmp_path / "started"
    target.write_text("old")
    new.write_text(f"#!/bin/sh\ntouch {marker}\n")
    script = tmp_path / "update.sh"
    script.write_text(updater.swap_script("linux", str(new), str(target)).replace("sleep 3", "sleep 0"))
    subprocess.run(["sh", str(script)], check=True, timeout=20)
    import time
    for _ in range(50):
        if marker.exists():
            break
        time.sleep(0.1)
    assert marker.exists()                                    # the new version was started
    assert "touch" in target.read_text() and not os.path.exists(str(target) + ".old")
    assert os.stat(target).st_mode & stat.S_IXUSR


@pytest.mark.skipif(sys.platform == "win32", reason="runs the Mac/Linux swap script")
def test_a_failed_swap_puts_the_old_app_back(tmp_path):
    target = tmp_path / "FirstNote"
    target.write_text("old")
    script = tmp_path / "update.sh"
    script.write_text(updater.swap_script("linux", str(tmp_path / "missing"), str(target)).replace("sleep 3", "sleep 0"))
    subprocess.run(["sh", str(script)], timeout=20)
    assert target.read_text() == "old"


def test_install_refuses_when_not_an_installed_app():
    with pytest.raises(RuntimeError, match="isn't an installed app"):
        updater.install({"asset": "a", "sums_url": "b", "url": "c"})


def test_check_full_reports_the_checksum_file(monkeypatch):
    release = {"tag_name": "v9.0.0", "html_url": "https://example.org/r", "assets": [
        {"name": f"FirstNote-{updater.asset_suffix()}", "browser_download_url": "https://example.org/a"},
        {"name": "SHA256SUMS.txt", "browser_download_url": "https://example.org/sums"}]}

    class Resp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    monkeypatch.setattr(updater.urllib.request, "urlopen", lambda *a, **k: Resp(json.dumps(release).encode()))
    found = updater.check_full(current="0.1.0")
    assert found["version"] == "v9.0.0" and found["sums_url"] == "https://example.org/sums" and found["asset"]


def test_unpack_still_finds_an_app_with_the_old_name(tmp_path):
    (tmp_path / "FirstNote").write_text("old name")
    t = tmp_path / "x.tar.gz"
    with tarfile.open(t, "w:gz") as tf:
        tf.add(tmp_path / "FirstNote", arcname="FirstNote")
    assert open(updater.unpack(str(t), str(tmp_path / "out"))).read() == "old name"


def test_unpack_complains_plainly_when_the_app_is_missing(tmp_path):
    (tmp_path / "readme.txt").write_text("x")
    t = tmp_path / "x.tar.gz"
    with tarfile.open(t, "w:gz") as tf:
        tf.add(tmp_path / "readme.txt", arcname="readme.txt")
    with pytest.raises(RuntimeError):
        updater.unpack(str(t), str(tmp_path / "out"))
