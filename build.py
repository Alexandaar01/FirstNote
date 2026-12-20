"""Build the desktop app for the computer you run this on.

    pip install -r requirements.txt pyinstaller
    python build.py

Output goes to dist/. Run it on a Mac to get the Mac app, on Windows for the
.exe, on Linux for the Linux program. GitHub does all three automatically
when you publish a release (see .github/workflows/release.yml).
"""

import sys

import PyInstaller.__main__

args = ["run_app.py", "--name", "GonabMusik", "--noconfirm", "--clean",
        "--collect-submodules", "mido", "--paths", "."]
if sys.platform == "darwin":
    args += ["--windowed"]                 # makes GonabMusik.app
elif sys.platform.startswith("win"):
    args += ["--windowed", "--onefile"]    # makes GonabMusik.exe
else:
    args += ["--onefile"]                  # makes a single Linux program

PyInstaller.__main__.run(args)
