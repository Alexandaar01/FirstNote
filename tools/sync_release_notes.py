"""Puts the current known-issues block into every published release's notes (run by GitHub, see sync-release-notes.yml).
It changes nothing else: only the text between the known-issues markers (or adds the block once)."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import known_issues as ki  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "Alexandaar01/FirstNote")


def gh(*args, stdin=None):
    return subprocess.run(["gh", "api", *args], input=stdin, capture_output=True, text=True, check=True).stdout


for r in json.loads(gh(f"repos/{REPO}/releases?per_page=100")):
    version = r["tag_name"].lstrip("v")
    old = r["body"] or ""
    new = ki.put_in_body(old, version)
    if new == old:
        print(version, "unchanged")
        continue
    gh(f"repos/{REPO}/releases/{r['id']}", "-X", "PATCH", "--input", "-", stdin=json.dumps({"body": new}))
    print(version, "updated")
