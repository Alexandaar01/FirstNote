# Resume here

**PAUSED by Alex on 2026-12-21 18:27 UTC ("pause my usage is up"). Do not publish or start new versions until he says continue.** Exact state below. If you are resuming from a pause, read this first.

## State
- **Public latest: 0.15.1** (0.15.0 passed the Mac check but was held back; 0.14.0 was also never public).
- **0.16.0 is pushed (commit ee73211) and its GitHub pre-release build was running when paused (release run 50868884950: Linux and Windows building, the Mac job queued). NEXT STEPS on continue: (1) check that run finished green on all 3 (if the Mac job never starts or gets cancelled, re-dispatch release.yml); (2) Mac check via Remote Control on the official download (reuse ~/Documents/FirstNote-test-0.15.1 only for the old version; download 0.16.0 into FirstNote-test-0.16.0, trash the 0.15.1 folder after it passes; also check the logo in the top bar is smooth and the Studio fits at 1040x740); (3) decision card, then publish dispatch; (4) then 0.17.0 (docked Studio shell, right-click menus, Denoise; see the research plan at the end of ROADMAP.md).** What 0.16.0 is: smooth logo (vector on Mac, exact-size picture elsewhere), rhythm-only search + match timeline, piano roll polish. Steps: push (release.yml builds the pre-release; if a GitHub Mac job never starts, re-dispatch release.yml) -> Mac check (reuse a download if the checksum matches; keep one test folder; trash old FirstNote copies) -> decision card -> publish dispatch.
- **Moved to 0.17.0:** the stereo engine, channel rack, patterns and playlist. Chord-progression similarity is not possible with melody-only library data (see ROADMAP). The plan to 0.20.1 is in ROADMAP.md.
- Alex's standing asks: every version looks visibly different and better (before/after shots in notes); originality check improves every version with real numbers (`python tools/accuracy.py`); Musipedia only as a browser link (API only with its owner's OK).

## The gate (every version)
Push -> GitHub builds 3 systems as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(auto mode asks for Alex's yes first: post a decision card "Publish X.Y.Z?" and wait). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
