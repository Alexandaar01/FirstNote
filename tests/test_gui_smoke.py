"""Opens the real window and visits every page. Skipped on computers with no screen or no Tk."""

import os
import sys
import types

import pytest

tk = pytest.importorskip("tkinter")


def texts_on_screen(widget):
    """Every label and button text inside a widget (buttons are drawn on canvases, so ask them directly)."""
    out = []
    for ch in widget.winfo_children():
        if ch.winfo_class() == "Label":
            out.append(ch.cget("text"))
        elif hasattr(ch, "text"):
            out.append(ch.text)
        out += texts_on_screen(ch)
    return out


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
        for page in ("check", "write", "library", "history", "help", "settings"):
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


def test_write_page_redo_clear_transpose_and_summary(app):
    app.show_page("write")
    app.melody_text.set("C4 D4 E4")
    app.undo_note()
    app.undo_note()
    assert app.melody_text.get() == "C4"
    app.redo_note()
    assert app.melody_text.get() == "C4 D4"
    app.transpose(12)
    assert app.melody_text.get() == "C5 D5"
    app.melody_text.set("C4 D4 E4:2")
    app.root.update()
    assert "3 notes" in app.summary.cget("text")
    app.melody_text.set("C4 zzz")
    assert "Can't read" in app.summary.cget("text")
    app.clear_notes()
    assert app.melody_text.get() == ""


def test_computer_keyboard_plays_the_piano(app, monkeypatch):
    from firstnote import notation
    monkeypatch.setattr(notation, "play", lambda *a, **k: None)      # no sound in tests
    app.show_page("write")
    app.melody_text.set("")
    app.root.focus_force()
    app.root.update()
    for ch in ("a", "d", "g"):
        app._on_key(types.SimpleNamespace(char=ch, state=0))
    assert app.melody_text.get() == "C4 E4 G4"
    app._on_key(types.SimpleNamespace(char="a", state=0x4))          # Ctrl+A is a shortcut, not a note
    assert app.melody_text.get() == "C4 E4 G4"
    app.show_page("check")
    app._on_key(types.SimpleNamespace(char="a", state=0))            # other pages ignore the keys
    assert app.melody_text.get() == "C4 E4 G4"


def test_undo_brings_back_a_cleared_melody(app):
    app.show_page("write")
    app.melody_text.set("C4 D4 E4")
    app.clear_notes()
    app.undo_note()
    assert app.melody_text.get() == "C4 D4 E4"


def test_no_page_is_wider_than_the_window(app):
    """A page that asks for more width than the window has gets its right edge (and buttons) cut off."""
    app.root.update()
    for page in ("check", "write", "library", "history", "help", "settings"):
        app.show_page(page)
        app.root.update()
        assert app.main.winfo_reqwidth() <= app.scroll.winfo_width(), page


def test_problem_details_are_saved_on_this_computer(app, monkeypatch, tmp_path):
    from firstnote import gui
    shown = []
    monkeypatch.setattr(gui.messagebox, "showerror", lambda title, text: shown.append(text))
    path = gui.log_problem("Traceback: pretend bug")
    assert path and "pretend bug" in open(path, encoding="utf-8").read()


def test_wheel_amounts_are_sensible_on_every_system():
    from firstnote.gui import wheel_pixels
    assert wheel_pixels(4, 0, "linux") < 0 < wheel_pixels(5, 0, "linux")
    assert wheel_pixels(0, -120, "win32") > 0 and wheel_pixels(0, 120, "win32") < 0     # one notch = 60 px
    assert abs(wheel_pixels(0, -120, "win32")) == 60
    assert wheel_pixels(0, -1, "darwin") == 6 and wheel_pixels(0, 2, "darwin") == -12   # gentle trackpad steps
    assert wheel_pixels(0, -500, "darwin") == 40 and wheel_pixels(0, -5000, "win32") == 240   # a flick can't jump a whole page


def test_mouse_wheel_scrolls_the_page_and_a_sideways_swipe_does_not(app):
    app.show_page("library")
    app.root.update()
    assert app.main.winfo_reqheight() > app.scroll.winfo_height()
    app.scroll.focus_force()
    app.scroll.event_generate("<Button-5>")
    app.root.update()
    after_down = app.scroll.yview()[0]
    assert after_down > 0
    app.scroll.event_generate("<Shift-Button-5>")
    app.root.update()
    assert app.scroll.yview()[0] == after_down            # sideways does nothing
    app.scroll.event_generate("<Button-4>")
    app.root.update()
    assert app.scroll.yview()[0] < after_down


def test_shortcuts_switch_pages(app):
    app.root.update()
    app.root.focus_force()
    mod = "Command" if sys.platform == "darwin" else "Control"       # same choice the app makes
    app.root.event_generate(f"<{mod}-Key-2>")
    app.root.update()
    assert app.page_name == "write"
    app.root.event_generate(f"<{mod}-Key-3>")
    app.root.update()
    assert app.page_name == "library"


def test_recent_files_and_results_screen(app, tmp_path):
    from firstnote import settings
    from firstnote.library import Library
    from firstnote.checker import check_notes
    from firstnote.notes import Note
    f = tmp_path / "idea.mid"
    f.write_bytes(b"x")
    app.remember_recent(str(f))
    assert settings.load()["recent"][0] == str(f)
    app.show_page("check")
    app.root.update()
    lib = Library(app.lib_path)
    notes = [Note(60 + (i * 5) % 9, i * 0.5, 0.5) for i in range(12)]
    app.show_results(check_notes(notes, None, 120, lib, "idea.mid"))
    lib.close()
    app.root.update()
    assert "empty" in " ".join(texts_on_screen(app.results))
    assert app.last_result["file"] == "idea.mid"


def test_every_tall_page_scrolls_with_the_wheel_both_ways(app):
    """The same check runs on Mac, Windows and Linux in CI: a wheel notch moves the page, and back."""
    app.root.update()
    tall = 0
    for page in ("check", "write", "library", "history", "help", "settings"):
        app.show_page(page)
        app.root.update()
        if app.main.winfo_reqheight() <= app.scroll.winfo_height():
            continue
        tall += 1
        assert app.scroll.yview()[0] == 0
        app.scroll.event_generate("<MouseWheel>", delta=-120 if sys.platform != "darwin" else -3)
        app.root.update()
        moved = app.scroll.yview()[0]
        assert moved > 0, page
        app.scroll.event_generate("<MouseWheel>", delta=120 if sys.platform != "darwin" else 3)
        app.root.update()
        assert app.scroll.yview()[0] < moved, page
    assert tall >= 2           # the Help and Library pages are always taller than the window


def test_history_page_and_folder_check(app, tmp_path):
    from firstnote import history
    from helpers import ODE_TO_JOY, write_midi
    folder = tmp_path / "ideas"
    folder.mkdir()
    write_midi(str(folder / "one.mid"), [ODE_TO_JOY])
    (folder / "broken.mid").write_bytes(b"nope")
    app._check_folder(str(folder))                       # one good file, one damaged one: the rest still runs
    items = history.load()
    assert [e["file"].endswith("one.mid") for e in items] == [True]
    app.show_page("history")
    app.root.update()
    shown = texts_on_screen(app.main)
    assert "one.mid" in shown and any(t.isupper() and len(t) > 5 for t in shown)
    assert "one.mid" in history.to_csv(items)
    history.clear()
    assert history.load() == []


def test_version_is_shown_in_the_title_and_settings_has_repair(app):
    from firstnote import __version__
    assert __version__ in app.root.title()
    app.show_page("settings")
    app.root.update()
    texts = texts_on_screen(app.main)
    assert "Repair now" in texts and "Reset settings" in texts and "Rebuild library index" in texts


def test_window_has_the_firstnote_icon(app):
    assert getattr(app.root, "_icon_image", None) is not None and app.root._icon_image.width() == 256


def test_colour_schemes_apply_live_and_are_remembered(app):
    from firstnote import settings
    app.show_page("settings")
    app.root.update()
    app.set_palette("sunset")
    assert app.c["accent"] == settings.PALETTES["sunset"][1] and settings.load()["palette"] == "sunset"
    assert app.header_icon is not None and app.root._icon_image.width() == 256
    app.prefs.update(custom_accent="#112233", custom_accent2="#445566")
    app.set_palette("custom")
    assert app.c["accent"] == "#112233"
    app.set_theme("light")                                   # light mode keeps the chosen colours (slightly deeper)
    assert app.c["bg"] == gui_themes()["light"]["bg"] and app.c["accent"] != gui_themes()["light"]["accent"]
    for page in ("check", "write", "library", "history", "help", "settings"):
        app.show_page(page)
        app.root.update()
    assert "Pick my own colours..." in texts_on_screen(app.main)


def gui_themes():
    from firstnote import gui
    return gui.THEMES


def test_clicking_the_page_takes_the_cursor_out_of_the_notes_box(app, monkeypatch):
    from firstnote import notation
    monkeypatch.setattr(notation, "play", lambda *a, **k: None)
    app.show_page("write")
    app.root.update()
    app.melody_text.set("")
    box = next(w for w in app.main.winfo_children()[0].winfo_children()[0].winfo_children() if w.winfo_class() == "Entry")
    box.focus_force()
    app.root.update()
    assert app.root.focus_get() is box
    app._release_focus(types.SimpleNamespace(widget=app.main))          # a click on the empty page
    assert app.root.focus_get() is not box
    app._on_key(types.SimpleNamespace(char="a", state=0))
    assert app.melody_text.get() == "C4"                                 # the keyboard piano plays again
    box.focus_force()
    app._release_focus(types.SimpleNamespace(widget=box))                # clicking the box keeps typing there
    assert app.root.focus_get() is box
