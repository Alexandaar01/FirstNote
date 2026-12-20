"""Song sources: strict license filter, resumable crawling, updates, and the library search."""

import io
import time

import pytest

from firstnote import sources
from firstnote.library import Library
from firstnote.mscx import read_mscx
from helpers import ODE_TO_JOY, as_notes, write_midi

PAGE = """<html><head><title>Lesson I, The Diatonic Scale, by Nicola Vaccai (1790–1848)</title></head><body>
<tr><td><b>Copyright:</b> <a href="../legal.html#publicdomain">{lic}</a></td></tr>
<td><a href="https://www.mutopiaproject.org/ftp/VaccaiN/LessonI/LessonI.ly">LilyPond file</a></td>
<td><a href="https://www.mutopiaproject.org/ftp/VaccaiN/LessonI/LessonI.mid">MIDI file</a></td></body></html>"""


@pytest.mark.parametrize("text,ok", [
    ("Public Domain", True), ("Creative Commons Attribution 4.0", True), ("Creative Commons Attribution 3.0", True),
    ("Creative Commons Attribution-ShareAlike 4.0", False), ("Creative Commons Attribution-NonCommercial 3.0", False),
    ("All rights reserved", False), ("", False)])
def test_only_free_to_use_licenses_pass(text, ok):
    assert sources.mutopia_ok(text) is ok


def test_mutopia_page_parsing():
    title, lic, midis = sources.parse_mutopia_page(PAGE.format(lic="Public Domain"))
    assert title == "Lesson I, The Diatonic Scale, by Nicola Vaccai"
    assert lic == "Public Domain" and midis == ["https://www.mutopiaproject.org/ftp/VaccaiN/LessonI/LessonI.mid"]
    assert sources.parse_mutopia_page("<html>not a piece</html>") is None


class FakeSite:
    """Pretends to be Mutopia: pieces 1..N exist, odd ones are Public Domain, even ones ShareAlike."""

    def __init__(self, tmp_path, count):
        self.count, self.requests = count, []
        write_midi(str(tmp_path / "p.mid"), [ODE_TO_JOY])
        self.midi = (tmp_path / "p.mid").read_bytes()

    def __call__(self, url, timeout=60):
        self.requests.append(url)
        if url.endswith(".mid"):
            return io.BytesIO(self.midi)
        n = int(url.rsplit("=", 1)[1])
        if n > self.count:
            raise sources.urllib.error.HTTPError(url, 404, "not found", {}, None)
        lic = "Public Domain" if n % 2 else "Creative Commons Attribution-ShareAlike 4.0"
        html = PAGE.format(lic=lic).replace("LessonI", f"Piece{n}").replace("Diatonic Scale", f"Piece {n}")
        return io.BytesIO(html.encode())


@pytest.fixture
def fast(monkeypatch):
    monkeypatch.setattr(sources, "MUTOPIA_PAUSE", 0)
    monkeypatch.setattr(sources, "MUTOPIA_MISSES", 3)


def test_mutopia_keeps_only_free_pieces_and_resumes(tmp_path, monkeypatch, fast):
    site = FakeSite(tmp_path, 6)
    monkeypatch.setattr(sources, "_open", site)
    lib = Library(str(tmp_path / "l.sqlite"))
    added, failed = sources.install("mutopia", lib)
    assert added == 3 and failed == []                  # pieces 1, 3, 5 only; ShareAlike skipped
    assert not any(u.endswith("Piece2.mid") for u in site.requests)  # never even downloaded
    assert lib.source_state("mutopia")[2] == "7"        # resume point: just after the newest piece
    # The site grows. An update only looks at the new pieces.
    site.count, site.requests = 9, []
    added, _ = sources.install("mutopia", lib)
    assert added == 2 and not any("id=1" in u and "id=1" == u[-4:] for u in site.requests)
    assert lib.source_state("mutopia")[0] == 5


def test_offline_stops_and_can_resume(tmp_path, monkeypatch, fast):
    def offline(url, timeout=60):
        raise sources.urllib.error.URLError("no internet")
    monkeypatch.setattr(sources, "_open", offline)
    lib = Library(str(tmp_path / "l.sqlite"))
    added, failed = sources.install("mutopia", lib)
    assert added == 0 and failed and lib.source_state("mutopia")[2] == "1"


def test_cancelled_install_is_marked_unfinished(tmp_path, monkeypatch, fast):
    monkeypatch.setattr(sources, "_open", FakeSite(tmp_path, 6))
    lib = Library(str(tmp_path / "l.sqlite"))
    calls = iter([False, False, True])
    sources.install("mutopia", lib, cancel=lambda: next(calls, True))
    assert lib.source_state("mutopia")[2].isdigit()


def test_github_source_skips_download_when_nothing_changed(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "latest_commit", lambda repo: "abc123")
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.set_source("openscore-lieder", "abc123")
    monkeypatch.setattr(sources, "_open", lambda *a, **k: pytest.fail("should not download"))
    assert sources.install("openscore-lieder", lib) == (0, [])


def test_weekly_update_due(tmp_path):
    lib = Library(str(tmp_path / "l.sqlite"))
    assert not sources.due_for_weekly_update(lib)            # nothing installed
    lib.set_source("mutopia", "5")
    assert not sources.due_for_weekly_update(lib)            # just updated
    lib.db.execute("UPDATE sources SET updated=?", (time.time() - 8 * 86400,))
    assert sources.due_for_weekly_update(lib)
    lib.set_source("lakh-clean", "done")                     # never-changing sets don't count
    lib.db.execute("UPDATE sources SET updated=? WHERE id='lakh-clean'", (0,))
    lib.db.execute("UPDATE sources SET updated=? WHERE id='mutopia'", (time.time(),))
    assert not sources.due_for_weekly_update(lib)


def test_remove_source_and_library_search(tmp_path):
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.index("mutopia:a", "Bach - Air", lambda: ([("m", as_notes(ODE_TO_JOY))], None))
    lib.index("lakh-clean:b", "Beatles - Yesterday", lambda: ([("m", as_notes(ODE_TO_JOY))], None))
    lib.set_source("mutopia", "9")
    assert lib.find_titles("bach air") == [("Bach - Air", "mutopia")]
    assert lib.find_titles("") == [] and lib.find_titles("zzz") == []
    lib.remove_source("mutopia")
    assert lib.find_titles("bach") == [] and lib.source_state("mutopia") is None
    assert lib.find_titles("beatles")  # other sources untouched


def test_old_archive_entries_are_renamed(tmp_path):
    path = str(tmp_path / "l.sqlite")
    lib = Library(path)
    lib.add("Old - Song", as_notes(ODE_TO_JOY), path="archive:Old/Song.mid")
    lib.db.execute("INSERT INTO files VALUES ('archive:Old/Song.mid', 0)")
    lib.db.commit()
    lib.close()
    assert Library(path).find_titles("old") == [("Old - Song", "lakh-clean")]


def test_every_source_has_a_free_license_and_credit():
    for s in sources.SOURCES:
        assert s.license and s.license_url.startswith("https://") and s.credit
        assert "NC" not in s.license.split() and "SA" not in s.license.split()  # no NonCommercial / ShareAlike
    ids = [s.id for s in sources.SOURCES]
    assert len(ids) == len(set(ids))


MSCX = """<museScore version="3.01"><Score><Part><Staff id="1"><StaffType group="pitched"/></Staff></Part>
<Staff id="1">
 <Measure><voice><TimeSig><sigN>4</sigN><sigD>4</sigD></TimeSig>
  <Chord><durationType>quarter</durationType><Note><pitch>60</pitch></Note></Chord>
  <Chord><durationType>quarter</durationType><dots>1</dots><Note><pitch>62</pitch></Note></Chord>
  <Chord><durationType>eighth</durationType><Note><pitch>64</pitch></Note></Chord>
  <Rest><durationType>quarter</durationType></Rest></voice></Measure>
 <Measure><voice>
  <Tuplet><normalNotes>2</normalNotes><actualNotes>3</actualNotes></Tuplet>
  <Chord><durationType>eighth</durationType><Note><pitch>65</pitch></Note></Chord>
  <Chord><durationType>eighth</durationType><Note><pitch>67</pitch></Note><Note><pitch>72</pitch></Note></Chord>
  <Chord><durationType>eighth</durationType><Note><pitch>69</pitch></Note></Chord><endTuplet/>
  <Chord><acciaccatura/><durationType>eighth</durationType><Note><pitch>30</pitch></Note></Chord>
  <Chord><durationType>half</durationType><Note><pitch>71</pitch></Note></Chord>
  <Chord><durationType>quarter</durationType><Note><pitch>72</pitch></Note></Chord></voice></Measure>
</Staff></Score></museScore>"""


def test_musescore_melody_is_read():
    notes = read_mscx(MSCX)
    assert [n.pitch for n in notes] == [60, 62, 64, 65, 72, 69, 71, 72]  # top note of a chord, grace note skipped
    beats = [round(n.start / 0.5, 3) for n in notes]
    assert beats == [0, 1, 2.5, 4, 4.333, 4.667, 5, 7]                 # dot = 1.5 beats, triplet = 1/3 each


def test_opening_the_library_leaves_no_lock(tmp_path):
    """Several parts of the app open the file at once (the window, the background self-check)."""
    a = Library(str(tmp_path / "l.sqlite"))
    b = Library(str(tmp_path / "l.sqlite"))
    b.index("mutopia:x", "X - Y", lambda: ([("m", as_notes(ODE_TO_JOY))], None))
    b.db.commit()
    assert a.find_titles("x")
