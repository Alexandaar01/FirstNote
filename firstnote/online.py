"""Musipedia melody search link. Opened in your browser only when you click Search."""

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
