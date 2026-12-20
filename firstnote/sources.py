"""The song sources you can add to your library, all free and openly licensed.

Each source says what it is, its license, and how to install and update it. The Library
screen lists them with a checkbox. Only sources whose licenses allow free use, including
commercial use, are listed; see THIRD_PARTY_NOTICES.md for the credits.

Everything here uses the internet, so it only runs when you click Download or Update
(or turned on the weekly option in Settings). The app keeps only small melody fingerprints.
"""

import contextlib
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import __version__

USER_AGENT = f"FirstNote/{__version__} (open-source melody checker; https://github.com/Alexandaar01/FirstNote)"


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    license: str        # short name shown in the app
    license_url: str
    size: str           # what to expect, in plain words
    blurb: str
    credit: str         # one-line credit for the notices
    updates: bool       # does "Update library" ever find anything new?
    install: object     # function(lib, cursor, progress, cancel) -> (added, failed, new_cursor)


def _open(url, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout)


@contextlib.contextmanager
def download(url, progress=None, cancel=None):
    """Download a big file to a temporary place and delete it when done."""
    fd, path = tempfile.mkstemp(prefix="firstnote_", suffix=os.path.splitext(url)[1] or ".tmp")
    try:
        with os.fdopen(fd, "wb") as out, _open(url) as r:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                if cancel and cancel():
                    raise InterruptedError("Cancelled")
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total, "download")
        yield path
    finally:
        if os.path.exists(path):
            os.remove(path)


# ---------- Lakh MIDI (clean set) ----------

LAKH_URL = "http://hog.ee.columbia.edu/craffel/lmd/clean_midi.tar.gz"


def install_lakh(lib, cursor, progress, cancel):
    with download(LAKH_URL, lambda d, t, _: progress(d >> 20, t >> 20, "Downloading (MB)"), cancel) as path:
        added, failed = lib.add_archive(path, lambda k, _t, name: progress(k, 0, name), "lakh-clean", cancel)
    return added, failed, "done"


# ---------- Mutopia Project (public-domain and CC-BY sheet music) ----------

MUTOPIA_PAGE = "https://www.mutopiaproject.org/cgibin/piece-info.cgi?id={}"
MUTOPIA_MISSES = 60       # stop after this many missing ids in a row: we've reached the newest piece
MUTOPIA_PAUSE = 0.15      # seconds between requests, to be kind to a volunteer-run site


def mutopia_ok(license_text):
    """Only Public Domain and plain Creative Commons Attribution. ShareAlike and NonCommercial are skipped."""
    t = license_text.strip().lower()
    return t == "public domain" or bool(re.fullmatch(r"creative commons attribution \d(\.\d)?", t))


def parse_mutopia_page(html):
    """Return (title, license, [midi urls]) from a Mutopia piece page, or None if it isn't one."""
    lic = re.search(r"<b>Copyright:</b>\s*<a[^>]*>([^<]+)</a>", html)
    title = re.search(r"<title>([^<]+)</title>", html)
    midis = re.findall(r'href="(https://www\.mutopiaproject\.org/ftp/[^"]+\.mid)"', html)
    if not (lic and title and midis):
        return None
    clean = re.sub(r"\s*\(\d{4}.{0,12}\)\s*$", "", title.group(1)).strip()  # drop "(1790-1848)"
    return clean, lic.group(1), midis[:4]


def install_mutopia(lib, cursor, progress, cancel):
    """Walk the piece numbers upward, resuming where the last run stopped."""
    from .midi import read_midi
    import io
    next_id = int(cursor or 1)
    misses, added, failed = 0, 0, []
    while misses < MUTOPIA_MISSES:
        if cancel and cancel():
            break
        progress(next_id, 0, f"Mutopia piece {next_id}")
        try:
            with _open(MUTOPIA_PAGE.format(next_id), 30) as r:
                page = parse_mutopia_page(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError:
            page = None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            failed.append((f"piece {next_id}", str(e)))
            break  # offline: stop now and resume from here next time
        if page is None:
            misses += 1
        else:
            misses = 0
            title, license_text, midis = page
            if mutopia_ok(license_text):
                for url in midis:
                    try:
                        with _open(url, 30) as r:
                            data = r.read()
                        added += lib.index(f"mutopia:{url}", title, lambda d=data: read_midi(file=io.BytesIO(d)))
                    except Exception as e:
                        failed.append((url, str(e)))
                    time.sleep(MUTOPIA_PAUSE)
        next_id += 1
        if next_id % 100 == 0:
            lib.db.commit()
        time.sleep(MUTOPIA_PAUSE)
    lib.db.commit()
    return added, failed, str(max(1, next_id - misses))  # resume just after the newest piece we saw


# ---------- OpenScore (CC0 scores from GitHub) ----------

def _github_installer(repo, prefix):
    def install(lib, cursor, progress, cancel):
        sha = latest_commit(repo)
        if sha and sha == cursor:
            return 0, [], cursor  # nothing new since last time
        url = f"https://codeload.github.com/{repo}/zip/refs/heads/main"
        with download(url, lambda d, t, _: progress(d >> 20, t >> 20, "Downloading (MB)"), cancel) as path:
            added, failed = lib.add_scores_zip(path, prefix, progress, cancel)
        return added, failed, sha or "done"
    return install


def latest_commit(repo):
    """The newest commit id of a GitHub repository (one tiny request), or None if we can't tell."""
    try:
        with _open(f"https://api.github.com/repos/{repo}/commits/main", 15) as r:
            return json.load(r)["sha"]
    except Exception:
        return None


SOURCES = [
    Source("lakh-clean", "Lakh MIDI: popular songs", "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/",
           "about 17,000 songs · download a few hundred MB (deleted after)",
           "Well-known songs from many styles, named by artist and title.",
           "Lakh MIDI Dataset (clean set) by Colin Raffel, CC BY 4.0, https://colinraffel.com/projects/lmd/",
           False, install_lakh),
    Source("mutopia", "Mutopia: classical sheet music", "Public Domain / CC BY",
           "https://www.mutopiaproject.org/legal.html",
           "about 2,000 pieces · many small downloads, takes a while the first time",
           "Classical pieces by Bach, Mozart, Beethoven and more. Only pieces marked Public Domain or CC BY are used.",
           "The Mutopia Project, https://www.mutopiaproject.org/ (Public Domain and CC BY pieces only)",
           True, install_mutopia),
    Source("openscore-lieder", "OpenScore Lieder: classical songs", "CC0 (public domain)",
           "https://creativecommons.org/publicdomain/zero/1.0/",
           "about 1,300 songs · large download (deleted after)",
           "19th-century art songs, written out by volunteers.",
           "OpenScore Lieder Corpus, CC0, https://github.com/OpenScore/Lieder",
           True, _github_installer("OpenScore/Lieder", "openscore-lieder")),
    Source("openscore-quartets", "OpenScore String Quartets", "CC0 (public domain)",
           "https://creativecommons.org/publicdomain/zero/1.0/",
           "a few hundred movements · large download (deleted after)",
           "String quartets by Haydn, Mozart, Beethoven and others, written out by volunteers.",
           "OpenScore String Quartets, CC0, https://github.com/OpenScore/StringQuartets",
           True, _github_installer("OpenScore/StringQuartets", "openscore-quartets")),
]
BY_ID = {s.id: s for s in SOURCES}


def install(source_id, lib, progress=None, cancel=None):
    """Install or update one source. Returns (added, failed)."""
    src = BY_ID[source_id]
    state = lib.source_state(source_id)
    cursor = state[2] if state else ""
    if state and not src.updates and cursor == "done":
        return 0, []  # a fixed collection that was fully added never changes
    progress = progress or (lambda *a: None)
    added, failed, new_cursor = src.install(lib, cursor, progress, cancel)
    if cancel and cancel() and not new_cursor.isdigit():
        new_cursor = "partial"  # stopped half way: the next run starts it again
    lib.set_source(source_id, new_cursor)
    return added, failed


def update_all(lib, progress=None, cancel=None):
    """Update every installed source that can have new songs."""
    total, problems = 0, []
    for src in SOURCES:
        if src.updates and lib.source_state(src.id):
            added, failed = install(src.id, lib, progress, cancel)
            total += added
            problems += failed
    return total, problems


def due_for_weekly_update(lib, days=7):
    """True if any updatable installed source hasn't been refreshed for `days` days."""
    now = time.time()
    return any(s.updates and (st := lib.source_state(s.id)) and now - st[1] > days * 86400 for s in SOURCES)
