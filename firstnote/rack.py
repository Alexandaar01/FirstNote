"""The plugin rack: a chain of tunable effects on a track (or on the whole song).

Every effect here is original maths on the samples (numpy only). An effect has a name, a group, a list of knobs
(`PARAMS`), a few presets, and one function that takes samples and returns samples (reverb and echo make the sound
a little longer, because their tails ring on).

A rack is a plain list that is saved inside the song:  [{"type": "eq", "on": true, "p": {"low": 3.0}}, ...]
Effects run from the first to the last. "on": false bypasses an effect.
"""

from functools import lru_cache

import numpy as np

SR = 22050
MAX_SLOTS = 10
BLOCK = 64            # level followers look at the sound in blocks of this many samples (fast, and plenty exact)


class Param:
    def __init__(self, key, name, lo, hi, default, fmt="{:.0f}", whole=False, names=None):
        self.key, self.name, self.lo, self.hi, self.default, self.fmt, self.whole, self.names = key, name, lo, hi, default, fmt, whole, names

    def clamp(self, v):
        try:
            v = min(self.hi, max(self.lo, float(v)))
        except (TypeError, ValueError):
            v = self.default
        return int(round(v)) if self.whole else v

    def show(self, v):
        if self.names:
            return self.names[int(round(v)) % len(self.names)]
        return self.fmt.format(v)


def P(key, name, lo, hi, default, fmt="{:.0f}", whole=False, names=None):
    return Param(key, name, lo, hi, default, fmt, whole, names)


def db(x):
    return 10.0 ** (np.asarray(x, dtype=np.float64) / 20.0)


# ---------------------------------------------------------------- tools shared by the effects

def stft_filter(y, response, n=1024, hop=256, sr=SR, with_spectrum=False):
    """Change a sound frame by frame in the frequency domain. `response(freqs, times)` gives a (frames, bins) array to multiply by.

    With with_spectrum=True it is called as response(freqs, times, spectrum), so a filter can look at the sound itself (noise reduction)."""
    y = np.asarray(y, np.float64)
    if len(y) < 8:
        return y
    win = np.sqrt(np.hanning(n + 1)[:-1])
    pad = n
    x = np.concatenate([np.zeros(pad), y, np.zeros(pad + n)])
    frames = (len(x) - n) // hop + 1
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.fft.rfft(x[idx] * win, axis=1)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    times = (hop * np.arange(frames) + n / 2 - pad) / sr
    spec = spec * (response(freqs, times, spec) if with_spectrum else response(freqs, times))
    out_frames = np.fft.irfft(spec, n, axis=1) * win
    out = np.zeros(len(x) + n)
    per = n // hop
    for j in range(per):
        rows = out_frames[j::per]
        out[j * hop:j * hop + rows.size] += rows.reshape(-1)
    return out[pad:pad + len(y)] / (per / 2.0)


def follow(y, attack, release, sr=SR, rms=False):
    """A level follower: one reading per block of samples, rising with `attack` seconds and falling with `release` seconds."""
    nb = max(1, len(y) // BLOCK)
    seg = np.abs(y[:nb * BLOCK]).reshape(nb, BLOCK)
    m = np.sqrt((seg ** 2).mean(axis=1)) if rms else seg.max(axis=1)
    a = np.exp(-BLOCK / sr / max(attack, 1e-4))
    r = np.exp(-BLOCK / sr / max(release, 1e-4))
    env = np.empty(nb)
    e = 0.0
    for i in range(nb):
        v = m[i]
        e = a * e + (1 - a) * v if v > e else r * e + (1 - r) * v
        env[i] = e
    return env


def to_samples(block_values, n):
    """Stretch one-value-per-block data to one value per sample (smoothly)."""
    centers = np.arange(len(block_values)) * BLOCK + BLOCK / 2
    return np.interp(np.arange(n), centers, block_values)


def lowpass(y, cutoff, sr=SR):
    spec = np.fft.rfft(y)
    f = np.fft.rfftfreq(len(y), 1.0 / sr)
    return np.fft.irfft(spec / np.sqrt(1 + (f / max(cutoff, 20.0)) ** 4), len(y))


def highpass(y, cutoff, sr=SR):
    spec = np.fft.rfft(y)
    f = np.fft.rfftfreq(len(y), 1.0 / sr)
    r = (f / max(cutoff, 20.0)) ** 2
    return np.fft.irfft(spec * r / np.sqrt(1 + r ** 2), len(y))


def modulated_delay(y, delay_samples):
    """Read the sound late by a changing number of samples (chorus, vibrato, tape wobble)."""
    n = len(y)
    return np.interp(np.arange(n) - delay_samples, np.arange(n), y, left=0.0)


def lfo(t, rate, shape=0):
    s = np.sin(2 * np.pi * rate * t)
    if shape == 1:
        return np.clip(4 * s, -1, 1)                       # squarish
    if shape == 2:
        return 2 / np.pi * np.arcsin(s)                    # triangle
    return s


# ---------------------------------------------------------------- the effects (each: samples, settings, context -> samples)

def fx_gain(y, p, ctx):
    return y * float(db(p["level"]))


def fx_eq(y, p, ctx):
    sr = ctx["sr"]
    f = np.maximum(np.fft.rfftfreq(len(y), 1.0 / sr), 1.0)
    lo = p["low"] / (1 + (f / p["low_freq"]) ** 4)
    hi = p["high"] * (f / p["high_freq"]) ** 4 / (1 + (f / p["high_freq"]) ** 4)
    total = lo + hi
    for g, fc, q in ((p["mid1"], p["mid1_freq"], p["mid1_q"]), (p["mid2"], p["mid2_freq"], p["mid2_q"])):
        total = total + g * np.exp(-0.5 * (np.log(f / fc) / (0.55 / q)) ** 2)
    return np.fft.irfft(np.fft.rfft(y) * db(total), len(y))


def fx_compressor(y, p, ctx):
    env = follow(y, p["attack"] / 1000, p["release"] / 1000, ctx["sr"])
    level = 20 * np.log10(env + 1e-9)
    reduction = -np.maximum(0.0, level - p["threshold"]) * (1 - 1 / p["ratio"])
    gain = to_samples(db(reduction + p["makeup"]), len(y))
    return (1 - p["mix"]) * y + p["mix"] * y * gain


def fx_limiter(y, p, ctx):
    y = y * float(db(p["gain"]))
    ceiling = float(db(p["ceiling"]))
    nb = max(1, len(y) // BLOCK)
    peak = np.abs(y[:nb * BLOCK]).reshape(nb, BLOCK).max(axis=1)
    want = np.minimum(1.0, ceiling / (peak + 1e-9))
    want = np.minimum(want, np.minimum(np.roll(want, 1), np.roll(want, -1)))         # look one block ahead and behind
    r = np.exp(-BLOCK / ctx["sr"] / max(p["release"] / 1000, 1e-4))
    g = np.empty(nb)
    last = 1.0
    for i in range(nb):
        last = min(want[i], r * last + (1 - r))
        g[i] = last
    out = y * to_samples(g, len(y))
    return np.clip(out, -ceiling, ceiling)


def fx_gate(y, p, ctx):
    env = follow(y, 0.002, 0.03, ctx["sr"])
    open_now = (20 * np.log10(env + 1e-9) > p["threshold"]).astype(float)
    floor = float(db(p["range"]))
    target = floor + (1 - floor) * open_now
    a = np.exp(-BLOCK / ctx["sr"] / max(p["attack"] / 1000, 1e-4))
    r = np.exp(-BLOCK / ctx["sr"] / max(p["release"] / 1000, 1e-4))
    g = np.empty(len(target))
    last = floor
    for i, t in enumerate(target):
        last = a * last + (1 - a) * t if t > last else r * last + (1 - r) * t
        g[i] = last
    return y * to_samples(g, len(y))


def fx_deesser(y, p, ctx):
    band = highpass(y, p["freq"], ctx["sr"])
    rest = y - band
    env = follow(band, 0.001, 0.04, ctx["sr"])
    over = np.maximum(0.0, 20 * np.log10(env + 1e-9) - p["threshold"])
    gain = to_samples(db(-over * p["amount"]), len(y))
    return rest + band * gain


@lru_cache(maxsize=24)
def _reverb_ir(kind, size, damp, sr):
    rng = np.random.RandomState(4321 + kind)
    seconds = (0.3 + 1.1 * size, 1.4 + 3.0 * size, 0.8 + 2.2 * size, 0.6 + 1.6 * size)[kind]
    n = int(seconds * sr)
    t = np.arange(n) / sr
    noise = rng.randn(n)
    smooth = np.convolve(noise, np.ones(8) / 8, "same")
    dark = np.clip(1 - np.exp(-t * (0.5 + 5 * damp) / max(seconds * 0.4, 0.1)), 0, 1)       # high frequencies fade first
    body = (1 - dark) * noise * (1.0 if kind == 2 else 0.6) + dark * smooth * 0.9
    ir = body * np.exp(-6.9 * t / seconds)
    if kind in (0, 1):                                  # room and hall: a few early echoes from the walls
        for k in range(10 if kind == 0 else 14):
            at = int(rng.uniform(0.004, 0.07 if kind == 0 else 0.11) * sr)
            ir[at] += rng.choice([-1, 1]) * (2.5 - k * 0.15)
    if kind == 3:                                       # spring: little chirps that repeat, like a metal spring
        chirp_t = np.arange(int(0.012 * sr)) / sr
        chirp = np.sin(2 * np.pi * (3200 * chirp_t - 150000 * chirp_t ** 2)) * np.hanning(len(chirp_t))
        for k in range(int(seconds / 0.034)):
            at = int(k * 0.034 * sr)
            seg = (chirp * np.exp(-6.9 * k * 0.034 / seconds))[:max(0, n - at)]
            ir[at:at + len(seg)] += seg * 1.6
    ir[0] = 0.0
    return ir / np.sqrt(np.sum(ir ** 2) + 1e-9)


def fx_reverb(y, p, ctx):
    sr = ctx["sr"]
    ir = _reverb_ir(int(p["kind"]), round(float(p["size"]), 1), round(float(p["damp"]), 1), sr)
    pre = np.zeros(int(p["predelay"] / 1000 * sr))
    ir = np.concatenate([pre, ir])
    n = len(y) + len(ir)
    size = 1 << int(np.ceil(np.log2(n)))
    wet = np.fft.irfft(np.fft.rfft(y, size) * np.fft.rfft(ir, size), size)[:n]
    out = np.zeros(n)
    out[:len(y)] = (1 - 0.5 * p["mix"]) * y
    return out + wet * (0.9 * p["mix"])


def fx_echo(y, p, ctx):
    shift = max(1, int(p["time"] * ctx["step"] * ctx["sr"]))
    extra = min(int(3.0 * ctx["sr"]), shift * 6)
    dry = np.concatenate([np.asarray(y, np.float64), np.zeros(extra)])
    out = dry.copy()
    echo = dry
    gain = 1.0
    smooth = 1 + int(p["tone"] * 6)
    for k in range(1, 14):
        gain *= p["feedback"]
        if gain < 0.02 or shift * k >= len(dry):
            break
        echo = np.concatenate([np.zeros(shift), echo[:-shift]])
        if smooth > 1:
            echo = np.convolve(echo, np.ones(smooth) / smooth, "same")
        out += p["mix"] * gain * echo
    return out


def fx_chorus(y, p, ctx):
    sr = ctx["sr"]
    t = np.arange(len(y)) / sr
    wet = np.zeros(len(y))
    for k, (rate_mult, phase, base) in enumerate(((1.0, 0.0, 0.016), (1.31, 2.1, 0.022))):
        d = (base + 0.006 * p["depth"] * np.sin(2 * np.pi * p["rate"] * rate_mult * t + phase)) * sr
        wet += modulated_delay(y, d) * 0.5
    return (1 - 0.35 * p["mix"]) * y + p["mix"] * 0.9 * wet


def fx_flanger(y, p, ctx):
    g = p["feedback"]

    def response(f, t):
        d = (0.0006 + 0.0035 * p["depth"] * (0.5 + 0.5 * np.sin(2 * np.pi * p["rate"] * t)))[:, None]
        comb = (1 + g * np.exp(-2j * np.pi * f[None, :] * d)) / (1 + g)
        return (1 - p["mix"]) + p["mix"] * comb
    return stft_filter(y, response, sr=ctx["sr"])


def fx_phaser(y, p, ctx):
    sr, stages = ctx["sr"], int(p["stages"])

    def response(f, t):
        centre = 350 * 2 ** (p["depth"] * 3.0 * (0.5 + 0.5 * np.sin(2 * np.pi * p["rate"] * t)))
        k = np.tan(np.pi * np.minimum(centre, sr * 0.45) / sr)
        a = ((k - 1) / (k + 1))[:, None]
        z = np.exp(-2j * np.pi * f[None, :] / sr)
        ap = ((a + z) / (1 + a * z)) ** stages
        return (1 + p["mix"] * ap) / (1 + p["mix"])
    return stft_filter(y, response, sr=sr)


def fx_distortion(y, p, ctx):
    peak = float(np.abs(y).max()) + 1e-9
    x = y / peak
    k = 1 + 14 * p["drive"]
    kind = int(p["kind"])
    if kind == 0:
        z = np.tanh(k * x) / np.tanh(k)
    elif kind == 1:
        z = np.clip(k * x, -1, 1)
    elif kind == 2:
        z = np.sin(np.minimum(k, 8) * x * np.pi / 2)
    else:
        z = np.tanh(k * x + 0.35 * k * x ** 2)
        z = (z - z.mean()) / (np.abs(z - z.mean()).max() + 1e-9)
    z = lowpass(z, 1500 * 8 ** p["tone"], ctx["sr"]) if p["tone"] < 0.98 else z
    z = z * peak * float(db(p["level"]))
    return (1 - p["mix"]) * y + p["mix"] * z


def fx_tape(y, p, ctx):
    sr = ctx["sr"]
    peak = float(np.abs(y).max()) + 1e-9
    k = 1 + 4 * p["drive"]
    z = np.tanh(k * y / peak) / np.tanh(k) * peak
    z = lowpass(z, 9000 - 6500 * p["warmth"], sr) + 0.15 * p["warmth"] * lowpass(z, 180.0, sr)
    if p["wobble"] > 0:
        t = np.arange(len(z)) / sr
        d = p["wobble"] * 0.0006 * sr * (np.sin(2 * np.pi * 0.7 * t) + 0.5 * np.sin(2 * np.pi * 6.3 * t + 1.0))
        z = modulated_delay(z, d + 0.0007 * sr)
    return z


def fx_filter(y, p, ctx):
    q = 0.6 + 11 * p["resonance"] ** 2
    kind = int(p["kind"])

    def response(f, t):
        fc = (p["cutoff"] * 2 ** (p["depth"] * 3.0 * np.sin(2 * np.pi * p["rate"] * t)))[:, None] if p["rate"] > 0 else p["cutoff"] * np.ones((len(t), 1))
        r = np.maximum(f[None, :], 1.0) / np.clip(fc, 30, ctx["sr"] * 0.45)
        den = np.sqrt((1 - r ** 2) ** 2 + (r / q) ** 2)
        shape = (1 / den, r ** 2 / den, (r / q) / den)[kind]
        return (1 - p["mix"]) + p["mix"] * np.minimum(shape, 6.0)
    return stft_filter(y, response, sr=ctx["sr"])


def fx_tremolo(y, p, ctx):
    t = np.arange(len(y)) / ctx["sr"]
    return y * (1 - p["depth"] * 0.5 * (1 - lfo(t, p["rate"], int(p["shape"]))))


def fx_vibrato(y, p, ctx):
    t = np.arange(len(y)) / ctx["sr"]
    amp = (p["depth"] * 0.000578) / (2 * np.pi * max(p["rate"], 0.1)) * ctx["sr"]       # cents -> samples
    return modulated_delay(y, amp * (1 + np.sin(2 * np.pi * p["rate"] * t)))


def fx_bitcrusher(y, p, ctx):
    peak = float(np.abs(y).max()) + 1e-9
    steps = 2.0 ** (int(p["bits"]) - 1)
    z = np.round(y / peak * steps) / steps * peak
    k = int(p["downsample"])
    if k > 1:
        z = np.repeat(z[::k], k)[:len(z)]
    return (1 - p["mix"]) * y + p["mix"] * z


def fx_ringmod(y, p, ctx):
    t = np.arange(len(y)) / ctx["sr"]
    return (1 - p["mix"]) * y + p["mix"] * y * np.sin(2 * np.pi * p["freq"] * t)


def fx_exciter(y, p, ctx):
    band = highpass(y, p["freq"], ctx["sr"])
    peak = float(np.abs(band).max()) + 1e-9
    harmonics = np.tanh(4 * band / peak) * peak
    return y + p["amount"] * highpass(harmonics, p["freq"], ctx["sr"])


def fx_transient(y, p, ctx):
    fast = follow(y, 0.001, 0.01, ctx["sr"])
    slow = follow(y, 0.03, 0.12, ctx["sr"])
    hit = np.clip(fast / (slow + 1e-6) - 1.0, 0.0, 1.0)
    gain = db(p["attack"] * hit + p["sustain"] * (1 - hit))
    return y * to_samples(gain, len(y))


# ---------------------------------------------------------------- the list of effects

EFFECTS = {}


def _add(key, name, group, params, fn, presets=None):
    EFFECTS[key] = dict(name=name, group=group, params=params, fn=fn, presets={"Default": {}, **(presets or {})})


def fx_gater(y, p, ctx):
    """Chops the sound with a rhythm that follows the song's tempo (trance gate, stutter, offbeat pumping)."""
    patterns = ("x.x.x.x.x.x.x.x.", ".x.x.x.x.x.x.x.x", "xxx.xx.xxx.xx.x", "xxxxxxxxxxxxxxxx", "x..x..x...x.x...")
    pat = patterns[int(p["pattern"]) % len(patterns)]
    step = ctx["step"] / (2 if int(p["speed"]) == 1 else 1)
    pos = (np.arange(len(y)) / ctx["sr"] / step)
    gate = np.array([1.0 if ch == "x" else 0.0 for ch in pat])[(np.floor(pos) % len(pat)).astype(int)]
    smooth = max(2, int(p["smooth"] * 0.02 * ctx["sr"]))
    kernel = np.hanning(smooth * 2 + 1)
    gate = np.convolve(gate, kernel / kernel.sum(), mode="same")
    return y * (1 - p["depth"] + p["depth"] * gate)


def fx_denoise(y, p, ctx):
    """Takes steady background noise (hiss, hum, fan, room noise) out of a recording. Original method: the quietest stretches of the
    recording are taken as 'just the noise', their frequency make-up is remembered, and every frame has that much taken away."""
    y = np.asarray(y, np.float64)
    if len(y) < 4096:
        return y
    floor_gain = float(db(-p["reduction"]))

    def gains(freqs, times, spec):
        power = np.abs(spec) ** 2
        energy = power.sum(axis=1)
        quiet = energy <= np.quantile(energy, 0.15)
        noise = power[quiet].mean(axis=0)
        noise = np.convolve(noise, np.ones(5) / 5, mode="same")                  # a smooth noise shape, not bin-by-bin luck
        steady = np.apply_along_axis(lambda col: np.convolve(col, np.ones(5) / 5, mode="same"), 0, power)      # judge each frame by its neighbours too
        steady = np.apply_along_axis(lambda row: np.convolve(row, np.ones(5) / 5, mode="same"), 1, steady)
        g = np.sqrt(np.clip(1.0 - p["sensitivity"] * noise[None, :] / (steady + 1e-12), floor_gain ** 2, 1.0))
        g = np.apply_along_axis(lambda row: np.convolve(row, np.ones(3) / 3, mode="same"), 1, g)      # smooth over frequency
        for k in range(1, len(g)):                                                # and over time: fast up (keep the attack), slow down
            g[k] = np.where(g[k] > g[k - 1], g[k], 0.55 * g[k - 1] + 0.45 * g[k])
        return g

    out = stft_filter(y, gains, sr=ctx["sr"], with_spectrum=True)
    return y * (1 - p["mix"]) + out * p["mix"]


def fx_octaver(y, p, ctx):
    """Adds a note an octave below (and/or above) the sound. Works best on one note at a time (bass, lead, voice)."""
    y = np.asarray(y, np.float64)
    out = y * p["dry"]
    if p["down"] > 0:
        body = lowpass(y, 500, ctx["sr"])
        sign = np.where(body >= 0, 1.0, -1.0)
        edges = np.flatnonzero((sign[1:] > 0) & (sign[:-1] <= 0)) + 1          # each rising zero crossing
        flip = np.zeros(len(y))
        flip[edges[::2]] = 1.0                                                  # toggles every second crossing: half the frequency
        square = np.where(np.cumsum(flip) % 2 == 0, 1.0, -1.0)
        env = to_samples(follow(body, 0.005, 0.05, ctx["sr"]), len(y))
        out = out + p["down"] * lowpass(square * env, 220, ctx["sr"])
    if p["up"] > 0:
        out = out + p["up"] * highpass(np.abs(y) - np.abs(y).mean(), 300, ctx["sr"])
    return out


def fx_autowah(y, p, ctx):
    """A filter that opens when you play loudly and closes as the sound dies away."""
    env = follow(y, 0.01, p["release"], ctx["sr"])
    env = env / (env.max() + 1e-9)
    q = 0.8 + 10 * p["resonance"] ** 2

    def response(f, t):
        e = np.interp(t * ctx["sr"], np.arange(len(env)) * BLOCK + BLOCK / 2, env)[:, None]
        fc = p["low"] * (p["high"] / p["low"]) ** (e ** 0.8)
        r = np.maximum(f[None, :], 1.0) / np.clip(fc, 40, ctx["sr"] * 0.45)
        den = np.sqrt((1 - r ** 2) ** 2 + (r / q) ** 2)
        shape = (r / q) / den
        return (1 - p["mix"]) + p["mix"] * (0.2 + np.minimum(shape * 2.2, 5.0))
    return stft_filter(y, response, sr=ctx["sr"])


def fx_resonator(y, p, ctx):
    """A ringing comb tuned to a note: sounds like a metal tube or plucked string (the sound rings at that pitch)."""
    freq = 440 * 2 ** ((p["note"] - 69) / 12)
    d = max(2, int(round(ctx["sr"] / freq)))
    y = np.asarray(y, np.float64)
    n = len(y) + int(ctx["sr"] * p["ring"])
    x = np.concatenate([y, np.zeros(n - len(y))])
    out = x.copy()
    g = min(0.97, p["feedback"])
    for k in range(d, n, d):
        out[k:k + d] += g * out[max(0, k - d):max(0, k - d) + len(out[k:k + d])]
    return (1 - p["mix"]) * x + p["mix"] * out * (1 - g * 0.5)



_add("gain", "Gain", "Dynamics", [P("level", "Level", -24, 24, 0, "{:+.1f} dB")], fx_gain,
     {"Quieter": dict(level=-6), "Louder": dict(level=6)})
_add("eq", "Equalizer", "Tone", [
    P("low", "Low", -18, 18, 0, "{:+.1f} dB"), P("low_freq", "Low freq", 40, 400, 120, "{:.0f} Hz"),
    P("mid1", "Mid 1", -18, 18, 0, "{:+.1f} dB"), P("mid1_freq", "Mid 1 freq", 150, 2000, 500, "{:.0f} Hz"), P("mid1_q", "Mid 1 width", 0.3, 6, 1.0, "{:.1f}"),
    P("mid2", "Mid 2", -18, 18, 0, "{:+.1f} dB"), P("mid2_freq", "Mid 2 freq", 800, 8000, 3000, "{:.0f} Hz"), P("mid2_q", "Mid 2 width", 0.3, 6, 1.0, "{:.1f}"),
    P("high", "High", -18, 18, 0, "{:+.1f} dB"), P("high_freq", "High freq", 3000, 10000, 8000, "{:.0f} Hz")], fx_eq, {
        "Warm": dict(low=3, mid2=-2, high=-3), "Bright": dict(high=5, mid2=2), "Telephone": dict(low=-18, high=-12, mid1=8, mid1_freq=1400, mid1_q=1.5),
        "Cut the mud": dict(mid1=-5, mid1_freq=280, mid1_q=1.5), "Vocal presence": dict(low=-6, mid2=3.5, mid2_freq=3500, high=2),
        "Bass boost": dict(low=7, low_freq=90), "Air": dict(high=6, high_freq=9500)})
_add("compressor", "Compressor", "Dynamics", [
    P("threshold", "Threshold", -60, 0, -18, "{:.0f} dB"), P("ratio", "Ratio", 1, 20, 3, "{:.1f}:1"), P("attack", "Attack", 1, 100, 10, "{:.0f} ms"),
    P("release", "Release", 20, 1000, 150, "{:.0f} ms"), P("makeup", "Make-up", 0, 24, 0, "{:+.0f} dB"), P("mix", "Mix", 0, 1, 1, "{:.0%}")], fx_compressor, {
        "Gentle": dict(threshold=-14, ratio=2, makeup=2), "Vocal": dict(threshold=-22, ratio=4, attack=6, release=120, makeup=5),
        "Punch": dict(threshold=-20, ratio=5, attack=25, release=90, makeup=4), "Squash": dict(threshold=-32, ratio=12, attack=3, release=200, makeup=10),
        "Parallel": dict(threshold=-30, ratio=10, attack=2, release=150, makeup=10, mix=0.4)})
_add("limiter", "Limiter / maximizer", "Dynamics", [
    P("gain", "Input gain", 0, 24, 6, "{:+.0f} dB"), P("ceiling", "Ceiling", -12, 0, -1, "{:.1f} dB"), P("release", "Release", 10, 500, 80, "{:.0f} ms")], fx_limiter, {
        "Safe": dict(gain=0, ceiling=-1), "Loud": dict(gain=9, ceiling=-0.5, release=60), "Streaming": dict(gain=4, ceiling=-1.5, release=120)})
_add("gate", "Noise gate", "Dynamics", [
    P("threshold", "Threshold", -80, -10, -45, "{:.0f} dB"), P("attack", "Attack", 0.5, 50, 3, "{:.1f} ms"), P("release", "Release", 10, 800, 120, "{:.0f} ms"),
    P("range", "Range", -80, 0, -60, "{:.0f} dB")], fx_gate, {
        "Tidy": dict(threshold=-50, range=-30), "Tight drums": dict(threshold=-35, release=60, range=-70), "Hard gate": dict(threshold=-30, release=30, range=-80)})
_add("denoise", "Denoise", "Dynamics", [
    P("reduction", "Reduction", 3, 30, 16, "{:.0f} dB"), P("sensitivity", "Noise level", 0.5, 3.0, 1.8, "{:.1f}x"), P("mix", "Amount", 0, 1, 1.0, "{:.0%}")], fx_denoise, {
        "Light": dict(reduction=10, sensitivity=1.2), "Voice": dict(reduction=16, sensitivity=1.8), "Heavy": dict(reduction=26, sensitivity=2.4)})
_add("deesser", "De-esser", "Dynamics", [
    P("freq", "Frequency", 3000, 10000, 6500, "{:.0f} Hz"), P("threshold", "Threshold", -50, -5, -26, "{:.0f} dB"), P("amount", "Amount", 0, 1, 0.7, "{:.0%}")], fx_deesser, {
        "Gentle": dict(amount=0.4), "Strong": dict(amount=1.0, threshold=-32)})
_add("reverb", "Reverb", "Space", [
    P("kind", "Type", 0, 3, 0, whole=True, names=["Room", "Hall", "Plate", "Spring"]), P("size", "Size", 0, 1, 0.5, "{:.0%}"), P("damp", "Damping", 0, 1, 0.5, "{:.0%}"),
    P("predelay", "Pre-delay", 0, 100, 10, "{:.0f} ms"), P("mix", "Mix", 0, 1, 0.3, "{:.0%}")], fx_reverb, {
        "Small room": dict(kind=0, size=0.2, mix=0.2), "Warm room": dict(kind=0, size=0.5, damp=0.7, mix=0.25), "Concert hall": dict(kind=1, size=0.7, mix=0.35, predelay=30),
        "Cathedral": dict(kind=1, size=1.0, damp=0.6, mix=0.45, predelay=40), "Bright plate": dict(kind=2, size=0.5, damp=0.2, mix=0.25),
        "Vocal plate": dict(kind=2, size=0.4, damp=0.4, mix=0.2, predelay=20), "Spring tank": dict(kind=3, size=0.5, mix=0.3), "Surf spring": dict(kind=3, size=0.8, mix=0.45)})
_add("echo", "Echo", "Space", [
    P("time", "Time", 1, 16, 3, "{:.0f} steps", whole=True), P("feedback", "Repeats", 0, 0.9, 0.4, "{:.0%}"), P("tone", "Tone", 0, 1, 0.3, "{:.0%}"),
    P("mix", "Mix", 0, 1, 0.35, "{:.0%}")], fx_echo, {
        "Slap": dict(time=2, feedback=0.15, mix=0.3), "Eighth notes": dict(time=2, feedback=0.4), "Dotted eighth": dict(time=3, feedback=0.45),
        "Quarter notes": dict(time=4, feedback=0.4), "Dub": dict(time=3, feedback=0.7, tone=0.7, mix=0.45), "Long tail": dict(time=6, feedback=0.6, tone=0.5)})
_add("chorus", "Chorus", "Movement", [
    P("rate", "Rate", 0.1, 5, 0.7, "{:.1f} Hz"), P("depth", "Depth", 0, 1, 0.5, "{:.0%}"), P("mix", "Mix", 0, 1, 0.5, "{:.0%}")], fx_chorus, {
        "Subtle": dict(depth=0.3, mix=0.35), "Lush": dict(rate=0.4, depth=0.8, mix=0.6), "Wobbly": dict(rate=3.0, depth=0.9)})
_add("flanger", "Flanger", "Movement", [
    P("rate", "Rate", 0.05, 5, 0.3, "{:.2f} Hz"), P("depth", "Depth", 0, 1, 0.7, "{:.0%}"), P("feedback", "Intensity", 0, 0.95, 0.6, "{:.0%}"),
    P("mix", "Mix", 0, 1, 0.5, "{:.0%}")], fx_flanger, {"Jet": dict(rate=0.15, depth=1.0, feedback=0.85), "Soft": dict(feedback=0.3, mix=0.4), "Fast": dict(rate=2.5)})
_add("phaser", "Phaser", "Movement", [
    P("stages", "Stages", 2, 12, 6, "{:.0f}", whole=True), P("rate", "Rate", 0.05, 4, 0.4, "{:.2f} Hz"), P("depth", "Depth", 0, 1, 0.8, "{:.0%}"),
    P("mix", "Mix", 0, 1, 0.6, "{:.0%}")], fx_phaser, {"Slow swirl": dict(rate=0.15, stages=8), "Classic": dict(), "Funky": dict(rate=1.2, stages=4, depth=0.6)})
_add("distortion", "Distortion", "Colour", [
    P("kind", "Type", 0, 3, 0, whole=True, names=["Soft", "Hard", "Fold", "Tube"]), P("drive", "Drive", 0, 1, 0.4, "{:.0%}"), P("tone", "Tone", 0, 1, 0.7, "{:.0%}"),
    P("level", "Level", -12, 6, 0, "{:+.0f} dB"), P("mix", "Mix", 0, 1, 1, "{:.0%}")], fx_distortion, {
        "Warm": dict(kind=3, drive=0.3), "Crunch": dict(kind=0, drive=0.55), "Fuzz": dict(kind=1, drive=0.9, tone=0.5), "Wavefold": dict(kind=2, drive=0.5),
        "Parallel grit": dict(kind=0, drive=0.8, mix=0.35)})
_add("tape", "Tape saturation", "Colour", [
    P("drive", "Drive", 0, 1, 0.4, "{:.0%}"), P("warmth", "Warmth", 0, 1, 0.5, "{:.0%}"), P("wobble", "Wow and flutter", 0, 1, 0.2, "{:.0%}")], fx_tape, {
        "Clean tape": dict(drive=0.2, warmth=0.3, wobble=0.05), "Old cassette": dict(drive=0.6, warmth=0.8, wobble=0.6), "Hot tape": dict(drive=0.9, warmth=0.5, wobble=0.1)})
_add("filter", "Filter", "Colour", [
    P("kind", "Type", 0, 2, 0, whole=True, names=["Low-pass", "High-pass", "Band-pass"]), P("cutoff", "Cutoff", 50, 12000, 2000, "{:.0f} Hz"),
    P("resonance", "Resonance", 0, 1, 0.3, "{:.0%}"), P("rate", "Sweep rate", 0, 4, 0, "{:.2f} Hz"), P("depth", "Sweep depth", 0, 1, 0.5, "{:.0%}"),
    P("mix", "Mix", 0, 1, 1, "{:.0%}")], fx_filter, {
        "Dark": dict(kind=0, cutoff=900), "Thin": dict(kind=1, cutoff=600), "Radio": dict(kind=2, cutoff=1800, resonance=0.4), "Wah sweep": dict(kind=2, cutoff=900, resonance=0.7, rate=1.5, depth=0.6),
        "Acid sweep": dict(kind=0, cutoff=700, resonance=0.8, rate=0.5, depth=0.7), "Slow opening": dict(kind=0, cutoff=500, resonance=0.5, rate=0.2, depth=0.9)})
_add("tremolo", "Tremolo", "Movement", [
    P("rate", "Rate", 0.5, 15, 5, "{:.1f} Hz"), P("depth", "Depth", 0, 1, 0.6, "{:.0%}"), P("shape", "Shape", 0, 2, 0, whole=True, names=["Smooth", "Choppy", "Triangle"])], fx_tremolo, {
        "Slow pulse": dict(rate=2, depth=0.8), "Amp tremolo": dict(rate=6, depth=0.5), "Helicopter": dict(rate=12, depth=1.0, shape=1)})
_add("vibrato", "Vibrato", "Movement", [P("rate", "Rate", 0.5, 10, 5.5, "{:.1f} Hz"), P("depth", "Depth", 0, 100, 25, "{:.0f} cents")], fx_vibrato, {
    "Gentle": dict(depth=12), "Wide": dict(depth=60, rate=4.5)})
_add("bitcrusher", "Bit-crusher", "Colour", [
    P("bits", "Bits", 2, 16, 8, "{:.0f}", whole=True), P("downsample", "Downsample", 1, 32, 4, "x{:.0f}", whole=True), P("mix", "Mix", 0, 1, 1, "{:.0%}")], fx_bitcrusher, {
        "Retro game": dict(bits=6, downsample=6), "Lo-fi": dict(bits=10, downsample=3, mix=0.6), "Destroyed": dict(bits=3, downsample=12)})
_add("ringmod", "Ring modulator", "Colour", [P("freq", "Frequency", 20, 2000, 300, "{:.0f} Hz"), P("mix", "Mix", 0, 1, 0.5, "{:.0%}")], fx_ringmod, {
    "Robot": dict(freq=150, mix=0.7), "Bell": dict(freq=800, mix=0.5), "Alien": dict(freq=40, mix=1.0)})
_add("exciter", "Exciter", "Tone", [P("freq", "From", 1000, 10000, 4000, "{:.0f} Hz"), P("amount", "Amount", 0, 1, 0.4, "{:.0%}")], fx_exciter, {
    "Sparkle": dict(freq=5000, amount=0.5), "Subtle air": dict(freq=7000, amount=0.25)})
_add("transient", "Transient shaper", "Dynamics", [P("attack", "Attack", -12, 12, 4, "{:+.0f} dB"), P("sustain", "Sustain", -12, 12, 0, "{:+.0f} dB")], fx_transient, {
    "Punchier": dict(attack=7, sustain=-2), "Softer": dict(attack=-6, sustain=2), "Longer": dict(attack=0, sustain=7)})

_add("gater", "Gater", "Movement", [
    P("pattern", "Pattern", 0, 4, 0, whole=True, names=["Pump", "Offbeat", "Stutter", "Fast", "Syncopated"]), P("speed", "Speed", 0, 1, 0, whole=True, names=["Normal", "Double"]),
    P("depth", "Depth", 0, 1, 1, "{:.0%}"), P("smooth", "Smooth", 0, 1, 0.3, "{:.0%}")], fx_gater, {
        "Trance gate": dict(pattern=2, speed=1, depth=1.0), "Pumping": dict(pattern=0, depth=0.8, smooth=0.5), "Offbeat chop": dict(pattern=1, depth=0.9),
        "Stutter": dict(pattern=3, speed=1, depth=1.0, smooth=0.1), "Syncopated": dict(pattern=4, depth=0.85)})
_add("octaver", "Octaver", "Colour", [
    P("down", "Octave down", 0, 1.5, 0.8, "{:.0%}"), P("up", "Octave up", 0, 1, 0, "{:.0%}"), P("dry", "Dry", 0, 1, 1, "{:.0%}")], fx_octaver, {
        "Fat bass": dict(down=1.0, up=0.0), "Fat lead": dict(down=0.6, up=0.2), "Shimmer": dict(down=0.0, up=0.6, dry=0.8)})
_add("autowah", "Auto-wah", "Movement", [
    P("low", "Closed", 150, 1200, 350, "{:.0f} Hz"), P("high", "Open", 1500, 6000, 2800, "{:.0f} Hz"), P("resonance", "Resonance", 0, 1, 0.6, "{:.0%}"),
    P("release", "Release", 0.05, 0.6, 0.18, "{:.2f} s"), P("mix", "Mix", 0, 1, 1, "{:.0%}")], fx_autowah, {
        "Funk guitar": dict(resonance=0.7, release=0.12), "Quack": dict(low=250, high=3500, resonance=0.85, release=0.1), "Soft sweep": dict(resonance=0.35, release=0.35, mix=0.7)})
_add("resonator", "Resonator", "Space", [
    P("note", "Note", 24, 96, 60, "{:.0f}", whole=True), P("feedback", "Ring", 0, 0.97, 0.85, "{:.0%}"), P("ring", "Tail", 0.1, 3, 1.0, "{:.1f} s"),
    P("mix", "Mix", 0, 1, 0.5, "{:.0%}")], fx_resonator, {
        "Metal tube": dict(note=55, feedback=0.9, mix=0.6), "Plucked string": dict(note=64, feedback=0.93, mix=0.45), "Glass": dict(note=84, feedback=0.95, mix=0.5)})

# ---- voice effects (the maths is in vocal.py)

def _vocal(name):
    def run(y, p, ctx):
        from . import vocal
        return getattr(vocal, name)(y, p, ctx)
    return run


def _names():
    from . import vocal
    return vocal


_v = _names()
_add("autotune", "Auto-tune", "Vocal", [
    P("key", "Key", 0, 11, 0, whole=True, names=_v.KEYS), P("scale", "Scale", 0, len(_v.SCALE_NAMES) - 1, 0, whole=True, names=_v.SCALE_NAMES),
    P("amount", "Amount", 0, 1, 1.0, "{:.0%}"), P("speed", "Retune", 0, 400, 40, "{:.0f} ms"),
    P("humanize", "Humanize", 0, 1, 0.2, "{:.0%}"), P("vibrato", "Vibrato", 0, 1.5, 1.0, "{:.0%}"),
    P("low", "Low note", 24, 72, 36, whole=True, names=_v.NOTE_NAMES), P("high", "High note", 60, 108, 96, whole=True, names=_v.NOTE_NAMES)], _vocal("autotune"), {
        "Natural": dict(amount=0.6, speed=130, humanize=0.5, vibrato=1.0), "Subtle fix": dict(amount=0.45, speed=170, humanize=0.6, vibrato=1.0),
        "Pop": dict(amount=0.85, speed=45, humanize=0.2, vibrato=1.0), "Hip hop / trap": dict(amount=1.0, speed=12, humanize=0.0, vibrato=0.7, scale=1),
        "R&B": dict(amount=0.8, speed=75, humanize=0.3, vibrato=1.15), "Rock": dict(amount=0.55, speed=95, humanize=0.5, vibrato=1.0),
        "Country": dict(amount=0.6, speed=100, humanize=0.4, vibrato=1.0, scale=3), "Electronic": dict(amount=1.0, speed=5, humanize=0.0, vibrato=0.4, scale=2),
        "Hard snap": dict(amount=1.0, speed=0, humanize=0.0, vibrato=0.0), "Gospel": dict(amount=0.7, speed=60, humanize=0.35, vibrato=1.3)})
_add("harmonizer", "Harmonizer", "Vocal", [
    P("key", "Key", 0, 11, 0, whole=True, names=_v.KEYS), P("scale", "Scale", 0, len(_v.SCALE_NAMES) - 1, 0, whole=True, names=_v.SCALE_NAMES),
    P("voice1", "Voice 1", -7, 7, 2, "{:+.0f} steps", whole=True), P("voice2", "Voice 2", -7, 7, 4, "{:+.0f} steps", whole=True),
    P("level1", "Level 1", 0, 1, 0.5, "{:.0%}"), P("level2", "Level 2", 0, 1, 0.4, "{:.0%}"),
    P("spread", "Spread", 0, 30, 8, "{:.0f} cents"), P("dry", "Original", 0, 1, 1.0, "{:.0%}")], _vocal("harmonize"), {
        "Third above": dict(voice1=2, level1=0.6, level2=0), "Third below": dict(voice1=-2, level1=0.6, level2=0),
        "Fifth above": dict(voice1=4, level1=0.55, level2=0), "Octave up": dict(voice1=7, level1=0.45, level2=0, scale=2),
        "Octave down": dict(voice1=-7, level1=0.5, level2=0, scale=2), "Choir": dict(voice1=2, voice2=4, level1=0.5, level2=0.45, spread=14),
        "Doubler": dict(voice1=0, voice2=0, level1=0.45, level2=0.45, spread=14), "Low and high": dict(voice1=-2, voice2=2, level1=0.45, level2=0.45)})
_add("robot", "Robot voice", "Vocal", [P("offset", "Pitch", -7, 7, 0, "{:+.0f} semitones", whole=True), P("mix", "Mix", 0, 1, 1.0, "{:.0%}")], _vocal("robot"), {
    "Monotone": dict(offset=0), "Low robot": dict(offset=-5), "High robot": dict(offset=4), "Chant": dict(offset=2, mix=0.85), "Half robot": dict(offset=0, mix=0.5)})
_add("vocoder", "Vocoder", "Vocal", [
    P("note", "Note", 24, 84, 48, whole=True, names=_v.NOTE_NAMES), P("chord", "Chord", 0, 5, 3, whole=True, names=_v.CHORD_NAMES),
    P("bands", "Bands", 8, 32, 16, "{:.0f}", whole=True), P("breath", "Breath", 0, 1, 0.3, "{:.0%}"), P("mix", "Mix", 0, 1, 1.0, "{:.0%}")], _vocal("vocoder"), {
        "Classic robot": dict(chord=0, note=45, bands=20), "Synth choir": dict(chord=3, note=48, bands=16), "Dark chord": dict(chord=4, note=41, bands=16),
        "Talking pad": dict(chord=5, note=52, bands=24, breath=0.45), "Power voice": dict(chord=2, note=43, bands=20)})

GROUPS = ["Dynamics", "Tone", "Space", "Movement", "Colour", "Vocal"]


# ---------------------------------------------------------------- racks

def defaults(kind):
    return {p.key: p.default for p in EFFECTS[kind]["params"]}


def clean_effect(e):
    """One slot made safe: unknown type -> None; knobs clamped; missing knobs defaulted."""
    if not isinstance(e, dict) or e.get("type") not in EFFECTS:
        return None
    kind = e["type"]
    given = e.get("p") if isinstance(e.get("p"), dict) else {}
    p = {x.key: x.clamp(given.get(x.key, x.default)) for x in EFFECTS[kind]["params"]}
    return {"type": kind, "on": bool(e.get("on", True)), "p": p}


def clean_rack(rack):
    if not isinstance(rack, (list, tuple)):
        return []
    out = [clean_effect(e) for e in rack]
    return [e for e in out if e][:MAX_SLOTS]


def new_effect(kind, preset="Default"):
    e = {"type": kind, "on": True, "p": defaults(kind)}
    e["p"].update(EFFECTS[kind]["presets"].get(preset, {}))
    return clean_effect(e)


def active(rack):
    return [e for e in clean_rack(rack) if e["on"]]


def apply(y, rack, step_seconds=0.15, sr=SR):
    """Run samples through a rack (first slot first). Returns the original array untouched when nothing is switched on."""
    slots = active(rack)
    if not slots:
        return y
    ctx = {"sr": sr, "step": step_seconds}
    out = np.asarray(y, np.float64)
    for e in slots:
        out = EFFECTS[e["type"]]["fn"](out, e["p"], ctx)
        out = np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)
    return out.astype(np.float32)


def rack_from_old_fx(fx):
    """Songs from 0.12.0 stored four simple effects; this turns them into the same four slots of a rack."""
    if not isinstance(fx, dict):
        return []

    def num(k, d=0.0):
        try:
            return float(fx.get(k, d))
        except (TypeError, ValueError):
            return d
    rack = []
    if num("drive") > 0:
        rack.append(new_effect("distortion"))
        rack[-1]["p"].update(kind=0, drive=min(1.0, num("drive")), mix=1.0)
    if num("chorus") > 0:
        rack.append(new_effect("chorus"))
        rack[-1]["p"].update(depth=min(1.0, num("chorus")), mix=min(1.0, num("chorus")))
    if num("delay") > 0:
        rack.append(new_effect("echo"))
        rack[-1]["p"].update(time=int(num("delay_steps", 4)), feedback=min(0.85, num("feedback", 0.35)), mix=min(1.0, num("delay")))
    if num("reverb") > 0:
        rack.append(new_effect("reverb"))
        rack[-1]["p"].update(kind=0, size=min(1.0, num("room", 0.5)), mix=min(1.0, num("reverb")))
    return clean_rack(rack)
