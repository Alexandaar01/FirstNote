"""Listen to audio: find the melody (pitch over time) and the beat (rhythm).

Melody uses the YIN pitch detector. Rhythm uses onset detection (where sounds
start) plus a tempo estimate. Both are written with numpy only, so they are
easy to read and run on any computer.

Works best on a single melody line (a hummed, sung, or played tune, or a lead
instrument). For a full mix it follows the loudest pitched sound.
"""

from dataclasses import dataclass

import numpy as np

from .notes import Note

FRAME = 2048
HOP = 256
FMIN, FMAX = 65.0, 1500.0   # roughly C2 .. F#6


# ---------- melody ----------

def pitch_track(y, sr, threshold=0.15):
    """Return (times, midi_pitch) per frame. Unvoiced frames have pitch NaN."""
    if len(y) < FRAME:
        y = np.pad(y, (0, FRAME - len(y)))
    half = FRAME // 2
    n = 1 + (len(y) - FRAME) // HOP
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    frames = y[idx]

    # Difference function d(tau) via FFT, all frames at once.
    size = 1 << int(np.ceil(np.log2(FRAME + half)))
    a = np.fft.rfft(frames, size)
    b = np.fft.rfft(frames[:, :half], size)
    corr = np.fft.irfft(a * np.conj(b), size)[:, :half]
    sq = np.cumsum(frames ** 2, axis=1)
    sq = np.concatenate([np.zeros((n, 1)), sq], axis=1)
    e0 = sq[:, half:half + 1]                                   # energy of x[0:half]
    etau = sq[:, half:2 * half] - sq[:, 0:half]                 # energy of x[tau:tau+half]
    d = e0 + etau - 2 * corr
    d[:, 0] = 0

    # Cumulative mean normalised difference.
    cum = np.cumsum(d[:, 1:], axis=1)
    taus = np.arange(1, half)
    cmnd = np.ones_like(d)
    cmnd[:, 1:] = d[:, 1:] * taus / np.maximum(cum, 1e-12)

    tmin, tmax = int(sr / FMAX), min(int(sr / FMIN), half - 1)
    region = cmnd[:, tmin:tmax]
    below = region < threshold
    has = below.any(axis=1)
    first = np.argmax(below, axis=1)

    pitches = np.full(n, np.nan)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    loud = rms > max(0.01, 0.05 * np.percentile(rms, 95))
    for i in np.nonzero(has & loud)[0]:
        t = first[i]
        while t + 1 < region.shape[1] and region[i, t + 1] < region[i, t]:
            t += 1  # walk down to the local minimum
        tau = t + tmin
        if 1 <= tau < half - 1:  # parabolic interpolation for accuracy
            s0, s1, s2 = cmnd[i, tau - 1], cmnd[i, tau], cmnd[i, tau + 1]
            den = s0 - 2 * s1 + s2
            tau = tau + (0.5 * (s0 - s2) / den if den else 0)
        f0 = sr / tau
        pitches[i] = 69 + 12 * np.log2(f0 / 440.0)
    times = (np.arange(n) * HOP + half) / sr
    return times, pitches


def extract_melody(y, sr, min_note=0.07, mode="auto"):
    """Turn audio into a list of notes.

    mode "solo" follows a single melody line (YIN); "mix" picks the lead melody
    out of a full arrangement (harmonic salience); "auto" decides by listening.
    """
    times, pitch = pitch_track(y, sr)
    if mode == "mix" or (mode == "auto" and _is_full_mix(y, pitch)):
        times, pitch = salience_track(y, sr)
    # Onset times converted to pitch-frame numbers (pitch frames are centred FRAME/2 later).
    onset_times = detect_onsets(y, sr)[0]
    onsets = {int(round((t * sr - FRAME // 2) / HOP)) + k for t in onset_times for k in (-1, 0, 1)}
    # Smooth small wobbles (vibrato, detector jitter) with a median filter.
    rounded = np.where(np.isnan(pitch), -1, np.round(_median(pitch, 5))).astype(int)
    frame_dt = HOP / sr
    notes, fresh = [], []          # fresh[k]: note k began with a new attack
    cur, start, start_fresh = -1, 0, True
    for i, p in enumerate(list(rounded) + [-1]):
        # A fresh attack on the same pitch (a repeated note) also starts a new note.
        repeated = p == cur and p >= 0 and i in onsets and i - start > 3
        if p != cur or repeated:
            if cur >= 0 and (i - start) * frame_dt >= min_note:
                notes.append(Note(int(cur), float(times[start]), float((i - start) * frame_dt)))
                fresh.append(start_fresh)
            start_fresh = repeated or i in onsets
            cur, start = p, i
    return _merge_glitches(notes, fresh)


def _frame_rms(y, n):
    yy = np.pad(y, (0, FRAME))
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    return np.sqrt(np.mean(yy[idx] ** 2, axis=1))


def _is_full_mix(y, pitch):
    """A solo line is clearly pitched almost everywhere it is loud; a band mix is not."""
    rms = _frame_rms(y, len(pitch))
    loud = rms > 0.1 * np.percentile(rms, 95)
    return loud.any() and np.mean(~np.isnan(pitch[loud])) < 0.6


# ---------- melody in a full mix ----------

MIX_LOW, MIX_HIGH = 52, 96          # lead melodies usually sit between E3 and C7
BINS_PER_SEMITONE = 3


def salience_track(y, sr, n_fft=4096, harmonics=8):
    """Follow the lead melody through a full mix.

    For every short slice of sound we find the spectral peaks, then score each
    possible pitch by how many of its harmonics are present (harmonic summation).
    A pitch only counts if its own fundamental is there, which stops the
    tracker from latching onto an octave below. A smoothness search (Viterbi)
    then picks the most likely melody path, preferring small steps.
    """
    half = FRAME // 2
    n = 1 + (max(len(y), FRAME) - FRAME) // HOP
    pad = n_fft // 2
    yy = np.pad(y, (pad, pad + n_fft))
    window = np.hanning(n_fft)
    grid = np.arange(MIX_LOW * BINS_PER_SEMITONE, MIX_HIGH * BINS_PER_SEMITONE + 1) / BINS_PER_SEMITONE
    sal = np.zeros((n, len(grid)))
    for i in range(n):
        centre = i * HOP + half + pad
        spec = np.abs(np.fft.rfft(yy[centre - n_fft // 2: centre + n_fft // 2] * window))
        peaks = np.nonzero((spec[1:-1] > spec[:-2]) & (spec[1:-1] >= spec[2:]))[0] + 1
        if len(peaks) == 0:
            continue
        peaks = peaks[np.argsort(spec[peaks])[-40:]]
        peaks = peaks[spec[peaks] > spec[peaks].max() * 0.01]       # within 40 dB of the loudest
        a, b, c = spec[peaks - 1], spec[peaks], spec[peaks + 1]
        den = a - 2 * b + c
        offs = np.where(den != 0, 0.5 * (a - c) / np.where(den == 0, 1, den), 0)
        freqs = (peaks + offs) * sr / n_fft
        mags = np.sqrt(b)
        midi = 69 + 12 * np.log2(np.maximum(freqs, 1) / 440)
        has_fund = np.zeros(len(grid), bool)
        for h in range(1, harmonics + 1):
            cand = midi - 12 * np.log2(h)
            dist = np.abs(cand[:, None] - grid[None, :])               # peaks x grid
            close = dist < 0.5
            w = np.cos(dist * np.pi) ** 2 * close
            sal[i] += (mags[:, None] * w * 0.8 ** (h - 1)).max(axis=0)
            if h == 1:
                has_fund = close.any(axis=0)
        sal[i] *= has_fund
    # Melodies are usually the highest clear voice: a gentle lean towards higher pitches.
    sal *= 1 + 0.01 * (grid - MIX_LOW)

    # Viterbi: best path through the salience, with a cost for big jumps.
    log_sal = np.log(sal + 1e-3 * (sal.max() + 1e-9))
    steps = np.arange(-12 * BINS_PER_SEMITONE, 12 * BINS_PER_SEMITONE + 1)
    jump_cost = -0.15 * np.abs(steps) / BINS_PER_SEMITONE
    reach = 12 * BINS_PER_SEMITONE
    here = np.arange(len(grid))
    # Row g lists every pitch we could have come from (g - step), so the whole search is one numpy step per frame.
    source = here[:, None] - steps[None, :] + reach
    rows = here
    score = log_sal[0].copy()
    back = np.zeros((n, len(grid)), dtype=np.int32)
    padded = np.full(len(grid) + 2 * reach, -np.inf)
    for i in range(1, n):
        padded[reach: reach + len(grid)] = score
        cand = padded[source] + jump_cost[None, :]
        pick = cand.argmax(axis=1)
        score = cand[rows, pick] + log_sal[i]
        back[i] = here - steps[pick]
    path = np.zeros(n, dtype=np.int32)
    path[-1] = int(np.argmax(score))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]

    pitch = grid[path].astype(float)
    chosen = sal[np.arange(n), path]
    voiced = chosen > 0.25 * np.median(sal.max(axis=1)[sal.max(axis=1) > 0]) if sal.any() else np.zeros(n, bool)
    pitch[~voiced] = np.nan
    times = (np.arange(n) * HOP + half) / sr
    return times, pitch


def _median(x, k):
    out = x.copy()
    h = k // 2
    for i in range(len(x)):
        w = x[max(0, i - h): i + h + 1]
        w = w[~np.isnan(w)]
        if not np.isnan(x[i]) and len(w):
            out[i] = np.median(w)
    return out


def _merge_glitches(notes, fresh):
    """Re-join a note that a short detector blip cut in two (no new attack between)."""
    out = []
    for n, f in zip(notes, fresh):
        if out and not f and n.pitch == out[-1].pitch and n.start - (out[-1].start + out[-1].duration) < 0.1:
            out[-1].duration = n.start + n.duration - out[-1].start
        else:
            out.append(n)
    return out


# ---------- rhythm ----------

@dataclass
class Rhythm:
    tempo: float          # beats per minute
    onsets: np.ndarray    # onset times in seconds
    pattern: np.ndarray   # 16 steps per bar: how often a hit lands on each step (0..1)


def onset_envelope(y, sr, n_fft=1024, hop=HOP):
    if len(y) < n_fft:
        y = np.pad(y, (0, n_fft - len(y)))
    n = 1 + (len(y) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(y[idx] * np.hanning(n_fft), axis=1))
    # Remove the steady background (hiss, hum) in each frequency band first,
    # so only real attacks stand out.
    spec = np.maximum(0, spec - 2 * np.median(spec, axis=0))
    logspec = np.log1p(100 * spec)
    flux = np.maximum(0, np.diff(logspec, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    if flux.max() > 0:
        flux = flux / flux.max()
    return flux


def detect_onsets(y, sr):
    env = onset_envelope(y, sr)
    if len(env) < 3:
        return np.array([]), env
    w = 8
    local_mean = np.convolve(env, np.ones(2 * w + 1) / (2 * w + 1), mode="same")
    peaks = (env[1:-1] > env[:-2]) & (env[1:-1] >= env[2:]) & (env[1:-1] > local_mean[1:-1] + 0.1) & (env[1:-1] > 0.3)
    frames = np.nonzero(peaks)[0] + 1
    keep, last = [], -10
    for f in frames:  # at least ~50 ms between onsets
        if f - last >= int(0.05 * sr / HOP):
            keep.append(f)
            last = f
    # Report the centre of the analysis window, which is close to the real attack time.
    return (np.array(keep) * HOP + 512) / sr, env


def estimate_tempo(env, sr, lo=60, hi=180):
    if len(env) < 8 or not env.any():
        return 120.0
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    fps = sr / HOP
    lags = np.arange(len(ac))
    bpm = np.where(lags > 0, 60 * fps / np.maximum(lags, 1), 0)
    mask = (bpm >= lo) & (bpm <= hi)
    if not mask.any():
        return 120.0
    # Gentle preference for tempos near 120 BPM, as most music sits there.
    weight = np.exp(-0.5 * (np.log2(np.maximum(bpm, 1) / 120) / 0.9) ** 2)
    best = np.argmax(np.where(mask, ac * weight, -np.inf))
    return float(bpm[best])


def extract_rhythm(y, sr):
    onsets, env = detect_onsets(y, sr)
    tempo = estimate_tempo(env, sr)
    return Rhythm(tempo, onsets, rhythm_pattern(onsets, tempo))


def rhythm_pattern(onsets, tempo, steps=16):
    """Fold onsets into one 4/4 bar of 16 steps, starting at the first onset."""
    pattern = np.zeros(steps)
    if len(onsets) == 0:
        return pattern
    step = 60.0 / tempo / 4
    pos = np.round((np.asarray(onsets) - onsets[0]) / step).astype(int) % steps
    np.add.at(pattern, pos, 1)
    return pattern / pattern.max()


def analyze_file(path):
    """Return (notes, rhythm) for an audio file."""
    from .audio import load
    y, sr = load(path)
    return extract_melody(y, sr), extract_rhythm(y, sr)
