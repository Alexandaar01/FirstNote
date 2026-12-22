# Resume here

**PAUSED by Alex on 2026-12-21 18:27 UTC ("pause my usage is up"). Do not publish or start new versions until he says continue.** Exact state below. If you are resuming from a pause, read this first.

## State
- **Public latest: 0.16.0** (published 2026-12-22 after the gate; 0.15.0 and 0.14.0 were never public).
- **0.17.0 (right-click menus, Denoise, inspector, Ubuntu as the 4th build) is in the gate:** work was on branch v017, merged to main when ready. Steps: push main (release.yml builds 4 systems; if a GitHub Mac job never starts, re-dispatch release.yml) -> Mac check via Remote Control on the official download -> if clean, publish yourself with the publish workflow (Alex 2026-12-22: "dont ask, as long as no issues no bugs then publish it"); if any bug, fix first.
- **Next:** 0.18.0 = recording view with the mic setup sidebar (input, level, monitor, latency test, tuner, count-in, One mic/Multi-input), audio-region menus, stereo engine start. See the research plan at the end of ROADMAP.md. Finish line stays 0.20.1.
- Alex's standing asks: every version looks visibly different and better (before/after shots in notes); originality check improves every version with real numbers (`python tools/accuracy.py`); Musipedia only as a browser link (API only with its owner's OK).

## The gate (every version)
Push -> GitHub builds 3 systems as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(auto mode asks for Alex's yes first: post a decision card "Publish X.Y.Z?" and wait). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
