"""Recording is only ever started by the user, stays in memory, and never touches the network."""

import socket
import sys
import types

import numpy as np
import pytest

from firstnote import record
from firstnote.checker import check_samples
from firstnote.library import Library
from helpers import ODE_TO_JOY, as_notes, synth


class FakeStream:
    instances = []

    def __init__(self, samplerate, channels, dtype, callback):
        self.callback, self.rate, self.running = callback, samplerate, False
        FakeStream.instances.append(self)

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def close(self):
        pass

    def feed(self, y):
        for i in range(0, len(y), 1024):
            block = y[i:i + 1024].astype(np.float32).reshape(-1, 1)
            self.callback(block, len(block), None, None)


@pytest.fixture
def fake_mic(monkeypatch):
    FakeStream.instances = []
    sd = types.SimpleNamespace(InputStream=FakeStream, query_devices=lambda kind: {"default_samplerate": 22050})
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    return sd


def test_nothing_opens_the_microphone_until_start(fake_mic):
    rec = record.Recorder()
    assert FakeStream.instances == [] and not rec.recording
    rec.start()
    assert len(FakeStream.instances) == 1 and rec.recording


def test_importing_the_app_never_loads_the_sound_library():
    pytest.importorskip("tkinter")
    import subprocess
    code = "import sys, firstnote.gui, firstnote.cli, firstnote.selfcheck; print('sounddevice' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=".")
    assert out.stdout.strip() == "False"


def test_available_does_not_open_anything(fake_mic):
    record.available()
    assert FakeStream.instances == []


def test_stop_closes_the_microphone_and_returns_the_sound(fake_mic):
    rec = record.Recorder()
    rec.start()
    stream = FakeStream.instances[0]
    stream.feed(synth(ODE_TO_JOY))
    y = rec.stop()
    assert not rec.recording and not stream.running
    assert abs(len(y) / 22050 - 9.0) < 0.1


def test_recording_is_only_in_memory(fake_mic, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    rec = record.Recorder()
    rec.start()
    FakeStream.instances[0].feed(synth(ODE_TO_JOY))
    rec.stop()
    assert list(tmp_path.iterdir()) == []  # nothing written anywhere


def test_discard_throws_the_recording_away(fake_mic):
    rec = record.Recorder()
    rec.start()
    FakeStream.instances[0].feed(synth(ODE_TO_JOY))
    rec.discard()
    assert len(rec.stop()) == 0


def test_recording_stops_growing_at_the_time_limit(fake_mic, monkeypatch):
    monkeypatch.setattr(record, "MAX_SECONDS", 2)
    rec = record.Recorder()
    rec.start()
    FakeStream.instances[0].feed(np.zeros(22050 * 5, np.float32))
    assert rec.truncated and len(rec.stop()) / 22050 < 2.1


def test_missing_sound_library_gives_a_helpful_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "sounddevice", None)  # makes `import sounddevice` fail
    with pytest.raises(record.RecordError, match="sounddevice"):
        record.Recorder().start()


def test_microphone_failure_leaves_nothing_open(fake_mic, monkeypatch):
    def broken(**kw):
        raise OSError("no microphone")
    monkeypatch.setattr(fake_mic, "InputStream", broken)
    rec = record.Recorder()
    with pytest.raises(record.RecordError, match="microphone"):
        rec.start()
    assert not rec.recording


def test_checking_a_recording_is_offline(fake_mic, tmp_path, monkeypatch):
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.add("Beethoven - Ode to Joy", as_notes(ODE_TO_JOY))
    rec = record.Recorder()
    rec.start()
    FakeStream.instances[0].feed(synth([p + 3 for p in ODE_TO_JOY], beat=0.35))
    y = rec.stop()

    def refuse(*a, **k):
        raise AssertionError("The app tried to use the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    r = check_samples(y, lib, "Your recording")
    assert r["hits"][0].title == "Beethoven - Ode to Joy" and r["hits"][0].score > 0.8
