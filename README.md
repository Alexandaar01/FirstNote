<p align="center"><img src="assets/icon-256.png" width="128" alt="FirstNote Studio icon"></p>

# FirstNote Studio

Check your melodies and beats for likeness to existing songs, before you release them.
**Your music never leaves your computer.** All listening and comparing happens on your desktop:
no server, no account, no cloud. Internet use is optional and only happens when you click for it.

> This is an early-warning tool, not legal advice. No tool can prove a melody is 100% original.

## What it does

1. **Listens** to your file (WAV, MP3, M4A, FLAC, MIDI...) and writes down the melody notes and the beat.
2. **Searches your local song library** for melodies with the same shape. Matches still count after
   a change of key or tempo, and a borrowed hook inside a longer song is still found.
3. **Compares drum patterns** too (many songs share beats, so these are shown as information).
4. **Shows a report**: how close each match is, which song, and where in both songs.
5. **Search the web on the engines you choose**: Google, Bing, DuckDuckGo, Brave, Yahoo, Startpage, Ecosia, Yandex, YouTube, WhoSampled, the Musipedia melody search, or any engine you add. Pick one or several (more engines, wider search) and which browser opens them (Chrome, Safari, Firefox, Edge, Opera, Brave, Vivaldi). You choose the first time you search.

## Record (optional)

The **Record** page (left rail) is a small recording desk for singing, humming or playing into a microphone. It is built so you stay in control:

- **Nothing records until you click Record** (or Test the microphone). The app never opens the microphone at start-up,
  in the background, or when you open the Record page. It doesn't even ask your computer for
  microphone permission until your first click. Leaving the page turns the microphone off.
- **You can always see it.** While the microphone is on, a red banner shows across the top of the app
  (**RECORDING**, or **MICROPHONE ON - not recording** while you only test the level), the window title starts with a red dot, and a live meter and timer run.
- **Mic setup panel:** pick the **input**, switch between **One mic** and **Multi-input** (every input of an audio interface recorded at once, each to its own take, each with its own meter and On/Off),
  set the **input gain**, see a clear level hint (too quiet, good, clipping), use the **tuner** (note, cents sharp or flat), a **count-in** (1 or 2 bars) and a **click** at your tempo (use headphones),
  and let the app **clean up each take** with the Denoise effect (Light or Voice) as soon as you stop.
- **Takes** (the newest 8) are listed with a waveform. Play, **Use in Studio** (an audio track), **Turn into notes** (your hum becomes a melody track), **Check it**, and right-click a take for Denoise, Normalize, Fade, Trim,
  five factory **mic chains** (podcast voice, demo vocal, acoustic guitar, phone-recording rescue, hum a melody), Save as WAV and Delete.
- **It stays on your computer.** Takes are held in memory only. They are never uploaded or forwarded, and
  they are never saved unless you click **Save as WAV** or put them in a song and save it. Closing the app throws them away.
- **It can't be left running.** A recording stops by itself after 5 minutes.
- On a Mac the permission box says: "FirstNote Studio uses the microphone only when you click Record..."
- Recording needs the free `sounddevice` add-on (already included in the downloadable apps). On Linux, install
  `libportaudio2` too. `tests/test_record.py` checks all of the above.

## Shortcuts

**Ctrl+O** (Cmd+O on a Mac) open a file, **Ctrl+1 to 7** switch pages, **Ctrl+Enter** check the melody you are writing. After a check you can **Hear what FirstNote Studio heard** and **Save report**, and your **Recent files** are listed on the first page. **Check a folder** checks up to 50 files at once, and the **History** page keeps the results (on your computer only; save them as a spreadsheet). The **Help** page explains every result.

## Write notes by hand

Open **Write notes** to write a whole piece in **parts** (up to 6). Every part is a line of notes (type them, click the piano, or play your
computer keyboard) in **any Studio instrument**, or a **drums** part on a 16-step pad grid with the Studio's kits and patterns. Write chords by joining notes with `+`
(`C4+E4+G4:2`) or pick **Chords** (major, minor, 7th, ...) and click one key. Pick a **Scale** to dim the keys outside it. **Play** hears the whole piece,
**Save to the Studio** sends it to the Studio as tracks (**From the Studio** brings a song back here), and **Save piece / Save MIDI / Save WAV** keep it. **Check this melody** compares the main line with the library.

Play it with your computer keyboard too: **A S D F G H J** are the white keys and **W E T Y U** the black keys (click the Octave buttons to change range). Use **Tap** to set the tempo by tapping along, **Undo/Redo/Clear**, and **Octave up/down** or **Up 1/Down 1** to move the whole tune. A live line under the box tells you how many notes you have, and points out anything it can't read.

Text format: `C4 D4 E4:0.5 F#4:0.5 G4:2 R Bb3` (note + octave, middle C is C4; the number after `:` is
the length in beats, default 1; `R` is a rest; `|` bar lines are optional). From the command line:
`firstnote check-notes "C4 D4 E4 F4 G4" --beat "x...x...x...x..." --save idea.mid`

## FirstNote Studio: make a song

Open **FirstNote Studio** (it takes over the whole window; **< Back** returns) to build a song with up to 6 tracks. Click notes into the **piano roll** (pick a note length first), fill the
**drum machine** (16 pads, 5 kits, accent and ghost hits, per-pad volume/pitch/chance, swing) by hand or with one of 10 presets (Four on the floor, Backbeat, Hip hop, Trap, House, Funk...), choose a sound for each melody
track in the **sound browser** (250 instruments and 500+ presets in 12 groups, with a search box), press **Tune** for tuning knobs, **Rack** for the effects rack (29 effects (Denoise is new) including auto-tune, harmonizer, robot voice and vocoder, up to 10 per track, plus **Master effects** for the whole song), open **Presets...** for 1701 factory presets with search and favourites, or press **Design a sound...** to shape your own (wave, fade, vibrato, width, noise, FM) and **Save to My sounds**, set each track's volume, and use **M**ute and **S**olo. Songs are 1, 2, 4, 8, 16 or 32 bars (name the parts with the Parts strip)
at 40 to 300 BPM. **Play** shows a moving playhead, **Undo** steps back, and **Check my song** compares your melody with the
library like the other pages do.

- **Record a take** goes to the Record page (nothing records until you click Record). Afterwards choose
  **Use in Studio** (it becomes an audio track) or **Turn into notes** (what you hummed becomes a melody track you can edit).
- **Save** keeps the whole song in one `.firstnote` file (a zip with a JSON description and your recordings). Drop one
  on the app icon, or use Open, to open it. **WAV...** exports the mix and **MIDI...** exports every track (drums on channel 10) for your DAW.
- Keys: **Space** plays/stops, **Ctrl+Z / Cmd+Z** undo, **Ctrl+S / Cmd+S** save, **arrow keys** move between bars; **Zoom** shows 1 to 8 bars at a time.
- All sounds are made by FirstNote Studio's own code. No samples, nothing to download, nothing copied from any other program.

The plan for the next versions (more instruments, mixer and effects, arrangement, automation, sampler, lessons...) is in
[ROADMAP.md](ROADMAP.md), and [FEATURES.md](FEATURES.md) lists what the big music apps have and what FirstNote Studio does about each.

## Works with your music software

FirstNote Studio talks to every DAW through standard files, so nothing needs installing inside your DAW:
**MIDI** (`.mid`) and **audio** (WAV, AIFF, MP3, M4A, FLAC, OGG, CAF) in, **MIDI and WAV** out.
Drop a file on the FirstNote Studio icon to check it straight away.

| Software | Get your idea into FirstNote Studio | Bring FirstNote Studio ideas back |
|---|---|---|
| **BandLab** | Right-click a MIDI region > Export Region > As MIDI. For audio, export/download your mix as WAV or MP3. | Drag the saved `.mid` or `.wav` onto a track. |
| **GarageBand** (Mac) | Share > Export Song to Disk (AIFF, WAV or MP3). GarageBand can't export MIDI, so check the audio. | Drag the `.mid` or `.wav` from Finder onto the tracks area. |
| **Logic Pro** | Select MIDI regions > File > Export > Selection as MIDI File. Or bounce audio (File > Bounce). | Drag the `.mid` or `.wav` into the tracks area. |
| **FL Studio** | File > Export > MIDI file, or File > Export > WAV/MP3 file. | Drag the `.mid` onto the Channel Rack/Piano roll, or the `.wav` into the Playlist. |
| **Ableton Live** | Right-click a MIDI clip > Export MIDI Clip, or File > Export Audio/Video. | Drag the file into a track. |
| **Anything else** (Studio One, Reaper, Cubase, Pro Tools, MuseScore...) | Export MIDI or WAV/MP3. | Import or drag in the MIDI or WAV. |

Tip: checking a **MIDI export of just your melody** gives the most exact result. A full-song audio export works too.

## Getting songs into your library

Open **Song library**, tick the free collections you want and click **Add selected**:

| Collection | What's in it | License |
|---|---|---|
| Lakh MIDI | about 17,000 popular songs | CC BY 4.0 |
| Mutopia | classical pieces (only Public Domain / CC BY ones) | Public Domain / CC BY |
| OpenScore Lieder | about 1,300 classical songs | CC0 |
| OpenScore String Quartets | string quartets | CC0 |

- **Update library** looks for new pieces (Mutopia and OpenScore grow over time). Tick *look for new songs about
  once a week* in the Song library page if you want that; it is off by default.
- **Library search** finds a song or composer in your library by name.
- **Add a folder...** adds any folder of MIDI or audio files you own. The files stay where they are.
- From the command line: `firstnote library list`, `firstnote library add mutopia`, `firstnote library update`,
  `firstnote library search bach`.

Every source was checked for a license that allows free use, including commercial use, and nothing
share-alike or non-commercial is included. The full list, credits, and the sources we **rejected and why**
are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Privacy

- Your audio and MIDI files are analysed on your computer and are **never uploaded**.
  An automated test (`tests/test_privacy.py`) blocks all internet access and checks a song end to end to prove it.
- The app has no server and no account, and collects no analytics or tracking.
- It goes online only when **you** click one of these, and each says so on screen:
  - **Add selected / Update library**: downloads the song collections you ticked (and weekly, only if you turn that on).
  - **Search**: opens your chosen search engines in your browser with the words in the search box, and,
    for melody engines like Musipedia, the up/down shape of your tune (letters like `UDRU`), never the audio.
  - **Check for updates**: asks GitHub for the latest version number. Checking at start-up is off
    unless you turn it on.
- Everything else, including the self-check and the whole library, works with the internet switched off.

## Licensing and sources

FirstNote Studio will be a paid product when 1.0 comes out: a one-time purchase of $65, no subscription. Until then you're welcome to read the code and try the test versions, and thank you for the support! It isn't free to sell, share or copy. FirstNote Studio itself is source-available under the PolyForm Strict license (see [LICENSE-PLAIN.md](LICENSE-PLAIN.md)):
free to read and use non-commercially, but not to sell, share or fork. The code libraries it uses are permissive open source
(MIT, BSD, PSF, public domain), and the optional song library is CC-BY 4.0 and credited. Full list and credits:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). FFmpeg is never bundled; the app only uses it if you install it.

## Light on storage

- The app never copies your songs. It stores only small melody and beat fingerprints
  (7 bytes per note) in one database file in your app data folder.
- The free song download is read straight from the archive, then deleted. The MIDI files are never unpacked.
- Only the 3 most melody-like parts of each song are kept (bass lines and pads are skipped).
- The database is compacted after each import, and the app shows how much space it uses.
- The app itself is a single file of about 15 MB.

## Install

Download the file for your computer from the Releases page:
`FirstNote-Studio-macos.zip`, `FirstNote-Studio-windows.zip` or `FirstNote-Studio-ubuntu.tar.gz` (from 0.17.0) or `FirstNote-Studio-linux.tar.gz`.
No Java or Python needed.

For MP3/M4A files, install ffmpeg once (Mac: `brew install ffmpeg`, Windows: `winget install ffmpeg`,
Linux: `sudo apt install ffmpeg`). WAV and MIDI work without it.

## Opening FirstNote Studio for the first time

FirstNote Studio is free to use, its code is public to read, and we haven't paid Apple or Microsoft for a "verified developer" badge,
so your computer shows a warning the first time. The app is safe to open: its code is all in this repository.

**Mac** ("FirstNote Studio can't be opened because Apple cannot check it for malware", or it just won't open):
1. Unzip `FirstNote-Studio-macos.zip` and drag **FirstNote Studio** into your **Applications** folder.
2. The surest fix: open **Terminal**, type `xattr -cr ` (with a space after it), drag FirstNote Studio from Applications into the Terminal window, press Return, then open FirstNote Studio. You only do this once.
3. Another way: try to open it, then open **System Settings > Privacy & Security**, scroll down and click **Open Anyway**. (On recent macOS versions the old right-click > Open trick no longer works.)

**Windows** ("Windows protected your PC"): unzip `FirstNote-Studio-windows.zip`, double-click **FirstNote-Studio.exe**, click **More info**, then **Run anyway**.

**Ubuntu** (own download from 0.17.0, built and started on Ubuntu 24.04 for every version): unpack `FirstNote-Studio-ubuntu.tar.gz` (`tar -xzf FirstNote-Studio-ubuntu.tar.gz`), then `chmod +x FirstNote-Studio` and run `./FirstNote-Studio`.

**Other Linux** (built on Ubuntu 22.04 to run on more systems): the same steps with `FirstNote-Studio-linux.tar.gz`.

**Check your download is genuine (optional):** every release includes `SHA256SUMS.txt`, the fingerprint of each download.
Put it next to your download and run `shasum -a 256 -c SHA256SUMS.txt --ignore-missing` (Mac),
`sha256sum -c SHA256SUMS.txt --ignore-missing` (Linux), or on Windows `certutil -hashfile FirstNote-Studio-windows.zip SHA256`
and compare the result with the matching line. If they match, the file is exactly what was published.

Removing these warnings completely needs the maker to pay for an Apple Developer ID (US$99 a year) and a
Windows code-signing certificate. That is an optional step for later; FirstNote Studio works the same either way.

## Known issues

Every bug we know about in a published version, which systems it touched and where it was fixed is in [KNOWN_ISSUES.md](KNOWN_ISSUES.md) (and on the download page). It is updated with every release.

## If something goes wrong

- A file won't open: FirstNote Studio says why in plain words (damaged file, or a type that needs ffmpeg). Convert it to WAV and try again.
- The app runs a self-check at start-up and repairs a damaged library by itself (Self-check button, or `firstnote selfcheck`).
- If a bug happens inside the app, you get a message and the app keeps running. The details are saved to an `error.log` file in FirstNote Studio's data folder on your computer. It is never sent anywhere, and has no music in it. Attach it if you report the problem.

## Updating and repairing (no need to uninstall)

- **Update now:** Settings > *Check for updates / Update now*. If a newer version exists, FirstNote Studio downloads it,
  checks it against the release's `SHA256SUMS.txt`, replaces itself and opens again. The old copy is kept until
  the new one is in place and put back if anything goes wrong. This only happens when you click, and only after you say yes.
- **Your data is kept apart from the app.** Settings, history and your song library live in their own folder
  (shown at the bottom of Settings), so updates and reinstalls never touch them.
- **Repair now:** Settings > *Repair* checks FirstNote Studio's own files, moves anything damaged aside (never deleting it),
  rebuilds the library's search index, and cleans up leftovers from an interrupted download.
  **Rebuild library index** and **Reset settings** do those two jobs on their own. Your songs are never deleted.
- You only need to uninstall if the app itself won't start. Then just download it again; your data is still there.

## What you can check

- **Full songs and beats** with bass, chords and drums: the app picks out the lead melody.
- **Solo lines**: a hummed or sung tune, a melody stem, or a single instrument (most precise).
- **MIDI exports** from your DAW (exact, no listening needed).

The app decides by itself whether a recording is a solo line or a full mix.

## Self-checking and updates

- On start-up the app runs a quick **self-check**: it listens to a test tune, tests the comparison,
  checks the library file and **rebuilds it if damaged**, and checks for ffmpeg. Run it any time with the
  Self-check button or `firstnote selfcheck`.
- **Check for updates** asks GitHub for a newer version and offers the download (also automatic at start-up if you tick the box).

## For developers

Want to help? Read [CONTRIBUTING.md](CONTRIBUTING.md). Found a bug or have an idea? Use the issue templates. Security and privacy: [SECURITY.md](SECURITY.md).

```
pip install -r requirements.txt pytest
python -m pytest            # run all tests
python -m firstnote        # open the app
python -m firstnote check my_song.wav
python build.py             # build the app for this computer into dist/
```

Code map (all small, plain Python + numpy):

| File | What it does |
|---|---|
| `audio.py` | load audio files |
| `analyze.py` | find melody notes (YIN for solo lines, harmonic salience + Viterbi for full mixes) and the beat |
| `midi.py` | read MIDI files |
| `compare.py` | score how alike two melodies or beats are |
| `library.py` | the local song database and search |
| `checker.py` | check one file and write the report |
| `sources.py` | the free song collections and how to add and update them |
| `mscx.py` | reads melodies from MuseScore files (OpenScore) |
| `online.py` | Musipedia link |
| `updater.py` | update check (opt-in) |
| `settings.py` | app settings (online features off by default) |
| `websearch.py` | search engines and browser choice |
| `selfcheck.py` | self-test and repair |
| `notation.py` | typed notes: read, write, transpose, play, save MIDI/WAV |
| `record.py` | the optional, click-to-start microphone recorder |
| `gui.py` / `cli.py` | app window / command line |

GitHub Actions runs every test on Mac, Windows and Linux on each change and nightly
(`.github/workflows/tests.yml`).

**Releasing a version:** add a plain-words entry to `CHANGELOG.md`, put the same text in
`release-notes/vX.Y.Z.md`, bump `__version__` in `firstnote/__init__.py`, and push to `main`.
GitHub builds the Mac, Windows and Linux apps (tests, a random-click test and a real launch of each built app) and puts the version up as a **test version** (a pre-release, hidden from the download page and from Update now). After the Mac check passes it is made the public release by the `publish` workflow (`release.yml`, `publish.yml`). A second workflow, `sync-release-notes.yml`, keeps the "Known issues" block in every release's notes in step with `docs/known-issues.json`. Both only change release notes and the pre-release/latest flag, and use the repository's own token (`contents: write`).
Every version's notes also show on the download site.

Copyright (c) 2026 Jamir Alexander Mack. Source-available under the PolyForm Strict license (see LICENSE and LICENSE-PLAIN.md): free to use non-commercially; no selling, sharing, forks or copies without the owner's permission. Releases before this change stay under the MIT license.
