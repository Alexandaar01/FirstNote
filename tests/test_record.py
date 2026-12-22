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


def test_tuner_reads_the_note_and_how_far_off_it_is():
    t = np.arange(16384) / 22050
    name, cents, hz = record.tuner_reading(np.sin(2 * np.pi * 440 * t) * 0.4, 22050)
    assert name == "A4" and abs(cents) <= 3 and abs(hz - 440) < 3
    name, cents, _ = record.tuner_reading(np.sin(2 * np.pi * 440 * 2 ** (30 / 1200) * t) * 0.4, 22050)
    assert name == "A4" and 24 <= cents <= 36                  # 30 cents sharp
    assert record.tuner_reading(np.zeros(8000), 22050) is None
    assert record.tuner_reading(np.random.default_rng(0).normal(0, 0.002, 8000), 22050) is None


def test_level_advice_words():
    assert "clipping" in record.level_advice(1.0, True)
    assert "quiet" in record.level_advice(0.1, False)
    assert record.level_advice(0.5, False) == "Good level."
    assert "silent" in record.level_advice(0.0, False)


def test_click_track_has_a_count_in_and_accents():
    y = record.click_track(120, 2, count_in_beats=4)
    assert abs(len(y) - 22050 * 4) < 5                         # 2 s of count-in + 2 s
    beat = 11025
    assert np.abs(y[:300]).max() > np.abs(y[beat:beat + 300]).max()        # the first beat of the bar is louder
    assert np.abs(y[beat * 4:beat * 4 + 300]).max() > 0.5


def test_devices_lists_inputs_only_and_never_opens_one(monkeypatch):
    opened = []
    sd = types.SimpleNamespace(
        InputStream=lambda **k: opened.append(k),
        query_devices=lambda *a, **k: [{"name": "Mic", "max_input_channels": 2, "default_samplerate": 44100.0},
                                       {"name": "Speakers", "max_input_channels": 0, "default_samplerate": 48000.0}])
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    assert record.devices() == [{"index": 0, "name": "Mic", "channels": 2, "rate": 44100}]
    assert opened == []
    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(query_devices=lambda *a: 1 / 0))
    assert record.devices() == []


def test_input_gain_and_clipping_are_measured(fake_mic):
    rec = record.Recorder()
    rec.gain_db = 12
    rec.start()
    FakeStream.instances[0].feed(np.full(2048, 0.4))
    assert rec.clipped and rec.peak >= 0.999                   # 0.4 x 4 = 1.6 is clipped
    rec.discard()


def test_listening_keeps_nothing(fake_mic):
    rec = record.Recorder()
    rec.start(keep=False)
    FakeStream.instances[0].feed(np.full(4096, 0.2))
    y, sr = rec.hearing()
    assert len(y) == 4096 and rec.seconds == 0
    assert len(rec.stop()) == 0


def make_monitor_sound(monkeypatch, fail_output=False):
    outs = []

    class Out:
        def __init__(self, samplerate, channels, dtype, callback):
            if fail_output:
                raise OSError("no output device")
            self.cb, self.started, self.closed = callback, False, False
            outs.append(self)

        def start(self):
            self.started = True

        def stop(self):
            self.started = False

        def close(self):
            self.closed = True

    FakeStream.instances = []
    sd = types.SimpleNamespace(InputStream=FakeStream, OutputStream=Out, query_devices=lambda kind: {"default_samplerate": 22050})
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    return outs


def test_hearing_yourself_is_off_unless_asked_for(monkeypatch):
    outs = make_monitor_sound(monkeypatch)
    rec = record.Recorder()
    rec.start()
    assert outs == []                                          # nothing is played back by default
    rec.discard()


def test_hearing_yourself_plays_the_microphone_to_the_output_and_closes(monkeypatch):
    outs = make_monitor_sound(monkeypatch)
    rec = record.Recorder()
    rec.start(monitor=True)
    assert len(outs) == 1 and outs[0].started
    FakeStream.instances[0].feed(np.full(2048, 0.3))
    out = np.zeros((1024, 1), np.float32)
    outs[0].cb(out, 1024, None, None)
    assert abs(float(out.max()) - 0.27) < 0.01                 # what the microphone heard, a little lower
    for _ in range(30):                                        # a long wait must not build up a delay: the queue stays short
        FakeStream.instances[0].feed(np.full(1024, 0.1))
    assert len(rec._monitor) <= 6
    rec.stop()
    assert outs[0].closed and not rec.recording
    quiet = np.ones((512, 1), np.float32)
    outs[0].cb(quiet, 512, None, None)
    assert float(np.abs(quiet).max()) == 0                     # nothing left to play after stopping


def test_recording_still_works_when_the_output_cannot_open(monkeypatch):
    make_monitor_sound(monkeypatch, fail_output=True)
    rec = record.Recorder()
    rec.start(monitor=True)
    assert rec.recording and "could not start" in rec.monitor_error
    FakeStream.instances[0].feed(np.full(8192, 0.2))
    assert len(rec.stop()) > 0
