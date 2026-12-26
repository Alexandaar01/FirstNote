# Third-party notices and credits

FirstNote is Copyright (c) 2026 Jamir Alexander Mack, released under the PolyForm Strict 1.0.0 license (see LICENSE and LICENSE-PLAIN.md; releases made before this change stay MIT).
All of its own code was written for this project. It builds on the free, open-source
software and open data below. Each is used as its license allows.

## Software included in the app

| Component | What it's used for | License |
|---|---|---|
| [Python](https://www.python.org/) | the language the app is written in | PSF License (permissive) |
| [NumPy](https://numpy.org/) | number crunching for audio analysis | BSD 3-Clause |
| [Mido](https://github.com/mido/mido) | reading MIDI files | MIT |
| [python-sounddevice](https://python-sounddevice.readthedocs.io/) and [PortAudio](http://www.portaudio.com/) | the microphone, only when you click Record | MIT |
| Tkinter / Tcl/Tk | the app window (ships with Python) | Tcl/Tk license (BSD-style) |
| SQLite | the local library file (ships with Python) | Public domain |

## Used to build the app (not part of your music or the library)

| Component | License |
|---|---|
| [PyInstaller](https://pyinstaller.org/) | GPL 2.0 with a special exception that allows building and distributing any app, including commercial ones |
| [pytest](https://pytest.org/) (tests only) | MIT |

## Optional, installed separately by the user

| Component | License |
|---|---|
| [FFmpeg](https://ffmpeg.org/), to open MP3/M4A/FLAC files | LGPL 2.1+ / GPL. Not bundled with FirstNote; the app runs it only if you installed it yourself |

## Methods

- Pitch detection uses the YIN method described in de Cheveigné & Kawahara,
  "YIN, a fundamental frequency estimator for speech and music," JASA 2002. Our code is our own.
- Melody-in-a-mix tracking uses harmonic summation and Viterbi decoding, standard published
  techniques. Our code is our own.

## Optional song sources (downloaded only when you click Add or Update in the Song library)

Every source below is free to use, including commercially. FirstNote keeps only small melody
fingerprints, never copies of the songs, and deletes what it downloads.

| Source | License | Credit |
|---|---|---|
| **Lakh MIDI Dataset, clean subset** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Colin Raffel, https://colinraffel.com/projects/lmd/ . Colin Raffel. "Learning-Based Methods for Comparing Sequences, with Applications to Audio-to-MIDI Alignment and Matching". PhD Thesis, 2016. |
| **The Mutopia Project** (only pieces marked Public Domain or CC BY; ShareAlike pieces are skipped) | Public Domain / [CC BY](https://www.mutopiaproject.org/legal.html) | The Mutopia Project and its contributors, https://www.mutopiaproject.org/ |
| **OpenScore Lieder Corpus** | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | OpenScore and its volunteers, https://github.com/OpenScore/Lieder |
| **OpenScore String Quartets** | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | OpenScore and its volunteers, https://github.com/OpenScore/StringQuartets |

The songs and scores in these collections are themselves works with their own histories; the app uses
them only to warn you about likeness and never copies, plays or shares them.

### Considered and not included

| Source | Why not |
|---|---|
| The Session (thesession.org) data | Its license adds a custom ban on some uses and uses the share-alike ODbL, which is unclear for our use. |
| Meertens Tune Collections | CC BY-NC-SA: non-commercial and share-alike. |
| Nottingham Music Database | No license stated, and part of it has a named rights holder. |
| Open Hymnal MIDI set | Mixed per-hymn rights ("most, but not all, in the public domain"), which can't be checked automatically. |
| GiantMIDI-Piano | Needs a manual disclaimer form to download; transcribed from recordings, so rights are less clear. |
| Lakh "full" and "matched" sets | Same license as the clean set, but files are named by hash so results couldn't show a song title. |
| piano-midi.de, MAESTRO, DCML corpora | Share-alike and/or non-commercial licenses. |

## Web searches (only when you click Search)

Search engines (Google, Bing, DuckDuckGo, Musipedia and others) are opened as normal web pages in
your browser, the same as typing the search yourself. FirstNote doesn't copy, store or share their
content and isn't affiliated with any of them. Their names belong to their owners.
