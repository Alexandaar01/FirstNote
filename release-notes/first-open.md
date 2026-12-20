
---

### Opening FirstNote for the first time

FirstNote is free and open source. We haven't paid Apple or Microsoft for a "verified developer" badge, so your computer may show a warning the first time. The app is safe to open: all of its code is public in this repository.

**Mac** ("Apple cannot check it for malware"): unzip `FirstNote-macos.zip` and drag **FirstNote** into **Applications**. Right-click (or Control-click) it, choose **Open**, then click **Open** again. If there is no Open button, go to **System Settings > Privacy & Security**, scroll down and click **Open Anyway**. Still blocked? Open Terminal and run `xattr -cr /Applications/FirstNote.app`. You only do this once. The Mac app is already signed with a free "ad-hoc" signature, so it stays intact.

**Windows** ("Windows protected your PC"): unzip `FirstNote-windows.zip`, double-click **FirstNote.exe**, click **More info**, then **Run anyway**.

**Linux:** unpack `FirstNote-linux.tar.gz` (`tar -xzf FirstNote-linux.tar.gz`), then run `chmod +x FirstNote` and `./FirstNote`.

**Check your download is genuine (optional):** every release has a `SHA256SUMS.txt` file. Put it next to your download and run `shasum -a 256 -c SHA256SUMS.txt --ignore-missing` (Mac), `sha256sum -c SHA256SUMS.txt --ignore-missing` (Linux), or on Windows run `certutil -hashfile FirstNote-windows.zip SHA256` and compare the result with the line in that file. If they match, the file is exactly what we published.

Removing these warnings completely needs paid certificates: an Apple Developer ID (about US$99 a year) and a Windows code-signing certificate. That is an optional step for later. FirstNote works the same either way.
