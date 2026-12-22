
---

### Opening FirstNote Studio for the first time

FirstNote Studio is free and open source. We haven't paid Apple or Microsoft for a "verified developer" badge, so your computer may show a warning the first time. The app is safe to open: all of its code is public in this repository.

**Mac** ("Apple cannot check it for malware", or the app simply won't open): unzip `FirstNote-Studio-macos.zip` and drag **FirstNote Studio** into **Applications**. Then the surest fix, once: open **Terminal**, type `xattr -cr ` (with a space after it), drag FirstNote Studio from Applications into the Terminal window, and press Return. Now open FirstNote Studio like any app. This removes the "downloaded from the internet" mark. Another way: try to open it, then go to **System Settings > Privacy & Security**, scroll down and click **Open Anyway** (on recent macOS versions right-click > Open no longer works). The Mac app is already signed with a free "ad-hoc" signature, so it stays intact. The zip also has a short "how to open" text file.

**Windows** ("Windows protected your PC"): unzip `FirstNote-Studio-windows.zip`, double-click **FirstNote-Studio.exe**, click **More info**, then **Run anyway**.

**Ubuntu** (its own download from version 0.17.0, `FirstNote-Studio-ubuntu.tar.gz`, built, tested and started on GitHub's Ubuntu 24.04 LTS computers for every version): unpack it (`tar -xzf FirstNote-Studio-ubuntu.tar.gz`), then run `chmod +x FirstNote-Studio` and `./FirstNote-Studio`. For sound, Ubuntu already has `paplay` (PulseAudio or PipeWire); if you hear nothing, run `sudo apt install pulseaudio-utils`. Opening MP3, M4A or FLAC files needs ffmpeg (`sudo apt install ffmpeg`).

**Other Linux** (built on Ubuntu 22.04 so it runs on more systems): unpack `FirstNote-Studio-linux.tar.gz` (`tar -xzf FirstNote-Studio-linux.tar.gz`), then run `chmod +x FirstNote-Studio` and `./FirstNote-Studio`.

**Check your download is genuine (optional):** every release has a `SHA256SUMS.txt` file. Put it next to your download and run `shasum -a 256 -c SHA256SUMS.txt --ignore-missing` (Mac), `sha256sum -c SHA256SUMS.txt --ignore-missing` (Linux), or on Windows run `certutil -hashfile FirstNote-Studio-windows.zip SHA256` and compare the result with the line in that file. If they match, the file is exactly what we published.

Removing these warnings completely needs paid certificates: an Apple Developer ID (about US$99 a year) and a Windows code-signing certificate. That is an optional step for later. FirstNote Studio works the same either way.
