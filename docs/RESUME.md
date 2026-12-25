# Resume here

**Running (Alex said continue 2026-12-22 and "do it all" to 0.20.1).** Standing rule: no publish decision cards; if a version passes the full gate with no bugs, publish it yourself (message the coordinator first only if auto mode blocks the dispatch). Exact state below.

## State (2026-12-25)
- **Public latest: 0.39.0 (0.38.0, 0.37.0, 0.36.0, 0.35.0, 0.34.1 before it).** 0.21.0 to 0.34.1 each passed a visible Mac check before publishing (0.34.0 was built but held back and never public; 0.34.1 is the same plus a Play fix). Every version is one branch (v035, v036, ...) stacked on the last; merge each into main with a `[skip ci]` commit when it is published (publish.yml reads notes from main).
- **Waiver (Alex, 2026-12-25 21:52 to 21:53, his words "do it" and "I meant still test"):** while he is away nothing may wait on an Allow tap. The Mac tests still run, but only the checks that need no tap through the Remote Control session (download, shasum, xattr, codesign, `--version`, selfcheck, launch and quit your own pid). Do not wait on or retry the screen-control Allow card; if it is not answered, skip only the on-screen part, publish once full tests, the random-click test and the app launch on all four systems (GitHub Mac build included) pass, and list the version below. When he is back, run the on-screen Mac checks for those versions together, **logo sharpness first** (zoom into the Studio-page logo, the Check-page logo and the Dock icon).
- **Published without a visible Mac check (command-line Mac checks passed, on-screen part skipped):** 0.35.0, 0.36.0, 0.37.0, 0.38.0 and 0.39.0 (2026-12-25; the 0.38.0 command-line check also saw a crash report written when the app was killed by pid, not seen on a normal Quit — check Quit from the menu).
- **Logo rule (Alex, 2026-12-25):** the logo looked pixelated in 0.13.1 to 0.33.0 (Studio page logo was a 256 px picture shrunk with subsample). Every logo must be drawn at its real size (`App.logo_canvas`, vector on a Mac); a test bans `.subsample(`/`.zoom(` in firstnote/; `tools/shots.py` saves `<version>-studio-logo-zoom.png` each version; every Mac check looks at it.
- Alex's standing asks: every version looks visibly different and better (before/after shots in notes); originality check improves with real numbers (`python tools/accuracy.py`, `--big`); several features per version, a refined icon, a bigger catalogue with counts, known issues listed, plain-language notes. Roadmap: ROADMAP.md "The road to 1.0".

## The gate (every version)
Push -> GitHub builds 4 systems (Mac, Windows, Linux on Ubuntu 22.04, Ubuntu 24.04) as a pre-release -> Mac check (Remote Control, env_01QmDKZrBsLpYgBxbvajYSuD; test copy closed after; Alex taps Allow) -> fix bugs first -> publish by dispatching the `publish` workflow:
`gh api -X POST repos/Alexandaar01/FirstNote/actions/workflows/publish.yml/dispatches -f ref=main -f 'inputs[version]=X.Y.Z'`
(Alex's standing rule: no decision card; publish yourself when the gate is clean). Known issues: `docs/known-issues.json` then `python tools/known_issues.py`; the sync workflow updates release notes.

## Rules for every version
Several features, a visible UI upgrade, a refined icon, a bigger catalogue with counts, screenshots in the notes, plain-language notes with "Checked before release" and the Windows line (GitHub's Windows computers only),
original code only, local-only, open licences only, short status to Alex every 2-3 versions, commit and push often. Sandbox: `/usr/bin/python3.12`; start Xvfb with `nohup Xvfb :9 -screen 0 1400x1000x24 &` if GUI tests skip;
never pipe pytest into `| tail` (redirect to a file). RC sessions: never leave a test running; tell them exactly what to do (a vague message can be misread).
