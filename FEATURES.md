# Feature inventory: what the big music apps have, and what FirstNote does about each

This list was compiled from the public feature pages and help centres of
[Logic Pro](https://www.apple.com/logic-pro/), [FL Studio](https://www.image-line.com/fl-studio/features),
[GarageBand](https://www.apple.com/mac/garageband/) and [BandLab](https://help.bandlab.com/hc/en-us/categories/360001466574-Studio),
as they were described on 2026-12-20/21. It lists *kinds* of features only. FirstNote builds its own versions from scratch;
it never uses their sounds, presets, names, artwork or code.

Status words: **Done** (in a published version), **v0.x.0** (planned for that version, see [ROADMAP.md](ROADMAP.md)),
**Simple version** (we do a plainer, honest version of it), **Out of reach** (with the reason), **Never** (against FirstNote's rules).

**Version numbers in this table were written for the first plan; ROADMAP.md has the current order and is the one to trust.**

Where "Apps" shows initials: L = Logic Pro, F = FL Studio, G = GarageBand, B = BandLab.

## 1. Making music: sequencing and editing notes

| Feature | Apps | FirstNote |
|---|---|---|
| Multi-track projects | LFGB | **Done 0.7.0** (up to 6 tracks), more later |
| Piano roll (click in notes) | LFGB | **Done 0.7.0**, zoom and bigger range **0.8.0**; upgrades in v0.12.0 |
| Step sequencer / pattern grid for drums | LFG | **Done 0.7.0**, 16 pads **0.11.0** |
| Note length choice, grid snapping | LFGB | **Done 0.7.0** (1/16 to whole); more snaps in v0.12.0 |
| Move, resize, copy, paste, select notes | LFGB | v0.15.0 |
| Velocity (how hard each note is) | LFGB | v0.15.0 |
| Scale highlighting and scale lock | LF | **Done 0.15.0** (Write notes piano: dimmed keys, snap to scale) |
| Chord tools / chord progression generator | LF | **Chord shapes done 0.15.0** (Write notes: 9 shapes, one click), v0.16.0 (chord track), v0.18.0 (chord trigger) |
| Quantize, humanize, groove | LFG | v0.15.0 |
| Note repeat, randomized steps, probability | LF | **Probability ("chance") and hit strength done 0.11.0**; note repeat later with the arpeggiator (v0.15.0) |
| Undo / redo | LFGB | **Done 0.7.0** (Studio undo, 50 steps) |
| Arpeggiator | LFG | v0.15.0 |
| Swing | LF | **Done 0.11.0** |
| Time signature and tempo changes | LFGB | v0.16.0 |
| Smart/tap tempo | LG | **Done** (Tap on Write page); tempo detection v0.20.0 |
| Score / notation view | L | v0.20.0 (basic view) |
| Hum or sing a melody and turn it into notes | (L audio-to-MIDI) | **Done 0.7.0** |
| Piano/keyboard playing from the computer keyboard | G | **Done** (Write notes page); into Studio in v0.16.0 |
| MIDI keyboard / controller input | LFGB | v0.17.0 (depends on each computer) |
| Metronome, count-in | LFGB | v0.15.0 |

## 2. Arrangement

| Feature | Apps | FirstNote |
|---|---|---|
| Timeline of clips and patterns (Playlist / Tracks area) | LFGB | v0.16.0 |
| Song sections, naming and reordering | LG | v0.16.0 |
| Loop region, markers | LFGB | v0.16.0 |
| Live Loops / clip launching grid | LG (B has loops) | v0.18.0 |
| Track stacks / folders | L | Simple version in v0.16.0 (groups/buses) |
| Tempo / time-signature track | L | v0.16.0 |
| Flashback capture (recover unrecorded playing) | L | v0.17.0 (simple version: keeps the last minute in memory while you play, never saved unless you click) |

## 3. Instruments and sounds

| Feature | Apps | FirstNote |
|---|---|---|
| Built-in piano | LG | **Done 0.7.0**, richer modelled piano with presets **0.9.0** |
| Many built-in instruments (keys, bass, strings, pads, leads...) | LFGB | **Done 0.9.0** (19 original synthesized instruments in 7 groups) |
| Presets for every instrument, categorised | LFGB | **Done 0.9.0**, 104 instruments and 404 presets with search in **0.12.0**; tags, favourites and a Preset menu for everything **done 0.13.0** (597 factory presets) |
| Synthesizer you can shape (oscillators, filters, envelopes, LFOs) | LF | **Done 0.10.0** (original sound designer: waves, envelope, vibrato, unison, noise, FM; save to My sounds). A true filter and LFO routing may follow in later versions. |
| FM / wavetable / resynthesis engines | LF | **FM done 0.10.0**; wavetable only if tests show it is fast enough |
| Drum machine with kits and per-pad control | LFG | **Done 0.11.0** (16 pads, 5 original synthesized kits, per-pad volume/pitch/chance) |
| Drum synthesizer | L | **Done 0.11.0** (all drums are synthesized) |
| Sampler (chop, slice, play recordings as instruments) | LFB | v0.18.0 |
| Sample-based realistic pianos/bass with mic positions, pedal noise | L | Out of reach as sampled libraries (size); improved modelled piano in v0.9.0 |
| Smart/touch instruments (strumming, chord strips) | G | v0.18.0 (on-screen chord strips, strum) |
| Guitar amps, cabinets, pedalboards | LG | v0.20.0 (simple amp/drive/cabinet effects chain), not model-accurate |
| Vintage synth emulations (named after real hardware) | L | Never copied; our own synth designs in v0.10.0 |
| Library of 3000+ sounds / 2M+ cloud sounds | LF | Out of reach (size and local-only rule). Presets grow with each version. |
| Sound packs, producer packs | LFB | v0.19.0 (open-licence packs, optional downloads you choose) |
| Loops library | LGB | v0.18.0 (own CC0 loops, optional download) |
| Third-party plug-ins (VST, AU, CLAP) | LF | **Out of reach** (hosting needs C++ code; the usual libraries are GPL) |
| Sound designer chaining (rack of instruments + effects) | F | v0.20.0 (add-on system, rack presets) |

## 4. Drummers and "session players"

| Feature | Apps | FirstNote |
|---|---|---|
| Virtual drummer that follows the song (styles, fills, kits) | LG | v0.18.0 (rule-based, original patterns) |
| Bass, piano, synth, guitar session players that follow chords | L | v0.18.0 (rule-based, honest: not AI) |
| Chord track | L | v0.16.0 |
| Chord detection from audio/MIDI | L | v0.19.0 (simple music only) |

## 5. Recording

| Feature | Apps | FirstNote |
|---|---|---|
| Record from the microphone | LFGB | **Done** (since 0.4; clicked on purpose, red banner, in memory only) and into Studio 0.7.0 |
| Many audio tracks | LFGB | Up to 6 tracks in 0.7.0, raised in later versions |
| Multi-take recording, comping, quick swipe | LGB | **Done 0.14.0** (comping window: best take per bar, crossfaded); swipe on the timeline in v0.16.0 |
| Punch-in/out | LFG | v0.17.0 |
| Record MIDI | LFGB | v0.17.0 |
| Record knob/Smart Control movements | LG | v0.17.0 (automation recording) |
| Input monitoring, low-latency | LFGB | v0.17.0 (depends on each system) |

## 6. Audio editing and tools

| Feature | Apps | FirstNote |
|---|---|---|
| Waveform editor: trim, split, fade, gain | LFGB | v0.17.0 |
| Time-stretch (Flex Time) | LFGB | v0.17.0 (simple version) |
| Pitch shift / pitch editing (Flex Pitch) | LF | v0.17.0 (shift), v0.14.0 (correction) |
| Pitch correction on vocals | LB | **Done 0.14.0** (auto-tune v1: key/scale, 10 genre presets, retune speed, humanize, vibrato, range, A/B, pitch graph, key finder); version 2 in v0.20.0 |
| Smart tempo (match audio to project) | LB | v0.19.0 |
| Reverse, normalize, slice | LFG | v0.17.0 |
| Stem splitting (vocals, drums, bass...) | LF B | **Out of reach as built-in** (models are hundreds of MB). Maybe an optional add-on later. |
| Beat slicing/rearranging | LF | v0.18.0 |
| Groove track (align to another track) | G | v0.15.0 (groove templates) |

## 7. Mixing and effects

| Feature | Apps | FirstNote |
|---|---|---|
| Mixer with volume and pan per track | LFGB | volume, mute, solo **Done 0.7.0**; **mixer view with faders, live meters and master strip Done 0.15.0**; pan comes with the stereo engine (v0.16.0) |
| Buses, sends, routing, groups | LF | v0.16.0 |
| EQ | LFGB | **Done 0.13.0** (knob EQ with low, mid and high bands); a drawn curve view is planned |
| Compressor, limiter, gate, de-esser | LFGB | **Done 0.13.0**; multiband compressor and sidechain v0.16.0 |
| Reverb, delay, chorus | LFGB | **Done 0.13.0** (reverb in 4 kinds, echo, chorus); convolution-style reverb later |
| Distortion, saturation, tape, bit-crusher | LF | **Done 0.13.0** (4 distortion kinds, tape, bit crusher, exciter) |
| Phaser, flanger, filters | LF | **Done 0.13.0** (also tremolo, vibrato, ring mod, transient shaper) |
| Stutter, gating, DJ-style FX | LF | v0.20.0 |
| Step-sequenced effects | L | v0.20.0 (maybe) |
| Automation (volume, pan, effect parameters) | LFGB | v0.17.0 |
| Effect chains and presets | LFGB | **Done 0.13.0**: per-track and master rack (up to 10 effects), 75 effect presets, 57 chains, 10 master chains |
| AutoMix / auto-balance | B | v0.19.0 (simple level balancing) |
| Mastering (automatic or manual) | LB | v0.19.0 (simple, not AI) |
| Reference track comparison | B | v0.19.0 |
| Spatial audio / Dolby Atmos | L | **Out of reach** |
| Loudness and spectrum meters | LFB | v0.19.0 |

## 8. Import, export and sharing

| Feature | Apps | FirstNote |
|---|---|---|
| Export mix as WAV | LFGB | **Done 0.7.0** |
| Export MIDI | LFGB | **Done 0.7.0** (multi-track, drums on channel 10) |
| Own project file | LFGB | **Done 0.7.0** (`.firstnote`, a zip with a JSON description) |
| Export stems/tracks | LFB | v0.19.0 |
| Import MIDI/audio into a project | LFGB | v0.19.0 (audio import of WAV now; others with ffmpeg) |
| MP3/AAC export | LFGB | Optional with the free ffmpeg tool, v0.19.0 |
| Open another app's projects | L (GarageBand projects) | **Out of reach** (proprietary formats); use MIDI/WAV/stems |
| Share to social, email, ringtone | G | Never in-app (local-only); export a file and share it yourself |
| Cloud projects, collaboration, forking | B | **Never** (local-only on purpose) |
| iPad/iPhone/Android apps, remote control apps | LGB | **Out of reach** |
| Live performance rig (MainStage) | L | **Out of reach** |

## 9. Learning and help

| Feature | Apps | FirstNote |
|---|---|---|
| Built-in lessons | G | v0.20.0 (original lessons) |
| AI assistant for questions | F | Out of reach; the Help page and tooltips instead |
| Real-time feedback while you play | G | v0.20.0 (simple note-matching exercises) |

## 10. Customisation and workflow

| Feature | Apps | FirstNote |
|---|---|---|
| Themes, layouts | F | **Done** (colour schemes since 0.6.1); Studio layouts v0.25.0 |
| Keyboard shortcuts, editable | LFGB | **Done 0.8.0** (fixed set: Space, undo, save, arrows), v0.25.0 (editable) |
| Multiple monitors / detachable windows | LF | v0.20.0 |
| Templates | LFGB | v0.20.0 |
| Extension system | F (plug-ins) | v0.20.0 (open-source add-ons) |

## 11. Presets, plugins and bringing your own files

| Feature | Apps | FirstNote |
|---|---|---|
| Their factory presets, loops and sounds | LFGB | **Never** (copyrighted). FirstNote builds a large library of its own original presets instead (growing every version) |
| Studio-grade effects (EQ, compressor, limiter, gate, de-esser, reverb, delay, chorus, flanger, phaser, saturation, stereo width, mastering chain) with presets | LFGB | **Done 0.13.0** (20 effects, mastering chains); multiband, stereo width and more later |
| Read open preset and sound formats (SF2, SFZ, MIDI, CC0/CC-BY packs) with a licence check | LF | v0.18.0 |
| Import presets, setups and projects you own from FL Studio, BandLab, Logic and others, converted to the nearest FirstNote instruments and effects, with a match report | LFGB | v0.19.0 (close approximation, not identical sound; proprietary formats only as far as can be read legally and reliably) |
| Export FirstNote work to other apps | LFGB | MIDI and WAV **Done**; stems, MusicXML, DAWproject v0.23.0 |
| Load third-party plugins (VST, AU) | LFGB | **Out of reach** (licensing and host libraries) |
| Open plugin interface (CLAP, MIT) for plugins you own | LF | Study in v0.20.0, honest limits in ROADMAP.md |

## What FirstNote has that those apps do not

- **The originality check** built into the studio: "Check my song" compares your melody with open-licensed songs on your computer.
  - Musipedia: no published terms or data licence found, so we do not copy its database; 0.15.0 adds a button that opens Musipedia's own search in your browser, and an in-app opt-in search only if its owner agrees (see ROADMAP.md).
- **Fully local:** no account, no cloud, no subscription, nothing uploaded.
- **Source-available (PolyForm Strict):** you can read all of it and use it non-commercially; selling, sharing and forks need the owner's permission.

## 12. Asked for by Alex on 2026-12-21 (plain status)

| Feature | FirstNote |
|---|---|
| Multiple simultaneous mic/input channels, each to its own track, per-input meters and monitoring, switchable with a one-mic mode | v0.17.0 |
| Layout style switch (channel-rack-first like FL Studio, or track-lane-first like BandLab) | v0.20.0 |
| Open CLAP plugin hosting (offline, knob panel, helper process) | v0.19.0 |
| VST3 hosting | Study only in v0.20.0 (large C++ interface, no plugin windows inside Tk) |
| Audio Units / paid third-party plugins shipped by us | Out of reach (Mac-only, copyright). Plugins you own can be loaded if open (CLAP). |
| Much larger original loop and sample libraries | Grows every version (200 loops in v0.18.0, 500+ by v0.20.0); opt-in open-licence sample downloads |
| Collaboration by file (versions, merge tracks, shared folder you own) | v0.19.0 |
| Real-time cloud collaboration, accounts, social features | Out: needs a server, breaks "your music never leaves your computer" |
