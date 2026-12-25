# What FirstNote Studio can and cannot do (version 0.33.0)

An honest summary, written for the end of the first big run (0.7.0 to 0.20.0). The long wish list is in [FEATURES.md](../FEATURES.md) and the plan is in [ROADMAP.md](../ROADMAP.md); this page says what is really in the app today.

## What it does well

**Checking whether your music is original (the first idea of the app)**
- Compares a song file, a whole folder, a typed melody, a recording, or a whole Studio project with the open-licence songs you added to your library.
- Finds a copied tune after it was moved to another key, played at another speed, played unevenly, cut to the middle, given extra notes, or had notes left out. In our own test (16 well-known public-domain tunes hidden among 56 songs, 15 kinds of change, three runs) it found 687 of 720 changed copies as the best match and flagged none of 90 unrelated random melodies.
- Also shows tunes that only share the *rhythm*, a timeline of where in your song a match sits, and a "To change it" hint for close matches. Saved reports. A plain browser link to Musipedia (nothing is sent unless you click it).
- Everything runs on your computer. The internet is only used when you click Add, Update, Search or Check for updates.

**Making music (FirstNote Studio)**
- Up to 6 tracks of notes, drums or recordings, 1 to 32 bars with named parts (Intro, Verse, Chorus...), tempo, swing, undo, a piano roll with note velocity and a 16-pad drum grid, a volume lane for each track, Pan, and a mixer with meters.
- 196 instruments in 12 groups, 5 drum kits, 29 effects (compressor, equalizer, reverb, echo, chorus, auto-tune, vocoder, Denoise and more) in a rack of up to 10 per track plus master effects, and **1336 factory presets**.
- Right-click menus for tracks, notes and recordings, an Inspector panel, three looks (Dark, Studio grey, Light) and nine colour schemes, a designer for your own sounds.
- A **Record** page with input choice, One mic or Multi-input, gain, a level meter, a tuner, a count-in and click, hearing yourself in headphones, clean-up, takes, mic chains and a lyrics pad. Recording only starts when you click, with a red banner showing the whole time.
- A **Learn** page with ear training (intervals, chords, higher or lower) and a saved score.
- Export WAV (stereo) and MIDI for GarageBand, Logic, FL Studio or BandLab. Open MIDI files. One `.firstnote` file holds a whole song.

**Being a trustworthy app**
- Mac, Windows, Linux and Ubuntu downloads, each built, tested and started on GitHub for every version. Mac was also checked by hand on a real Mac before each public version. Windows was tested on GitHub's Windows computers only.
- Source-available (PolyForm Strict; older releases MIT), open-licence data only, no hidden network use, per-version plain-language notes, a Known issues list by system.

## What it does not do (yet)

- **It is not Logic, FL Studio or BandLab.** Those have thousands of sounds, years of plugins and huge teams. FirstNote Studio is a small, honest, local studio: good for sketching songs, recording a hum or a take, cleaning it up, and checking originality.
- **The sound engine is mono.** Pan places a track left or right, and WAV export and playback are stereo, but instruments and recordings are mono and there are no stereo-width effects.
- **Limits of size:** 6 tracks, 32 bars, 5 minutes per recording.
- **Not built:** a channel rack with patterns and a playlist (arrangement beyond the bar grid), a sampler, SoundFont (SF2) and SFZ loading, a loop browser and loop packs, session players that follow chords, a clip-launch performance mode, time-stretching and pitch-shifting of recordings, live playing into the Studio from a MIDI keyboard (the Write notes page has an on-screen and computer-keyboard piano), automation of knobs other than volume, plug-in hosting (VST3, CLAP), importers and exporters for other apps' presets, collaboration by file, a layout switch (rack-first or lanes-first), a built-in loudness meter and auto-master.
- **Recording:** there is no latency test, no punch in/out and no take comping window beyond the simple "Comp" picker. Hearing yourself has a small delay and needs headphones. Multi-input was tested with a simulated interface only.
- **The originality check only knows the songs in your library** (free collections you add). It is an early warning, not legal advice. It finds a copy in 95% of our test cases, but it finds only 21 of 48 when a quarter of the notes are missing, and it does not compare chords, lyrics or audio recordings of the same song by other performers.
- **Mac and Windows downloads are not notarized or signed with paid certificates**, so a Mac needs one command (`xattr -cr`) the first time, and Windows shows a SmartScreen warning. A paid certificate is an optional later step.

## Where to go next (suggested order)
1. Channel rack, patterns and a longer playlist, with a real stereo engine (the biggest gap).
2. A sampler with SoundFont and SFZ import, and a loop browser with original loop packs.
3. Live playing from a MIDI keyboard and from the computer keyboard, a latency test, punch in/out.
4. More automation (any knob), auto-master and a loudness meter.
5. Paid code signing and notarization, if you want the first-open steps gone.
