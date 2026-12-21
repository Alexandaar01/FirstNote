"""Auto-update: check GitHub for a newer release and download it.

Releases are built automatically for Mac, Windows and Linux (see
.github/workflows/release.yml). The app checks only when you click
"Check for updates", or at start-up if you turned that on. It sends nothing
about you or your music: it just asks GitHub for the latest version number.
Nothing is downloaded or installed without your OK. "Update now" installs the new version over the old one,
after checking the download against the release's SHA256SUMS.txt; settings, history and library are kept.
"""

import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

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


def check_full(repo=UPDATE_REPO, current=__version__, timeout=8):
    """Return {"version", "url", "sums_url"} if a newer version exists, else None."""
    req = urllib.request.Request(API.format(repo), headers={"Accept": "application/vnd.github+json",
                                                            "User-Agent": "FirstNote-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    latest = data.get("tag_name", "")
    if not latest or _parse(latest) <= _parse(current):
        return None
    found = {"version": latest, "url": data.get("html_url"), "sums_url": None, "asset": None}
    for a in data.get("assets", []):
        if a["name"].endswith(asset_suffix()):
            found["url"], found["asset"] = a["browser_download_url"], a["name"]
        elif a["name"] == "SHA256SUMS.txt":
            found["sums_url"] = a["browser_download_url"]
    return found


def check(repo=UPDATE_REPO, current=__version__, timeout=8):
    """Return (latest_version, download_url) if newer than current, else None."""
    found = check_full(repo, current, timeout)
    return (found["version"], found["url"]) if found else None


def download(url):
    """Download the new version next to the temp folder and return its path."""
    path = os.path.join(tempfile.gettempdir(), os.path.basename(url))
    urllib.request.urlretrieve(url, path)
    return path


# ---------- installing the update in place ----------
# Your settings, history and library live in a separate data folder, so replacing the app never touches them.

def app_location(executable=None, platform=None):
    """The file or folder to replace when updating, or None when FirstNote isn't running as an installed app."""
    exe = executable or (sys.executable if getattr(sys, "frozen", False) else None)
    if not exe:
        return None
    if (platform or sys.platform) == "darwin":
        bundle = os.path.dirname(os.path.dirname(os.path.dirname(exe)))     # FirstNote Studio.app/Contents/MacOS/FirstNote Studio
        return bundle if bundle.endswith(".app") else None
    return exe


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path, sums_text, name=None):
    """True if the file's SHA-256 matches its line in SHA256SUMS.txt (lines look like 'hash  filename')."""
    name = name or os.path.basename(path)
    for line in sums_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            return parts[0].lower() == sha256_of(path)
    return False


def _find(folder, names):
    """The new program inside an unpacked download (the app was called FirstNote before it became FirstNote Studio)."""
    for n in names:
        if os.path.exists(os.path.join(folder, n)):
            return os.path.join(folder, n)
    raise RuntimeError("The download doesn't contain the app. Download the update by hand instead.")


def unpack(archive, folder):
    """Unpack the download and return the path of the new app inside it."""
    if archive.endswith(".tar.gz"):
        with tarfile.open(archive) as t:
            t.extractall(folder, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(folder)
        return _find(folder, ("FirstNote-Studio", "FirstNote"))
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():                       # refuse paths that climb out of the folder
            if os.path.isabs(member) or ".." in member.replace("\\", "/").split("/"):
                raise ValueError("unsafe path in the download")
        z.extractall(folder)
    return _find(folder, ("FirstNote-Studio.exe", "FirstNote.exe") if os.name == "nt" else ("FirstNote Studio.app", "FirstNote.app"))


def swap_script(platform, new, target):
    """A tiny script that waits for FirstNote to close, swaps in the new version, and starts it again.

    The old version is kept as <name>.old until the new one is in place, and put back if the swap fails.
    """
    if platform == "win32":
        return (f'@echo off\r\ntimeout /t 3 /nobreak >nul\r\n'
                f'move /y "{target}" "{target}.old" >nul || exit /b 1\r\n'
                f'move /y "{new}" "{target}" >nul || (move /y "{target}.old" "{target}" >nul & exit /b 1)\r\n'
                f'del /f /q "{target}.old" >nul 2>&1\r\nstart "" "{target}"\r\n')
    mac = platform == "darwin"
    copy = f'cp -R "{new}" "{target}"' if mac else f'cp "{new}" "{target}" && chmod +x "{target}"'
    after = f'xattr -cr "{target}" 2>/dev/null; open "{target}"' if mac else f'"{target}" &'
    undo = f'rm -rf "{target}"; mv "{target}.old" "{target}"'
    return ("#!/bin/sh\nsleep 3\n"
            f'mv "{target}" "{target}.old" || exit 1\n'
            f'if {copy}; then\n  rm -rf "{target}.old"\n  {after}\nelse\n  {undo}\n  exit 1\nfi\n')


def install(found, progress=None, platform=None):
    """Download, check and unpack the new version, then start the swap script. Returns after launching it.

    The caller must close the app right afterwards so the script can replace it.
    """
    target = app_location(platform=platform)
    if not target:
        raise RuntimeError("This copy of FirstNote isn't an installed app, so it can't update itself.")
    if not found.get("asset") or not found.get("sums_url"):
        raise RuntimeError("This release has no download for your computer yet.")
    if not os.access(os.path.dirname(target), os.W_OK):
        raise RuntimeError(f"FirstNote can't change {os.path.dirname(target)}. Download the update by hand instead.")
    work = tempfile.mkdtemp(prefix="FirstNote-update-")
    archive = os.path.join(work, found["asset"])
    if progress:
        progress("Downloading the new version...")
    urllib.request.urlretrieve(found["url"], archive)
    with urllib.request.urlopen(urllib.request.Request(found["sums_url"], headers={"User-Agent": "FirstNote-updater"}),
                                timeout=20) as r:
        sums = r.read().decode("utf-8", "replace")
    if not verify(archive, sums, found["asset"]):
        raise RuntimeError("The download didn't match its checksum, so it was not installed. Try again later.")
    if progress:
        progress("Installing...")
    new = unpack(archive, os.path.join(work, "new"))
    plat = platform or sys.platform
    script = os.path.join(work, "update.bat" if plat == "win32" else "update.sh")
    with open(script, "w", newline="") as f:
        f.write(swap_script(plat, new, target))
    if plat == "win32":
        subprocess.Popen(["cmd", "/c", script], creationflags=0x00000008 | 0x00000200, close_fds=True)
    else:
        subprocess.Popen(["sh", script], start_new_session=True, close_fds=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
