import shutil
import subprocess

import numpy as np
import pytest

from gonabmusik import audio
from gonabmusik.analyze import estimate_tempo, extract_melody, extract_rhythm, onset_envelope
from helpers import ODE_TO_JOY, SR, TWINKLE, synth


def pitches(y):
    return [n.pitch for n in extract_melody(y, SR)]


def test_hears_simple_tune():
    tune = [60, 62, 64, 65, 67, 69, 71, 72]
    assert pitches(synth(tune, harmonics=False)) == tune


def test_hears_repeated_notes_separately():
    # Ode to Joy starts with two E's in a row; they must stay two notes.
    got = pitches(synth(ODE_TO_JOY))
    assert got[:4] == [64, 64, 65, 67]


def test_hears_tune_with_rich_tone_and_noise():
    got = pitches(synth(TWINKLE, noise=0.02))
    # Allow a small number of mistakes, like a real recording.
    matches = sum(a == b for a, b in zip(got, TWINKLE))
    assert matches >= len(TWINKLE) - 3


def test_low_and_high_notes():
    tune = [40, 45, 50, 79, 84]
    assert pitches(synth(tune, beat=0.4, harmonics=False)) == tune


def test_silence_gives_no_notes():
    assert extract_melody(np.zeros(SR, np.float32), SR) == []


def test_tempo_of_click_track():
    bpm = 100
    y = np.zeros(SR * 8, np.float32)
    for k in np.arange(0, 8, 60 / bpm):
        i = int(k * SR)
        y[i:i + 200] = np.hanning(200)
    assert abs(estimate_tempo(onset_envelope(y, SR), SR) - bpm) < 4


def test_rhythm_pattern_shape():
    r = extract_rhythm(synth([60] * 16, beat=0.25), SR)
    assert len(r.pattern) == 16 and r.pattern.max() == 1


def test_wav_roundtrip(tmp_path):
    y = synth(TWINKLE[:8])
    f = tmp_path / "t.wav"
    audio.save_wav(str(f), y)
    back, sr = audio.load(str(f))
    assert sr == SR and abs(len(back) - len(y)) < 2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_mp3_file(tmp_path):
    wav, mp3 = tmp_path / "t.wav", tmp_path / "t.mp3"
    audio.save_wav(str(wav), synth(TWINKLE[:10], harmonics=False))
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), str(mp3)], check=True)
    y, sr = audio.load(str(mp3))
    assert pitches(y) == TWINKLE[:10]


def test_missing_file_is_a_clear_error():
    with pytest.raises(audio.AudioError):
        audio.load("does-not-exist.wav")


# ----- full songs: lead melody with chords, bass and drums -----

from helpers import FRERE_JACQUES, full_mix  # noqa: E402
from gonabmusik.compare import melody_similarity  # noqa: E402
from helpers import as_notes  # noqa: E402


@pytest.mark.parametrize("tune", [ODE_TO_JOY, TWINKLE, FRERE_JACQUES])
def test_hears_melody_in_full_band_mix(tune):
    got = pitches(full_mix(tune))
    assert sum(a == b for a, b in zip(got, tune)) >= len(tune) - 2


def _vibrato_lead(tune, beat=0.3, gain=0.6):
    t = np.arange(int(SR * beat)) / SR
    out = []
    for q in tune:
        f = 440 * 2 ** ((q - 69) / 12) * (1 + 0.01 * np.sin(2 * np.pi * 5.5 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        env = np.minimum(1, t / 0.02) * np.minimum(1, (beat - t) / 0.02)
        out.append(gain * 0.3 * (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * env)
    return np.concatenate(out).astype(np.float32)


def test_hears_quiet_singer_like_lead_in_mix():
    rng = np.random.default_rng(3)
    tune = list(rng.integers(58, 80, 24))
    y = full_mix(tune) - synth(tune) + _vibrato_lead(tune)  # swap the lead for a quieter, wobbly one
    notes = extract_melody(y, SR)
    assert melody_similarity(notes, as_notes(tune)).score > 0.9


def test_solo_line_still_uses_precise_mode():
    # Low notes below the full-mix range must still be heard in a solo recording.
    assert pitches(synth([40, 43, 45, 47, 48], beat=0.4, harmonics=False)) == [40, 43, 45, 47, 48]
