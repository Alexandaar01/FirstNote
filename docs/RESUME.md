# Resume here

**Not paused: work is running (Alex said "continue" on 2026-12-21).** If you are resuming from a pause, read this first.

## State
- **Public latest: 0.14.1** (published 2026-12-21 after the gate; 0.14.0 was never public).
- **0.15.0 passed the Mac check but was held back (never public); 0.15.1 = same + 3 small fixes (dark dropdowns, skipped-track message, old Violet default -> Signal once) goes through the gate now** (new look, logo v4, Write notes rebuilt, mixer view, Check this project, accuracy harness, Musipedia button, 130 instruments, 28 effects, 776 presets). Steps: push (release.yml builds the pre-release) -> Mac check (reuse a download if the checksum matches; keep one test folder) -> decision card -> publish dispatch. 
- **Moved to 0.16.0:** the stereo engine, channel rack and patterns (with the playlist). The plan to 0.20.1 is in ROADMAP.md.
- Alex's standing asks: every version looks visibly different and better (before/after shots in notes); originality check improves every version with real numbers (`python tools/accuracy.py`); Musipedia only as a browser link (API only with its owner's OK).

## The gate (every version)
Push -> GitHub builds 3 systems as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(auto mode asks for Alex's yes first: post a decision card "Publish X.Y.Z?" and wait). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
