"""Per-track tuning: how far a track's notes are moved, and how its instrument's attack, release and tone are changed.

(Effects live in rack.py. Songs saved by 0.12.0 stored four simple effects; rack.rack_from_old_fx turns those into rack slots.)
"""

TUNE_DEFAULTS = dict(octave=0, semitones=0, cents=0, attack=1.0, release=1.0, tone=0.0)
TUNE_RANGES = dict(octave=(-3, 3), semitones=(-12, 12), cents=(-100, 100), attack=(0.2, 5.0), release=(0.2, 5.0), tone=(-1.0, 1.0))


def clean_tune(values):
    """A complete, safe tuning dict: unknown keys dropped, missing ones defaulted, numbers clamped."""
    out = dict(TUNE_DEFAULTS)
    if isinstance(values, dict):
        for k, (lo, hi) in TUNE_RANGES.items():
            try:
                out[k] = min(hi, max(lo, float(values.get(k, out[k]))))
            except (TypeError, ValueError):
                pass
    out["octave"], out["semitones"] = int(round(out["octave"])), int(round(out["semitones"]))
    return out


def pitch_offset(tune):
    """How many semitones (with decimals) a track's tuning moves every note."""
    t = clean_tune(tune)
    return t["octave"] * 12 + t["semitones"] + t["cents"] / 100.0


def tune_key(tune):
    """The (attack x, release x, tone) part of the tuning, as a tuple the note cache can use."""
    t = clean_tune(tune)
    if t["attack"] == 1.0 and t["release"] == 1.0 and t["tone"] == 0.0:
        return ()
    return (round(t["attack"], 3), round(t["release"], 3), round(t["tone"], 3))
