"""Build the desktop app for the computer you run this on.

    pip install -r requirements.txt pyinstaller
    python build.py

Output goes to dist/. Run it on a Mac to get the Mac app, on Windows for the
.exe, on Linux for the Linux program. GitHub does all three automatically
when you push a version tag (see .github/workflows/release.yml).
"""

import os
import plistlib
import subprocess
import sys

import PyInstaller.__main__

MIC_TEXT = ("FirstNote uses the microphone only when you click Record, to listen to a melody you hum, "
            "sing or play. The recording stays on this computer and is never uploaded.")

args = ["run_app.py", "--name", "FirstNote", "--noconfirm", "--clean",
        "--collect-submodules", "mido", "--collect-all", "sounddevice", "--paths", "."]
# The app icon (made by tools/make_icon.py): the file icon on each system, plus the picture the window itself shows.
SEP = os.pathsep
args += ["--add-data", f"assets/icon-256.png{SEP}assets", "--add-data", f"assets/icon.ico{SEP}assets",
         "--add-data", f"assets/icon-masks.npz{SEP}assets"]
if sys.platform == "darwin":
    args += ["--icon", "assets/icon.icns"]
elif sys.platform.startswith("win"):
    args += ["--icon", "assets/icon.ico"]
if sys.platform == "darwin":
    args += ["--windowed", "--osx-bundle-identifier", "app.firstnote.FirstNote"]   # makes FirstNote.app
elif sys.platform.startswith("win"):
    args += ["--windowed", "--onefile"]    # makes FirstNote.exe
else:
    args += ["--onefile"]                  # makes a single Linux program

PyInstaller.__main__.run(args)

if sys.platform == "darwin":
    # macOS shows this sentence in its "FirstNote would like to access the microphone" box.
    plist_path = os.path.join("dist", "FirstNote.app", "Contents", "Info.plist")
    with open(plist_path, "rb") as f:
        info = plistlib.load(f)
    info["NSMicrophoneUsageDescription"] = MIC_TEXT
    from firstnote import __version__
    info["CFBundleShortVersionString"] = info["CFBundleVersion"] = __version__      # what Finder's Get Info shows
    with open(plist_path, "wb") as f:
        plistlib.dump(info, f)
    # Changing the plist breaks the app's signature, so sign it again (free, local "ad-hoc" signature).
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", os.path.join("dist", "FirstNote.app")], check=True)
