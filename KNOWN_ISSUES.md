# Known issues

Every bug we know about in a published FirstNote Studio version, which systems it touched, and where it was fixed. A system is only listed when we saw the bug there; "not tied to one system" means it was in shared code and we did not see it on one system only. Windows is tested on GitHub's Windows computers, not on a personal PC.

Newest and still-open items first. This file is made from `docs/known-issues.json` by `tools/known_issues.py`, and the download page shows the same list.

| Version | System | What went wrong | Status | Fixed in |
|---|---|---|---|---|
| 0.20.1 to 0.23.0 | Mac | In the Studio, the hint 'Make the window wider (at least 1240 pixels) to show the inspector' stays in the status bar after the window has been made wide enough. Only the message is affected. Seen on a Mac (not checked on Windows or Linux). | Open | Next version |
| 0.20.0 (test version, never made public) | Mac | On the Record page, words typed in the Lyrics pad could be lost if you changed page while the cursor was still in the box. On a small window the pad was also partly cut off at the bottom. Found by the Mac check before release. | Fixed before release | 0.20.1 |
| 0.19.0 and older (some for many versions) | Linux | Two rare errors in the Studio: asking for a piano-roll menu while a recording track was picked, and pressing 'Hear without the effect' after Undo or Delete had removed the track the effects window was about. An error box (Copy error details) could appear; nothing was lost. Found by the random-click test on Linux; the code is the same on every system. | Fixed | 0.20.1 |
| 0.19.0 (test version, never made public) | Mac | In the Studio the Inspector button could say "Inspector on" while the panel was not showing; pressing it off and on brought the panel back. Only the look was affected. Found by the Mac check before release. | Fixed before release | 0.20.1 |
| 0.17.0 and older | Linux | In the Studio, if you were looking at a later page of bars and then opened or started a song with fewer bars, an error box could appear (Copy error details). Nothing was lost and the app kept running. Found by the random-click test on Linux; the code is the same on every system, so it may also have happened on a Mac or Windows. | Fixed | 0.18.0 |
| 0.16.0 | Linux | In the Studio, picking a recording (audio) track could cut off the track list on the left so the tracks under the first one were hidden until you picked a note track again. Found while taking screenshots on Linux; the layout is the same on every system, so it probably affected older versions too. | Fixed | 0.17.0 |
| 0.14.1 | Mac | In the Presets window the list's slim scrollbar stays visible at full height when there is nothing to scroll (for example under Favourites). Only the look is affected. Seen on a Mac (not checked on Windows or Linux). | Fixed | 0.15.1 |
| 0.14.0 (test version, never made public) | Mac | In the Auto-tune pitch graph the "grey: as sung" label can sit on top of the highest note line. Only the look is affected. Found by the Mac check before release. | Fixed before release | 0.14.1 |
| 0.14.0 (test version, never made public) | Mac | In the dark theme the page scrollbar has a bright white track that stands out. Only the look is affected. Found by the Mac check before release. | Fixed before release | 0.14.1 |
| 0.13.1 | Mac | At the default window size the drum view needs a small scroll, and the top bar moves partly off the screen when you scroll down (the new top bar was a little taller). Seen on a Mac; nothing is broken. | Fixed | 0.14.0 |
| 0.13.0 (test version, never made public) | Mac | In the Presets window the tag row was cut off, so the Mine tag that the app pointed to was not visible after saving your own preset (the preset was saved and showed in the All list). Found by the Mac check before release. | Fixed before release | 0.13.1 |
| 0.1.0 to 0.12.1 (every Mac download so far) | Mac | macOS blocks the app the first time it is opened, because it is downloaded and not yet notarised by Apple. The one-line Terminal step in the release notes fixes it. | Open, workaround | Needs a paid Apple Developer ID (about $99 a year) to remove for good |
| 0.12.0 | Windows, Linux | The Windows build failed on GitHub because of a mistake in one of our own tests, and the Linux build was stopped with it. So 0.12.0 has a Mac download only and no checksums file. The Mac download was not tested on a real Mac. | Broken release, use 0.12.1 | 0.12.1 |
| 0.11.1 (earlier versions use the same code but were not tried for this) | Mac | The app ignored a polite "please quit" from the system (Dock Quit, logging out) and had to be force-closed. Found on a Mac; Windows and Linux were not checked for this. | Fixed | 0.12.0 |
| 0.7.0 to 0.11.0 | Not tied to one system | Found by the random-click test: a drawing error on the piano after leaving Write notes, a confusing message when opening a missing or damaged MIDI file, and the recorder window breaking after a colour change. | Fixed | 0.11.1 |
| 0.6.0 to 0.11.0 | Mac, Windows, Linux | Update now may show an error once when moving to FirstNote Studio, because the app's file name changed. Download 0.11.1 or newer from the release page by hand this one time. | Fixed | 0.11.1 (new names understood) |
| 0.7.0 to 0.10.0 | Mac | Sorry-something-went-wrong boxes appeared in the Studio ("winfo_toplevel") after choosing a sound, starting a new song or pressing Check my song, and could stop keyboard shortcuts until you clicked the page. Seen on a Mac; Windows and Linux were not checked for this. | Fixed | 0.11.0 |
| 0.1.0 to 0.6.1 | Mac | Finder's Get Info showed version 0.0.0 instead of the real version number. | Fixed | 0.6.2 |
| 0.4.0 to 0.6.1 | Not tied to one system | After typing in the notes box, the keyboard piano keys (A S D F G H J) kept typing letters instead of playing notes. | Fixed | 0.6.2 |
| 0.6.0 | Mac | The first build of 0.6.0 on GitHub failed one test that only breaks on a Mac (the shortcut key test). It was fixed and rebuilt before the downloads went up, so the published 0.6.0 is fine. | Fixed before release | 0.6.0 (rebuilt) |
| 0.1.0 to 0.5.0 | Mac, Windows | The app showed a wrong or default icon in the Dock, taskbar and window. | Fixed | 0.6.0 |
| 0.2.0 to 0.5.0 | Mac, Windows | Scrolling with a trackpad or mouse could jump too far, or the page moved when you swiped sideways. (Linux was not checked for this.) | Fixed | 0.6.0 |
| 0.1.0 to 0.4.0 | Windows | Rarely, a start-up clash: the start-up check and the library page tried to create the library file at the same moment. | Fixed | 0.5.0 |
| 0.1.0 to 0.4.0 | Not tied to one system | A silent or nearly empty file said your music was different, instead of saying there was not enough to check. | Fixed | 0.5.0 |
| 0.1.0 to 0.3.0 | Not tied to one system | On some pages the right-hand edge of the window could cut off buttons. | Fixed | 0.4.0 |
| 0.1.0 | Not tied to one system | Rarely, a "database is locked" error when the app did two things at once. | Fixed | 0.2.0 |

Found a bug that is not here? Please open an issue on the project page.
