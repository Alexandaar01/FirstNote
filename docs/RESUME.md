# Resume here

**Not paused: work is running (Alex said "continue" on 2026-12-21).** If you are resuming from a pause, read this first.

## State
- **Public latest: 0.14.1** (published 2026-12-21 after the gate; 0.14.0 never public). Older line follows for history: 0.13.1 (published through the gate on 2026-12-21: GitHub build green on 3 systems + Mac check passed).
- **0.14.0 was NOT published** (Mac check passed but showed 2 look issues: pitch-graph legend over a note line, white scrollbar track in dark theme). **0.14.1 = same features + both fixes**; 0.14.1 is PUBLISHED (build green on 3 systems, Mac check passed) (open cosmetic: Presets list bar always visible, fix in 0.15.0). **Next: build 0.15.0 (new look, new logo, Write notes with all instruments, 44.1 kHz stereo, channel rack + mixer, Check this project).**. After it: 0.15.0 (see ROADMAP.md). Alex also asked: Musipedia only as an opt-in browser link (no scraping; API only with the owner's OK).
- **The plan to 0.20.1 is in ROADMAP.md** (Alex asked for an FL Studio + BandLab style revamp: channel rack, patterns, mixer, playlist, recording view; 44.1 kHz stereo engine arrives in 0.15.0).

## The gate (every version)
Push -> GitHub builds 3 systems as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(auto mode asks for Alex's yes first: post a decision card "Publish X.Y.Z?" and wait). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
