"""Command line: `firstnote <command>`. With no command, the app window opens."""

import argparse
import sys

from . import __version__


def main(argv=None):
    p = argparse.ArgumentParser(prog="firstnote", description="Check your melodies and beats for likeness to existing songs.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd")
    c = sub.add_parser("check", help="check a MIDI or audio file")
    c.add_argument("file")
    n = sub.add_parser("check-notes", help='check notes you type, e.g. "C4 D4 E4:0.5 G4:2"')
    n.add_argument("melody", help="notes like C4 D4 E4:0.5 (length in beats after ':'), R for a rest")
    n.add_argument("--bpm", type=float, default=120)
    n.add_argument("--beat", default="", help="16 steps, x = hit, . = silence, e.g. x...x...x...x...")
    n.add_argument("--save", default="", help="also save it as a MIDI file")
    a = sub.add_parser("add", help="add a folder of songs (MIDI or audio) to your library")
    a.add_argument("folder")
    sub.add_parser("download-library", help="download the free Lakh MIDI song set (~17,000 songs) into your library")
    w = sub.add_parser("search", help="search the web on your chosen engines")
    w.add_argument("words", nargs="*", help="what to search for, e.g. a song name")
    w.add_argument("--contour", default="", help="melody shape as U/D/R letters, for melody engines")
    sub.add_parser("selfcheck", help="test the app and repair what it can")
    sub.add_parser("update", help="check for a newer version")
    sub.add_parser("gui", help="open the app window")
    args = p.parse_args(argv)

    if args.cmd in (None, "gui"):
        from .gui import run
        return run()

    from .library import Library
    if args.cmd == "check":
        from .checker import check, format_report
        lib = Library()
        print(format_report(check(args.file, lib)))
    elif args.cmd == "check-notes":
        from .checker import check_notes, format_report
        from .notation import NotationError, parse_beat, parse_melody, save_midi
        try:
            notes = parse_melody(args.melody, args.bpm)
        except NotationError as e:
            print(e)
            return 2
        beat = parse_beat(args.beat)
        if args.save:
            save_midi(args.save, notes, args.bpm, beat)
            print(f"Saved {args.save}")
        print(format_report(check_notes(notes, beat, args.bpm, Library())))
    elif args.cmd == "add":
        lib = Library()
        added, failed = lib.add_folder(args.folder, progress=_progress)
        lib.compact()
        print(f"\nAdded {added} files. {len(failed)} could not be read. Library size: {lib.size_mb():.1f} MB.")
    elif args.cmd == "download-library":
        from .library import OPEN_LIBRARY_URL
        from .online import download_open_library
        lib = Library()
        print("Downloading the Lakh MIDI clean set (CC-BY 4.0, Colin Raffel)...")
        added, failed = download_open_library(lib, OPEN_LIBRARY_URL,
                                              lambda d, t: _progress(d >> 20, t >> 20, "MB"),
                                              lambda k, _t, name: _progress(k, "?", name))
        print(f"\nAdded {added} songs. Library size: {lib.size_mb():.0f} MB. The download was deleted.")
    elif args.cmd == "search":
        from . import websearch
        settings = websearch.load_settings()
        if settings is None:
            settings = {"engines": list(websearch.DEFAULT_ENGINES), "custom": {}, "browser": "System default"}
            print("Using the default engines. Pick your own in the app under 'Search engines...'.")
        for name, url in websearch.search(settings, " ".join(args.words), args.contour):
            print(f"{name}: {url}")
    elif args.cmd == "selfcheck":
        from .selfcheck import run
        report = run()
        for ok, msg in report:
            print({True: "OK   ", False: "FIX  ", None: "NOTE "}[ok] + msg)
        return 0 if all(ok is not False for ok, _ in report) else 1
    elif args.cmd == "update":
        from .updater import check
        try:
            found = check()
        except Exception as e:
            print(f"Could not check for updates: {e}")
            return 1
        print(f"New version {found[0]}: {found[1]}" if found else f"You have the latest version ({__version__}).")
    return 0


def _progress(done, total, label=""):
    sys.stdout.write(f"\r{done}/{total} {str(label)[-60:]:60}")
    sys.stdout.flush()
