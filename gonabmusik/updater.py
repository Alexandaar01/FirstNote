"""Auto-update: check GitHub for a newer release and download it.

Releases are built automatically for Mac, Windows and Linux (see
.github/workflows/release.yml). The app checks only when you click
"Check for updates", or at start-up if you turned that on. It sends nothing
about you or your music: it just asks GitHub for the latest version number.
Nothing is downloaded or installed without your OK.
"""

import json
import os
import sys
import tempfile
import urllib.request

from . import UPDATE_REPO, __version__

API = "https://api.github.com/repos/{}/releases/latest"


def _parse(v):
    return tuple(int(x) for x in v.lstrip("v").split(".")[:3] if x.isdigit())


def asset_suffix():
    if sys.platform == "darwin":
        return "macos.zip"
    if os.name == "nt":
        return "windows.zip"
    return "linux.tar.gz"


def check(repo=UPDATE_REPO, current=__version__, timeout=8):
    """Return (latest_version, download_url) if newer than current, else None."""
    req = urllib.request.Request(API.format(repo), headers={"Accept": "application/vnd.github+json",
                                                            "User-Agent": "GonabMusik-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    latest = data.get("tag_name", "")
    if not latest or _parse(latest) <= _parse(current):
        return None
    for a in data.get("assets", []):
        if a["name"].endswith(asset_suffix()):
            return latest, a["browser_download_url"]
    return latest, data.get("html_url")


def download(url):
    """Download the new version next to the temp folder and return its path."""
    path = os.path.join(tempfile.gettempdir(), os.path.basename(url))
    urllib.request.urlretrieve(url, path)
    return path
