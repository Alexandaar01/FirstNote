"""Optional online checks. The app works fully without these.

- Musipedia: searches its melody collection by contour (Parsons code).
  We open the search in your web browser, the same way you would use the site.
- Free song library: downloads the Lakh MIDI set, indexes it, and deletes the download.
"""

import os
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


def download_open_library(library, url, progress=None, index_progress=None):
    """Download the free song set, add it to the library, then delete the download.

    The archive is read directly, so the thousands of MIDI files are never
    unpacked onto your disk. Only the small fingerprints stay in the library.
    """
    tmp = os.path.join(tempfile.gettempdir(), "gonabmusik_library.tar.gz")
    try:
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
        return library.add_archive(tmp, progress=index_progress)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
