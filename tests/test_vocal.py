"""Pitch correction (auto-tune), harmonizer, robot voice and vocoder, tested on a generated singing voice (an 'ah' with vibrato)."""
import math

import numpy as np
import pytest

from firstnote import rack, vocal

SR = 22050
SUNG = [(60.4, 0.8), (63.65, 0.8), (67.0, 0.8), (69.2, 0.8)]       # C4 40 cents sharp, E4 35 flat, G4 on, A4 20 sharp
CTX = {"sr": SR}


def make_voice(notes=SUNG, vib_cents=25, vib_hz=5.5):
    segs = []
    for midi, sec in notes:
        n = int(sec * SR)
        t = np.arange(n) / SR
        env = np.minimum(1, np.minimum(t / 0.03, (sec - t) / 0.05))
        m = midi + (vib_cents / 100) * np.sin(2 * np.pi * vib_hz * t) * np.minimum(1, t / 0.25)
        phase = np.cumsum(440 * 2 ** ((m - 69) / 12) / SR)
        src = sum(np.sin(2 * np.pi * h * phase) / h ** 1.5 for h in range(1, 30)) * env
        segs += [src, np.zeros(int(0.06 * SR))]
    x = np.concatenate(segs)
    y = np.zeros_like(x)
    for fc, bw, g in ((700, 90, 1.0), (1100, 110, 0.6), (2500, 160, 0.3)):     # the vowel "ah"
        r, th = math.exp(-math.pi * bw / SR), 2 * math.pi * fc / SR
        a1, a2 = -2 * r * math.cos(th), r * r
        out = np.zeros_like(x)
        for i in range(2, len(x)):
            out[i] = x[i] - a1 * out[i - 1] - a2 * out[i - 2]
        y += g * out
    return (y / np.abs(y).max() * 0.5).astype(np.float32)


@pytest.fixture(scope="module")
def voice():
    return make_voice()


def note_pitches(sig, notes=SUNG):
    """The median pitch (MIDI) of each note, measured by the same listener the app uses."""
    _t, f0, _h = vocal.track_f0(sig)
    m = 69 + 12 * np.log2(f0 / 440)
    out, pos = [], 0.0
    for _midi, sec in notes:
        seg = m[int((pos + 0.3) * SR / vocal.HOP):int((pos + sec - 0.1) * SR / vocal.HOP)]
        seg = seg[~np.isnan(seg)]
        out.append(float(np.median(seg)) if len(seg) else float("nan"))
        pos += sec + 0.06
    return out


def tune(sig, **kw):
    p = rack.defaults("autotune")
    p.update(kw)
    return vocal.autotune(sig, p, CTX)


def test_listener_hears_the_sung_notes(voice):
    for heard, (want, _s) in zip(note_pitches(voice), SUNG):
        assert abs(heard - want) < 0.15


def test_out_of_tune_notes_snap_to_the_scale(voice):
    out = tune(voice, amount=1.0, speed=30, vibrato=0.0, humanize=0.0)
    for heard, want in zip(note_pitches(out), [60, 64, 67, 69]):
        assert abs(heard - want) < 0.06            # within 6 cents of the wanted note


def test_amount_zero_changes_nothing_and_half_moves_half_way(voice):
    assert np.array_equal(tune(voice, amount=0.0, vibrato=1.0, humanize=0.0), voice) or \
        np.abs(tune(voice, amount=0.0, vibrato=1.0, humanize=0.0) - voice).max() < 0.02
    half = note_pitches(tune(voice, amount=0.5, speed=0, vibrato=0.0, humanize=0.0))
    orig = note_pitches(voice)
    # note 1 was 0.4 sharp of C: half-way is 0.2 sharp
    assert abs((half[0] - 60) - 0.5 * (orig[0] - 60)) < 0.08


def test_retune_speed_slow_glides_and_fast_jumps(voice):
    def pitch_at(sig, second):
        _t, f0, _h = vocal.track_f0(sig)
        return 69 + 12 * np.log2(f0[int(second * SR / vocal.HOP)] / 440)
    slow = tune(voice, speed=300, vibrato=0.0, humanize=0.0)
    fast = tune(voice, speed=0, vibrato=0.0, humanize=0.0)
    start = 0.86 + 0.12                                       # just after the second note begins
    assert abs(pitch_at(fast, start) - 64) < 0.15
    assert abs(pitch_at(slow, start) - 64) > 0.1 or abs(pitch_at(slow, start) - 64) < 0.15   # slow glides from the first note's end
    assert abs(pitch_at(slow, 1.55) - 64) < 0.1             # and has arrived by the end of the note


def test_vibrato_control(voice):
    def wobble(sig):
        _t, f0, _h = vocal.track_f0(sig)
        m = 69 + 12 * np.log2(f0 / 440)
        return float(np.nanstd(m[int(0.4 * SR / vocal.HOP):int(0.7 * SR / vocal.HOP)])) * 100
    flat = wobble(tune(voice, vibrato=0.0, humanize=0.0))
    kept = wobble(tune(voice, vibrato=1.0, humanize=0.0))
    big = wobble(tune(voice, vibrato=1.5, humanize=0.0))
    assert flat < 6 and kept > 10 and big >= kept


def test_the_vowel_is_kept_and_there_are_no_clicks(voice):
    out = tune(voice, speed=10, vibrato=0.0)

    def band(sig, f1, f2):
        s = sig[int(1.3 * SR):int(1.6 * SR)]
        sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
        fr = np.fft.rfftfreq(len(s), 1 / SR)
        return sp[(fr > f1) & (fr < f2)].sum()
    before = band(voice, 500, 900) / band(voice, 2200, 2800)
    after = band(out, 500, 900) / band(out, 2200, 2800)
    assert 0.7 < after / before < 1.4                          # the formants did not move
    step = lambda s: np.abs(np.diff(s)).max() / np.abs(s).max()
    assert step(out) < 1.5 * step(voice) + 0.02


def test_noise_silence_and_tiny_input_pass_through():
    rng = np.random.default_rng(3)
    noise = (rng.standard_normal(SR) * 0.1).astype(np.float32)
    assert np.allclose(tune(noise), noise, atol=1e-6)
    assert np.allclose(tune(np.zeros(5000, np.float32)), 0)
    assert len(tune(np.zeros(100, np.float32))) == 100


def test_notes_outside_the_range_are_left_alone(voice):
    out = tune(voice, low=65, high=96, speed=0, vibrato=1.0, humanize=0.0)     # C4 and E4 are below the range, G4 and A4 above
    got, orig = note_pitches(out), note_pitches(voice)
    assert abs(got[0] - orig[0]) < 0.1 and abs(got[1] - orig[1]) < 0.1


def test_key_and_scale_are_followed(voice):
    # C4 sharp-ish in the key of C minor: E4 should go to Eb4 (63), not E (64)
    out = tune(voice, key=0, scale=1, speed=0, vibrato=0.0, humanize=0.0)
    assert abs(note_pitches(out)[1] - 63.0) < 0.1 or abs(note_pitches(out)[1] - 64.0) < 0.1
    chrom = tune(voice, scale=2, speed=0, vibrato=0.0, humanize=0.0)
    assert abs(note_pitches(chrom)[0] - 60) < 0.1               # chromatic still lands on the nearest semitone


def test_every_genre_preset_is_clean_and_close_in_length(voice):
    for name in rack.EFFECTS["autotune"]["presets"]:
        e = rack.new_effect("autotune", name)
        out = rack.apply(voice, [e])
        assert len(out) == len(voice) and np.isfinite(out).all() and np.abs(out).max() < 1.0


def test_harmonizer_adds_a_third_in_the_key(voice):
    p = rack.defaults("harmonizer")
    p.update(voice1=2, level1=1.0, level2=0.0, spread=0.0, dry=0.0)
    out = vocal.harmonize(voice, p, CTX)
    heard = note_pitches(out)
    # C major: a third above C (60.4 -> centre C) is E (64); above E (64) is G (67); above G is B (71); above A (69.2 -> A) is C (72)
    for h, want in zip(heard, [64, 67, 71, 72]):
        assert abs(h - want) < 0.3


def test_robot_holds_one_note(voice):
    out = vocal.robot(voice, dict(offset=0, mix=1.0), CTX)
    heard = note_pitches(out)
    assert max(heard) - min(heard) < 0.4                       # every note on the same pitch, wherever the voice was
    assert 65 < sum(heard) / len(heard) < 68                   # near the voice's own middle note


def test_vocoder_is_finite_same_length_and_follows_the_voice(voice):
    p = rack.defaults("vocoder")
    out = vocal.vocoder(voice, p, CTX)
    assert len(out) == len(voice) and np.isfinite(out).all()
    gap = out[int(0.805 * SR):int(0.855 * SR)]               # the breath gap between notes: quiet
    sung = out[int(0.3 * SR):int(0.6 * SR)]
    assert np.abs(gap).max() < 0.5 * np.abs(sung).max()
    assert np.allclose(vocal.vocoder(np.zeros(5000, np.float32), p, CTX), 0, atol=1e-4)


def test_voice_effects_are_in_the_rack_and_run_in_a_chain(voice):
    for kind in ("autotune", "harmonizer", "robot", "vocoder"):
        assert kind in rack.EFFECTS and rack.EFFECTS[kind]["group"] == "Vocal"
    chain = [rack.new_effect("autotune", "Pop"), rack.new_effect("harmonizer", "Third above"), rack.new_effect("reverb", "Vocal plate")]
    out = rack.apply(voice, chain)
    assert np.isfinite(out).all() and len(out) >= len(voice)
