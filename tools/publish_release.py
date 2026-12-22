"""Makes a tested release candidate the public release. Run only after the Mac check passed.

Usage:  GitHub runs it from the \"publish\" workflow (Actions > publish > Run workflow, type the version).
It only works on a test version (pre-release). It uses the GitHub command line tool (`gh`, REST only): removes the "Test version" line from the notes, turns off
"pre-release" and makes it the latest release. It refuses unless the downloads for all four systems (Mac, Windows, Linux and Ubuntu, Ubuntu from 0.17.0) and SHA256SUMS.txt are there.
"""
import json
import subprocess
import sys

import os

REPO = os.environ.get("GITHUB_REPOSITORY", "Alexandaar01/FirstNote")
NEED = ["FirstNote-Studio-macos.zip", "FirstNote-Studio-windows.zip", "FirstNote-Studio-linux.tar.gz", "SHA256SUMS.txt"]


def gh(*args, stdin=None):
    return subprocess.run(["gh", "api", *args], input=stdin, capture_output=True, text=True, check=True).stdout


def main(version):
    rel = json.loads(gh(f"repos/{REPO}/releases/tags/v{version}"))
    if not rel["prerelease"]:
        sys.exit(f"v{version} is already public: nothing to do")
    have = {a["name"] for a in rel["assets"]}
    need = list(NEED)
    if tuple(int(x) for x in version.split(".")[:2]) >= (0, 17):        # the separate Ubuntu download starts with 0.17.0
        need.insert(3, "FirstNote-Studio-ubuntu.tar.gz")
    missing = [n for n in need if n not in have]
    if missing:
        sys.exit("Not publishing: missing " + ", ".join(missing))
    body = rel["body"]
    lines = body.split("\n")
    if lines and lines[0].startswith("> **Test version"):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    payload = json.dumps({"body": "\n".join(lines), "prerelease": False, "draft": False, "make_latest": "true"})
    gh(f"repos/{REPO}/releases/{rel['id']}", "-X", "PATCH", "--input", "-", stdin=payload)
    print(f"v{version} is now the public release")


if __name__ == "__main__":
    main(sys.argv[1])
