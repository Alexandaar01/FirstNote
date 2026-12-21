import numpy as np
import pytest

from firstnote import rack, studio

SR = rack.SR


def sound(seconds=2.0, f=220.0):
    t = np.arange(int(seconds * SR)) / SR
    return (0.5 * np.sin(2 * np.pi * f * t) * np.exp(-3 * (t % 0.5))).astype(np.float32)


def noise(seconds=1.0, seed=1):
    return (0.3 * np.random.RandomState(seed).randn(int(seconds * SR))).astype(np.float32)


def one(etype, preset="Default", **over):
    e = rack.new_effect(etype, preset)
    e["p"].update(over)
    return rack.clean_rack([e])


def run(y, rack_):
    return rack.apply(y, rack_, 0.15)


def band_level(y, lo, hi):
    spec = np.abs(np.fft.rfft(y))
    f = np.fft.rfftfreq(len(y), 1 / SR)
    return float(spec[(f >= lo) & (f < hi)].sum())


def test_there_are_about_twenty_effects_with_presets_and_four_reverbs():
    assert len(rack.EFFECTS) >= 20
    assert set(rack.GROUPS) >= {e["group"] for e in rack.EFFECTS.values()}
    for kind, spec in rack.EFFECTS.items():
        assert spec["params"] and "Default" in spec["presets"], kind
    assert [p for p in rack.EFFECTS["reverb"]["params"] if p.key == "kind"][0].names == ["Room", "Hall", "Plate", "Spring"]


def test_every_effect_and_preset_is_clean_and_not_too_slow():
    y = sound()
    for kind, spec in rack.EFFECTS.items():
        for name in spec["presets"]:
            out = run(y, [rack.new_effect(kind, name)])
            assert np.isfinite(out).all() and len(out) >= len(y), (kind, name)
            assert np.abs(out).max() < 10, (kind, name, np.abs(out).max())


def test_settings_are_always_safe():
    e = rack.clean_effect({"type": "compressor", "on": 1, "p": {"ratio": 99, "threshold": "x", "junk": 5}})
    assert e["p"]["ratio"] == 20 and e["p"]["threshold"] == -18 and "junk" not in e["p"] and e["on"] is True
    assert rack.clean_effect({"type": "nope"}) is None and rack.clean_effect("x") is None
    assert rack.clean_rack("nonsense") == [] and len(rack.clean_rack([rack.new_effect("gain")] * 30)) == rack.MAX_SLOTS
    assert rack.clean_rack([{"type": "eq", "p": {"low": 100}}])[0]["p"]["low"] == 18


def test_nothing_on_means_untouched_and_bypass_works():
    y = sound()
    assert rack.apply(y, [], 0.15) is y
    off = one("distortion", drive=1.0)
    off[0]["on"] = False
    assert rack.apply(y, off, 0.15) is y


def test_equalizer_boosts_and_cuts_the_right_band():
    n = noise(2)
    flat = band_level(n, 30, 70)
    boosted = band_level(run(n, one("eq", low=12, low_freq=100)), 30, 70)
    assert boosted > 2.5 * flat
    cut = band_level(run(n, one("eq", high=-18, high_freq=5000)), 6000, 10000)
    assert cut < 0.3 * band_level(n, 6000, 10000)
    mid = band_level(run(n, one("eq", mid1=12, mid1_freq=1000, mid1_q=2)), 900, 1100)
    assert mid > 2.5 * band_level(n, 900, 1100)


def test_compressor_makes_loud_parts_closer_to_quiet_parts():
    t = np.arange(2 * SR) / SR
    y = (np.sin(2 * np.pi * 220 * t) * np.where(t < 1, 0.8, 0.1)).astype(np.float32)
    out = run(y, one("compressor", threshold=-30, ratio=8, attack=2, release=50, makeup=0))
    before = np.abs(y[SR // 4:SR]).max() / np.abs(y[int(1.3 * SR):]).max()
    after = np.abs(out[SR // 4:SR]).max() / np.abs(out[int(1.3 * SR):]).max()
    assert after < 0.6 * before
    assert np.abs(run(y, one("compressor", ratio=1))[:SR]).max() == pytest.approx(np.abs(y[:SR]).max(), rel=0.05)


def test_limiter_never_goes_over_its_ceiling():
    y = sound() * 3
    out = run(y, one("limiter", gain=6, ceiling=-3))
    assert np.abs(out).max() <= 10 ** (-3 / 20) + 1e-6


def test_gate_silences_quiet_parts_but_keeps_loud_ones():
    t = np.arange(2 * SR) / SR
    y = (np.sin(2 * np.pi * 330 * t) * np.where(t < 1, 0.6, 0.004)).astype(np.float32)
    out = run(y, one("gate", threshold=-40, range=-80, release=40))
    assert np.abs(out[int(1.4 * SR):]).max() < 0.1 * np.abs(y[int(1.4 * SR):]).max() + 1e-6
    assert np.abs(out[SR // 4:SR]).max() > 0.5


def test_deesser_only_tames_the_hissy_part():
    t = np.arange(SR) / SR
    y = (0.4 * np.sin(2 * np.pi * 300 * t) + 0.4 * np.sin(2 * np.pi * 8000 * t)).astype(np.float32)
    out = run(y, one("deesser", freq=6000, threshold=-30, amount=1.0))
    assert band_level(out, 7500, 8500) < 0.6 * band_level(y, 7500, 8500)
    assert band_level(out, 250, 350) > 0.9 * band_level(y, 250, 350)


def test_reverbs_ring_on_and_differ():
    y = sound(0.5)
    tails = {}
    for kind in range(4):
        out = run(y, one("reverb", kind=kind, mix=0.6, size=0.6))
        assert len(out) > len(y) + SR // 2
        tails[kind] = out
        assert np.abs(out[len(y) + 2000:len(y) + 6000]).max() > 1e-4
    assert not np.allclose(tails[0][:20000], tails[1][:20000])
    assert not np.allclose(tails[2][:20000], tails[3][:20000])


def test_echo_repeats_come_back_in_time():
    y = np.zeros(SR, np.float32)
    y[100:140] = 0.8
    out = run(y, one("echo", time=4, feedback=0.5, mix=0.6, tone=0.0))          # 4 steps of 0.15 s = 0.6 s
    at = int(0.6 * SR)
    assert np.abs(out[at:at + 200]).max() > 0.2 and np.abs(out[int(0.3 * SR):int(0.5 * SR)]).max() < 1e-6
    assert np.abs(out[2 * at:2 * at + 200]).max() > 0.05


@pytest.mark.parametrize("kind", ["chorus", "flanger", "phaser", "tremolo", "vibrato", "tape", "filter", "exciter", "transient", "ringmod", "bitcrusher", "distortion"])
def test_effects_change_the_sound_and_keep_it_bounded(kind):
    y = sound()
    out = run(y, one(kind, "Default", mix=1.0) if "mix" in {p.key for p in rack.EFFECTS[kind]["params"]} else one(kind))
    n = min(len(out), len(y))
    assert not np.allclose(out[:n], y[:n], atol=1e-3), kind
    assert np.abs(out).max() < 4 * np.abs(y).max() + 1


def test_filter_types_cut_the_right_side():
    n = noise(2)
    low = run(n, one("filter", kind=0, cutoff=500, resonance=0.1))
    high = run(n, one("filter", kind=1, cutoff=3000, resonance=0.1))
    assert band_level(low, 4000, 9000) < 0.1 * band_level(n, 4000, 9000)
    assert band_level(high, 100, 800) < 0.1 * band_level(n, 100, 800)


def test_tremolo_changes_loudness_over_time_and_bitcrusher_steps():
    steady = (0.5 * np.sin(2 * np.pi * 440 * np.arange(SR) / SR)).astype(np.float32)
    out = run(steady, one("tremolo", rate=4, depth=1.0))
    assert out.std() < steady.std() and np.abs(out[:SR // 8]).max() != np.abs(out[SR // 8:SR // 4]).max()
    crushed = run(steady, one("bitcrusher", bits=3, downsample=1, mix=1.0))
    assert len(np.unique(np.round(crushed, 5))) <= 9


def test_transient_shaper_adds_punch():
    y = np.zeros(SR, np.float32)
    t = np.arange(SR // 2) / SR
    y[:SR // 2] = (np.sin(2 * np.pi * 150 * t) * np.exp(-8 * t)).astype(np.float32)
    punchy = run(y, one("transient", attack=12, sustain=0))
    assert np.abs(punchy[:300]).max() > np.abs(y[:300]).max()


def test_order_matters_and_each_slot_runs_in_turn():
    y = sound()
    a = run(y, [rack.new_effect("distortion", "Fuzz"), rack.new_effect("filter", "Dark")])
    b = run(y, [rack.new_effect("filter", "Dark"), rack.new_effect("distortion", "Fuzz")])
    assert not np.allclose(a[:SR], b[:SR], atol=1e-3)


def test_tracks_and_the_master_use_their_racks():
    p = studio.new_project()
    studio.toggle_note(p.tracks[0], 0, 60, 4)
    plain = studio.render_project(p)
    p.tracks[0].rack = one("reverb", kind=1, mix=0.7, size=0.8)
    assert len(studio.render_project(p)) > len(plain) - 1 and not np.allclose(studio.render_project(p)[:20000], plain[:20000])
    p.tracks[0].rack = []
    p.master = one("filter", kind=0, cutoff=300)
    assert not np.allclose(studio.render_project(p)[:20000], plain[:20000])
    assert studio.render_project(p).max() <= 0.9001                                   # the song still never clips


def test_recorded_audio_tracks_can_use_a_rack_too():
    p = studio.new_project()
    t = studio.add_track(p, "audio", audio=sound(1.0))
    base = studio.render_track(p, t)
    t.rack = one("filter", kind=0, cutoff=200)
    assert not np.allclose(studio.render_track(p, t)[:5000], base[:5000], atol=1e-3)
