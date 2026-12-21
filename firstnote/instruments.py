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
    "strings": dict(cat="Strings and pads", name="Strings", gm=48, spectrum="saw", decay=0.0, bright=0.12, floor=1.0, attack=0.22,
                    release=0.35, unison=[-9, 0, 9], vibrato=(5.2, 8, 0.25), gain=0.9, presets={
                        "Default": {}, "Slow": dict(attack=0.6, release=0.7), "Tight": dict(attack=0.05, release=0.15), "Wide": dict(unison=[-18, -6, 6, 18])}),
    "warm_pad": dict(cat="Strings and pads", name="Warm pad", gm=89, spectrum="tri", decay=0.0, floor=1.0, attack=0.5, release=0.7,
                     unison=[-7, 7], vibrato=(0.35, 6, 0.0), gain=1.0, presets={
                         "Default": {}, "Airy": dict(spectrum=[1, .3, .1], attack=0.9, release=1.2), "Dark": dict(spectrum=[1, .12], attack=0.4)}),
    "glass_pad": dict(cat="Strings and pads", name="Glass pad", gm=92, spectrum=[1, .0, .5, .0, .4, .0, .3], decay=0.0, floor=1.0, attack=0.35,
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
CATEGORIES = []
for _k, _v in INSTRUMENTS.items():
    if _v["cat"] not in CATEGORIES:
        CATEGORIES.append(_v["cat"])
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


def _spectrum(spec, count):
    k = np.arange(1, count + 1)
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


@lru_cache(maxsize=384)
def synth_note(pitch, seconds, sound="piano", sr=SR):
    """One note as float32 samples (a little longer than `seconds`, for the release)."""
    return (_render(pitch, seconds, sound, sr) * _level(sound, sr)).astype(np.float32)


def _render(pitch, seconds, sound, sr):
    v = _voice(sound)
    release = v.get("release", 0.05)
    n = max(1, int((seconds + release) * sr))
    t = np.arange(n) / sr
    f0 = 440.0 * 2 ** ((pitch - 69) / 12)
    rng = np.random.RandomState(pitch * 131 + 7)
    unison = v.get("unison") or [0]
    out = np.zeros(n)
    vib = v.get("vibrato")
    if v.get("fm"):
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
        amps = _spectrum(v.get("spectrum", "sine"), count)
        stretch, decay, bright, floor = v.get("stretch", 0.0), v.get("decay", 0.0), v.get("bright", 0.0), v.get("floor", 0.0)
        norm = max(float(amps.sum()), 1e-6) * len(unison)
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
                ph = 2 * np.pi * fk * t + phase0[i]
                if vib:
                    rate, cents, delay = vib
                    depth = np.minimum(1.0, np.maximum(0.0, t - delay) / 0.25)
                    ph = ph + fk * cents * 0.000578 / rate * depth * np.sin(2 * np.pi * rate * t)   # 0.000578 = ln(2)/1200
                fade = floor + (1 - floor) * np.exp(-t * (decay + (k - 1) * bright))
                out += amps[i] * fade * np.sin(ph)
    if v.get("noise"):
        out += norm * v["noise"] * rng.uniform(-1, 1, n) * np.exp(-t * v.get("noise_decay", 20.0))
    out = out / norm
    attack = max(v.get("attack", 0.005), 0.001)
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
