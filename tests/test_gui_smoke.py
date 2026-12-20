"""Opens the real window and visits every page. Skipped on computers with no screen or no Tk."""

import os
import sys
import types

import pytest

tk = pytest.importorskip("tkinter")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display available")
    from firstnote import gui
    app = gui.App(root)
    root.update()
    yield app
    root.destroy()


def test_every_page_and_both_themes_open(app):
    for theme in ("dark", "light"):
        app.set_theme(theme)
        for page in ("check", "write", "library", "settings"):
            app.show_page(page)
            app.root.update()
    assert app.page_name == "settings"


def test_library_page_lists_every_source_and_searches(app):
    from firstnote import sources
    app.show_page("library")
    assert set(app.source_vars) == {s.id for s in sources.SOURCES}
    app.find_text.set("nothing here")
    app.find_in_library()
    assert "Nothing in your library" in app.find_results.cget("text")


def test_write_page_builds_a_melody_and_checks_it(app):
    app.show_page("write")
    app.melody_text.set("C4 D4 E4:0.5")
    app.add_token("G4")
    assert app.melody_text.get() == "C4 D4 E4:0.5 G4"
    app.undo_note()
    assert app.melody_text.get() == "C4 D4 E4:0.5"
    notes, bpm, beat = app.typed()
    assert [n.pitch for n in notes] == [60, 62, 64]


def test_recording_window_does_not_open_the_microphone(app, monkeypatch):
    opened = []

    class Stream:
        def __init__(self, **k):
            opened.append(k)

        def start(self): pass
        def stop(self): pass
        def close(self): pass

    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(
        InputStream=Stream, query_devices=lambda kind: {"default_samplerate": 22050}))
    app.open_recorder()
    app.root.update()
    assert opened == [] and not app.rec_active          # window open, microphone still off
    app.rec_start()
    assert len(opened) == 1 and app.rec_active           # only after Start is clicked
    app.rec_stop()
    assert not app.rec_active
    app.close_recorder()
    assert app.rec_window is None
