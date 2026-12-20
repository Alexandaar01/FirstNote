"""Proof for the privacy promise: checking music never touches the internet."""

import socket

import pytest

from gonabmusik import audio, selfcheck, settings
from gonabmusik.checker import check, format_report
from gonabmusik.library import Library
from helpers import ODE_TO_JOY, full_mix, write_midi


@pytest.fixture
def no_internet(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("The app tried to use the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def test_checking_music_is_fully_offline(no_internet, tmp_path):
    songs = tmp_path / "songs"
    songs.mkdir()
    write_midi(str(songs / "song.mid"), [ODE_TO_JOY])
    lib = Library(str(tmp_path / "lib.sqlite"))
    lib.add_folder(str(songs))
    f = tmp_path / "mine.wav"
    audio.save_wav(str(f), full_mix(ODE_TO_JOY))
    report = format_report(check(str(f), lib))
    assert "VERY CLOSE" in report


def test_selfcheck_is_offline(no_internet, tmp_path):
    selfcheck.run(str(tmp_path / "lib.sqlite"))


def test_update_check_is_off_by_default(tmp_path):
    assert settings.load(str(tmp_path / "missing.json"))["check_updates_on_start"] is False
    settings.save({"check_updates_on_start": True}, str(tmp_path / "s.json"))
    assert settings.load(str(tmp_path / "s.json"))["check_updates_on_start"] is True
