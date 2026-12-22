# Resume here

**Running (Alex said continue 2026-12-22 and "do it all" to 0.20.1).** Standing rule: no publish decision cards; if a version passes the full gate with no bugs, publish it yourself (message the coordinator first only if auto mode blocks the dispatch). Exact state below.

## State
- **Public latest: 0.16.0** (published 2026-12-22 after the gate; 0.15.0 and 0.14.0 were never public).
- **0.17.0 (right-click menus, Denoise, inspector, Ubuntu as the 4th build):** on main, 4 builds green as a pre-release; Mac check via Remote Control running (needs Alex's Allow tap). If it passes clean, publish it with the publish workflow and confirm `releases/latest`.
- **0.18.0 (Record page + mic setup panel, takes + mic chains, audio menu extras, Studio grey look, matcher handles left-out/added notes; 796 presets) is on branch v018**, version bumped to 0.18.0, notes written. Merge v018 into main only after 0.17.0 is published (release.yml reads `__version__`).
- **0.19.0 (stereo + pan, volume lane, "to change it" hints, 815 presets) is on branch v019; 0.20.0 (Learn page, lyrics pad, hear yourself, docs/STATUS.md) is on branch v020** (stacked: v018 < v019 < v020). Order to ship: publish 0.17.0 (pre-release built, Mac check pending Alex's Allow tap), then 0.18.0 (already on main, building), then merge v019 into main, wait for the build and Mac check, publish; then v020 the same way. Each merge: push, wait for the 4 builds, re-dispatch release.yml if a job stalls, Mac check, publish.
- **0.20.1 (last):** only fixes for what the Mac checks or users find, then the final honest summary to Alex (use docs/STATUS.md).
- Alex's standing asks: every version looks visibly different and better (before/after shots in notes); originality check improves every version with real numbers (`python tools/accuracy.py`); Musipedia only as a browser link (API only with its owner's OK).

## The gate (every version)
Push -> GitHub builds 4 systems (Mac, Windows, Linux on Ubuntu 22.04, Ubuntu 24.04) as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(Alex's standing rule: no decision card; publish yourself when the gate is clean). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
