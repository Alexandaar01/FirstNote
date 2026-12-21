# Resume here (paused by Alex, 2026-12-21)

Alex said "pause for now". Nothing is half-done. When he says **continue**, pick up exactly here and carry on, version by version, up to **0.20.1**, following ROADMAP.md.

## Where things stand
- **Public (latest): 0.12.1.** Mac check passed. (0.12.0 failed on Windows and Linux builds, listed in KNOWN_ISSUES.md.)
- **0.13.0 is a test version (pre-release) and will never be public.** Its Mac check passed except the Presets window cut off the "Mine" tag. It stays a hidden pre-release on GitHub; the fix went into 0.13.1.
- **0.13.1 is pushed and is being built by GitHub as a test version (pre-release).** It has everything from 0.13.0 (20-effect rack on every track and the master, 597 factory presets, Preset menu with Mine/Favourites, simpler Tune window) plus the Mine fix and a cleaner look (icon in the Studio bar, grouped file buttons, segmented Bars control, tidier track strips, real piano keys, glossy notes, coloured rack effects). Checked so far: 286 tests, self-check, diagnose, studio smoke, random-click seeds 51-53 and 61-63, local build + launch (0.13.0 build). **Not yet done: the Mac check of 0.13.1 and the publish.**

## First steps on "continue"
1. Check the `release` run for v0.13.1 on GitHub: all three builds, checksums and SHA256SUMS.txt must be green and the release must be a pre-release. If a build failed, fix and push a new commit touching release-notes/ (an unfinished pre-release without SHA256SUMS.txt is rebuilt automatically).
2. Mac check on Alex's Mac (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD): download `FirstNote-Studio-macos.zip` and `SHA256SUMS.txt` from the v0.13.1 pre-release into `~/Documents/FirstNote-test-0.13.1`, verify checksum and signature, `--version` 0.13.1, selfcheck, click through Studio (Sounds search, Tune, Rack, Master effects, Presets incl. the **Mine** button after saving a setup, save/open), all pages at about 1040x765, quit with Cmd+Q, close the test copy. Alex needs to tap Allow.
3. If it passes: run the **publish** workflow (GitHub Actions > publish > Run workflow, version 0.13.1). If it finds a bug: fix first, ship the fix as the next patch version through the same gate, and add the bug to `docs/known-issues.json` (by system) and run `python tools/known_issues.py`.
4. Tell Alex briefly that 0.13.1 is public, with the plain feature list (counts: 104 instruments, 20 effects, 597 presets), then start the next version.

## The next version: 0.14.0 (see ROADMAP.md)
Vocal tuning (auto-tune v1: key/scale, genre presets, amount, retune speed, humanize, vibrato, formant keeping, note range, bypass, A/B), mic chain, takes and comping, tuner, harmonizer, vocoder, vocal chain presets, plus **icon version 3** and another look upgrade, and a bigger catalogue (more instruments, effects and presets, with counts in the release notes). Original DSP only (YIN/pYIN + PSOLA or phase vocoder); be honest in the notes about quality; test on recorded and generated voices.

## Rules that apply to every version
- **Release gate:** push, GitHub builds all 3 systems (tests, random-click test, built app started) as a pre-release; Mac check on Alex's Mac (test copy closed after); fix bugs first; then the `publish` workflow. Never delete or replace a published release; fixes ship as new versions.
- Several features per version, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the release notes, plain-language notes with "Checked before release" and the Windows line ("tested on GitHub's Windows computers only, not on a personal PC").
- **Known issues:** every bug, by system, in `docs/known-issues.json` (KNOWN_ISSUES.md, the website table and the release notes follow from it).
- Local-only, opt-in internet, open/free licences only (never copy BandLab/FL/Logic presets or sounds), simple code, storage-light.
- Short status to Alex after every 2-3 versions. Commit and push often.
- Sandbox tips: `/usr/bin/python3.12`; Xvfb `:9` (start with `Xvfb :9 -screen 0 1400x1000x24 &` if tests skip with "no display"); never pipe pytest output into `| tail`, redirect to a file.
- Repo stays named `FirstNote` (do not rename). Data folder stays "FirstNote".
