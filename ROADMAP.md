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
   **Alex (2026-12-21): every version looks visibly different and better than the one before** (new or reworked screens, polish, refined colours and icon), kept usable so changes improve rather than confuse, with **before and after screenshots** in the release notes. 0.15.0 is the first big redesign.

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
  GPL, which clashes with FirstNote's own license); Dolby Atmos/spatial audio; MainStage-style live rigs; iPad/iPhone/Android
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
- **0.12.0 / 0.12.1 Instruments II.** 104 instruments, 404 presets, tuning knobs, sound search, colour-coded tracks, level meter, icon v2, clean quit. 0.12.0 failed to build on Windows (our test mistake), 0.12.1 is the fixed release. **Done**
- **0.13.0 / 0.13.1 Plugin rack and Preset menu.** 20 effects, rack per track and master, 597 factory presets, Preset menu, cleaner look. 0.13.0 was a test version (never public); 0.13.1 is the release. **Done (public)**

### Coming (the plan up to 0.20.1)

Each line is a theme plus the other things that ship with it. The standing items (look upgrade, icon, bigger catalogue,
improvements) are in every version and are not repeated below.

- **0.13.1 Polish and fixes.** Fixes for anything found by the Mac check of 0.13.0, icon v3, cleaner Studio look, more presets and effect presets. *Then pause until Alex says continue.*
- **0.14.1 (= 0.14.0 + two look fixes)**: **Done: public latest (2026-12-21).**
- **0.14.0 Vocal tuning, voice effects and comping.** *Held back (Mac check found two small look issues); shipped as 0.14.1.*
  **Auto-tune version 1** as a rack effect (key and scale with key finder, 10 genre presets, amount, retune speed, humanize, vibrato keep, note range, bypass and A/B,
  formants kept), harmonizer, robot voice, vocoder, 19 vocal chains, **comping** (pick the best bar from each take), 14 more instruments, tidier look.
- **0.15.0 The new look, Write notes, the mixer view and a better originality check.** *Shipped as 0.15.1 (0.15.0 passed the Mac check but was held back for three small fixes). In the gate, see docs/RESUME.md.*
  **Done in 0.15.0:** a whole new look (new colour system, side rail with drawn icons, new top bar, new panels, buttons, segmented switches, LCD clock, new piano-roll well); a new logo and icon (version 4, glass tile with a glowing F-note and level bars);
  **Write notes rebuilt** (up to 6 parts, every Studio instrument per part, drums part with kits and patterns, chords written as `C4+E4+G4` or picked with one click, scale highlight and lock, Save to the Studio, From the Studio, Save piece, MIDI in and out);
  **Mixer view** (a strip per track with fader, live meter, Rack, Mute, Solo, and a master strip); **Check this project** (each melody track and the whole song) and an **accuracy test** (`tools/accuracy.py`) with numbers in the notes; octave-jump matching;
  the **Musipedia button** (opens their website on your click); 12 more instruments (130), 4 more effects (28: gater, octaver, auto-wah, resonator), 10 more effect chains and 10 more track setups (776 presets).
  **Moved to 0.16.0 so they are done properly:** the 44.1 kHz stereo engine (pan, stereo effects), the channel rack and patterns (they need the stereo engine and the playlist to make sense).
- **0.16.0 A smooth logo, a sharper originality check, a visible polish.** *Built and in the gate (see docs/RESUME.md).*
  **Done in 0.16.0:** the logo redrawn smooth (rounded mark, crisp edges, 512 px artwork, drawn at exactly the size shown in the top bar; on a Mac it is drawn with vector lines so it is sharp on Retina screens);
  the **rhythm-only search** (a tune re-written on other notes is found by its long and short notes, with strict rules so plain rhythms do not count), the **match timeline** strip, a tip for old libraries to rebuild the index;
  the piano roll with shaded bars and glowing notes, play/stop/record symbols on the buttons.
  **Chord-progression similarity is NOT done:** the library only keeps the melody line, so the harmony would be a guess and the most common chord patterns would flag almost every pop song. It needs the real chords (arrives with the multi-track library in a later version).
  **Honest scope note:** the stereo engine, channel rack, patterns and playlist were too large to do properly in the same version; they are now 0.17.0, and later versions move one number later or merge so the finish line stays 0.20.1.
- **(moved to 0.19.0) Stereo engine, channel rack, patterns, playlist (arrangement) and piano roll pro.**
  *Engine first:* 44.1 kHz **stereo** (pan, stereo effects) instead of 22 kHz mono. **Channel rack:** one row per instrument or drum sound with mute, solo, volume, pan and a 16-step sequencer on the row.
  **Patterns:** Pattern 1, 2, 3... each holding the notes and steps of every channel; copy, rename, colour. Mixer pan, sends and buses arrive here too.
  A timeline where patterns, audio recordings and automation clips are placed, moved, split and looped, with loop region, markers, tempo and time-signature changes, zoom and a chord track.
  Piano roll pro: select, move, resize, copy, velocity lane, snap, scale lock, chord stamps, quantize, humanize, ghost notes of other channels, MIDI import.
- **0.17.0 and 0.18.0 Recording studio view, right-click menus, inspector, Denoise (0.17.0, published) and the Record page with the mic setup panel, takes, tuner, count-in, Multi-input, audio menu extras and Studio grey (0.18.0). *Done.* Still to come from this plan: headphone monitoring, latency test, punch in/out, automation lanes, live playing (0.19.0).**
  A recording view with input choice, big record button, input level meter, count-in and metronome, punch in/out, **mic monitoring**, takes list with the comping window, a live tuner and a vocal-chain picker.
  **Multiple mic and input channels, switchable:** a toggle between *One mic* (simple) and *Multi-input* (every input of your audio interface recorded at the same time, each to its own track, with its own meter, monitor, arm button and vocal chain). Recording only starts when you press Record, with the red banner always visible; nothing records in the background.
  Low-latency live playing from the computer keyboard and USB MIDI keyboards. Waveform editing (trim, split, fade, normalize, time-stretch, pitch-shift) and automation clips for any knob.
- **0.18.0 Browser, sampler, loops, session players and the synth workstation.**
  A side browser (sounds, presets, patterns, samples, loops) you can drag from. Sampler with chop and slice, **SoundFont (SF2) and SFZ** with a licence check, loops and beat packs written by us,
  rule-based drummer/bass/piano/guitar players that follow the chords, a clip-launch grid, and a tunable synth workstation (two oscillators, filter, envelopes, LFOs, unison, arpeggiator).
  **Bigger libraries, within our rules:** original loops and beat packs written by us (grown every version: a first pack of 200 loops here, 500+ by 0.20.0), plus **optional, opt-in downloads** of open-licence sample sets (CC0 / CC-BY SoundFonts and SFZ, each shown with its licence and size before you choose it, never bundled, never automatic).
- **0.19.0 Master, listen, more effects and the importers/exporters.**
  Auto-master, spectrum analyzer, loudness meter, reference compare; multiband compressor, sidechain, convolution-style reverb, stereo width, ping-pong echo, stutter and more effects.
  The **Preset Importer/Exporter** and the **Plugin Importer/Exporter** (see below), plus stems, MusicXML and DAWproject export.
  **Open plugin hosting (CLAP):** load free CLAP plugins you own (CLAP is an open, MIT-licensed standard) as effects and instruments, run in a separate helper process so a bad plugin can't crash FirstNote Studio; you get a generic knob panel for each plugin's parameters (plugin windows come later).
  **Collaboration by file, no server:** save versioned snapshots, send the `.firstnote` file by any means you like, and **merge** a friend's tracks into your song (their changes appear as new tracks to accept or drop); optional use of a shared folder you already have (iCloud, Dropbox, Syncthing) with safe save-as-new-version so nobody overwrites anyone.
- **0.20.0 Learn, make it yours and polish.**
  Lessons and ear training, custom layouts and key bindings, MIDI learn, accessibility; a **layout style switch** (a channel-rack-first layout like FL Studio, or a track-lane-first layout like BandLab; same features, you pick how they are arranged); a study of VST3 hosting; pitch correction version 2; a full feature audit against FEATURES.md and a
  final summary of what FirstNote Studio can and cannot do.
- **0.20.1 Final fixes.** Anything the Mac check or users find in 0.20.0, then the last full summary to Alex (what exists, honest quality limits against the biggest commercial studios).

**The revamp Alex asked for (2026-12-21): "a mix between FL Studio and BandLab, with every feature both have, recording that looks like those".**
The look and workflow follow those apps' *ideas* (a channel rack, patterns, a playlist, a mixer with inserts, a recording view, a loop browser), but every screen, sound, icon and line of
code is original to FirstNote Studio. Each version also gets a visible look upgrade and more effects and presets. What is realistic, and what stays out, said plainly (Alex asked for all of it):
- **Third-party plugins:** open CLAP plugin hosting is planned for 0.19.0 (offline, generic knob panel, helper process). VST3 hosting is only studied in 0.20.0, because it is a large C++ interface and plugin windows can't live inside our window. **Audio Units are Mac-only and stay out. Paid plugins from other companies cannot be shipped or copied, and plugins that are not open have to be bought by you; we only load ones you own.**
- **Sound libraries:** we cannot match thousands of professionally recorded samples. We write original loops and packs every version, and offer opt-in downloads of open-licence sample sets with the licence shown first. The apps' own factory libraries are copyrighted and never copied.
- **Collaboration:** real-time cloud collaboration needs a server, accounts and hosting, which breaks "your music never leaves your computer", so it **stays out**. File-based collaboration (versions, merge, shared folder you already own) is planned for 0.19.0.
- **Social features** (profiles, feeds, community) stay out for the same reason.


### The headline feature: Check my song (originality), better in every version

Alex's words (2026-12-21): the originality check is the biggest selling point, together with being a premium studio. So **every version improves it**, and every release's notes
say what changed and show **honest accuracy numbers from our own tests** (for example "found 37 of 40 changed copies"; the test copies are made by moving, speeding up, and changing notes of known tunes).

**What it is, plainly (written in the app and the notes every time):** it finds *musical similarity* (melody, rhythm and chords) between your song and the **open-licence reference library on your computer**.
It is an early warning, **not a legal ruling**, and it can only find similarity to songs that are in that open library (it does not know every song in the world and it ignores lyrics).
Only small fingerprints of open-licence songs are stored, never the songs themselves, and nothing is sent anywhere.

Standing items for every version: better matching accuracy; a bigger open reference library (open licences only, fingerprints only, each source credited); clearer match reports; check from inside the studio on the current project; and the accuracy numbers.

**Musipedia (Alex asked 2026-12-21; checked the same day):** Musipedia (run by Rainer Typke since 1997) lets anyone add and edit entries, and offers a public SOAP search interface
(`www.musipedia.org/soap`: search by melody, rhythm or contour, up to 100 results, needs a Musipedia login). But I found **no published terms, no data licence, and no rate limits**, and the entries are user-contributed with unstated copyright.
So we will **not** copy, bundle or scrape the Musipedia database. Plan:
1. **0.15.0:** an **opt-in "Also search Musipedia" button** in Check my song that opens Musipedia's own search page in the user's browser with the tune's contour filled in. The user clicks it; nothing is sent by us in the background.
2. **Only if Musipedia's owner agrees in writing** (Alex or I can write to them; the search service is theirs to allow): an in-app opt-in "Search Musipedia online" that sends only the contour/notes the user typed or picked (never audio, never a project), shows what will be sent, is off by default, and credits Musipedia. Until then it stays a plain browser link.
3. Open-licence libraries stay the only data we store (fingerprints only).

Planned steps:
- **0.15.0:** a **Check this project** button inside the Studio that checks each track and the whole mix, with a per-track result; an **accuracy test harness** (`tools/accuracy.py`) that makes changed copies of known tunes and prints how many are found, reported in the notes from now on.
- **0.16.0:** **chord-progression similarity** (the harmony as a fingerprint, key-independent), and **rhythm-only similarity** shown beside the melody result; a bars-by-bars **match timeline** showing where in your song each match sits.
- **0.17.0:** a bigger open library (more open-licence collections such as public-domain folk, hymn and classical sets, each with its licence shown), and similarity that survives a different instrument, tempo change and swing.
- **0.18.0:** **side-by-side listening**: hear your passage and the matching passage one after the other, with the notes shown together, and a **what to change** hint (which notes or beats drive the match).
- **0.19.0:** a saved **originality report** (text and web page) for your records, scores calibrated against the test numbers, and checking of exported stems.
- **0.20.0 / 0.20.1:** a full accuracy audit with published numbers and the limits written down plainly.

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
license-compatible with FirstNote (permissive, e.g. MIT or BSD). This is a study first; FirstNote Studio does not claim to load Logic, FL Studio or BandLab plugins or preset files.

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

## Studio revamp plan from research (Alex, 2026-12-21: "more features from FL Studio and BandLab, look at their menus and pages, sidebar with mic tuning, right-click options like denoise, a UI that mixes FL Studio / BandLab / Logic Pro")

**Method and rule.** Read-only study of the makers' public pages and manuals (BandLab help centre and Studio FAQ, the FL Studio online manual, the Logic Pro user guide). We take the *workflow ideas only* (what a menu offers, where a tool lives). Every screen, icon, colour, sound, algorithm and line of code is original to FirstNote Studio; no screenshots, presets or art are copied. Sources used: help.bandlab.com (Denoise, Voice Cleaner, input and latency settings), blog.bandlab.com/studio-faq (Track View, track menu, AutoPitch, automation, lyrics), image-line.com FL Studio manual (Browser, Channel Rack, Playlist, Piano roll, Mixer, per-window menus, detach, performance mode), support.apple.com Logic Pro guide (Library, Inspector, Smart Controls, Tracks area region actions, take lanes).

**What the three apps share that we lack (found in the study), grouped by the Alex asks:**
1. **A docked layout (a mix of the three).** Left sidebar = a *Browser* with tabs (Sounds, Presets, Loops and samples, Files, Projects), as in FL's Browser and Logic's Library and BandLab's sound panel. Right panel = an *Inspector* for the selected track or region (name, colour, sound, volume, pan, input, effects list, sends), as in Logic. Centre = the arrangement (playlist / track lanes). Bottom = a switchable dock: piano roll, mixer, channel rack (FL), smart knobs (Logic's Smart Controls: 8 big macro knobs for the sound). Every panel can be hidden, resized, or popped out as its own window (FL's *Detach*).
2. **Mic and input setup sidebar (BandLab style).** Input device choice, input level meter, **monitor toggle** (headphones only warning), **latency test and fix**, count-in and metronome, tuner, and the **One mic / Multi-input** switch Alex asked for. Everything off until you press Record; the red banner stays.
3. **Right-click (context) menus everywhere.**
   - *Track header:* Rename, Colour, Duplicate (with or without content), Mute / Solo / Solo-safe, Collapse, Move up / down, Freeze (render to audio), Bounce, Group, Delete, Set input, Add effect.
   - *Audio region / take:* **Denoise** (BandLab's one-click region action), **Voice cleaner** (noise + de-ess + tone in one go), Normalize, Gain, Reverse, Fade in / out and crossfade (Logic), Split at playhead, Trim, Loop, Duplicate, Mute, Pitch / speed, Detect tempo, Bounce, Take lanes and comp (Logic and BandLab).
   - *Note / pattern clip:* Quantize, Humanize (BandLab), Transpose, Velocity, Legato, Scale snap, Chord stamp, Duplicate, Alias (a linked copy, Logic), Make unique, Colour.
   - *Mixer strip:* Rename, Colour, Insert slot menu (replace, move, bypass), Send routing, Link, Mono / stereo, Phase flip, Reset.
   - *Piano roll:* tool menu (draw, select, slice, mute), ghost notes of other channels (FL), stamp chords and scales.
4. **Channel rack, patterns, playlist and performance mode (FL).** Planned already (0.17.0), plus time markers, detachable windows, and a clip-launch grid (performance mode).
5. **Vocal chain and pitch tools (BandLab).** AutoPitch-style one-click correction exists as Auto-tune (0.14); add a *Voice cleaner* chain and a *Denoise* effect.
6. **Automation lanes for volume, pan and any effect knob (BandLab, FL, Logic).**
7. **Lyrics pad (BandLab)** that scrolls with the song and sits beside the recording view.

**Prioritised list and versions** (the plan from 0.17.0 now carries this; finish line stays 0.20.1, so some items merge):
| Priority | Feature | Version |
|---|---|---|
| 1 | **Right-click menus** on tracks, notes and the mixer (the table above, first the items that need no new engine) + keyboard shortcuts shown in the menus | 0.17.0 |
| 1 | **Docked Studio shell**: left Browser sidebar, right Inspector, bottom dock (piano roll / mixer), panels hide, resize and detach | 0.17.0 |
| 1 | **Denoise effect and region action** (original spectral noise reduction that learns the noise from the quietest part), **Voice cleaner** chain | 0.17.0 |
| 1 | Stereo engine, channel rack, patterns, playlist, time markers | 0.17.0 and 0.18.0 |
| 2 | **Recording view with the mic setup sidebar**: input choice, level, monitor, latency test, noise-gate toggle, tuner, count-in, metronome, One mic / Multi-input | 0.18.0 |
| 2 | Audio region right-click: normalize, reverse, fade, crossfade, split, trim, loop, take lanes and comp, freeze, bounce | 0.18.0 |
| 2 | Automation lanes and clips | 0.18.0 |
| 3 | Smart knobs (8 macro knobs per sound), loop browser and Looper-style loop packs written by us | 0.19.0 |
| 3 | Performance mode (clip launch grid), session players | 0.19.0 |
| 3 | Lyrics pad, layout presets (FL-style rack-first, BandLab-style lanes-first, Logic-style inspector) | 0.20.0 |
| 4 | Importers/exporters, CLAP hosting, collaboration by file | later in 0.19 to 0.20 as planned |

**Honest limits.** We copy no assets, so it will look like *our* studio that works the way these apps work. Logic's and FL's depth (thousands of sounds, years of plugins) cannot be matched; the aim is a coherent, fast, local studio with the same kinds of tools in the same kinds of places.

## The road to 1.0 (Alex, 2026-12-22: "continue until version 1.0 ... almost 80 versions down the line ... keep making it better and looking better with each update until it is better than all the others")

Versions after 0.20.1 are numbered 0.21.0, 0.22.0 ... up to 0.99.x, then **1.0.0**. Every one follows "The rules every version follows" and the release gate above: several features, a visibly better look, a refined icon, bigger catalogue with counts, tests, random-click test, Mac check on the official build, 4-system build on GitHub, plain release notes with before/after pictures, Known issues update, and "Check my song" more accurate (real numbers from `tools/accuracy.py`). No publish questions: a version that passes the whole gate with no bugs is published; bugs are fixed first. This is a plan by stage; each version's exact list is written when it starts, from what Alex has asked for and what the last Mac check showed.

| Stage | Versions | Theme (what Alex will notice) |
|---|---|---|
| A. Finish the basics | 0.20.1 to 0.29 | Fixes from Mac checks, honest summary (docs/STATUS.md), channel rack and patterns, playlist/arrangement, markers, layout presets (FL-style / BandLab-style / Logic-style), MIDI learn, undo everywhere |
| B. Sound | 0.30 to 0.39 | Sampler and SF2/SFZ import, more original instruments (target 300), drum kits, synth with modulation, arpeggiator, session players, loop packs we write ourselves |
| C. Audio | 0.40 to 0.49 | Take lanes and comping, time-stretch, pitch correction v2, vocal tools, freeze/bounce, better denoise, latency tuning, stereo everywhere |
| D. Mixing and mastering | 0.50 to 0.59 | Sends/buses, sidechain, EQ analyser, loudness meter, mastering chain with reference compare, 1,500+ presets, plugin importer/exporter (reads only files the user owns) |
| E. Look and feel | 0.60 to 0.69 | New design pass every version: spacing, motion, themes, icons per feature, smooth vector logo at every size, big-screen and small-screen layouts, accessibility (keyboard-only, contrast, text size) |
| F. Check my song 2 | spread across all stages | Chord and rhythm similarity, bigger fingerprint library (open data only), audio-to-audio matching, plain-language "what to change" hints; accuracy numbers go up in every release notes |
| G. Learn and share | 0.70 to 0.79 | Ear training and theory lessons, templates, project export to open formats (MIDI, MusicXML, DAWproject, stems), collaboration by file |
| H. Polish for 1.0 | 0.80 to 0.99 | Speed and memory on old laptops, installer sizes, every page fit-tested on small screens, full Known-issues clean-up, documentation and website rewrite, long random-click runs, final Mac/Windows/Linux/Ubuntu checks |
| 1.0.0 | | The release: everything above stable, honest comparison page ("what it does well, what others do better"), no open Known issues that lose user work |

**Honest note.** "Better than all the others" is a direction, not something a number proves: bigger commercial apps will keep more sounds and plugins. FirstNote Studio aims to win on being fully local, free and open, simple, fast to learn, and having the originality check built in. Each version's notes say plainly what is done and what is not.
