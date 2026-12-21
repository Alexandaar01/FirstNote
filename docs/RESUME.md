# Resume here

**Not paused: work is running (Alex said "continue" on 2026-12-21).** If you are resuming from a pause, read this first.

## State
- **Public latest: 0.13.1** (published through the gate on 2026-12-21: GitHub build green on 3 systems + Mac check passed).
- **In progress: 0.14.0**: vocal tuning and voice effects. Done so far (committed on main): `firstnote/vocal.py` (pitch tracking, PSOLA correction, harmonizer, robot, vocoder, key finder),
  4 new rack effects (autotune with 10 genre presets, harmonizer, robot, vocoder), 19 vocal chains, comping window (`comp_page.py`, `studio.comp`), 14 more instruments, tests (`tests/test_vocal.py` etc.).
  Still to do: A/B and "Find key" buttons in the rack window, icon v3, look upgrade, release notes v0.14.0 + CHANGELOG + FEATURES + README/Help, shots, full checks, then the gate.
- **The plan to 0.20.1 is in ROADMAP.md** (Alex asked for an FL Studio + BandLab style revamp: channel rack, patterns, mixer, playlist, recording view; 44.1 kHz stereo engine arrives in 0.15.0).

## The gate (every version)
Push -> GitHub builds 3 systems as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(auto mode asks for Alex's yes first: post a decision card "Publish X.Y.Z?" and wait). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
