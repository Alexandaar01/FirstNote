"""Voice tools: pitch correction (auto-tune), harmonizer, robot voice and vocoder. Original maths, numpy only.

How pitch correction works, in plain words:
1. Listen: follow the voice's pitch every 6 milliseconds (the YIN method) and note where it is silent or noisy ("unvoiced").
2. Decide: split the pitch into the slow part (the note you aimed at) and the fast part (vibrato). Find the nearest note
   in the chosen key and scale, and move toward it at the chosen retune speed.
3. Move the pitch with PSOLA: the voice is cut into one-pitch-period grains and laid back down closer together or farther
   apart. Because each grain keeps its own shape, the vowel (the formants) stays the same, so the voice does not turn into a
   chipmunk or a giant. Breaths and consonants (unvoiced parts) are left exactly as recorded.
Honest limits: it works on one voice (or one instrument) at a time, best on clean recordings. Very noisy recordings, whispers
and fast, wide pitch jumps can sound rough. It is simple code, not a copy of any commercial tuner.
"""

import numpy as np


SR = 22050
FRAME = 1024
HOP = 128
FMIN, FMAX = 70.0, 900.0
NOTE_NAMES = [f"{n}{o}" for o in range(-1, 10) for n in ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")][:128]
SCALE_NAMES = ["Major", "Minor", "Chromatic", "Major pentatonic", "Minor pentatonic", "Blues", "Dorian", "Mixolydian", "Harmonic minor"]
SCALE_NOTES = {
    "Major": [0, 2, 4, 5, 7, 9, 11], "Minor": [0, 2, 3, 5, 7, 8, 10], "Chromatic": list(range(12)),
    "Major pentatonic": [0, 2, 4, 7, 9], "Minor pentatonic": [0, 3, 5, 7, 10], "Blues": [0, 3, 5, 6, 7, 10],
    "Dorian": [0, 2, 3, 5, 7, 9, 10], "Mixolydian": [0, 2, 4, 5, 7, 9, 10], "Harmonic minor": [0, 2, 3, 5, 7, 8, 11],
}
KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


# ---------------------------------------------------------------- 1. listen

def track_f0(y, sr=SR, thr=0.22):
    """Pitch of every frame in Hz (NaN where the sound is silent or not pitched). Returns (times, f0, hop_seconds)."""
    y = np.asarray(y, np.float64)
    if len(y) < FRAME:
        y = np.pad(y, (0, FRAME - len(y)))
    half = FRAME // 2
    n = 1 + (len(y) - FRAME) // HOP
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    frames = y[idx]
    size = 1 << int(np.ceil(np.log2(FRAME + half)))
    a = np.fft.rfft(frames, size)
    b = np.fft.rfft(frames[:, :half], size)
    corr = np.fft.irfft(a * np.conj(b), size)[:, :half]
    sq = np.concatenate([np.zeros((n, 1)), np.cumsum(frames ** 2, axis=1)], axis=1)
    d = sq[:, half:half + 1] + (sq[:, half:2 * half] - sq[:, 0:half]) - 2 * corr
    d[:, 0] = 0
    cum = np.cumsum(d[:, 1:], axis=1)
    taus = np.arange(1, half)
    cmnd = np.ones_like(d)
    cmnd[:, 1:] = d[:, 1:] * taus / np.maximum(cum, 1e-12)
    tmin, tmax = int(sr / FMAX), min(int(sr / FMIN), half - 2)
    region = cmnd[:, tmin:tmax]
    below = region < thr
    has = below.any(axis=1)
    first = np.argmax(below, axis=1)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    loud = rms > max(0.004, 0.03 * np.percentile(rms, 95))
    f0 = np.full(n, np.nan)
    for i in np.nonzero(has & loud)[0]:
        t = first[i]
        while t + 1 < region.shape[1] and region[i, t + 1] < region[i, t]:
            t += 1
        tau = t + tmin
        if 1 <= tau < half - 1:
            s0, s1, s2 = cmnd[i, tau - 1], cmnd[i, tau], cmnd[i, tau + 1]
            den = s0 - 2 * s1 + s2
            tau = tau + (0.5 * (s0 - s2) / den if den else 0)
        f0[i] = sr / tau
    f0 = _despike(f0)
    times = (np.arange(n) * HOP + half) / sr
    return times, f0, HOP / sr


def _despike(f0):
    """Drop frames whose pitch is far from the frames around them (a stray octave jump or a glitch at the start of a note)."""
    out = f0.copy()
    n = len(f0)
    midi = 69 + 12 * np.log2(np.where(np.isnan(f0), 440.0, f0) / 440.0)
    for i in range(n):
        if np.isnan(f0[i]):
            continue
        near = [midi[k] for k in range(max(0, i - 3), min(n, i + 4)) if k != i and not np.isnan(f0[k])]
        if len(near) < 2 or abs(midi[i] - float(np.median(near))) > 2.0:
            out[i] = np.nan
    return out


def runs(voiced, min_len=6):
    """(start, end) frame pairs of unbroken voiced stretches (short gaps of up to 3 frames are bridged)."""
    v = voiced.copy()
    n = len(v)
    i = 0
    while i < n:                                   # stray one-to-three-frame blips (the start of a note) are not pitch
        if v[i]:
            j = i
            while j < n and v[j]:
                j += 1
            if j - i < 4:
                v[i:j] = False
            i = j
        else:
            i += 1
    i = 0
    while i < n:                                   # bridge small gaps
        if not v[i]:
            j = i
            while j < n and not v[j]:
                j += 1
            if 0 < i and j < n and j - i <= 3:
                v[i:j] = True
            i = j
        else:
            i += 1
    out, i = [], 0
    while i < n:
        if v[i]:
            j = i
            while j < n and v[j]:
                j += 1
            if j - i >= min_len:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


# ---------------------------------------------------------------- 2. decide

def _smooth(x, width):
    if width <= 1 or len(x) < 3:
        return x.copy()
    k = np.ones(width) / width
    pad = width // 2
    xp = np.concatenate([np.full(pad, x[0]), x, np.full(width - 1 - pad, x[-1])])
    return np.convolve(xp, k, mode="valid")


def _nearest_in_scale(center, allowed, prev):
    """The scale note nearest `center` (in MIDI numbers). `prev` is the note chosen last frame: it is kept until the voice is
    clearly nearer another note, so a pitch hovering between two notes does not flutter."""
    base = int(np.floor(center))
    best, best_d = None, 99.0
    for cand in range(base - 3, base + 5):
        if cand % 12 in allowed:
            d = abs(center - cand)
            if d < best_d:
                best, best_d = cand, d
    if best is None:
        return center, prev
    if prev is not None and prev % 12 in allowed and abs(center - prev) < best_d + 0.18:
        return prev, prev
    return best, best


def tuning_curve(f0, hop, key=0, scale="Major", amount=1.0, speed_ms=30.0, humanize=0.0, vibrato=1.0, low=36, high=96, fixed_note=None, sr=SR):
    """For every frame: the wanted pitch in MIDI numbers (NaN where the frame is not voiced) and the original pitch.
    Returns (midi_in, midi_out). `fixed_note` pins every note to one pitch (robot voice)."""
    allowed = set((key + s) % 12 for s in SCALE_NOTES.get(scale, SCALE_NOTES["Major"]))
    midi_in = np.full(len(f0), np.nan)
    ok = ~np.isnan(f0)
    midi_in[ok] = 69 + 12 * np.log2(f0[ok] / 440.0)
    midi_out = midi_in.copy()
    amount = float(np.clip(amount, 0, 1))
    tau = max(speed_ms, 0.0) / 1000.0
    alpha = 1.0 if tau <= 1e-4 else 1.0 - np.exp(-hop / tau)
    inside = np.zeros(len(f0), bool)
    for a, b in runs(ok):
        inside[a:b] = True
    midi_in[~inside] = np.nan                       # stray blips that are not real pitch are forgotten
    midi_out[~inside] = np.nan
    for a, b in runs(ok):
        seg = midi_in[a:b].copy()
        bad = np.isnan(seg)
        if bad.any():                                  # bridged gaps: hold the last pitch
            idx = np.where(~bad, np.arange(len(seg)), 0)
            np.maximum.accumulate(idx, out=idx)
            seg = seg[idx]
        center = _smooth(seg, max(3, int(round(0.16 / hop))))      # the slow part: the note aimed at
        vib = seg - center                                           # the fast part: vibrato and wobble
        held, prev = [], None
        for c in center:
            if fixed_note is not None:
                note = float(fixed_note)
            else:
                note, prev = _nearest_in_scale(c, allowed, prev)
                if note < low or note > high:
                    note = c                                          # outside the range: leave as sung
            held.append(note)
        held = np.array(held)
        moved = np.empty_like(center)
        cur = center[0] if alpha < 1.0 else held[0]
        for i in range(len(center)):                                # glide toward the wanted note at the retune speed
            cur = cur + alpha * (held[i] - cur)
            moved[i] = cur
        out = center + amount * (moved - center)
        out = out + humanize * 0.35 * (center - held) * amount      # keep a little natural drift
        out = out + vibrato * vib
        midi_out[a:b] = np.where(bad, np.nan, out)
    return midi_in, midi_out


# ---------------------------------------------------------------- 3. move the pitch (PSOLA)

def _period_at(f0_samples, i):
    return max(20.0, min(float(f0_samples[i]), 800.0))


def _marks(y, start, end, period):
    """Pitch marks: one near every waveform peak between start and end. `period(i)` gives the period in samples at i."""
    marks = []
    p0 = _period_at(period, start)
    lo, hi = int(start), int(min(end, start + p0))
    if hi <= lo:
        return marks
    pos = lo + int(np.argmax(y[lo:hi]))
    marks.append(pos)
    while True:
        p = _period_at(period, min(pos, end - 1))
        guess = pos + p
        if guess >= end - p * 0.5:
            break
        a, b = int(guess - 0.2 * p), int(guess + 0.2 * p) + 1
        a, b = max(a, pos + 2), min(b, len(y))
        if b <= a:
            break
        pos = a + int(np.argmax(y[a:b]))
        marks.append(pos)
    return marks


def shift(y, f0, hop, midi_in, midi_out, sr=SR, extra=None):
    """Move the pitch of every voiced stretch from `midi_in` to `midi_out` (per frame). Everything else is left as is.
    Returns a new array of the same length."""
    y = np.asarray(y, np.float64)
    n = len(y)
    out = y.copy()
    ok = ~np.isnan(f0)
    frame_t = (np.arange(len(f0)) * HOP + FRAME // 2)
    for a, b in runs(ok):
        diff = midi_out[a:b] - midi_in[a:b]
        diff = np.where(np.isnan(diff), 0.0, diff)
        if np.max(np.abs(diff)) < 0.02:
            continue
        s0 = int(max(frame_t[a] - HOP, 0))
        s1 = int(min(frame_t[b - 1] + HOP, n))
        if s1 - s0 < 400:
            continue
        # period (samples) and ratio (new pitch / old pitch) at every sample of this stretch
        t = np.arange(s0, s1)
        ff = np.interp(t, frame_t[a:b], np.where(ok[a:b], f0[a:b], np.nan_to_num(np.nanmean(f0[a:b]))))
        rat = 2.0 ** (np.interp(t, frame_t[a:b], diff) / 12.0)
        period = np.zeros(n)
        ratio = np.ones(n)
        period[s0:s1] = sr / ff
        ratio[s0:s1] = rat
        seg = _psola(y, period, ratio, s0, s1)
        # blend in and out over 8 ms so the join with the untouched sound is not heard
        fade = max(8, int(0.008 * sr))
        w = np.ones(s1 - s0)
        f = min(fade, (s1 - s0) // 2)
        w[:f] = np.linspace(0, 1, f)
        w[-f:] = np.linspace(1, 0, f)
        out[s0:s1] = (1 - w) * y[s0:s1] + w * seg[s0:s1]
    return out


def _psola(y, period, ratio, s0, s1):
    marks = _marks(y, s0, s1, period)
    n = len(y)
    res = np.zeros(n)
    wsum = np.zeros(n)
    if len(marks) < 3:
        return y
    marks = np.array(marks)
    t = float(marks[0])
    while t < s1:
        i = int(min(max(t, s0), s1 - 1))
        r = float(ratio[i])
        k = int(np.argmin(np.abs(marks - t)))
        m = int(marks[k])
        p = int(max(24, min(period[m] if period[m] > 0 else period[i], 800)))
        half = p
        a, b = m - half, m + half
        ta = int(round(t)) - half
        g = y[max(a, 0):min(b, n)]
        if len(g) == 2 * half and ta >= 0 and ta + 2 * half <= n:
            win = np.hanning(2 * half + 2)[1:-1]
            res[ta:ta + 2 * half] += g * win
            wsum[ta:ta + 2 * half] += win
        t += period[i] / max(r, 0.25)
    good = wsum > 1e-3
    res[good] /= wsum[good]
    res[~good] = y[~good]
    return res


# ---------------------------------------------------------------- the effects (called from rack.py)

def autotune(y, p, ctx):
    sr = ctx["sr"]
    times, f0, hop = track_f0(y, sr)
    if np.all(np.isnan(f0)):
        return y
    mi, mo = tuning_curve(f0, hop, key=int(p["key"]), scale=SCALE_NAMES[int(p["scale"]) % len(SCALE_NAMES)], amount=p["amount"],
                          speed_ms=p["speed"], humanize=p["humanize"], vibrato=p["vibrato"], low=p["low"], high=p["high"], sr=sr)
    return shift(y, f0, hop, mi, mo, sr)


def _scale_target(center, key, scale, steps):
    ladder = [k for k in range(0, 128) if (k - key) % 12 in SCALE_NOTES[scale]]
    arr = np.array(ladder)
    near = int(np.argmin(np.abs(arr - center)))
    return float(arr[int(np.clip(near + steps, 0, len(arr) - 1))])


def harmonize(y, p, ctx):
    sr = ctx["sr"]
    times, f0, hop = track_f0(y, sr)
    if np.all(np.isnan(f0)):
        return y
    scale = SCALE_NAMES[int(p["scale"]) % len(SCALE_NAMES)]
    mi, _ = tuning_curve(f0, hop, key=int(p["key"]), scale="Chromatic", amount=0, vibrato=1.0, sr=sr)
    wet = np.zeros(len(y))
    for steps, level, detune in ((p["voice1"], p["level1"], p["spread"]), (p["voice2"], p["level2"], -p["spread"])):
        if level <= 0.001:
            continue
        mo = mi.copy()
        ok = ~np.isnan(mi)
        for a, b in runs(ok):
            c = _smooth(np.where(np.isnan(mi[a:b]), np.nanmean(mi[a:b]), mi[a:b]), max(3, int(round(0.16 / hop))))
            tgt = np.array([_scale_target(v, int(p["key"]), scale, int(steps)) for v in c])
            mo[a:b] = mi[a:b] + (tgt - c) + detune / 100.0
        voice = shift(y, f0, hop, mi, mo, sr)
        voiced = np.zeros(len(y))
        ft = np.arange(len(f0)) * HOP + FRAME // 2
        mask = np.interp(np.arange(len(y)), ft, ok.astype(float))
        voiced = voice * np.clip(mask * 1.5, 0, 1)            # the harmony only sings where the voice does
        wet += level * voiced
    return p["dry"] * y + wet


def robot(y, p, ctx):
    sr = ctx["sr"]
    times, f0, hop = track_f0(y, sr)
    if np.all(np.isnan(f0)):
        return y
    voiced = f0[~np.isnan(f0)]
    flat = float(np.median(69 + 12 * np.log2(voiced / 440.0))) + p["offset"]        # the voice's own middle note, so it works for any voice
    mi, mo = tuning_curve(f0, hop, amount=1.0, speed_ms=0.0, vibrato=0.0, fixed_note=flat, sr=sr)
    wet = shift(y, f0, hop, mi, mo, sr)
    return (1 - p["mix"]) * y + p["mix"] * wet


CHORDS = [[0], [0, 12], [0, 7, 12], [0, 4, 7, 12], [0, 3, 7, 12], [0, 5, 7, 12]]
CHORD_NAMES = ["Single note", "Octaves", "Power chord", "Major chord", "Minor chord", "Suspended"]


def vocoder(y, p, ctx):
    """A channel vocoder: the voice's loudness in each band shapes a synth chord, so the chord seems to speak."""
    sr = ctx["sr"]
    n = len(y)
    if n < 2048:
        return y
    t = np.arange(n) / sr
    carrier = np.zeros(n)
    for semi in CHORDS[int(p["chord"]) % len(CHORDS)]:
        f = 440.0 * 2 ** ((p["note"] + semi - 69) / 12.0)
        for h in range(1, 40):
            if f * h > sr / 2 - 200:
                break
            carrier += np.sin(2 * np.pi * f * h * t) / h           # a bright saw-like tone
        carrier += 0.4 * np.sin(2 * np.pi * f * 1.004 * t)         # a little detune for width
    bands = int(p["bands"])
    edges = np.geomspace(120.0, min(7500.0, sr / 2 - 100), bands + 1)
    size, hop = 1024, 256
    win = np.sqrt(np.hanning(size + 1)[:-1])
    pad = size
    xm = np.concatenate([np.zeros(pad), y, np.zeros(pad + size)])
    xc = np.concatenate([np.zeros(pad), carrier, np.zeros(pad + size)])
    frames = (len(xm) - size) // hop + 1
    idx = np.arange(size)[None, :] + hop * np.arange(frames)[:, None]
    sm = np.fft.rfft(xm[idx] * win, axis=1)
    sc = np.fft.rfft(xc[idx] * win, axis=1)
    freqs = np.fft.rfftfreq(size, 1.0 / sr)
    gain = np.zeros(sm.shape)
    for k in range(bands):
        sel = (freqs >= edges[k]) & (freqs < edges[k + 1])
        if not sel.any():
            continue
        em = np.sqrt((np.abs(sm[:, sel]) ** 2).mean(axis=1))
        ec = np.sqrt((np.abs(sc[:, sel]) ** 2).mean(axis=1)) + 1e-9
        gain[:, sel] = (em / ec)[:, None]
    out_frames = np.fft.irfft(sc * gain, size, axis=1) * win
    out = np.zeros(len(xm) + size)
    per = size // hop
    for j in range(per):
        rows = out_frames[j::per]
        out[j * hop:j * hop + rows.size] += rows.reshape(-1)
    wet = out[pad:pad + n] / (per / 2.0)
    hiss = y - np.convolve(y, np.ones(6) / 6, mode="same")          # consonants (s, t, f) come through as a little of the original
    wet = wet + p["breath"] * hiss * 1.5
    ref = np.sqrt(np.mean(y ** 2)) + 1e-9
    wet *= ref / (np.sqrt(np.mean(wet ** 2)) + 1e-9)
    return (1 - p["mix"]) * y + p["mix"] * wet


# ---------------------------------------------------------------- finding the key of a recording

_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])      # how much each note of a major key is used (Krumhansl)
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def detect_key(y, sr=SR):
    """Guess the key of a melody or vocal. Returns (key 0-11, scale 0 = major / 1 = minor, how sure 0-1), or None when there is no pitch.
    A song in C major and one in A minor use the same notes, so the guess can land on the relative key: check it by ear."""
    _t, f0, _h = track_f0(y, sr)
    ok = ~np.isnan(f0)
    if ok.sum() < 20:
        return None
    midi = np.round(69 + 12 * np.log2(f0[ok] / 440.0)).astype(int) % 12
    hist = np.bincount(midi, minlength=12).astype(float)
    best, second = (-2.0, 0, 0), -2.0
    for mode, profile in ((0, _MAJOR), (1, _MINOR)):
        for key in range(12):
            r = float(np.corrcoef(hist, np.roll(profile, key))[0, 1])
            if r > best[0]:
                best, second = (r, key, mode), best[0]
            elif r > second:
                second = r
    return best[1], best[2], float(np.clip((best[0] - second) * 4 + 0.3, 0, 1))


def graph_data(y, p, sr=SR, seconds=20.0):
    """What the pitch graph shows: times, the pitch as sung and the pitch after correction (MIDI numbers, NaN where not pitched)."""
    y = np.asarray(y, np.float64)[:int(seconds * sr)]
    times, f0, hop = track_f0(y, sr)
    mi, mo = tuning_curve(f0, hop, key=int(p["key"]), scale=SCALE_NAMES[int(p["scale"]) % len(SCALE_NAMES)], amount=p["amount"],
                          speed_ms=p["speed"], humanize=p["humanize"], vibrato=p["vibrato"], low=p["low"], high=p["high"], sr=sr)
    return times, mi, mo
