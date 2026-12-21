# FirstNote Studio roadmap: from melody checker to a full, simple music studio

FirstNote Studio (called FirstNote until 0.11.0) started as a tool that checks whether your melody sounds too close to an existing song.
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
5. **Every version is tested** (full test suite, diagnostic, built app launched, a random-click stress test) and checked on a real
   Mac (with the test copy closed afterwards). Windows is tested on GitHub's Windows computers only, and the release notes say so.
   Release notes are short and in plain language.
6. **Every version also brings, as standing items:** a visible look upgrade (cleaner, more advanced, original design), a refined
   icon, a bigger catalogue (more instruments, more effects, more presets, with the counts in the release notes) and improvements to
   what shipped before.

## The target

Alex's goal for FirstNote Studio: **all a producer needs is a microphone and this software.** That means a full vocal chain
(mic recording, takes and comping, pitch correction, compression, EQ, de-essing, reverb), instruments, drum kits, loops and beat
packs written by us, a big effects set, mastering, and export. FirstNote Studio will get a long way toward that, but it will not
match the biggest commercial studios in sound quality or depth; each release's notes say honestly where it falls short.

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

Each version has one main theme **and** a bundle of other features from different areas, so every release brings several new
things (the "Also in this version" lists). Anything in [FEATURES.md](FEATURES.md) that is realistic is scheduled below; whatever is
not here is marked there as out of reach, with the reason.

Status key: **Done** (published), **Next**, **Planned**.

### Published

- **0.7.0 Studio.** Up to 6 tracks, piano roll, drum grid, 5 sounds, tempo, record a take, hum to notes, WAV/MIDI export, `.firstnote` files, "Check my song". **Done**
- **0.8.0 Workspace.** Full-window layout, transport bar, zoom, shortcuts. **Done**
- **0.9.0 Instruments.** 19 instruments, 60+ presets, sound browser. **Done**
- **0.10.0 Sound designer.** Your own sounds, My sounds, flat sliders. **Done**
- **0.11.0 Beat maker.** 16 pads, 5 kits, accents and ghosts, per-pad settings, swing, 10 presets. **Done**
- **0.11.1 New name.** The app is FirstNote Studio; new file names; copyable error box; random-click stress test fixes. **Done**

### Coming (the plan up to 0.20.0)

Each line is a theme plus the other things that ship with it. The standing items (look upgrade, icon, bigger catalogue,
improvements) are in every version and are not repeated below.

- **0.12.0 Instruments II.** *Ready now.*
  104 instruments in 12 groups (guitars, basses, bowed strings, synth leads/pads/plucks, brass, woodwinds, mallets, world, voices), 400+ presets,
  plucked-string model, per-track tuning (octave, semitones, fine tune, attack, release, tone), first effects (drive, chorus, echo, reverb),
  sound-browser search, colour-coded tracks, level meter, refined icon, clean close on quit signals.
- **0.13.0 Plugin rack and Preset menu.**
  A rack on every track and on the master with add, remove, reorder, bypass and tunable knobs. About 20 effects: parametric EQ, compressor,
  limiter/maximizer, gate, de-esser, four reverbs (room, hall, plate, spring), echo, chorus, flanger, phaser, distortion, tape saturation, resonant
  filter, tremolo, vibrato, bit-crusher, ring modulator, exciter, transient shaper. One **Preset menu** with categories, tags, search and
  favourites for instruments, effect chains, drum kits and whole tracks, plus saving your own. First 100+ original rack presets (vocal, guitar, bass, drums, master).
- **0.14.0 Vocal tuning and the mic chain.**
  **Pitch correction ("auto-tune") version 1:** key and scale, genre presets (pop, hip hop/trap, R&B, rock, country, electronic, natural),
  amount, retune speed (natural to hard snap), humanize, vibrato control, formant keeping, note range, bypass and A/B. Effects on recorded
  audio tracks, takes and simple comping, a tuner, harmonizer, vocoder, vocal chain presets.
- **0.15.0 Synth workstation and piano roll pro.**
  Two oscillators, filter, envelopes, LFOs, unison, arpeggiator; a tunable instrument panel. Select/move/resize/copy notes, velocity lane, snap, scale lock,
  chord stamps, quantize, humanize, MIDI import, metronome and count-in, tap tempo, idea generator.
- **0.16.0 Arrangement and mixer.**
  Timeline with clips and patterns, sections, loop, markers, tempo and time-signature changes, chord track; stereo and pan, channel strips, buses,
  sends, master, per-channel meters, sidechain, stereo effects (ping-pong echo, auto-pan, stereo width), multiband compressor.
- **0.17.0 Play live, audio editing and automation.**
  Low-latency live playing from the computer keyboard and USB MIDI keyboards, **mic monitoring**, punch-in recording; waveform editing, trim, split, fade,
  normalize, time-stretch and pitch-shift; draw and record automation for any knob.
- **0.18.0 Session players, loops and the sampler.**
  Rule-based drummer, bass, piano and guitar players that follow the chords; a clip-launch grid; loops and beat packs written by us; a sampler
  (your own sounds, chop and slice) that also reads **SoundFont (SF2) and SFZ** sets with a licence check shown first.
- **0.19.0 Master, listen, and the importers/exporters.**
  Auto-master, spectrum analyzer, loudness meter, reference compare. The **Preset Importer/Exporter** and the **Plugin Importer/Exporter** (see below), plus stems, MusicXML and DAWproject export.
- **0.20.0 Learn, make it yours and polish.**
  Lessons and ear training, custom layouts and key bindings, MIDI learn, accessibility; pitch correction version 2; a full feature audit against FEATURES.md and a
  final summary of what FirstNote Studio can and cannot do.

### Preset Importer/Exporter and Plugin Importer/Exporter (0.19.0)

Goal: bring in presets, plugin setups and projects you already own from FL Studio, BandLab, Logic and similar apps, and convert them to the
**closest FirstNote instruments and effects**, and send your FirstNote work back out. We ship none of those apps' sounds or presets;
the tools only read the user's own files.

1. **Open, documented formats first (exact):** MIDI, WAV/AIFF audio stems, MusicXML, SF2/SFZ sample sets, and the open DAWproject project format.
2. **Proprietary formats (best effort):** FL Studio `.flp`/`.fst`, Logic projects and patches, BandLab exports. Only what can be read legally and
   reliably (usually tracks, notes, tempo, names). Licences and terms are checked before each is added, and the app says plainly what could not be read.
   Plugin preset files such as `.fxp/.fxb` hold values only that plugin understands, so they convert only for plugins we know.
3. **Mapping step:** reads which instrument and effect a preset or plugin chain uses, picks the nearest FirstNote instrument or effect and settings,
   and shows a **match report**: matched, approximated, or could not convert.
4. **Honest limit:** notes, timing and arrangement carry over exactly; the *sound* is a close approximation, not identical, because the
   sound engines differ. Only embedded samples or SoundFonts can give an identical sound.

### Plugin interface (study in 0.20.0)

Loading outside plugins would use an open standard such as CLAP (MIT licence), only for open plugins the user owns. Realistic limits:
hosting native plugins from Python is hard, VST and Audio Units are out of reach (licensing and host libraries), and any plugin host library must be
MIT-compatible. This is a study first; FirstNote Studio does not claim to load Logic, FL Studio or BandLab plugins or preset files.

### After 0.20.0

Anything in [FEATURES.md](FEATURES.md) that is realistic and still missing moves to 0.21.0 and later.

The order may change if something turns out harder or matters more to you, and this page is updated whenever it does.
If a version needs a new library, it is only added after its licence is checked and written down in the release notes.

## Release gate (Alex's rule, 2026-12-21)

Only working versions are published, and fixes happen before publishing, not after.
1. Push the version. GitHub runs all tests, the random-click test and starts the built app on Mac, Windows (GitHub's Windows computers only) and Linux. The release is created as a **pre-release / test version** (not latest, not on the site, not offered by Update now).
2. A Mac check runs on Alex's real Mac on that exact download (checksum, signature, --version, selfcheck, click-through, normal quit). One per version. The test copy is closed afterwards.
3. Any bug found is fixed first (a new test version of the same number if nothing was public yet).
4. Only then the `publish` workflow (Actions > publish > Run workflow, type the version) runs `tools/publish_release.py` and makes it public. Sessions cannot edit releases themselves; GitHub's own workflows can (Alex approved this, 2026-12-21).
5. Every known bug of every version is kept in `docs/known-issues.json` (-> KNOWN_ISSUES.md, download page, release notes). Update it every release, by system.
