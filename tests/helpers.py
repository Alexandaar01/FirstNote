"""Test helpers: public-domain tunes and a tiny synthesizer."""

import numpy as np

from gonabmusik.notes import Note

SR = 22050

ODE_TO_JOY = [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62,
              64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60]
TWINKLE = [60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60,
           67, 67, 65, 65, 64, 64, 62, 67, 67, 65, 65, 64, 64, 62]
FRERE_JACQUES = [60, 62, 64, 60, 60, 62, 64, 60, 64, 65, 67, 64, 65, 67,
                 67, 69, 67, 65, 64, 60, 67, 69, 67, 65, 64, 60]


def as_notes(pitches, beat=0.3, offset=0.0):
    return [Note(p, offset + i * beat, beat * 0.9) for i, p in enumerate(pitches)]


def synth(pitches, beat=0.3, harmonics=True, noise=0.0, seed=0):
    """Render a tune with a plucked, slightly rich tone, like a simple instrument."""
    t = np.arange(int(SR * beat)) / SR
    env = np.minimum(1, t / 0.01) * np.exp(-2.5 * t)
    out = []
    for p in pitches:
        f = 440 * 2 ** ((p - 69) / 12)
        tone = np.sin(2 * np.pi * f * t)
        if harmonics:
            tone += 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(6 * np.pi * f * t)
        out.append(0.3 * tone * env)
    y = np.concatenate(out)
    if noise:
        y += noise * np.random.default_rng(seed).standard_normal(len(y))
    return y.astype(np.float32)


def write_midi(path, melodies, drums=None, bpm=120):
    """melodies: list of pitch lists (one per channel). drums: list of 16-step hits per bar."""
    import mido
    mid = mido.MidiFile(ticks_per_beat=480)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    mid.tracks.append(meta)
    for ch, pitches in enumerate(melodies):
        tr = mido.MidiTrack()
        for p in pitches:
            tr.append(mido.Message("note_on", channel=ch, note=p, velocity=90, time=0))
            tr.append(mido.Message("note_off", channel=ch, note=p, velocity=0, time=480))
        mid.tracks.append(tr)
    if drums:
        tr = mido.MidiTrack()
        gap = 0
        for _ in range(4):
            for hit in drums:
                if hit:
                    tr.append(mido.Message("note_on", channel=9, note=36, velocity=100, time=gap))
                    tr.append(mido.Message("note_off", channel=9, note=36, velocity=0, time=60))
                    gap = 60
                else:
                    gap += 120
        mid.tracks.append(tr)
    mid.save(path)


def full_mix(pitches, beat=0.3, seed=0):
    """A small 'band' arrangement: lead melody, chord pad, bass line and drums."""
    rng = np.random.default_rng(seed)
    lead = synth(pitches, beat=beat)
    n = len(lead)
    t = np.arange(n) / SR
    # Chords change every 4 melody notes, built under the melody.
    pad = np.zeros(n, np.float32)
    bass = np.zeros(n, np.float32)
    seg = int(beat * 4 * SR)
    for k in range(0, n, seg):
        root = 48 + (pitches[min(len(pitches) - 1, k // int(beat * SR))] % 12)
        tt = t[k:k + seg] - t[k]
        for p in (root, root + 4, root + 7):
            pad[k:k + seg] += 0.06 * np.sin(2 * np.pi * 440 * 2 ** ((p - 69) / 12) * tt)
        f = 440 * 2 ** ((root - 24 - 69) / 12)
        bass[k:k + seg] += 0.25 * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt)) * np.exp(-1.5 * tt)
    drums = np.zeros(n, np.float32)
    step = beat
    for k, start in enumerate(np.arange(0, n / SR, step)):
        i = int(start * SR)
        m = min(n - i, 2500)
        if m <= 0:
            continue
        env = np.exp(-np.arange(m) / 400)
        if k % 2 == 0:  # kick
            drums[i:i + m] += 0.5 * np.sin(2 * np.pi * 55 * np.arange(m) / SR) * env
        else:           # snare
            drums[i:i + m] += 0.15 * rng.standard_normal(m) * env
        h = min(n - i, 600)  # hi-hat every step
        drums[i:i + h] += 0.04 * rng.standard_normal(h) * np.exp(-np.arange(h) / 100)
    return (lead + pad + bass + drums).astype(np.float32)
