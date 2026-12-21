"""FirstNote's built-in instruments. Every sound is made by maths (no recordings, no sample packs).

An instrument is a "voice": a mix of overtones (partials) that each fade at their own speed, an
attack and release, optional vibrato, detuned copies (for a wide, string-like sound), a little
breath or pluck noise, or a simple FM bell-tone. A preset is the same voice with a few settings changed.
Nothing here is copied from any other program: these are textbook sound-synthesis recipes.

A sound is named "instrument" or "instrument/Preset", for example "piano/Bright".
"""

import json
import os
from functools import lru_cache

import numpy as np

SR = 22050

# Voice settings (all optional):
#   spectrum   "saw", "square", "tri", "sine", or a list of overtone strengths
#   ratios     explicit overtone frequency ratios, for bells and mallets (instead of 1, 2, 3, ...)
#   stretch    makes the overtones slightly sharp, like a real piano string
#   decay      how fast every overtone fades (per second); bright  extra fading per overtone number
#   floor      level the sound settles at (1 = organ-like, no fading)
#   attack, release  seconds
#   vibrato    (rate in Hz, depth in cents, delay in seconds)
#   unison     detune (in cents) of each copy, for a wide sound
#   noise, noise_decay   a burst of noise at the start
#   fm         (ratio, index, index_decay): FM tone, used for electric piano and bells
#   open       (start, end, seconds): brightness that opens or closes over time, as harmonic numbers (brass swells, synth plucks)
#   res        resonance bump at that brightness edge (0 to 3)
#   pulse      width of a pulse wave (0.05 to 0.5); use spectrum "pulse"
#   tremolo    (rate in Hz, depth 0 to 1) wobble of loudness
#   formants   [(Hz, width, strength)]: vowel-like peaks, for voices and wah sounds
#   breath     steady air/bow noise (0 to 0.3)
#   body       name of a body resonance in BODIES (guitar box, violin wood...), body_mix how much of it
#   drive      0 to 1 soft clipping (amps, overdrive)
#   engine     "ks" = plucked string model (Karplus-Strong): ring (seconds), soft (0.05 bright to 0.5 dull),
#              pick (pick position 0 to 0.5), excite (smooth the pluck), courses [(cents, gain)] for double strings
#   gain       (not used: every instrument is levelled to the same loudness automatically)
#   gm         General MIDI program number used when exporting MIDI
INSTRUMENTS = {
    "piano": dict(cat="Keys", name="Piano", gm=0, spectrum=[1, .55, .3, .2, .12, .08, .05, .03], stretch=0.0004,
                  decay=1.6, bright=0.45, floor=0.0, attack=0.004, release=0.12, gain=1.0, presets={
                      "Default": {}, "Bright": dict(spectrum=[1, .8, .6, .45, .3, .2, .12, .08, .05], bright=0.3),
                      "Mellow": dict(spectrum=[1, .3, .1, .04], decay=1.3), "Honky": dict(unison=[-14, 0, 12], decay=1.9),
                      "Dream": dict(attack=0.05, decay=0.8, release=0.5, unison=[-6, 6])}),
    "epiano": dict(cat="Keys", name="Electric piano", gm=4, fm=(1.0, 1.6, 4.0), spectrum="sine", decay=1.2, floor=0.0,
                   attack=0.004, release=0.15, gain=1.0, presets={
                       "Default": {}, "Tine": dict(fm=(14.0, 0.9, 12.0), decay=1.6), "Soft": dict(fm=(1.0, 0.7, 3.0)),
                       "Bark": dict(fm=(1.0, 3.0, 5.0)), "Chorus": dict(unison=[-9, 9])}),
    "organ": dict(cat="Keys", name="Organ", gm=16, spectrum=[1, .0, .8, .6, .0, .5, .0, .4], floor=1.0, decay=0.0,
                  attack=0.012, release=0.05, vibrato=(6.0, 6, 0.0), gain=0.9, presets={
                      "Default": {}, "Jazz": dict(spectrum=[1, 0, .9, .1, 0, 0, 0, 0]), "Full": dict(spectrum=[1, .9, .8, .7, .6, .5, .4, .3]),
                      "Soft": dict(spectrum=[1, 0, .3, 0, 0, 0, 0, 0]), "Rock": dict(spectrum=[1, .6, 1, .8, 0, .6, 0, .4], vibrato=(7.0, 12, 0.0))}),
    "clav": dict(cat="Plucked", name="Clav", gm=7, spectrum="saw", decay=3.5, bright=0.5, attack=0.002, release=0.06,
                 floor=0.0, gain=0.9, presets={"Default": {}, "Funky": dict(bright=1.2, decay=5.0), "Mellow": dict(bright=0.15)}),
    "pluck": dict(cat="Plucked", name="Pluck", gm=45, spectrum="saw", decay=2.0, bright=1.0, attack=0.002, release=0.05,
                  noise=0.15, noise_decay=60.0, floor=0.0, gain=1.0, presets={
                      "Default": {}, "Harp": dict(spectrum="tri", bright=0.4, decay=1.4, noise=0.05), "Guitar": dict(spectrum="saw", bright=1.4, decay=2.4),
                      "Soft": dict(spectrum="tri", bright=0.8, noise=0.0)}),
    "sub_bass": dict(cat="Bass", name="Sub bass", gm=38, spectrum=[1, .12, .03], decay=0.3, floor=0.55, attack=0.008,
                     release=0.08, gain=1.0, presets={"Default": {}, "Deep": dict(spectrum=[1], floor=0.7), "Warm": dict(spectrum=[1, .3, .1, .05])}),
    "synth_bass": dict(cat="Bass", name="Synth bass", gm=39, spectrum="saw", decay=0.4, bright=2.2, floor=0.35, attack=0.004,
                       release=0.07, gain=1.0, presets={"Default": {}, "Wobble": dict(vibrato=(5.0, 40, 0.0)), "Growl": dict(unison=[-12, 0, 12], bright=1.4),
                                                        "Square": dict(spectrum="square", bright=1.5)}),
    "pluck_bass": dict(cat="Bass", name="Plucked bass", gm=33, spectrum=[1, .6, .35, .2, .1, .05], decay=2.2, bright=0.8, floor=0.0,
                       attack=0.003, release=0.08, noise=0.1, noise_decay=80.0, gain=1.0, presets={
                           "Default": {}, "Round": dict(spectrum=[1, .3, .1]), "Slap": dict(bright=1.8, noise=0.25), "Upright": dict(decay=1.5, attack=0.01)}),
    "strings": dict(cat="Strings", name="Strings", gm=48, spectrum="saw", decay=0.0, bright=0.12, floor=1.0, attack=0.22,
                    release=0.35, unison=[-9, 0, 9], vibrato=(5.2, 8, 0.25), gain=0.9, presets={
                        "Default": {}, "Slow": dict(attack=0.6, release=0.7), "Tight": dict(attack=0.05, release=0.15), "Wide": dict(unison=[-18, -6, 6, 18])}),
    "warm_pad": dict(cat="Strings", name="Warm pad", gm=89, spectrum="tri", decay=0.0, floor=1.0, attack=0.5, release=0.7,
                     unison=[-7, 7], vibrato=(0.35, 6, 0.0), gain=1.0, presets={
                         "Default": {}, "Airy": dict(spectrum=[1, .3, .1], attack=0.9, release=1.2), "Dark": dict(spectrum=[1, .12], attack=0.4)}),
    "glass_pad": dict(cat="Strings", name="Glass pad", gm=92, spectrum=[1, .0, .5, .0, .4, .0, .3], decay=0.0, floor=1.0, attack=0.35,
                      release=0.8, unison=[-11, 0, 11], vibrato=(4.0, 5, 0.3), gain=0.9, presets={
                          "Default": {}, "Shimmer": dict(spectrum=[1, .5, .4, .3, .25, .2, .15], unison=[-15, 15]), "Choir-ish": dict(spectrum=[1, .5, .1, .3, .05])}),
    "square_lead": dict(cat="Leads", name="Square lead", gm=80, spectrum="square", decay=0.2, bright=0.1, floor=0.9, attack=0.006,
                        release=0.06, vibrato=(5.5, 14, 0.18), gain=0.9, presets={
                            "Default": {}, "Chip": dict(vibrato=None, bright=0.0, decay=0.0), "Fat": dict(unison=[-10, 10]), "Pluck": dict(decay=3.0, floor=0.0)}),
    "saw_lead": dict(cat="Leads", name="Saw lead", gm=81, spectrum="saw", decay=0.3, bright=0.25, floor=0.85, attack=0.006, release=0.07,
                     vibrato=(5.5, 12, 0.2), gain=0.85, presets={
                         "Default": {}, "Super": dict(unison=[-14, -5, 5, 14]), "Bright": dict(bright=0.05), "Mellow": dict(bright=0.7)}),
    "soft_lead": dict(cat="Leads", name="Soft lead", gm=85, spectrum=[1, .2, .05], decay=0.0, floor=1.0, attack=0.04, release=0.1,
                      vibrato=(5.0, 9, 0.3), gain=1.0, presets={"Default": {}, "Pure": dict(spectrum=[1], vibrato=(5.0, 6, 0.4)), "Breathy": dict(noise=0.06, noise_decay=3.0)}),
    "bell": dict(cat="Mallets", name="Bell", gm=14, ratios=[1, 2.76, 5.4, 8.93, 13.34], spectrum=[1, .6, .4, .25, .15], decay=1.4, bright=0.3,
                 floor=0.0, attack=0.002, release=0.4, gain=1.0, presets={
                     "Default": {}, "Church": dict(decay=0.7, release=1.0), "Chime": dict(ratios=[1, 2.0, 3.0, 4.2, 5.4], decay=1.0), "Tiny": dict(decay=3.0)}),
    "marimba": dict(cat="Mallets", name="Marimba", gm=12, ratios=[1, 3.93, 9.9], spectrum=[1, .35, .12], decay=4.5, bright=0.6, floor=0.0,
                    attack=0.002, release=0.1, noise=0.08, noise_decay=90.0, gain=1.0, presets={
                        "Default": {}, "Vibes": dict(ratios=[1, 4.0, 10.0], decay=1.8, vibrato=(5.5, 8, 0.0)), "Wood": dict(decay=7.0)}),
    "music_box": dict(cat="Mallets", name="Music box", gm=10, ratios=[1, 2.0, 3.0, 4.01, 5.4], spectrum=[1, .5, .3, .2, .1], decay=2.2, bright=0.4,
                      floor=0.0, attack=0.001, release=0.3, gain=0.9, presets={"Default": {}, "Toy": dict(spectrum=[1, .8, .6, .5, .4], decay=3.5), "Dreamy": dict(decay=1.2, release=0.8)}),
    "brass": dict(cat="Winds and brass", name="Brass", gm=61, spectrum="saw", decay=0.0, bright=0.18, floor=1.0, attack=0.07, release=0.12,
                  vibrato=(5.0, 10, 0.3), gain=0.85, presets={"Default": {}, "Stab": dict(attack=0.015, decay=3.0, floor=0.0, release=0.1),
                                                              "Section": dict(unison=[-10, 0, 10]), "Mute": dict(bright=0.6)}),
    "flute": dict(cat="Winds and brass", name="Flute", gm=73, spectrum=[1, .35, .1, .05], decay=0.0, floor=1.0, attack=0.07, release=0.1,
                  vibrato=(5.2, 12, 0.25), noise=0.05, noise_decay=2.5, gain=1.0, presets={
                      "Default": {}, "Pan": dict(noise=0.12, spectrum=[1, .2]), "Whistle": dict(spectrum=[1], noise=0.02), "Airy": dict(noise=0.15, noise_decay=1.2)}),
}

# The five names used by version 0.7.0 still work.
ALIASES = {"soft": "soft_lead", "square": "square_lead", "saw": "saw_lead"}
from . import instrument_set as _set          # noqa: E402  (the big list added in 0.12.0)

for _k, _g in _set.MOVED.items():
    INSTRUMENTS[_k]["cat"] = _g
for _k, _v in _set.NEW.items():
    INSTRUMENTS[_k] = _v
# The browser shows the groups in a fixed order; inside a group, instruments keep the order they are written in.
CATEGORIES = [g for g in _set.GROUPS if any(v["cat"] == g for v in INSTRUMENTS.values())]
INSTRUMENTS = {k: v for g in CATEGORIES for k, v in INSTRUMENTS.items() if v["cat"] == g}
DEFAULT = "piano"


def split(sound):
    """'piano/Bright' -> ('piano', 'Bright'). Unknown names fall back to the default piano."""
    if is_custom(sound):
        return "custom", "Default"
    name, _, preset = str(sound).partition("/")
    name = ALIASES.get(name, name)
    if name not in INSTRUMENTS:
        return DEFAULT, "Default"
    return name, preset if preset in INSTRUMENTS[name]["presets"] else "Default"


def valid(sound):
    if is_custom(sound):
        return decode(sound) is not None
    name, _, preset = str(sound).partition("/")
    name = ALIASES.get(name, name)
    return name in INSTRUMENTS and (not preset or preset in INSTRUMENTS[name]["presets"])


def label(sound):
    if is_custom(sound):
        return (decode(sound) or DESIGN_DEFAULTS)["name"]
    name, preset = split(sound)
    inst = INSTRUMENTS[name]
    return inst["name"] if preset == "Default" else f"{inst['name']} - {preset}"


def program(sound):
    """General MIDI program number for a sound (used when exporting MIDI)."""
    if is_custom(sound):
        return 81 if (decode(sound) or {}).get("wave") in ("saw", "square") else 88
    return INSTRUMENTS[split(sound)[0]]["gm"]


def all_sounds():
    return [n if p == "Default" else f"{n}/{p}" for n, v in INSTRUMENTS.items() for p in v["presets"]]


def _voice(sound):
    if is_custom(sound):
        return design_voice(decode(sound) or DESIGN_DEFAULTS)
    name, preset = split(sound)
    v = dict(INSTRUMENTS[name])
    v.update(INSTRUMENTS[name]["presets"][preset])
    return v


def _spectrum(spec, count, width=0.25):
    k = np.arange(1, count + 1)
    if spec == "pulse":
        return np.abs(np.sin(np.pi * k * width)) / k
    if isinstance(spec, (list, tuple)):
        a = np.zeros(count)
        a[:min(count, len(spec))] = spec[:count]
        return a
    if spec == "saw":
        return 1.0 / k
    if spec == "square":
        return np.where(k % 2 == 1, 1.0 / k, 0.0)
    if spec == "tri":
        return np.where(k % 2 == 1, 1.0 / k ** 2, 0.0)
    return np.where(k == 1, 1.0, 0.0)


@lru_cache(maxsize=64)
def _level(sound, sr):
    """How much to scale a sound so every instrument is about equally loud (measured on a middle C)."""
    y = _render(60, 1.0, sound, sr)
    rms = float(np.sqrt(np.mean(y[:sr // 2] ** 2))) + 1e-9
    return min(0.2 / rms, 1.1 / (float(np.abs(y).max()) + 1e-9))


@lru_cache(maxsize=512)
def synth_note(pitch, seconds, sound="piano", sr=SR, tune=()):
    """One note as float32 samples (a little longer than `seconds`, for the release).

    pitch can have decimals (60.25 = a quarter of a semitone sharp). tune is (attack x, release x, tone), all optional:
    attack and release are multipliers (1 = the sound as designed) and tone runs from -1 (darker) to +1 (brighter).
    """
    attack, release, tone = (tuple(tune) + (1.0, 1.0, 0.0))[:3] if tune else (1.0, 1.0, 0.0)
    y = _render(pitch, seconds, sound, sr, attack, release) * _level(sound, sr)
    if tone:
        y = tilt(y, tone, sr)
    peak = float(np.abs(y).max())
    if peak > 1.2:                                     # very high or low notes can come out hot: keep every note in range
        y = y * (1.2 / peak)
    return y.astype(np.float32)


def tilt(y, tone, sr=SR):
    """Make a sound darker (tone < 0) or brighter (tone > 0) by tilting its spectrum around 1 kHz."""
    n = len(y)
    f = np.fft.rfftfreq(n, 1 / sr)
    gain = np.clip((np.maximum(f, 50.0) / 1000.0) ** (0.6 * float(tone)), 0.2, 5.0)
    out = np.fft.irfft(np.fft.rfft(y) * gain, n)
    peak_in, peak_out = float(np.abs(y).max()) + 1e-9, float(np.abs(out).max()) + 1e-9
    return out * min(1.0, peak_in * 1.2 / peak_out)


# Body resonances: (frequency Hz, strength, ring time s). They give a guitar its wooden box, a violin its voice.
BODIES = {
    "guitar": [(95, 1.0, 0.06), (200, 0.8, 0.05), (400, 0.5, 0.04), (900, 0.35, 0.03), (2200, 0.2, 0.02)],
    "nylon": [(110, 1.0, 0.06), (220, 0.7, 0.05), (480, 0.4, 0.04), (1300, 0.25, 0.03)],
    "electric": [(120, 0.5, 0.03), (900, 0.5, 0.02), (2800, 0.7, 0.015), (5000, 0.3, 0.01)],
    "amp": [(100, 0.8, 0.02), (700, 0.5, 0.015), (2500, 1.0, 0.012), (4500, 0.6, 0.008)],
    "violin": [(280, 0.9, 0.05), (450, 0.7, 0.04), (700, 0.8, 0.03), (1300, 0.6, 0.02), (3000, 0.9, 0.012)],
    "cello": [(95, 0.9, 0.07), (190, 0.8, 0.05), (330, 0.7, 0.04), (700, 0.6, 0.03), (1500, 0.4, 0.02)],
    "bass": [(60, 1.0, 0.08), (120, 0.8, 0.06), (250, 0.5, 0.04)],
    "small": [(500, 0.8, 0.02), (1500, 0.9, 0.015), (3500, 0.6, 0.01)],
    "wood": [(180, 0.8, 0.04), (600, 0.6, 0.03), (1800, 0.4, 0.02)],
    "horn": [(350, 0.9, 0.03), (900, 0.8, 0.025), (2200, 0.5, 0.02)],
    "reed": [(500, 0.8, 0.025), (1200, 0.7, 0.02), (2600, 0.4, 0.015)],
    "sitar": [(150, 0.8, 0.05), (600, 0.6, 0.03), (2400, 0.8, 0.02), (4200, 0.7, 0.015)],
}


@lru_cache(maxsize=32)
def _body_ir(name, sr):
    t = np.arange(int(0.12 * sr)) / sr
    ir = np.zeros(len(t))
    for f, a, tau in BODIES[name]:
        ir += a * np.exp(-t / tau) * np.sin(2 * np.pi * f * t)
    ir[0] += 1.0                       # keep the original sound too
    return ir / np.abs(ir).sum() * 3


def _body(y, name, mix, sr):
    if name not in BODIES or mix <= 0:
        return y
    n = len(y)
    size = 1 << int(np.ceil(np.log2(n + int(0.12 * sr))))
    wet = np.fft.irfft(np.fft.rfft(y, size) * np.fft.rfft(_body_ir(name, sr), size), size)[:n]
    rms_y, rms_w = np.sqrt(np.mean(y ** 2)) + 1e-9, np.sqrt(np.mean(wet ** 2)) + 1e-9
    return (1 - mix) * y + mix * wet * (rms_y / rms_w)


def _ks_string(f, n, v, sr, rng):
    """One plucked string (Karplus-Strong): a burst of noise that circles a loop, losing its highs a little each lap."""
    base = max(4, int(round(sr / f)))                     # loop length in samples (a whole number)
    ratio = f / (sr / base)                               # read the loop slightly faster or slower to hit the exact pitch
    need = int(n * ratio) + 4
    x = rng.uniform(-1, 1, base)
    comb = max(1, int(base * v.get("pick", 0.3)))         # where the string is plucked (near the bridge is thin and twangy)
    x = x - np.roll(x, comb)
    for _ in range(int(v.get("excite", 0))):              # soften the pick
        x = (x + np.roll(x, 1)) / 2
    x -= x.mean()
    soft = min(0.5, max(0.02, v.get("soft", 0.4)))
    damp = 10 ** (-3 * (base / sr) / max(v.get("ring", 2.0), 0.05))      # 60 dB quieter after `ring` seconds
    blocks, prev, total = [x], x, base
    while total < need:
        prev = damp * ((1 - soft) * prev + soft * np.roll(prev, 1))
        blocks.append(prev)
        total += base
    y = np.concatenate(blocks)
    return np.interp(np.arange(n) * ratio, np.arange(len(y)), y)


def _render(pitch, seconds, sound, sr, attack_mult=1.0, release_mult=1.0):
    v = _voice(sound)
    release = max(0.005, v.get("release", 0.05) * release_mult)
    n = max(1, int((seconds + release) * sr))
    t = np.arange(n) / sr
    f0 = 440.0 * 2 ** ((pitch - 69) / 12)
    rng = np.random.RandomState(int(pitch * 131) % 100000 + 7)
    unison = v.get("unison") or [0]
    out = np.zeros(n)
    vib = v.get("vibrato")
    if v.get("engine") == "ks":
        courses = v.get("courses") or [(0, 1.0)]
        for cents, g in courses:
            out += g * _ks_string(f0 * 2 ** (cents / 1200), n, v, sr, rng)
        out /= max(1e-9, float(np.abs(out[:max(1, min(n, sr // 10))]).max()))
        norm = 1.0
    elif v.get("fm"):
        ratio, index, idecay = v["fm"]
        decay, floor = v.get("decay", 1.0), v.get("floor", 0.0)
        env = floor + (1 - floor) * np.exp(-t * decay)
        for d in unison:
            fd = f0 * 2 ** (d / 1200)
            mod = index * np.exp(-t * idecay) * np.sin(2 * np.pi * fd * ratio * t)
            out += env * np.sin(2 * np.pi * fd * t + mod + rng.uniform(0, 6.28))
        norm = len(unison)
    else:
        ratios = v.get("ratios")
        count = len(ratios) if ratios else 24
        amps = _spectrum(v.get("spectrum", "sine"), count, v.get("pulse", 0.25))
        stretch, decay, bright, floor = v.get("stretch", 0.0), v.get("decay", 0.0), v.get("bright", 0.0), v.get("floor", 0.0)
        norm = max(float(amps.sum()), 1e-6) * len(unison)
        opening = v.get("open")
        if opening:
            h = opening[1] - (opening[1] - opening[0]) * np.exp(-t / max(opening[2], 0.01))     # brightness edge, in harmonic numbers
        res = v.get("res", 0.0)
        forms = v.get("formants")
        for d in unison:
            fd = f0 * 2 ** (d / 1200)
            phase0 = rng.uniform(0, 6.28, count)
            for i in range(count):
                k = i + 1
                if amps[i] == 0:
                    continue
                fk = fd * (ratios[i] if ratios else k * (1 + stretch * k * k) ** 0.5)
                if fk >= sr / 2 * 0.95:
                    continue
                a = amps[i]
                if forms:
                    a = a * (0.05 + sum(g * np.exp(-((fk - fr) / bw) ** 2) for fr, bw, g in forms))
                ph = 2 * np.pi * fk * t + phase0[i]
                if vib:
                    rate, cents, delay = vib
                    depth = np.minimum(1.0, np.maximum(0.0, t - delay) / 0.25)
                    ph = ph + fk * cents * 0.000578 / rate * depth * np.sin(2 * np.pi * rate * t)   # 0.000578 = ln(2)/1200
                fade = floor + (1 - floor) * np.exp(-t * (decay + (k - 1) * bright))
                if opening:
                    r = k / h
                    fade = fade / np.sqrt(1 + r ** 4)
                    if res:
                        fade = fade * (1 + res * np.exp(-(np.log(r + 1e-9) / 0.3) ** 2))
                out += a * fade * np.sin(ph)
    if v.get("noise"):
        out += norm * v["noise"] * rng.uniform(-1, 1, n) * np.exp(-t * v.get("noise_decay", 20.0))
    if v.get("breath"):
        air = np.convolve(rng.uniform(-1, 1, n), np.ones(3) / 3, "same")
        out += norm * v["breath"] * air * np.minimum(1.0, t / 0.08)
    if v.get("tremolo"):
        rate, depth = v["tremolo"]
        out *= 1 - depth * 0.5 * (1 - np.cos(2 * np.pi * rate * t))
    out = out / norm
    if v.get("body"):
        out = _body(out, v["body"], v.get("body_mix", 0.6), sr)
    if v.get("engine") == "ks":                     # plucked notes of every pitch start equally strong
        out = out / (np.abs(out).max() + 1e-9) * 0.5
    if v.get("drive"):
        k = 1 + 9 * v["drive"]
        out = np.tanh(k * out / (np.abs(out).max() + 1e-9)) / np.tanh(k)
    attack = max(v.get("attack", 0.005) * attack_mult, 0.001)
    env = np.minimum(1.0, t / attack)
    env *= np.where(t <= seconds, 1.0, np.maximum(0.0, 1 - (t - seconds) / max(release, 1e-3)))
    return out * env


# ---------------------------------------------------------------- your own sounds (the sound designer)

CUSTOM = "custom:"
WAVES = ("sine", "tri", "saw", "square", "organ", "bell")
DESIGN_DEFAULTS = dict(name="My sound", wave="saw", bright=0.5, decay=0.0, floor=1.0, attack=0.01, release=0.15,
                       vib_depth=0.0, vib_rate=5.5, vib_delay=0.2, spread=0.0, voices=1, noise=0.0,
                       fm_on=False, fm_ratio=1.0, fm_index=1.5, fm_decay=3.0)
RANGES = dict(bright=(0.0, 3.0), decay=(0.0, 8.0), floor=(0.0, 1.0), attack=(0.001, 1.5), release=(0.02, 2.0),
              vib_depth=(0.0, 60.0), vib_rate=(0.5, 9.0), vib_delay=(0.0, 1.0), spread=(0.0, 30.0), voices=(1, 4),
              noise=(0.0, 0.3), fm_ratio=(0.5, 14.0), fm_index=(0.0, 4.0), fm_decay=(0.0, 12.0))


def clean_design(d):
    """A complete, safe set of designer settings (anything missing or out of range is fixed)."""
    out = dict(DESIGN_DEFAULTS)
    d = d if isinstance(d, dict) else {}
    out["name"] = str(d.get("name", out["name"]))[:30] or out["name"]
    out["wave"] = d.get("wave") if d.get("wave") in WAVES else out["wave"]
    out["fm_on"] = bool(d.get("fm_on", False))
    for k, (lo, hi) in RANGES.items():
        try:
            out[k] = min(hi, max(lo, float(d.get(k, out[k]))))
        except (TypeError, ValueError):
            pass
    out["voices"] = int(round(out["voices"]))
    return out


def encode(design):
    """A designed sound as a short text that is stored inside the song, so songs carry their sounds."""
    return CUSTOM + json.dumps(clean_design(design), sort_keys=True, separators=(",", ":"))


def is_custom(sound):
    return isinstance(sound, str) and sound.startswith(CUSTOM)


@lru_cache(maxsize=128)
def decode(sound):
    """The designer settings in a custom sound, or None if the text is damaged."""
    try:
        d = json.loads(sound[len(CUSTOM):])
    except (TypeError, ValueError):
        return None
    return clean_design(d) if isinstance(d, dict) else None


def design_voice(d):
    d = clean_design(d)
    v = dict(spectrum={"organ": [1, 0, .8, .6, 0, .5, 0, .4], "bell": [1, .6, .4, .25, .15]}.get(d["wave"], d["wave"]),
             decay=d["decay"], bright=d["bright"], floor=d["floor"], attack=d["attack"], release=d["release"])
    if d["wave"] == "bell":
        v["ratios"] = [1, 2.76, 5.4, 8.93, 13.34]
    if d["vib_depth"] > 0:
        v["vibrato"] = (d["vib_rate"], d["vib_depth"], d["vib_delay"])
    if d["voices"] > 1 and d["spread"] > 0:
        n = d["voices"]
        v["unison"] = [-d["spread"] + 2 * d["spread"] * i / (n - 1) for i in range(n)]
    if d["noise"] > 0:
        v["noise"], v["noise_decay"] = d["noise"], 15.0
    if d["fm_on"]:
        v["fm"] = (d["fm_ratio"], d["fm_index"], d["fm_decay"])
    return v


def design_from(sound):
    """Designer settings that sound close to a built-in sound (a starting point, not an exact copy)."""
    if is_custom(sound):
        return dict(decode(sound) or DESIGN_DEFAULTS)
    v = _voice(sound)
    spec = v.get("spectrum", "sine")
    wave = spec if isinstance(spec, str) and spec in WAVES else ("bell" if v.get("ratios") else "organ" if len(spec) > 4 and spec[1] == 0 else
                                                                  "saw" if isinstance(spec, list) and len(spec) > 5 else "sine")
    vib = v.get("vibrato") or (5.5, 0.0, 0.2)
    uni = v.get("unison") or [0]
    fm = v.get("fm")
    return clean_design(dict(name=label(sound), wave=wave, bright=v.get("bright", 0.0), decay=v.get("decay", 0.0), floor=v.get("floor", 0.0),
                             attack=v.get("attack", 0.01), release=v.get("release", 0.1), vib_rate=vib[0], vib_depth=vib[1],
                             vib_delay=vib[2], voices=min(4, len(uni)), spread=max(abs(u) for u in uni), noise=v.get("noise", 0.0),
                             fm_on=bool(fm), fm_ratio=fm[0] if fm else 1.0, fm_index=fm[1] if fm else 1.5, fm_decay=fm[2] if fm else 3.0))


def my_sounds_path():
    from .library import data_dir
    return os.path.join(data_dir(), "my_sounds.json")


def load_my_sounds(path=None):
    """Sounds you saved from the designer: {name: settings}. A damaged file just gives an empty list."""
    try:
        with open(path or my_sounds_path(), encoding="utf-8") as f:
            data = json.load(f)
        return {str(k)[:30]: clean_design(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_my_sound(name, design, path=None):
    path = path or my_sounds_path()
    sounds = load_my_sounds(path)
    d = clean_design(dict(design, name=name))
    sounds[d["name"]] = d
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(sounds, f, indent=1)
    os.replace(path + ".tmp", path)
    return d


def delete_my_sound(name, path=None):
    path = path or my_sounds_path()
    sounds = load_my_sounds(path)
    if sounds.pop(name, None) is not None:
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(sounds, f, indent=1)
        os.replace(path + ".tmp", path)
