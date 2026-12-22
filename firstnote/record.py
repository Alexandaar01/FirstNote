"""Record a melody with the microphone. Strictly on purpose.

The rules this file keeps:
  - Nothing is recorded until the user clicks Record. Importing this file, starting the app,
    and opening the Record screen do not touch the microphone or ask for permission.
  - While recording, the app shows a clear red "RECORDING" indicator (see gui.py).
  - The recording lives in memory only. It is never uploaded, forwarded or saved
    unless the user clicks Save. Closing the screen or the app throws it away.
  - There is no background or hidden capture, and a recording stops by itself after
    MAX_SECONDS so it can't be left running by accident.
  - "Test the microphone" (level meter and tuner) opens the microphone too, so it shows the same red banner,
    keeps nothing, and closes when you click it again or leave the Record page.
"""

from collections import deque

import numpy as np

from .audio import SAMPLE_RATE, _resample

MAX_SECONDS = 300  # five minutes


class RecordError(Exception):
    pass


def available():
    """True if recording is possible. Looks for the sound library without opening the microphone."""
    import importlib.util
    import sys
    try:
        return importlib.util.find_spec("sounddevice") is not None
    except (ValueError, ImportError):  # already imported in an unusual way
        return sys.modules.get("sounddevice") is not None



def devices():
    """The sound inputs this computer has: [{'index', 'name', 'channels', 'rate'}]. Only lists them; the microphone stays closed."""
    try:
        import sounddevice as sd
        found = sd.query_devices()
    except Exception:
        return []
    out = []
    for i, d in enumerate(found):
        try:
            if d["max_input_channels"] > 0:
                out.append({"index": i, "name": str(d["name"]), "channels": int(d["max_input_channels"]),
                            "rate": int(d["default_samplerate"])})
        except (KeyError, TypeError):
            continue
    return out


def tuner_reading(y, sr):
    """What note is being sung or played in these samples? Returns (note name, cents off, frequency in Hz) or None."""
    import numpy as np
    from .analyze import pitch_track
    from .notation import note_name
    y = np.asarray(y, np.float64)
    if len(y) < 2048 or float(np.sqrt(np.mean(y ** 2))) < 0.01:
        return None
    _, midi = pitch_track(y, sr)
    midi = midi[~np.isnan(midi)]
    if len(midi) < 2:
        return None
    m = float(np.median(midi))
    near = int(round(m))
    return note_name(near), int(round((m - near) * 100)), 440.0 * 2 ** ((m - 69) / 12)


def level_advice(peak, clipped):
    """A plain-words hint about the microphone level (peak is 0..1)."""
    if clipped or peak >= 0.98:
        return "Too loud: it is clipping. Turn the input down."
    if peak >= 0.7:
        return "Strong. A little more quietly would be safer."
    if peak >= 0.25:
        return "Good level."
    if peak >= 0.05:
        return "A bit quiet. Move closer or turn the input up."
    return "Almost silent. Is the right input chosen?"


def click_track(bpm, seconds, count_in_beats=4, beats_per_bar=4, sr=SAMPLE_RATE):
    """A metronome as samples: `count_in_beats` clicks, then clicks to the end of `seconds`. Accent on the first beat of a bar."""
    import numpy as np
    n = int(sr * (seconds + count_in_beats * 60.0 / bpm))
    y = np.zeros(n, np.float32)
    t = np.arange(int(sr * 0.03)) / sr
    beat, i = 60.0 / bpm, 0
    while True:
        at = int(i * beat * sr)
        if at >= n:
            break
        f, amp = (1500, 0.8) if i % beats_per_bar == 0 else (1000, 0.5)
        tick = (np.sin(2 * np.pi * f * t) * np.exp(-t * 120) * amp).astype(np.float32)
        y[at:at + len(tick)] += tick[:max(0, n - at)]
        i += 1
    return y


class Recorder:
    def __init__(self):
        self._chunks = []
        self._stream = None
        self._rate = SAMPLE_RATE
        self._keep = True
        self._recent = np.zeros(0, np.float32)
        self.channels = 1
        self.gain_db = 0.0           # digital input gain, applied to everything this recorder hears
        self.level = 0.0             # loudness of the latest sound, 0..1, for the on-screen meter
        self.levels = [0.0]          # the same for each input channel
        self.peak = 0.0              # the loudest sample since the microphone was opened (0..1)
        self.clipped = False
        self.truncated = False
        self.channel_audio = []      # after stop(): one array per input channel, at the app's rate
        self._out = None             # the headphone output when "hear yourself" is on
        self._monitor = deque()
        self.monitor_error = ""      # why hearing yourself could not start (recording itself still works)

    @property
    def recording(self):
        return self._stream is not None

    @property
    def seconds(self):
        return sum(len(c) for c in self._chunks) / self._rate

    def start(self, device=None, channels=1, keep=True, monitor=False):
        """Open the microphone. Only call this from a click. With keep=False it only listens (meter and tuner) and keeps nothing."""
        if self._stream is not None:
            return
        try:
            import sounddevice as sd
        except (ImportError, OSError) as e:
            raise RecordError(
                "Recording needs the free 'sounddevice' add-on. Install it with: pip install sounddevice "
                "(on Linux also: sudo apt install libportaudio2).") from e
        self._chunks, self.truncated, self.level, self.peak, self.clipped = [], False, 0.0, 0.0, False
        self._keep, self.channels = keep, max(1, int(channels))
        self.levels, self.channel_audio = [0.0] * self.channels, []
        self._recent = np.zeros(0, np.float32)
        self.monitor_error = ""
        try:
            if device is None:
                self._rate = int(sd.query_devices(kind="input")["default_samplerate"])
                extra = {}
            else:
                self._rate = int(sd.query_devices(device)["default_samplerate"])
                extra = {"device": device}
            self._stream = sd.InputStream(samplerate=self._rate, channels=self.channels, dtype="float32",
                                          callback=self._on_audio, **extra)
            if monitor:
                self._open_monitor(sd)
            self._stream.start()
        except Exception as e:
            self._stream = None
            self._close_monitor()
            raise RecordError(
                f"Couldn't open the microphone: {e}. Check that one is connected and that FirstNote is allowed "
                "to use it (Mac: System Settings > Privacy & Security > Microphone).") from e

    def _open_monitor(self, sd):
        """Play what the microphone hears to the default output ("hear yourself"). Off unless asked for; use headphones."""
        try:
            self._monitor.clear()
            self._out = sd.OutputStream(samplerate=self._rate, channels=1, dtype="float32", callback=self._on_output)
            self._out.start()
        except Exception as e:
            self._out = None
            self.monitor_error = f"Hearing yourself could not start ({e}). Recording still works."

    def _on_output(self, outdata, frames, time, status):
        outdata[:] = 0.0
        need, at = frames, 0
        while need > 0 and self._monitor:
            block = self._monitor[0]
            take = min(need, len(block))
            outdata[at:at + take, 0] = block[:take]
            at += take
            need -= take
            if take == len(block):
                self._monitor.popleft()
            else:
                self._monitor[0] = block[take:]

    def _close_monitor(self):
        out, self._out = self._out, None
        self._monitor.clear()
        if out is not None:
            try:
                out.stop()
                out.close()
            except Exception:
                pass

    def _on_audio(self, data, frames, time, status):
        block = np.asarray(data, np.float32).reshape(len(data), -1)[:, :self.channels]
        if self.gain_db:
            block = np.clip(block * (10 ** (self.gain_db / 20)), -1.0, 1.0)
        per = np.sqrt(np.mean(block ** 2, axis=0))
        self.levels = [float(min(1.0, v * 6)) for v in per]
        self.level = max(self.levels)
        top = float(np.abs(block).max()) if len(block) else 0.0
        self.peak = max(self.peak, top)
        if top >= 0.999:
            self.clipped = True
        mono = block.mean(axis=1)
        self._recent = np.concatenate([self._recent, mono])[-4096:]
        if self._out is not None:
            self._monitor.append(mono * 0.9)
            while len(self._monitor) > 6:               # never let the delay grow: drop the oldest sound instead
                self._monitor.popleft()
        if not self._keep:
            return
        if self.seconds >= MAX_SECONDS:
            self.truncated = True
            return
        self._chunks.append(block.copy())

    def hearing(self):
        """The latest half-second as (samples, rate), for the tuner."""
        return self._recent.copy(), self._rate

    def stop(self):
        """Close the microphone and return the recording (all inputs mixed) as samples at the app's sample rate."""
        stream, self._stream = self._stream, None
        self._close_monitor()
        if stream is not None:
            stream.stop()
            stream.close()
        self.level, self.levels = 0.0, [0.0] * self.channels
        if not self._chunks:
            self.channel_audio = []
            return np.zeros(0, np.float32)
        y = np.concatenate(self._chunks)                      # (frames, channels)
        self.channel_audio = [_resample(y[:, i].copy(), self._rate, SAMPLE_RATE) for i in range(y.shape[1])]
        return _resample(y.mean(axis=1), self._rate, SAMPLE_RATE)

    def discard(self):
        self.stop()
        self._chunks = []
        self.channel_audio = []
