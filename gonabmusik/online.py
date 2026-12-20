"""Optional online checks. The app works fully without these.

- Musipedia: searches its melody collection by contour (Parsons code).
  We open the search in your web browser, the same way you would use the site.
- Open song library download: fetches the free Lakh MIDI set into your library.
"""

import os
import tarfile
import tempfile
import urllib.request
import webbrowser

from .notes import parsons

MUSIPEDIA_CONTOUR_URL = "https://www.musipedia.org/contour/{}"


def musipedia_url(notes, max_len=24):
    """Link to Musipedia's contour search for the start of your melody."""
    code = parsons(notes)[:max_len]
    return MUSIPEDIA_CONTOUR_URL.format(code) if len(code) >= 4 else None


def open_musipedia(notes):
    url = musipedia_url(notes)
    if url:
        webbrowser.open(url)
    return url


def download_open_library(dest, url, progress=None):
    """Download and unpack a .tar.gz of MIDI files into dest. Returns the folder."""
    os.makedirs(dest, exist_ok=True)
    tmp = os.path.join(tempfile.gettempdir(), "gonabmusik_library.tar.gz")
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as out:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    with tarfile.open(tmp, "r:gz") as tar:
        # Only plain files and folders, and nothing that escapes dest.
        safe = [m for m in tar.getmembers()
                if (m.isfile() or m.isdir())
                and os.path.realpath(os.path.join(dest, m.name)).startswith(os.path.realpath(dest) + os.sep)]
        tar.extractall(dest, members=safe)
    os.remove(tmp)
    return dest
