"""Record a melody with the microphone. Strictly on purpose.

The rules this file keeps:
  - Nothing is recorded until the user clicks Record. Importing this file, starting the app,
    and opening the Record screen do not touch the microphone or ask for permission.
  - While recording, the app shows a clear red "RECORDING" indicator (see gui.py).
  - The recording lives in memory only. It is never uploaded, forwarded or saved
    unless the user clicks Save. Closing the screen or the app throws it away.
  - There is no background or hidden capture, and a recording stops by itself after
    MAX_SECONDS so it can't be left running by accident.
"""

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


class Recorder:
    def __init__(self):
        self._chunks = []
        self._stream = None
        self._rate = SAMPLE_RATE
        self.level = 0.0  # loudness of the latest sound, 0..1, for the on-screen meter
        self.truncated = False

    @property
    def recording(self):
        return self._stream is not None

    @property
    def seconds(self):
        return sum(len(c) for c in self._chunks) / self._rate

    def start(self):
        """Open the microphone. Only call this from a click on the Record button."""
        if self._stream is not None:
            return
        try:
            import sounddevice as sd
        except (ImportError, OSError) as e:
            raise RecordError(
                "Recording needs the free 'sounddevice' add-on. Install it with: pip install sounddevice "
                "(on Linux also: sudo apt install libportaudio2).") from e
        self._chunks, self.truncated, self.level = [], False, 0.0
        try:
            self._rate = int(sd.query_devices(kind="input")["default_samplerate"])
            self._stream = sd.InputStream(samplerate=self._rate, channels=1, dtype="float32",
                                          callback=self._on_audio)
            self._stream.start()
        except Exception as e:
            self._stream = None
            raise RecordError(
                f"Couldn't open the microphone: {e}. Check that one is connected and that FirstNote is allowed "
                "to use it (Mac: System Settings > Privacy & Security > Microphone).") from e

    def _on_audio(self, data, frames, time, status):
        chunk = data[:, 0].copy()
        self.level = float(min(1.0, np.sqrt(np.mean(chunk ** 2)) * 6))
        if self.seconds >= MAX_SECONDS:
            self.truncated = True
            return
        self._chunks.append(chunk)

    def stop(self):
        """Close the microphone and return the recording as samples at the app's sample rate."""
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.stop()
            stream.close()
        self.level = 0.0
        if not self._chunks:
            return np.zeros(0, np.float32)
        y = np.concatenate(self._chunks)
        return _resample(y, self._rate, SAMPLE_RATE)

    def discard(self):
        self.stop()
        self._chunks = []
