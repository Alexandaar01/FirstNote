# Contributing to FirstNote

Thank you for helping! FirstNote is a small, friendly project. Fixes, new ideas, better docs and bug reports are all welcome.

## The rules that keep it good

1. **Your music stays on your computer.** Nothing may use the internet unless the user clicks a button for it. No tracking, no accounts, no hidden recording. `tests/test_privacy.py` and `tests/test_record.py` check this; please keep them passing.
2. **Only open, free song sources.** A source goes in the library only if its license allows anyone to use it, even commercially (public domain, CC0, CC BY, MIT...). Never add anything "non-commercial", "share-alike" or unclear. Write down the license in `THIRD_PARTY_NOTICES.md` and explain any source you reject.
3. **Keep it simple.** Plain Python, few dependencies (numpy, mido). If a short clear version and a clever version both work, choose the short clear one. A new person should be able to read any file in a few minutes.
4. **Every change comes with a test**, and all tests pass.

## Who owns contributions
FirstNote Studio is owned by Jamir Alexander Mack and licensed under PolyForm Strict (see LICENSE-PLAIN.md), which does not allow forks or copies. By opening a pull request you give the owner the right to include your change in FirstNote Studio under its license. Please do not publish forks or copies of the code.

## Try it

```
pip install -r requirements.txt pytest
python -m pytest             # all tests (the window test is skipped if there is no screen)
python -m firstnote          # open the app
tools/diagnose.sh            # the full health check we run before every release
```

## Where things are

See the "Code map" in the [README](README.md#for-developers). Tests live in `tests/`; `tests/helpers.py` can make a test tune, a full "band" mix and a MIDI file for you.

## Sending a change

1. Fork the project and make a branch.
2. Make the change and add a test.
3. Run `python -m pytest`.
4. Open a pull request and say, in plain words, what changed and why.

## Releasing (maintainers)

Add a plain-words entry to `CHANGELOG.md` (no jargon: anyone should understand what changed), copy it to `release-notes/vX.Y.Z.md`, bump `__version__` in `firstnote/__init__.py` and push to `main`. GitHub builds Mac, Windows and Linux apps, adds the checksum file and publishes the release. Run `tools/diagnose.sh` first and mention the result in the notes.

## Be kind

Please follow our short [Code of Conduct](CODE_OF_CONDUCT.md).
