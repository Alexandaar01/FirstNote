# FirstNote roadmap: from melody checker to a full, simple music studio

FirstNote started as a tool that checks whether your melody sounds too close to an existing song.
It is now growing into a complete (but simple) place to **make** music too: write, record, beat-make,
mix and export, on Mac, Windows and Linux, with everything staying on your computer.

This page is the plan, and it tries to be honest. Dates are not promised; versions ship one at a time.
The full feature-by-feature list (what Logic Pro, FL Studio, GarageBand and BandLab have, and what FirstNote does about each)
is in [FEATURES.md](FEATURES.md).

## The rules every version follows

1. **Original and open only.** Every sound, preset, icon and line of code is made for FirstNote, or comes from a source with a
   verified open licence (CC0, public domain, MIT, CC-BY with credit). Nothing is copied from Logic Pro, FL Studio,
   GarageBand, BandLab or any other product: not their sounds, presets, names, artwork or layouts. FirstNote has its own
   name, look, sounds and file format (`.firstnote`).
2. **Local-first.** Your music never leaves your computer. The internet is only used when you click Update/Add/Search.
   Recording only starts when you click Start, with a visible red banner. No hidden network use, ever.
3. **Mac, Windows and Linux** for every version, with the same release files, checksums and first-open steps as before.
4. **Simple code, small download.** Few dependencies, readable Python, tests for everything, sounds are made by
   maths (not bulky sample packs) unless an optional open pack is worth its size.
5. **Every version is tested** (full test suite, diagnostic, built app launched) and checked on a real Mac and a real
   Windows PC before it is announced, with short plain-language release notes.

## What "rival Logic Pro or FL Studio" can and cannot mean

Those programs took hundreds of people and decades. FirstNote will not match them feature for feature, and saying so would be
misleading. What is realistic, for one open-source Python app:

- **Realistic and planned:** multi-track song making, piano roll, drum machine and pattern sequencer, arrangement timeline,
  many built-in instruments and a sound designer, mixer with sends and a set of effects, automation, audio recording and
  editing, sampler, presets and templates, chord/scale helpers, rule-based "session players", mastering tools,
  MIDI and audio import/export, lessons, custom colours and layouts.
- **Possible but limited:** live low-latency playing (depends on each computer's audio system), time-stretch and pitch tools
  (good, not studio-grade), "auto-mastering" (loudness and tone matching, not AI), chord detection (simple music only).
- **Out of reach (and why):** loading third-party VST/AU/CLAP plug-ins (needs C++ hosting code and the usual host libraries are
  GPL, which clashes with FirstNote's MIT licence); Dolby Atmos/spatial audio; MainStage-style live rigs; iPad/iPhone/Android
  apps; cloud sound libraries, cloud collaboration or social features (FirstNote is local-only on purpose); AI stem splitting
  as a built-in (the open models are hundreds of megabytes plus heavy libraries; may come later as an optional add-on);
  Apple's or Image-Line's sound libraries (not ours to use). Real "AI session musicians" are replaced by honest rule-based
  generators.

## Architecture note (why some things are done the way they are)

FirstNote renders your song with numpy and plays the result (render, then play). That keeps the code small and works the same
on every system, but it means changes are heard the next time you press Play, not instantly while it plays.
Version 0.16.0 adds a real-time path (low-latency playing of instruments from a keyboard) using an open-source audio library,
and its quality will depend on each computer. Where a feature depends on that, it is marked.

## The versions

Status key: **Done** (published), **Next**, **Planned**.

| Version | Theme | What it adds | Status |
|---|---|---|---|
| 0.7.0 | **Studio** (first) | New Studio page: up to 6 tracks, piano roll, drum grid with presets, 5 built-in sounds, volume/mute/solo per track, tempo, 1-8 bars, play/stop with playhead, undo, record a take into a track, hum-to-notes, export WAV and MIDI, save/open `.firstnote` songs, "Check my song" | **Done** |
| 0.8.0 | **A new home: the Studio workspace** | Dedicated full-window Studio layout (transport bar, track lanes, editor panel, browser panel) with space-bar play, keyboard shortcuts, zoom, scrolling timeline, better theme for the workspace | **Done** (0.8.0: workspace, tracks panel, transport, zoom, shortcuts; timeline lanes arrive with the arrangement in 0.13.0) |
| 0.9.0 | **Instruments I** | Instrument browser; 12+ original synthesized instruments (electric piano, organ, strings, pads, bass, bell, mallet, brass-style, lead) in categories, each with several presets | **Done** (19 instruments, 60+ presets, sound browser) |
| 0.10.0 | **Sound designer** | Own synth: oscillators, envelope (ADSR), filter, LFO, unison, noise; save your own presets | **Done** (sound designer, My sounds) |
| 0.11.0 | **Beat maker** | Drum machine with 16 pads, several original synthesized kits, per-pad volume/pitch/pan, velocity, swing, probability (as "chance"); the pattern bank moves to 0.13.0 | **Done** |
| 0.12.0 | **Piano roll pro** | Select/move/resize/copy/paste notes, velocity lane, snap choices, scale highlight and lock, chord stamps, quantize, humanize, transpose | Next |
| 0.13.0 | **Arrangement** | Timeline with clips/patterns, pattern bank (chain several drum patterns), sections, loop region, markers, duplicate/split, tempo and time-signature changes | Planned |
| 0.14.0 | **Mixer and effects I** | Channel strips (volume, pan), buses and sends, EQ, compressor, reverb, delay, chorus, distortion, filter, effect chains and presets | Planned |
| 0.15.0 | **Audio editing** | Waveform view, trim/split/fade/gain, normalize, reverse, time-stretch and pitch-shift, loop import, multi-take recording and comping | Planned |
| 0.16.0 | **Play it live** | Low-latency playing (computer keyboard and USB/MIDI keyboards), metronome and count-in, record MIDI, punch-in | Planned (depends on audio library tests on each system) |
| 0.17.0 | **Automation** | Draw volume, pan, effect and tempo changes over time | Planned |
| 0.18.0 | **Session players and Live Loops** | Chord track; rule-based drummer, bass, piano and guitar-style players that follow the chords; a grid to trigger loops live | Planned |
| 0.19.0 | **Sampler** | Chop, slice and play recordings as instruments; pitch-mapped samples; drum sampler; own CC0 loop pack (optional download) | Planned |
| 0.20.0 | **Master and listen** | Loudness meter, spectrum, simple auto-master (tone and loudness match, limiter), reference compare, chord detection, tempo detection | Planned |
| 0.21.0 | **Presets and templates** | Preset browser with tags and favourites, genre templates, project templates, shareable preset packs | Planned |
| 0.22.0 | **Import, export and DAW bridge** | Stems and multi-track export, MIDI import into tracks, import songs from MIDI+WAV, basic score view, MusicXML export | Planned |
| 0.23.0 | **Learn** | Original lessons (rhythm, notes, chords, scales, mixing), arpeggiator, chord trigger, tooltips and onboarding | Planned |
| 0.24.0 | **Vocals and effects II** | Offline pitch correction, gate, de-esser, phaser/flanger, bit-crusher, tape saturation, stutter and DJ-style effects, vocal chain presets | Planned |
| 0.25.0 | **Make it yours** | Custom layouts, key bindings, themes for the Studio, add-on system for open-source extensions | Planned |
| 0.26.0 | **Polish and 1.0 candidate** | Speed, stability, accessibility, full manual, complete test sweep on all three systems | Planned |

The order may change if something turns out harder, or if something matters more to you, and the table is updated whenever it does.
If a version needs a new library, it is only added after its licence is checked and written down in the release notes.
