"""Builds KNOWN_ISSUES.md from docs/known-issues.json (the website reads the same file).

Usage:  python tools/known_issues.py            writes KNOWN_ISSUES.md
        python tools/known_issues.py notes 0.6.1  prints the short note for one version
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "known-issues.json"


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def key(v):
    return tuple(int(x) for x in v.split("."))


def affects(issue, version):
    return key(issue["from"]) <= key(version) <= key(issue["to"])


def table(issues):
    rows = ["| Version | System | What went wrong | Status | Fixed in |", "|---|---|---|---|---|"]
    for i in issues:
        rows.append("| %s | %s | %s | %s | %s |" % (
            i["versions"], ", ".join(i["systems"]), i["problem"].replace("|", "/"), i["status"], i["fixed_in"]))
    return "\n".join(rows)


def markdown():
    return (
        "# Known issues\n\n"
        "Every bug we know about in a published FirstNote Studio version, which systems it touched, and where it was fixed. "
        "A system is only listed when we saw the bug there; \"not tied to one system\" means it was in shared code and we did not see it on one system only. "
        "Windows is tested on GitHub's Windows computers, not on a personal PC.\n\n"
        "Newest and still-open items first. This file is made from `docs/known-issues.json` by `tools/known_issues.py`, "
        "and the download page shows the same list.\n\n"
        + table(sorted(load(), key=lambda i: key(i["to"]), reverse=True)) + "\n\n"
        "Found a bug that is not here? Please open an issue on the project page.\n")


START, END = "<!-- known-issues -->", "<!-- /known-issues -->"


def note(version):
    """The block put into a release's notes (between markers, so it can be replaced when the list changes)."""
    found = [i for i in load() if affects(i, version)]
    if not found:
        return ""
    lines = [START]
    for i in found:
        if i["status"].startswith("Broken release"):
            lines.append("> **This version is broken. Please use %s instead.**" % i["fixed_in"])
            lines.append(">")
    lines.append("> **Known issues in this version** (full list: KNOWN_ISSUES.md on the project page)")
    for i in found:
        lines.append("> - %s: %s. **%s.**" % (
            ", ".join(i["systems"]), i["problem"].rstrip("."),
            "Fixed in " + i["fixed_in"] if i["status"].startswith("Fixed") else i["status"]))
    lines.append(END)
    return "\n".join(lines) + "\n\n"


def put_in_body(body, version):
    """Returns the release notes with the known-issues block added or replaced."""
    note_text = note(version)
    if START in body and END in body:
        a, b = body.index(START), body.index(END) + len(END)
        return body[:a] + note_text.rstrip("\n") + body[b:]
    if not note_text:
        return body
    first_open = "\n---\n"
    if first_open in body:
        head, tail = body.split(first_open, 1)
        return head.rstrip() + "\n\n" + note_text.rstrip("\n") + "\n" + first_open + tail
    return body.rstrip() + "\n\n" + note_text.rstrip("\n") + "\n"


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "notes":
        print(note(sys.argv[2]), end="")
    else:
        (ROOT / "KNOWN_ISSUES.md").write_text(markdown(), encoding="utf-8")
