# What's new in FirstNote

Every version is described here in plain words. Newest first.
Version numbers go up like this: 0.1.0 is the first release, 0.1.1 is a small fix,
0.2.0 adds something new, 1.0.0 is the first fully finished version.

## 0.3.0: faster listening and better at spotting copies

**What's new**
- **Listening to full songs is more than twice as fast.** A one-minute song with drums and bass now takes about 2 seconds instead of about 5.
- **Checking against your library is faster too.** Comparing a long tune with a big song is about 10 times quicker, so searches stay quick as your library grows.
- **Better at spotting copies that were changed a little.** Real recordings are never heard perfectly, and a copied tune often has a note or two changed. FirstNote now forgives small slips, so a copy with about one wrong or missing note in ten is found far more reliably (in our test, 37 of 40 copies instead of 34 of 40).
- Every download now comes with a **SHA256SUMS.txt** file so you can check that your download is exactly what was published, and the steps for opening the app the first time are at the bottom of these notes for Mac, Windows and Linux.

**Still true**
- Your music never leaves your computer. The internet is only used when you click Add, Update, Search or Check for updates.

**Checked before release:** a full check was run on a Linux computer and on a Mac. 104 automated tests pass, including a test that the new fast comparison gives exactly the same answers as the old slow one, a test that copies with slips are still found, the offline (no internet) test, a test that opens every page in light and dark mode, and a test that the microphone stays off until you click Start. The built app starts and passes its own self-check.

## 0.2.0: a much bigger song library

**What's new**
- You can now choose from four free song collections instead of one: popular songs (Lakh), classical pieces (Mutopia), and classical songs and string quartets (OpenScore). Every one is free for anyone to use, even commercially, and each is credited in the app.
- New **Library search**: type a song, artist or composer to see if it is already in your library.
- New **Update library** button, plus an optional "look for new songs about once a week" setting. It is off unless you turn it on.
- Each source shows its license, roughly how big it is, and how many songs you have from it. You can stop a download any time and remove a source later.
- Pages now scroll if your window is small.

**Fixed**
- Fixed a rare "database is locked" problem when the app did two things at once.

**Still true**
- Your music never leaves your computer. The internet is only used when you click Add, Update, Search or Check for updates.

**Checked before release:** 100 automated tests pass, including the offline test, a test that opens every page of the app in light and dark mode, and a test that the microphone stays off until you click Start.

## 0.1.0: the first version

FirstNote checks whether your melody or beat sounds too much like a song that already exists, so you can fix it before you share your music.

**What it does**
- Listens to your song, beat or hum and finds the tune and the rhythm. It works on a single instrument and on a full song with drums and bass.
- Compares your tune with a library of songs and shows how close each match is. It still spots a copy that was moved to a different key or speed.
- Lets you hum, sing or play a tune into your microphone and check it. It only records when you click Start, shows a red banner while it does, and never saves or sends the recording unless you choose to save it.
- Lets you type or click in your own notes and beats, play them back, and save them as MIDI or WAV.
- Works with BandLab, GarageBand, Logic Pro, FL Studio and Ableton by sharing MIDI and audio files.
- Opens a web search on the search engines you choose (Google, Bing, DuckDuckGo and more), including Musipedia for tunes.
- Has a clean look with light and dark modes.

**Your privacy**
- Your music never leaves your computer. The internet is only used when you click Download, Search or Check for updates.

**Good to know**
- It is an early warning, not legal advice.
- To open MP3 and M4A files you need to install a free tool called ffmpeg. WAV, AIFF and MIDI work without it.
- On a Mac, right-click the app and choose Open the first time.
