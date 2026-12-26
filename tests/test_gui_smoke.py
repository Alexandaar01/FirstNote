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


from firstnote import studio, write_page  # noqa: E402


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
    for theme in ("dark", "studio", "midnight", "forest", "dusk", "sand", "ocean", "rose", "contrast", "mint", "sky", "peach", "lavender", "copper", "light"):
        app.set_theme(theme)
        for page in ("check", "write", "studio", "record", "learn", "library", "history", "help", "settings"):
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


def fake_sound(monkeypatch, channels=1):
    """A pretend sound library: records which streams were opened and lets a test feed sound in."""
    opened = []

    class Stream:
        def __init__(self, **k):
            opened.append(self)
            self.k = k

        def start(self): pass
        def stop(self): pass
        def close(self): pass

    devices = [{"name": "Built-in mic", "max_input_channels": 1, "default_samplerate": 22050},
               {"name": "Interface", "max_input_channels": channels, "default_samplerate": 22050}]

    def query(device=None, kind=None):
        if device is None:
            return {"default_samplerate": 22050}
        return devices if device == "all" else devices[device]

    def query_devices(*a, **k):
        if not a and not k:
            return devices
        return devices[a[0]] if a and isinstance(a[0], int) else {"default_samplerate": 22050}

    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(InputStream=Stream, query_devices=query_devices))
    return opened


def feed(stream, y):
    import numpy as np
    ch = stream.k["channels"]
    for i in range(0, len(y), 1024):
        block = np.repeat(y[i:i + 1024].reshape(-1, 1), ch, axis=1).astype(np.float32)
        stream.k["callback"](block, len(block), None, None)


def test_record_page_does_not_open_the_microphone(app, monkeypatch):
    opened = fake_sound(monkeypatch)
    app.open_recorder()
    app.root.update()
    assert app.page_name == "record" and opened == [] and not app.rec_active   # page open, microphone still off
    app.record_view.toggle_record()
    assert len(opened) == 1 and app.rec_active and app.rec_mode == "record"    # only after Record is clicked
    app.record_view.toggle_record()
    assert not app.rec_active and app.rec_mode is None
    app.close_recorder()


def test_leaving_the_record_page_turns_the_microphone_off(app, monkeypatch):
    import numpy as np
    opened = fake_sound(monkeypatch)
    app.show_page("record")
    app.record_view.toggle_record()
    feed(opened[0], np.sin(np.arange(40000) / 20.0) * 0.4)
    app.show_page("check")
    assert not app.rec_active and app.rec_mode is None
    assert len(app.takes) == 1                                  # what was recorded is kept as a take, in memory only
    app.takes.clear()


def test_test_the_microphone_listens_but_keeps_nothing(app, monkeypatch):
    import numpy as np
    opened = fake_sound(monkeypatch)
    app.show_page("record")
    app.record_view.toggle_test()
    assert app.rec_mode == "listen" and app.rec_active and app.rec_listening
    t = np.arange(8000) / 22050
    feed(opened[0], np.sin(2 * np.pi * 440 * t) * 0.4)
    pump(app, 0.4)
    assert app.recorder.peak > 0.3 and app.recorder.seconds == 0
    app.record_view.toggle_test()
    assert not app.rec_active and app.takes == []


def test_record_page_takes_menu_and_clean_up(app, monkeypatch):
    import numpy as np
    opened = fake_sound(monkeypatch)
    app.takes.clear()
    app.show_page("record")
    app.record_view.clean_var.set("Light")
    app.record_view.changed()
    app.record_view.toggle_record()
    rng = np.random.default_rng(1)
    t = np.arange(44100) / 22050
    feed(opened[0], np.sin(2 * np.pi * 330 * t) * 0.3 + rng.normal(0, 0.01, len(t)))
    app.record_view.toggle_record()
    assert len(app.takes) == 1 and app.takes[0]["cleaned"]
    menu = {i[0]: i[1] for i in app.record_view.take_menu(0) if i}
    assert {"Denoise", "Normalize", "Use in Studio", "Delete this take", "Check it"} <= set(menu)
    assert "Chain: Podcast voice" in menu
    n0 = len(app.takes[0]["audio"])
    menu["Chain: Podcast voice"]()
    assert app.takes[0]["audio"].dtype.name == "float32" and len(app.takes[0]["audio"]) == n0
    before = float(np.abs(app.takes[0]["audio"]).max())
    menu["Normalize"]()
    assert float(np.abs(app.takes[0]["audio"]).max()) >= before
    menu["Use in Studio"]()
    assert app.project.tracks[-1].kind == "audio"
    app.show_page("record")
    app.record_view.delete(0)
    assert app.takes == []
    app.project_dirty = False


def test_multi_input_records_each_input_to_its_own_take(app, monkeypatch):
    import numpy as np
    opened = fake_sound(monkeypatch, channels=4)
    app.takes.clear()
    app.show_page("record")
    v = app.record_view
    v.device_var.set("Interface")
    v.mode_var.set("multi")
    v.changed()
    assert v.channel_count() == 4 and len(v.chan_meters) == 4
    v.arm[2].set("0")
    v.toggle_record()
    assert opened[-1].k["channels"] == 4
    feed(opened[-1], np.sin(np.arange(30000) / 15.0) * 0.4)
    v.toggle_record()
    assert [t["name"] for t in app.takes] == ["Take %d - Input %d" % (app.take_count - 2 + i, n) for i, n in enumerate((1, 2, 4))]
    app.takes.clear()


def test_record_page_survives_a_colour_change_while_the_mic_is_on(app, monkeypatch):
    import numpy as np
    opened = fake_sound(monkeypatch)
    app.show_page("record")
    app.record_view.toggle_test()
    app.set_theme("light")
    pump(app, 0.3)
    assert app.rec_mode == "listen" and app.rec_active
    feed(opened[0], np.sin(np.arange(5000) / 10.0) * 0.4)
    pump(app, 0.3)
    app.show_page("check")
    assert not app.rec_active
    app.set_theme("dark")


def test_count_in_waits_before_the_microphone_opens(app, monkeypatch):
    opened = fake_sound(monkeypatch)
    import firstnote.notation as notation
    monkeypatch.setattr(notation, "play_samples", lambda *a, **k: None)
    app.show_page("record")
    v = app.record_view
    v.bpm_var.set("240")
    v.count_var.set("4")
    v.changed()
    v.toggle_record()
    assert app.rec_mode == "count" and opened == [] and not app.rec_active
    pump(app, 1.4)
    assert app.rec_mode == "record" and len(opened) == 1
    v.toggle_record()
    app.takes.clear()
    v.count_var.set("0")
    v.changed()
    v.toggle_record()
    v.toggle_record()
    v.count_var.set("4")
    v.changed()
    v.toggle_record()
    v.toggle_record()                                            # cancel during the count-in
    assert app.rec_mode is None and not app.rec_active
    app.takes.clear()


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
    for page in ("check", "write", "studio", "library", "history", "help", "settings"):
        app.show_page(page)
        app.root.update()
        assert app.main.winfo_reqwidth() <= app.scroll.winfo_width(), page
    app.root.geometry("1040x740")                      # and at the smallest window the app allows
    app.show_page("studio")
    app.studio.select(1)                               # the drums editor
    for page in ("check", "write", "studio", "library", "history", "help", "settings"):
        app.show_page(page)
        app.root.update()
        assert app.main.winfo_reqwidth() <= app.scroll.winfo_width(), (page, app.main.winfo_reqwidth(), app.scroll.winfo_width())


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
    assert app.page_name == "studio"
    app.root.event_generate(f"<{mod}-Key-4>")
    app.root.update()
    assert app.page_name == "record"
    app.root.event_generate(f"<{mod}-Key-5>")
    app.root.update()
    assert app.page_name == "learn"
    app.root.event_generate(f"<{mod}-Key-6>")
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
    for page in ("check", "write", "studio", "library", "history", "help", "settings"):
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
    assert getattr(app.root, "_icon_image", None) is not None and app.root._icon_image.width() == (512 if sys.platform == "darwin" else 256)


def test_colour_schemes_apply_live_and_are_remembered(app):
    from firstnote import settings
    app.show_page("settings")
    app.root.update()
    app.set_palette("sunset")
    assert app.c["accent"] == settings.PALETTES["sunset"][1] and settings.load()["palette"] == "sunset"
    if sys.platform == "darwin":                            # a Mac draws the logo with vector lines, others use a picture made at its size
        assert app.header_icon is None and app.header.find_withtag("logo")
    else:
        assert app.header_icon is not None
    assert app.root._icon_image.width() == (512 if sys.platform == "darwin" else 256)
    app.prefs.update(custom_accent="#112233", custom_accent2="#445566")
    app.set_palette("custom")
    assert app.c["accent"] == "#112233"
    app.set_theme("light")                                   # light mode keeps the chosen colours (slightly deeper)
    assert app.c["bg"] == gui_themes()["light"]["bg"] and app.c["accent"] != gui_themes()["light"]["accent"]
    for page in ("check", "write", "studio", "library", "history", "help", "settings"):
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


def click(app, x, y):
    cv = app.studio.canvas
    cv.event_generate("<Button-1>", x=x, y=y)
    app.root.update()


def test_studio_clicks_notes_and_drums_and_saves(app, monkeypatch, tmp_path):
    from firstnote import studio
    from firstnote import studio_page
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear", lambda *a: None)
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear_drum", lambda *a: None)
    app.show_page("studio")
    app.root.update()
    assert app.studio.canvas is not None
    steps, x0, sw = app.studio.geometry()
    for i in range(6):
        click(app, x0 + (i * 2 + 0.5) * sw, studio_page.ROW_H * (3 + i % 3) + 3)
    t = app.project.tracks[0]
    assert len(t.notes) == 6
    click(app, x0 + 0.5 * sw, studio_page.ROW_H * 3 + 3)       # clicking a note again removes it
    assert len(t.notes) == 5
    app.studio.undo()
    app.root.update()
    assert len(app.project.tracks[0].notes) == 6
    app.studio.select(1)
    app.root.update()
    steps, x0, sw = app.studio.geometry()                      # the drums editor has wider name labels
    click(app, x0 + 0.5 * sw, 5)
    assert app.project.tracks[1].pattern["kick"][0] == 1
    app.studio.drum_preset("Backbeat")
    assert sum(app.project.tracks[1].pattern["snare"]) == 4
    # save, new, open
    path = str(tmp_path / "t.firstnote")
    monkeypatch.setattr(studio_page.filedialog, "asksaveasfilename", lambda **k: path)
    assert app.studio.save_song() is True
    assert not app.project_dirty
    app.project_dirty = False
    app.studio.new()
    assert studio.is_empty(app.project)
    app.studio.open_path(path)
    assert len(app.project.tracks[0].notes) == 6 and app.project_path == path


def test_studio_tracks_mixer_and_checking(app, monkeypatch):
    from firstnote import studio
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear", lambda *a: None)
    app.show_page("studio")
    st = app.studio
    st.add("melody")
    app.root.update()
    assert len(app.project.tracks) == 3 and app.studio_selected == 2
    st.flip(app.project.tracks[1], "mute")
    assert app.project.tracks[1].mute
    st.remove(2)
    assert len(app.project.tracks) == 2
    shown = []
    monkeypatch.setattr("firstnote.studio_page.messagebox.showinfo", lambda *a: shown.append(a))
    st.check_song()                                   # nothing to check yet
    assert shown and app.page_name == "studio"
    texts = texts_on_screen(app.main)
    assert "Check this project" in texts and "WAV..." in texts and "Record a take" in texts


def test_unsaved_studio_song_asks_before_closing(app, monkeypatch):
    from firstnote import studio
    app.show_page("studio")
    studio.toggle_note(app.project.tracks[0], 0, 60)
    app.project_dirty = True
    asked = []
    monkeypatch.setattr("firstnote.studio_page.messagebox.askyesnocancel", lambda *a: asked.append(a) or None)
    app.quit()                                        # answer "cancel": the window must stay open
    assert asked and app.root.winfo_exists()
    app.project_dirty = False


def pump(app, seconds=2.0):
    import time
    end = time.time() + seconds
    while time.time() < end:
        app.root.update()
        time.sleep(0.02)


def test_hummed_recording_becomes_notes_and_audio_track(app, monkeypatch):
    import numpy as np
    sys.path.insert(0, os.path.dirname(__file__))
    from helpers import ODE_TO_JOY, synth
    from firstnote import studio
    app.show_page("studio")
    y = np.concatenate([np.zeros(11025, np.float32), synth(ODE_TO_JOY[:12], beat=0.4)])
    app.rec_samples, app.recorder = y, None
    app.rec_window = None
    app.rec_to_studio(True)
    pump(app)
    t = app.project.tracks[-1]
    assert t.name == "Hummed melody" and len(t.notes) >= 8
    assert t.notes[0][0] == 0                                   # starts at the beginning of the song
    assert app.project.bars >= 2 and app.studio_selected == len(app.project.tracks) - 1
    app.rec_samples = y
    app.rec_to_studio(False)
    assert app.project.tracks[-1].kind == "audio" and len(app.project.tracks[-1].audio) == len(y)
    assert not studio.is_empty(app.project)
    app.project_dirty = False


def test_check_my_song_uses_the_studio_melody(app, monkeypatch):
    from firstnote import studio
    app.show_page("studio")
    t = app.project.tracks[0]
    for i, pit in enumerate([64, 64, 65, 67, 67, 65, 64, 62]):
        studio.toggle_note(t, i * 2, pit, 2)
    seen = {}
    monkeypatch.setattr(app, "_check_project", lambda p: seen.update(n=len(studio.lead_notes(p)), tracks=len(p.tracks)))
    monkeypatch.setattr(app, "background", lambda fn, *a: fn(*a))
    app.studio.check_song()
    assert seen == {"n": 8, "tracks": 2}
    app.project_dirty = False


def test_studio_uses_the_whole_window_and_back_returns(app):
    app.show_page("write")
    app.root.update()
    assert app.header.winfo_ismapped() and app.sidebar.winfo_ismapped()
    app.show_page("studio")
    app.root.update()
    assert not app.header.winfo_ismapped() and not app.sidebar.winfo_ismapped()
    app.studio.canvas.update()
    assert app.studio.canvas.winfo_width() > 600
    app.leave_studio()
    app.root.update()
    assert app.page_name == "write" and app.header.winfo_ismapped() and app.sidebar.winfo_ismapped()
    app.show_page("studio")
    app.show_page("help")                                  # any other page brings the usual layout back
    app.root.update()
    assert app.sidebar.winfo_ismapped()


def test_studio_space_bar_zoom_and_arrow_keys(app, monkeypatch):
    from firstnote import studio
    played = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: played.append(len(y)))
    monkeypatch.setattr("firstnote.notation.stop_playing", lambda: played.append("stop"))
    app.show_page("studio")
    studio.toggle_note(app.project.tracks[0], 0, 60, 4)
    studio.set_bars(app.project, 8)
    app.root.update()
    app.root.focus_force()
    app.root.update()
    app.root.event_generate("<space>")
    app.root.update()
    assert played and played[0] != "stop" and app.studio.play_started is not None
    app.root.event_generate("<space>")
    app.root.update()
    assert played[-1] == "stop" and app.studio.play_started is None
    app.studio.zoom(+1)
    assert app.studio_view == 4 and app.studio.geometry()[0] == 64
    app.root.event_generate("<Right>")
    app.root.update()
    assert app.studio_page_start == 4
    app.root.event_generate("<Left>")
    app.root.update()
    assert app.studio_page_start == 0
    app.project_dirty = False


def test_space_bar_in_the_tempo_box_does_not_play(app, monkeypatch):
    app.show_page("studio")
    app.root.update()
    entry = [app.studio.tempo_entry]
    entry[0].focus_force()
    app.root.update()
    entry[0].event_generate("<space>")
    app.root.update()
    assert app.studio.play_started is None


def test_sound_browser_picks_an_instrument_and_preset(app, monkeypatch):
    from firstnote import instruments
    heard = []
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear_phrase", lambda self, s, tune=None: heard.append(s))
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    app.studio.open_sounds(t)
    app.root.update()
    win = app.studio.browser
    lbs = []

    def find(w):
        for ch in w.winfo_children():
            if ch.winfo_class() == "Listbox":
                lbs.append(ch)
            find(ch)
    find(win)
    groups, insts, presets = lbs
    assert groups.get(0) == instruments.CATEGORIES[0] and insts.size() >= 3
    groups.selection_clear(0, "end")
    groups.selection_set(instruments.CATEGORIES.index("Mallets"))
    groups.event_generate("<<ListboxSelect>>")
    app.root.update()
    listed = [insts.get(i) for i in range(insts.size())]
    assert set(["Bell", "Marimba", "Music box", "Vibraphone", "Xylophone", "Glockenspiel", "Steel drum", "Kalimba", "Tubular bells", "Steel pan", "Chapel bells", "Glass harmonica", "Tuned cowbell", "Wind-up box", "Handbells", "Ice bells", "Rain chimes", "Wood block", "FM marimba", "Gong"]) <= set(listed) and len(listed) == len(set(listed))          # new instruments may join the group; none may vanish or repeat
    insts.selection_set(0)
    insts.event_generate("<<ListboxSelect>>")
    app.root.update()
    presets.selection_clear(0, "end")
    presets.selection_set(1)
    presets.event_generate("<<ListboxSelect>>")
    app.root.update()
    assert heard[-1] == "bell/Church"
    app.studio.browser_use()
    app.root.update()
    assert app.project.tracks[0].sound == "bell/Church"
    assert "Bell - Church" in texts_on_screen(app.main)
    app.studio.undo()
    app.root.update()
    assert app.project.tracks[0].sound == "piano"
    app.project_dirty = False


def test_sound_designer_shapes_a_sound_and_saves_it(app, monkeypatch, tmp_path):
    from firstnote import instruments
    from firstnote.designer_page import SoundDesigner
    heard = []
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear_phrase", lambda self, s, tune=None: heard.append(s))
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    d = SoundDesigner(app.studio, t)
    app.root.update()
    assert d.design["wave"] == "saw" or d.design["wave"] in instruments.WAVES        # started from the piano's settings
    d.wave.set("square")
    d.name.set("Test buzz")
    d.sliders["attack"].event_generate("<Button-1>", x=60, y=12)
    app.root.update()
    assert d.design["attack"] > 0.1
    d.hear()
    assert instruments.is_custom(heard[-1]) and instruments.decode(heard[-1])["wave"] == "square"
    monkeypatch.setattr("firstnote.designer_page.simpledialog.askstring", lambda *a, **k: "Buzzer")
    monkeypatch.setattr(instruments, "my_sounds_path", lambda: str(tmp_path / "mine.json"))
    d.save()
    app.root.update()
    assert instruments.label(app.project.tracks[0].sound) == "Buzzer"
    assert "Buzzer" in instruments.load_my_sounds(str(tmp_path / "mine.json"))
    assert "Buzzer" in texts_on_screen(app.main)
    # the browser now lists it under My sounds
    app.studio.open_sounds(app.project.tracks[0])
    app.root.update()
    lbs = []

    def find(w):
        for ch in w.winfo_children():
            if ch.winfo_class() == "Listbox":
                lbs.append(ch)
            find(ch)
    find(app.studio.browser)
    assert lbs[0].get(lbs[0].size() - 1) == "My sounds" and lbs[1].get(0) == "Buzzer"
    app.studio.browser.destroy()
    app.project_dirty = False


def test_drum_editor_kits_brush_pads_and_swing(app, monkeypatch):
    from firstnote import studio
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear_drum", lambda *a: None)
    app.show_page("studio")
    app.studio.select(1)
    app.root.update()
    steps, x0, sw = app.studio.geometry()
    assert x0 == 82 and app.studio.canvas.winfo_height() >= 16 * 19
    t = app.project.tracks[1]
    app.studio_brush.set(2)
    click(app, x0 + 2.5 * sw, 19 * 2 + 4)                       # an accented snare (third row)
    assert t.pattern["snare"][2] == 2 and app.studio_pad == "snare"
    app.studio_brush.set(3)
    click(app, x0 + 3.5 * sw, 19 * 5 + 4)                       # a ghost hat (sixth row)
    assert t.pattern["hat"][3] == 3
    click(app, 20, 19 * 12 + 4)                                  # a click on the pad name picks the pad
    assert app.studio_pad == "ride" and sum(map(sum, t.pattern.values())) == 5
    app.studio.set_kit("808")
    app.root.update()
    assert t.kit == "808"
    app.studio.set_swing(30)
    assert app.project.swing == 0.3
    app.studio.drum_preset("Trap")
    assert sum(t.pattern["openhat"]) > 0
    app.studio.undo()
    app.project_dirty = False


def test_a_click_on_a_widget_that_is_already_gone_does_not_raise(app):
    app._release_focus(types.SimpleNamespace(widget=".!frame.!canvas99"))       # Tk passes a destroyed widget as plain text
    app._release_focus(types.SimpleNamespace(widget=app.root))
    app.show_page("studio")
    app.root.update()
    app.root.event_generate("<Button-1>", x=5, y=5)
    app.root.update()


def raise_and_catch(app, message):
    try:
        raise ValueError(message)
    except ValueError:
        app.show_error(*sys.exc_info())


def test_error_box_shows_details_copies_them_and_does_not_stack(app, tmp_path):
    raise_and_catch(app, "pretend bug one")
    app.root.update()
    box = app.error_box
    assert box.winfo_exists()
    assert "pretend bug one" in " ".join(texts_on_screen(box)) and "Copy error details" in texts_on_screen(box)
    raise_and_catch(app, "pretend bug two")                     # a second error must not open a second box
    app.root.update()
    assert app.error_box is box and "1 more" in " ".join(texts_on_screen(box))
    app.error_copy.event_generate("<Button-1>", x=5, y=5)
    app.root.update()
    clip = app.root.clipboard_get()
    assert "pretend bug one" in clip and "pretend bug two" in clip and clip.startswith("FirstNote ") and "Traceback" in clip
    assert "Python" in clip
    box.destroy()
    app.root.update()
    raise_and_catch(app, "pretend bug three")                   # after the box is closed a new one may open
    assert app.error_box.winfo_exists() and app.error_box is not box
    app.error_box.destroy()


def test_help_page_can_copy_and_clear_the_error_log(app):
    raise_and_catch(app, "log me")
    app.error_box.destroy()
    app.show_page("help")
    app.root.update()
    assert "Copy error log" in texts_on_screen(app.main)
    app.copy_error_log()
    assert "log me" in app.root.clipboard_get()
    app.clear_error_log()
    app.copy_error_log()
    pump(app, 0.4)
    assert app.status_text.get().startswith("There are no errors")


def test_a_bug_in_background_work_is_reported_with_details(app, monkeypatch):
    shown = []
    monkeypatch.setattr(app, "show_error", lambda *a: shown.append(a))
    monkeypatch.setattr(gui_messagebox(), "showerror", lambda *a: shown.append(("friendly", a)))

    def boom():
        raise KeyError("a real bug")

    def friendly():
        from firstnote.audio import AudioError
        raise AudioError("not a sound file")
    for fn in (boom, friendly):
        app.background(fn)
        pump(app, 0.6)
    assert shown[0][0] is KeyError and shown[1][0] == "friendly"


def gui_messagebox():
    from firstnote import gui
    return gui.messagebox


def test_opening_a_missing_or_damaged_midi_file_gives_a_plain_message(app, monkeypatch, tmp_path):
    from firstnote import gui
    shown = []
    monkeypatch.setattr(gui.messagebox, "showerror", lambda title, text: shown.append(text))
    bad = tmp_path / "bad.mid"
    bad.write_bytes(b"not midi")
    app.show_page("write")
    app._load_midi_into_editor(str(bad))
    app._load_midi_into_editor(str(tmp_path / "missing.mid"))
    assert len(shown) == 2 and all("isn't a MIDI file" in t for t in shown)
    assert getattr(app, "error_box", None) is None


def test_a_stop_signal_closes_the_app_and_keeps_an_unsaved_song(app, tmp_path, monkeypatch):
    from firstnote import studio
    monkeypatch.setattr("firstnote.library.data_dir", lambda: str(tmp_path))
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    studio.toggle_note(t, 0, 60, 2)
    app.project_dirty = True
    app.root.destroy = lambda: None                       # the test fixture closes the window itself
    app.quit_quietly()
    assert (tmp_path / "recovered-song.firstnote").exists()
    assert studio.load_project(str(tmp_path / "recovered-song.firstnote")).tracks[0].notes


def test_signal_handler_is_installed_and_asks_for_a_close(app):
    import signal
    before = {n: signal.getsignal(n) for n in (signal.SIGTERM, signal.SIGINT)}
    try:
        app.catch_stop_signals()
        assert signal.getsignal(signal.SIGTERM) is not signal.SIG_DFL
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        assert app._stop_asked
    finally:
        for n, h in before.items():
            signal.signal(n, h)


def test_sound_browser_search_finds_instruments_in_every_group(app, monkeypatch):
    monkeypatch.setattr("firstnote.studio_page.StudioPage.hear_phrase", lambda self, s, tune=None: None)
    app.show_page("studio")
    app.root.update()
    app.studio.open_sounds(app.project.tracks[0])
    app.root.update()
    lbs = []

    def find(w):
        for ch in w.winfo_children():
            if ch.winfo_class() == "Listbox":
                lbs.append(ch)
            find(ch)
    find(app.studio.browser)
    groups, insts, presets = lbs
    app.studio.browser_search.set("guitar")
    app.root.update()
    found = [insts.get(i) for i in range(insts.size())]
    assert len(found) >= 8 and any("Electric guitar (muted)" in f for f in found) and any("(Guitars)" in f for f in found)
    insts.selection_set(found.index(next(f for f in found if f.startswith("Ukulele")) if any(f.startswith("Ukulele") for f in found) else found[0]))
    insts.event_generate("<<ListboxSelect>>")
    app.root.update()
    assert presets.size() >= 2
    app.studio.browser_search.set("zzzz-nothing")
    app.root.update()
    assert insts.size() == 0
    app.studio.browser.destroy()


def test_instrument_card_and_track_colours(app):
    from firstnote import studio_page
    app.show_page("studio")
    app.root.update()
    texts = texts_on_screen(app.main)
    assert "Sounds..." in texts and "Tune" in texts and "Rack" in texts and "Presets..." in texts and "KEYS" in texts and "Piano" in texts
    assert len(set(studio_page.TRACK_COLORS)) == len(studio_page.TRACK_COLORS) >= 6
    assert studio_page.track_color(0) != studio_page.track_color(1) and studio_page.track_color(6) == studio_page.track_color(0)


def test_tune_window_knobs_change_the_track_and_can_be_undone(app, monkeypatch):
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(len(y)))
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    app.studio.open_tune(t)
    app.root.update()
    w = app.studio.tune_window
    assert {"octave", "semitones", "cents", "attack", "release", "tone"} <= set(w.knobs)
    app.studio.edit()
    w.knobs["octave"].set(1, call=True)
    w.knobs["tone"].set(0.5, call=True)
    assert t.tune["octave"] == 1 and abs(t.tune["tone"] - 0.5) < 1e-9
    w.page.hear_track(t)
    assert heard
    w.reset()
    assert t.tune == {}
    w.close()
    app.root.update()
    app.studio.undo()
    assert app.page_name == "studio"


def test_rack_window_adds_tunes_reorders_bypasses_and_removes(app, monkeypatch):
    from firstnote import rack
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(len(y)))
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    app.studio.open_rack(t)
    app.root.update()
    w = app.studio.rack_window
    w.add("eq")
    w.add("compressor")
    w.add("reverb")
    assert [e["type"] for e in t.rack] == ["eq", "compressor", "reverb"] and w.index == 2
    assert set(w.knobs) == {p.key for p in rack.EFFECTS["reverb"]["params"]}
    w.knobs["mix"].set(0.6, call=True)
    assert abs(t.rack[2]["p"]["mix"] - 0.6) < 1e-9
    w.knobs["kind"].set(3, call=True)
    assert t.rack[2]["p"]["kind"] == 3
    w.preset("Cathedral")
    assert t.rack[2]["p"]["kind"] == 1 and heard
    w.move(2, -1)
    assert [e["type"] for e in t.rack] == ["eq", "reverb", "compressor"] and w.index == 1
    w.toggle(0)
    assert t.rack[0]["on"] is False
    w.remove(0)
    assert [e["type"] for e in t.rack] == ["reverb", "compressor"]
    for _ in range(12):
        monkeypatch.setattr("tkinter.messagebox.showinfo", lambda *a, **k: None)
        w.add("gain")
    assert len(t.rack) == rack.MAX_SLOTS
    app.studio.undo()                                   # every change was remembered
    w.hear()
    w.close()
    app.root.update()
    assert app.page_name == "studio"


def test_master_rack_window_edits_the_whole_song(app, monkeypatch):
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: None)
    app.show_page("studio")
    app.root.update()
    app.studio.open_rack("master")
    app.root.update()
    w = app.studio.rack_window
    w.add("limiter")
    assert [e["type"] for e in app.project.master] == ["limiter"]
    w.hear()
    w.close()
    assert "Master effects (1)" in texts_on_screen(app.main)


def test_preset_window_searches_hears_uses_favourites_and_saves_mine(app, monkeypatch, tmp_path):
    from tkinter import simpledialog
    from firstnote import presets
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(len(y)))
    monkeypatch.setattr("firstnote.presets.store_path", lambda: str(tmp_path / "presets.json"))
    app.show_page("studio")
    app.root.update()
    app.studio.open_presets()
    app.root.update()
    w = app.studio.preset_window
    assert w.list.size() > 300
    w.query.set("vocal telephone")
    app.root.update()
    assert w.list.size() >= 1 and "Telephone" in w.list.get(0)
    w.list.selection_set(0)
    w.describe()
    w.hear()
    assert heard
    w.favourite()
    assert w.store["favorites"] and (tmp_path / "presets.json").exists()
    w.pick_kind("beat")
    w.query.set("")
    app.root.update()
    assert w.list.size() == len(studio.DRUM_PRESETS)
    w.pick_kind("setup")
    app.root.update()
    w.list.selection_set(0)
    w.use()                                              # the preset goes onto the selected track and the window closes
    app.root.update()
    assert app.project.tracks[0].rack and app.studio.preset_window is None
    assert app.project.tracks[0].sound != "piano"
    app.studio.undo()
    assert not app.project.tracks[0].rack
    app.studio.open_presets("chain")
    app.root.update()
    w = app.studio.preset_window
    monkeypatch.setattr(simpledialog, "askstring", lambda *a, **k: "My test chain")
    app.project.tracks[0].rack = presets.factory()[500]["data"].get("rack", []) or []
    w.save_mine("chain")
    assert any(p["name"] == "My test chain" for p in w.store["mine"])
    w.query.set("")
    w.pick_kind(None, "mine")                           # the Mine button lists only your own presets
    app.root.update()
    assert w.list.size() == 1 and "My test chain" in w.list.get(0)
    w.pick_kind(None, False)
    app.root.update()
    assert w.tags.winfo_reqwidth() <= w.list.winfo_toplevel().winfo_width()   # tag chips are never cut off
    w.pick_kind("chain")
    w.query.set("my test")
    app.root.update()
    assert w.list.size() == 1 and "[mine]" in w.list.get(0)
    w.list.selection_set(0)
    w.delete()
    assert not any(p["name"] == "My test chain" for p in w.store["mine"])
    w.close()


def test_a_preset_that_does_not_fit_shows_a_plain_message(app, monkeypatch):
    shown = []
    monkeypatch.setattr("tkinter.messagebox.showinfo", lambda title, msg, **k: shown.append(msg))
    app.show_page("studio")
    app.root.update()
    app.studio.open_presets("beat")
    app.root.update()
    w = app.studio.preset_window
    w.list.selection_set(0)
    w.use()                                              # a beat, but the melody track is selected
    assert shown and "drums track" in shown[0] and app.studio.preset_window is w
    w.close()


def test_knob_drag_wheel_and_double_click(app):
    from firstnote.widgets import Knob
    got = []
    k = Knob(app.main, app, "Test", 0, 10, 5, got.append, default=2)
    k.pack()
    app.root.update()
    k._press(type("E", (), {"y": 100})())
    k._drag(type("E", (), {"y": 20})())              # drag up 80 px = half the range
    assert abs(k.get() - 10) < 1e-6 or k.get() > 5
    k._reset(None)
    assert k.get() == 2 and got[-1] == 2
    k._nudge(-1)
    assert k.get() < 2
    k.destroy()


def test_level_meter_lights_more_segments_when_louder(app):
    from firstnote.widgets import LevelMeter
    m = LevelMeter(app.main, app)
    m.pack()
    m.set(0.2)
    low = len([i for i in m.find_all() if m.itemcget(i, "fill") != app.c["entry"]])
    m.set(1.0)
    high = len([i for i in m.find_all() if m.itemcget(i, "fill") != app.c["entry"]])
    assert high > low
    m.destroy()


def test_comp_window_picks_bars_and_makes_a_new_track(app, monkeypatch):
    from firstnote import studio
    import numpy as np
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(len(y)))
    app.show_page("studio")
    app.root.update()
    bar = int(app.project.step_seconds * 16 * studio.SR)
    app.project.bars = 2
    studio.add_track(app.project, "audio", "Take 1", audio=np.full(2 * bar, 0.4, np.float32))
    studio.add_track(app.project, "audio", "Take 2", audio=np.full(2 * bar, -0.4, np.float32))
    app.show_page("studio")
    app.root.update()
    assert "Comp takes..." in texts_on_screen(app.main)
    app.studio.open_comp()
    app.root.update()
    w = app.studio.comp_window
    assert len(w.takes) == 2 and w.picks == [w.takes[0]] * 2
    from tkinter import Event
    e = Event()
    e.x, e.y = 120 + 70 * 1 + 10, 22 + 46 + 10                       # bar 2, second take
    w.click(e)
    assert w.picks == [w.takes[0], w.takes[1]]
    w.hear()
    assert heard
    count = len(app.project.tracks)
    w.make()
    app.root.update()
    assert len(app.project.tracks) == count + 1 and app.project.tracks[-1].name == "Comp" and app.studio.comp_window is None


def test_rack_window_hears_without_the_effect_and_finds_the_key(app, monkeypatch):
    import numpy as np
    from firstnote import rack, studio, vocal
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(np.asarray(y).copy()))
    app.show_page("studio")
    app.root.update()
    sr = studio.SR
    t = np.arange(int(3 * sr)) / sr                                 # a steady A3 'voice'
    wave = sum(np.sin(2 * np.pi * 220 * h * t) / h for h in range(1, 12)).astype(np.float32) * 0.2
    tr = studio.add_track(app.project, "audio", "Vocal", audio=wave)
    tr.rack = [rack.new_effect("filter", "Dark")]
    app.studio_selected = len(app.project.tracks) - 1
    app.show_page("studio")
    app.root.update()
    app.studio.open_rack(tr)
    app.root.update()
    w = app.studio.rack_window
    w.hear()
    w.hear_dry()
    n = min(len(heard[0]), len(heard[1]))
    assert len(heard) == 2 and np.abs(heard[0][:n] - heard[1][:n]).max() > 0.05      # with the dark filter vs without it: different sound
    assert tr.rack[0]["on"] is True                                   # the real song was not changed
    w.add("autotune")
    app.root.update()
    w.find_key()
    app.root.update()
    assert tr.rack[-1]["p"]["key"] == 9 and "A" in w.key_note.cget("text")     # A is the note that is sung
    w.close()


def test_autotune_pitch_graph_draws_for_a_voice_and_explains_when_empty(app):
    import numpy as np
    from firstnote import rack, studio
    app.show_page("studio")
    app.root.update()
    sr = studio.SR
    t = np.arange(int(2 * sr)) / sr
    voice = sum(np.sin(2 * np.pi * 233 * h * t) / h for h in range(1, 10)).astype(np.float32) * 0.2
    tr = studio.add_track(app.project, "audio", "Vocal", audio=voice)
    tr.rack = [rack.new_effect("autotune", "Pop")]
    app.studio_selected = len(app.project.tracks) - 1
    app.show_page("studio")
    app.studio.open_rack(tr)
    app.root.update()
    w = app.studio.rack_window
    w.show_graph()
    app.root.update()
    assert len(w.graph.find_all()) > 5                                  # note lines and two pitch lines
    legend = [i for i in w.graph.find_all() if w.graph.type(i) == "text" and "as sung" in w.graph.itemcget(i, "text")][0]
    lowest_y = min(w.graph.bbox(i)[1] for i in w.graph.find_all() if w.graph.type(i) == "line")
    assert w.graph.bbox(legend)[3] <= lowest_y + 1                      # the legend sits above every line, not on one
    tr.audio = np.zeros(2000, np.float32)
    w.show_graph()
    assert any("Nothing to show" in w.graph.itemcget(i, "text") for i in w.graph.find_all() if w.graph.type(i) == "text")
    w.close()


def test_flat_scrollbar_draws_and_moves_the_view(app):
    from firstnote.gui import FlatScrollbar
    moved = []
    bar = FlatScrollbar(app.root, lambda *a: moved.append(a), app.c)
    bar.place(x=0, y=0, width=12, height=200)
    app.root.update()
    bar.set(0.25, 0.5)
    app.root.update()
    assert len(bar.find_all()) == 1                                     # one drawn thumb
    class E:  # a click on the empty track jumps there
        y = 180
    bar._press(E)
    assert moved and moved[-1][0] == "moveto"
    bar.destroy()


def test_write_page_builds_with_parts_chords_scale_lock_and_saves_to_the_studio(app, monkeypatch):
    from tkinter import messagebox
    monkeypatch.setattr(messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: (_ for _ in ()).throw(AssertionError(a)))
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    from firstnote import notation as nt
    monkeypatch.setattr(nt, "play_samples", lambda *a, **k: None)
    app.show_page("write")
    app.melody_text.set("")
    app.write_chord.set("major")
    app.press_pitch(60)
    assert app.melody_text.get() == "C4+E4+G4"
    app.write_chord.set("off")
    app.write_key.set("C")
    app.write_scale.set("Major")
    assert app.snap_to_scale(61) in (60, 62) and app.snap_to_scale(62) == 62
    app.melody_text.set("C4 D4 E4 G4")
    # a drums part and a second notes part
    app.write_active = 0
    app.write_parts.append(write_page.Part("drums"))
    app.write_active = 1
    app.show_page("write")                                   # the drums grid page
    app.root.update()
    assert app.write_grid.winfo_exists() and app.piano is None
    studio.apply_drum_preset(app.write_parts[1].track, "Backbeat", 16)
    app.root.update()
    app.write_active = 0
    app.show_page("write")
    assert app.melody_text.get() == "C4 D4 E4 G4"
    write_page.save_to_studio(app)
    assert app.page_name == "studio"
    assert [t.kind for t in app.project.tracks] == ["melody", "drums"]
    assert app.project.tracks[0].notes[0] == [0, 60, 4]
    # and back again
    app.show_page("write")
    write_page.from_studio(app)
    assert app.write_parts[0].text == "C4 D4 E4 G4"


def _piece():
    lead = write_page.Part("notes", "Lead", "flute", "C4 D4 E4 G4")
    bass = write_page.Part("notes", "Bass", "synth_bass", "C2:2 G2:2")
    kit = write_page.Part("drums")
    studio.apply_drum_preset(kit.track, "Backbeat", 16)
    return [lead, bass, kit]


def test_write_page_opens_a_midi_file_as_parts(app, tmp_path, monkeypatch):
    from tkinter import messagebox
    monkeypatch.setattr(messagebox, "showinfo", lambda *a, **k: None)
    p = write_page.to_project(_piece(), "100")
    path = str(tmp_path / "piece.mid")
    studio.to_midi(p, path)
    app.show_page("write")
    write_page.load_midi_parts(app, path)
    assert len(app.write_parts) >= 2 and all(x.kind == "notes" for x in app.write_parts)
    assert app.bpm.get() == "100"


def test_mixer_view_has_a_strip_per_track_and_the_faders_set_the_volume(app):
    import numpy as np
    app.show_page("studio")
    app.root.update()
    page = app.studio
    page.mode.set("mixer")
    page.set_mode()
    app.root.update()
    assert page.mixer is not None and len(page.mixer.faders) == len(app.project.tracks)
    t = app.project.tracks[0]
    page.mixer.faders[id(t)].set(35, call=True)
    assert t.volume == 0.35 and app.project_dirty
    page.set_volume(t, 60)                                          # the track list's slider moves the mixer's fader too
    assert page.mixer.faders[id(t)].value == 60
    page.stem_levels = {id(t): np.array([0.2, 0.9])}
    page.levels = np.array([0.5, 0.7])
    page.mixer.set_levels(0.05)
    assert page.mixer.meters[id(t)].level > 0.8 and page.mixer.master_meter.level > 0.6
    page.mixer.silence()
    assert page.mixer.meters[id(t)].level == 0
    page.mode.set("edit")
    page.set_mode()
    assert page.mixer is None and page.canvas is not None
    app.studio_mode = "edit"


def test_render_project_can_hand_back_each_track_at_its_level_in_the_mix():
    import numpy as np
    from firstnote import studio
    p = studio.new_project()
    studio.toggle_note(p.tracks[0], 0, 60, 4)
    studio.toggle_drum(p.tracks[1], "kick", 0)
    stems = []
    y = studio.render_project(p, stems=stems)
    assert [t.kind for t, _x in stems] == ["melody", "drums"]
    total = sum(np.pad(x, (0, len(y) - len(x))) for _t, x in stems)
    assert np.allclose(total, y, atol=1e-3)                          # the stems add up to the finished mix (no master effects)


def test_check_results_show_the_by_track_list_and_a_musipedia_button_that_opens_only_on_click(app, monkeypatch):
    from firstnote import compare, notation
    from firstnote.checker import check_notes
    from firstnote.library import Library
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda url: opened.append(url))
    notes = notation.parse_melody("E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4", 120)
    lib = Library(app.lib_path)
    lib.add("Ode to Joy", notes)
    lib.db.commit()
    r = check_notes(notes, None, 120, lib, "Song")
    lib.close()
    app.show_page("check")
    app.show_results(r, [("Melody", r), ("Other", r)])
    app.root.update()
    texts = []

    def walk(w):
        for ch in w.winfo_children():
            if ch.winfo_class() == "Label":
                texts.append(ch.cget("text"))
            walk(ch)
    walk(app.results)
    assert "BY TRACK" in texts and any("Ode to Joy" in t for t in texts)
    assert opened == []                                              # nothing opens until you click
    app.open_musipedia(r)
    assert opened and opened[0].startswith("https://www.musipedia.org/contour/")


def test_a_closed_segment_switch_does_not_break_when_its_value_changes_later(app):
    var = tk.StringVar(value="a")
    box = app.segment(app.root, [("a", "A"), ("b", "B")], var)
    box.pack()
    app.root.update()
    box.destroy()
    var.set("b")                     # used to raise "invalid command name" from the stale repaint
    app.root.update()


def test_dropdown_is_drawn_in_app_colours_and_follows_its_value(app):
    var = tk.StringVar(value="Major")
    picked = []
    box = app.dropdown(app.root, ["Off", "Major", "Minor"], var, picked.append)
    box.pack()
    app.root.update()
    assert "Major" in box.text
    var.set("Minor")
    assert "Minor" in box.text
    box.destroy()
    var.set("Off")                           # no error after the drop-down is gone
    app.root.update()


def test_check_project_says_which_short_tracks_were_not_checked(app, tmp_path):
    from firstnote import checker, compare
    from firstnote.library import Library
    p = studio.new_project()
    t = p.tracks[0]
    t.notes = [[0, 60, 1], [1, 62, 1]]
    lib = Library(str(tmp_path / "lib.db"))
    try:
        res = checker.check_project(p, lib)
    finally:
        lib.close()
    assert t.name in res["skipped"] and not res["tracks"]
    app.show_page("check")
    r = res["overall"]
    app.show_results(r, res["tracks"], res["skipped"])
    assert any("too short to compare" in x for x in texts_on_screen(app.results))


def test_results_show_a_match_timeline_and_a_same_rhythm_section(app):
    from firstnote import notation
    from firstnote.checker import check_notes
    from firstnote.library import Hit, Library
    notes = notation.parse_melody("E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4:1.5 D4:0.5 D4:2", 120)
    lib = Library(app.lib_path)
    r = check_notes(notes, None, 120, lib, "Song")
    lib.close()
    r["hits"] = [Hit("Ode to Joy", "melody", "", "melody", 0.9, "12 notes alike", 2, 10),
                 Hit("Other tune", "melody", "", "rhythm", 0.75, "the same long and short notes", 0, 12)]
    app.show_page("check")
    app.show_results(r)
    app.root.update()
    texts = texts_on_screen(app.results)
    assert "WHERE IT MATCHES IN YOUR MELODY" in texts
    assert any("Same rhythm, different notes" in t for t in texts)
    canvases = [w for w in app.results.winfo_children() if w.winfo_class() == "Canvas"]
    assert canvases and canvases[0].find_all()                      # the strip was drawn


def test_vector_logo_draws_on_any_canvas_in_the_chosen_colours(app):
    from firstnote import logo
    cv = tk.Canvas(app.root, width=120, height=120)
    logo.draw(cv, 4, 4, 100, "#2ee6a8", "#5b8cff")
    items = cv.find_withtag("logo")
    assert len(items) >= 1 + len(logo.BANDS)                             # the tile, then each step of the gradient as an exact shape
    fills = {cv.itemcget(i, "fill") for i in items}
    assert len(fills) > 15                                               # a smooth run of colours, not a few flat blocks
    assert "#" in cv.itemcget(items[-1], "fill")


def test_right_click_menus_on_tracks_and_the_roll_do_their_jobs(app, monkeypatch):
    from firstnote import studio
    app.show_page("studio")
    page = app.studio
    p = app.project
    n_tracks = len(p.tracks)
    acts = lambda menu: {i[0]: i[1] for i in menu if i}
    texts = [i[0] for i in page.track_menu(0) if i]
    assert "Rename..." in texts and "Duplicate track" in texts and "Choose sound..." in texts and "Move down" in texts and "Move up" not in texts
    drum_k = [i for i, t in enumerate(p.tracks) if t.kind == "drums"][0]
    assert "Duplicate track" not in [i[0] for i in page.track_menu(drum_k) if i]
    acts(page.track_menu(0))["Duplicate track"]()
    app.root.update()
    assert len(app.project.tracks) == n_tracks + 1
    acts(app.studio.track_menu(1))["Mute"]()
    assert app.project.tracks[1].mute
    app.studio.undo()                                   # every menu action can be undone
    app.studio.undo()
    assert len(app.project.tracks) == n_tracks and not app.project.tracks[0].mute
    # an audio track gets the recording tools
    import numpy as np
    t = studio.add_track(app.project, "audio", "Take", audio=(0.05 * np.sin(np.arange(22050) * 0.07)).astype("float32"))
    app.studio_selected = len(app.project.tracks) - 1
    app.show_page("studio")
    labels = [i[0] for i in app.studio.track_menu(len(app.project.tracks) - 1) if i]
    assert any(x.startswith("Denoise") for x in labels) and any(x.startswith("Normalize") for x in labels)
    acts(app.studio.track_menu(len(app.project.tracks) - 1))[[x for x in labels if x.startswith("Denoise")][0]]()
    assert app.project.tracks[-1].rack[0]["type"] == "denoise"
    last = len(app.project.tracks) - 1
    before = float(np.abs(app.project.tracks[last].audio).max())
    acts(app.studio.track_menu(last))["Louder (+3 dB)"]()
    assert float(np.abs(app.project.tracks[last].audio).max()) > before * 1.3
    n_before = len(app.project.tracks)
    acts(app.studio.track_menu(last))["Repeat to fill the song"]()
    assert len(app.project.tracks[last].audio) >= before and app.studio is not None
    app.project.tracks[last].audio = np.tile(app.project.tracks[last].audio, 3)
    acts(app.studio.track_menu(last))["Split in the middle (two tracks)"]()
    assert len(app.project.tracks) == n_before + 1 and app.project.tracks[last + 1].name.endswith("part 2")
    # right-clicking the roll
    app.studio_selected = 0
    app.show_page("studio")
    pg = app.studio
    tr = pg.track()
    studio.toggle_note(tr, 0, 60, 2)
    items = [i[0] for i in pg.roll_menu(types.SimpleNamespace(x=0, y=0)) if i]
    assert "Clear all notes" in items and "Delete note" not in items
    studio_page_mod = sys.modules["firstnote.studio_page"]
    steps, x0, sw = pg.geometry()
    r = studio_page_mod.ROWS - 1 - (60 - app.studio_low)
    ev = types.SimpleNamespace(x=x0 + sw * 0.5, y=r * studio_page_mod.ROW_H + 3)
    names = [i[0] for i in pg.roll_menu(ev) if i]
    assert "Delete note" in names
    acts(pg.roll_menu(ev))["Note up an octave"]()
    assert tr.notes[0][1] == 72
    assert studio_page_mod.clean_menu([None, False, ("a", 1), None, None, ("b", 2), None]) == [("a", 1), None, ("b", 2)]


def test_inspector_shows_the_picked_track_and_adds_effects(app, monkeypatch):
    from firstnote import rack, studio, studio_page
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 0)       # a small test screen (GitHub's Windows one) cannot be 1300 wide
    app.root.geometry("1300x800")
    app.root.update()
    app.show_page("studio")
    app.studio.toggle_inspector()
    app.root.update()
    page = app.studio
    assert page.inspector_box is not None
    names = texts_on_screen(page.inspector_box)
    assert "INSPECTOR" in names and app.project.tracks[0].name in names and "+ Add effect" in names
    page.add_effect(app.project.tracks[0], "denoise")
    app.root.update()
    assert app.project.tracks[0].rack[-1]["type"] == "denoise"
    assert "Denoise" in texts_on_screen(app.studio.inspector_box)
    app.studio.undo()
    assert not any(e["type"] == "denoise" for e in app.project.tracks[0].rack)
    app.studio.toggle_inspector()                           # and it can be put away again
    assert app.studio.inspector_box is None


def test_inspector_does_not_open_in_a_narrow_window(app):
    app.root.geometry("1050x760")
    app.root.update()
    app.show_page("studio")
    app.studio.toggle_inspector()
    app.root.update()
    assert app.studio.inspector_box is None and "wider" in app.status_text.get()


def test_track_list_is_not_cut_off_when_a_short_recording_track_is_picked(app):
    import numpy as np
    from firstnote import studio
    app.show_page("studio")
    for name in ("Take 1", "Take 2"):
        studio.add_track(app.project, "audio", name, audio=(0.05 * np.sin(np.arange(22050) * 0.07)).astype("float32"))
    app.studio_selected = len(app.project.tracks) - 1                 # the editor for a recording is short
    app.show_page("studio")
    import time
    end = time.time() + 0.6
    while time.time() < end:                                           # let the cards settle
        app.root.update()
        time.sleep(0.02)
    card = app.studio.left.winfo_children()[0]
    assert app.studio.left.winfo_height() >= card.winfo_reqheight() - 2, "the track list was clipped by the short editor"


def test_a_stale_bar_page_after_the_song_gets_shorter_does_not_break_drawing(app):
    app.show_page("studio")
    app.studio_page_start = 6                                   # looking at bar 7 of an 8-bar song...
    app.project.bars = 2                                        # ...then a 2-bar song replaces it
    app.studio.draw()
    app.root.update()
    assert app.studio_page_start == 0
    app.project_dirty = False


def test_pan_slider_on_the_mixer_and_in_the_inspector_and_the_menu(app, monkeypatch):
    from firstnote import studio_page
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 0)
    app.root.geometry("1300x800")
    app.show_page("studio")
    page = app.studio
    t = app.project.tracks[0]
    acts = lambda menu: {i[0]: i[1] for i in menu if i}
    assert "Pan left" in acts(page.track_menu(0)) and "Pan to the centre" not in acts(page.track_menu(0))
    acts(page.track_menu(0))["Pan left"]()
    assert app.project.tracks[0].pan == -1.0
    assert "Pan to the centre" in acts(app.studio.track_menu(0))
    app.studio.undo()
    assert app.project.tracks[0].pan == 0
    app.studio_mode = "mixer"
    app.show_page("studio")
    mixer = app.studio.mixer
    sl = mixer.pans[id(app.project.tracks[0])]
    sl.set(50)
    app.studio.set_pan(app.project.tracks[0], 50)
    assert app.project.tracks[0].pan == 0.5 and mixer.pans[id(app.project.tracks[0])].get() == 50
    app.studio_mode = "edit"
    app.studio_inspector = True
    app.show_page("studio")
    app.root.update()
    assert "PAN" in texts_on_screen(app.studio.inspector_box)
    app.project.tracks[0].pan = 0
    app.studio_inspector = False
    app.project_dirty = False


def test_volume_lane_in_the_studio_adds_drags_and_removes_points(app):
    import types
    app.studio_lane = True
    app.studio_selected = 0
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    assert page.lane is not None and t.auto == []
    steps, x0, sw = page.geometry()
    ev = lambda step, level: types.SimpleNamespace(x=x0 + step * sw, y=(60 - 8) - level * (60 - 16), x_root=0, y_root=0)
    page.lane_press(ev(8, 0.5))
    page.lane_release(None)
    assert t.auto == [[8.0, 0.5]]
    page.lane_press(ev(8, 0.5))                                          # pressing on the point grabs it
    page.lane_drag(ev(12, 1.0))
    page.lane_release(None)
    assert t.auto == [[12.0, 1.0]]
    page.lane_press(ev(20, 0.2))
    page.lane_release(None)
    assert len(t.auto) == 2
    names = {i[0]: i[1] for i in page.lane_menu(ev(12, 1.0)) if i}
    assert "Remove this point" in names and "Clear the volume lane" in names
    names["Remove this point"]()
    assert len(t.auto) == 1
    {i[0]: i[1] for i in page.lane_menu(ev(3, 1.0)) if i}["Fade in over the first bar"]()
    assert t.auto == [[0.0, 0.0], [16.0, 1.0]]
    {i[0]: i[1] for i in page.lane_menu(ev(3, 1.0)) if i}["Duck to half from here"]()
    assert any(pt[1] == 0.5 for pt in t.auto)
    app.studio.undo()
    app.studio.undo()
    app.studio_lane = False
    app.project_dirty = False


def test_learn_page_asks_plays_scores_and_remembers(app, monkeypatch):
    heard = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: heard.append(len(y)))
    app.show_page("learn")
    v = app.learn_view
    assert v.q["kind"] == "interval" and heard == []              # nothing plays until you press Play
    v.play()
    assert heard and heard[0] > 22050
    wrong = [n for n in v.q["choices"] if n != v.q["answer"]][0]
    v.answer(wrong)
    assert "Not this time" in v.feedback.cget("text")
    v.answer(v.q["answer"])                                       # a second answer to the same question is ignored
    s = app.prefs["learn"]["interval:1"]
    assert s["asked"] == 1 and s["right"] == 0
    v.next_question(play=False)
    v.answer(v.q["answer"])
    s = app.prefs["learn"]["interval:1"]
    assert s["asked"] == 2 and s["right"] == 1 and s["streak"] == 1
    v.kind.set("chord")
    v.level.set("3")
    v.changed()
    assert v.q["kind"] == "chord" and len(v.q["choices"]) == 7 and app.prefs["learn_level"] == 3
    app.show_page("check")
    app.prefs["learn"] = {}


def test_lyrics_pad_on_the_record_page_is_saved_with_the_song(app, tmp_path):
    from firstnote import studio
    app.show_page("record")
    v = app.record_view
    v.lyrics.insert("end", "la la la")
    v.lyrics_changed()
    assert app.project.lyrics == "la la la" and app.project_dirty
    path = str(tmp_path / "words.firstnote")
    studio.save_project(app.project, path)
    assert studio.load_project(path).lyrics == "la la la"
    assert studio.copy_project(app.project).lyrics == "la la la"
    app.show_page("check")
    app.show_page("record")
    assert app.record_view.lyrics.get("1.0", "end-1c") == "la la la"       # it is still there when you come back
    app.project.lyrics = ""
    app.project_dirty = False


def test_lyrics_are_kept_when_you_leave_the_page_with_the_cursor_still_in_the_box(app):
    """Found on the Mac check of 0.20.0: words typed and then a page change lost the words."""
    app.show_page("record")
    v = app.record_view
    v.lyrics.focus_force()
    v.lyrics.insert("end", "words with the cursor still here")      # no key release, as with pasted or dropped text
    app.show_page("learn")
    assert app.project.lyrics == "words with the cursor still here"
    app.show_page("record")
    assert app.record_view.lyrics.get("1.0", "end-1c") == "words with the cursor still here"
    app.project.lyrics = ""
    app.project_dirty = False


def test_inspector_button_only_says_on_when_the_panel_is_there(app, monkeypatch):
    """Found on the Mac check of 0.19.0: the button said 'Inspector on' with no panel."""
    from firstnote import studio_page
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 100000)     # a window that is too narrow for the panel
    app.studio_inspector = True
    app.show_page("studio")
    assert app.studio_inspector is False and app.studio.inspector_box is None
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 0)
    app.studio.toggle_inspector()
    assert app.studio.inspector_box is not None
    app.studio.toggle_inspector()
    assert app.studio.inspector_box is None


def test_roll_menu_does_not_fail_when_a_recording_is_picked(app):
    """Found by the random-click test: a recording track has no piano roll, but its geometry was still asked for."""
    import types
    import numpy as np
    from firstnote import studio
    app.show_page("studio")
    studio.add_track(app.project, "audio", "Take", audio=np.zeros(2000, dtype="float32"))
    app.studio.select(len(app.project.tracks) - 1)
    assert app.studio.canvas is None and app.studio.geometry()[0] > 0
    app.studio.roll_menu(types.SimpleNamespace(x=10, y=10))


def test_hear_without_the_effect_survives_the_track_going_away(app, monkeypatch):
    """Found by the random-click test: the effects window was open while Undo or Delete removed its track."""
    import numpy as np
    from firstnote import rack, studio
    monkeypatch.setattr("firstnote.notation.play_samples", lambda *a, **k: None)
    app.show_page("studio")
    tr = studio.add_track(app.project, "audio", "Vocal", audio=np.zeros(3000, dtype="float32"))
    tr.rack = [rack.new_effect("filter", "Dark")]
    app.studio_selected = len(app.project.tracks) - 1
    app.show_page("studio")
    app.studio.open_rack(tr)
    app.root.update()
    w = app.studio.rack_window
    app.project.tracks.remove(tr)
    w.hear_dry()                                                      # no error box


def test_parts_strip_names_the_parts_and_undo_takes_them_back(app):
    app.show_page("studio")
    app.root.update()
    s = app.studio
    assert s.sections is not None
    labels = [i[0] for i in s.sections_menu(types.SimpleNamespace(x=300, y=5)) if i]
    assert any(x.startswith("Play from bar") for x in labels) and any(x.startswith("Chorus starts at bar") for x in labels)
    s.section_edit("set", 0, "Intro")
    s.section_edit("set", 1, "Chorus")
    assert app.project.sections == [[0, "Intro"], [1, "Chorus"]]
    s.app.root.update()
    texts = [s.sections.itemcget(i, "text") for i in s.sections.find_all() if s.sections.type(i) == "text"]
    assert "Intro" in texts and "Chorus" in texts
    s.undo()
    assert app.studio.p.sections == [[0, "Intro"]]
    app.studio.section_edit("remove", 0)
    assert app.project.sections == []
    app.studio.section_edit("clear", 0)


def test_a_32_bar_song_pages_and_play_from_a_bar_skips_the_start(app, monkeypatch):
    played = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: played.append(len(y)))
    app.show_page("studio")
    app.root.update()
    app.studio.bars.set(32)
    app.studio.set_bars()
    assert app.project.bars == 32
    studio.toggle_note(app.project.tracks[0], 0, 60, 4)
    app.studio.page(1)
    app.studio.page(1)
    assert 0 < app.studio_page_start < 32 and app.studio.geometry()[0] > 0
    app.studio.play()
    app.studio.stop()
    app.studio.play(16)
    app.studio.stop()
    assert played[1] < played[0] * 0.6                               # starting at bar 17 of 32 plays about half
    app.project.bars = 2
    app.studio_page_start = 0


def test_song_overview_shows_long_songs_and_clicking_it_jumps(app):
    app.show_page("studio")
    app.root.update()
    assert app.studio.overview is None                                   # a 2-bar song needs no overview
    app.studio.bars.set(32)
    app.studio.set_bars()
    studio.toggle_note(app.project.tracks[0], 16 * 20, 60, 2)
    app.show_page("studio")
    app.root.update()
    s = app.studio
    assert s.overview is not None
    s.draw_overview()
    x0 = 56 + (s.overview.winfo_width() - 58) * 20.5 / 32                 # the middle of bar 21
    s.overview_click(types.SimpleNamespace(x=x0))
    assert app.studio_page_start == 20 - 20 % s.view
    items = [i[0] for i in s.sections_menu(types.SimpleNamespace(x=200, y=5)) if i]
    assert any(x.startswith("Copy bar") for x in items) and any(x.startswith("Fill the rest") for x in items)
    s.copy_edit(20, 1, 21)
    assert [16 * 21, 60, 2] in app.project.tracks[0].notes
    s.undo()
    assert [16 * 21, 60, 2] not in app.studio.p.tracks[0].notes
    app.project.bars = 2
    app.studio_page_start = 0


def test_loop_and_click_change_what_is_played_and_show_on_the_parts_strip(app, monkeypatch):
    played = []
    monkeypatch.setattr("firstnote.notation.play_samples", lambda y, *a, **k: played.append(y.copy()))
    app.show_page("studio")
    app.root.update()
    studio.toggle_note(app.project.tracks[0], 0, 60, 4)
    s = app.studio
    s.play()
    s.stop()
    plain = played[0]
    labels = [i[0] for i in s.sections_menu(types.SimpleNamespace(x=200, y=5)) if i]
    assert any(x.startswith("Loop the song") for x in labels) and any(x.startswith("Click (metronome)") for x in labels)
    s.switch("studio_click", "Click")
    s.play()
    s.stop()
    assert len(played[1]) == len(plain) and abs(played[1] - plain).max() > 0.05      # same length, a click added
    s.switch("studio_click", "Click")
    s.switch("studio_loop", "Loop")
    s.play()
    assert s.loop_len and len(played[2]) > 3 * len(plain)                              # the song repeated many times
    s.stop()
    s.app.root.update()
    texts = [s.sections.itemcget(i, "text") for i in s.sections.find_all() if s.sections.type(i) == "text"]
    assert any("LOOP" in t for t in texts)
    s.switch("studio_loop", "Loop")


def test_scale_highlight_is_offered_for_a_melody_and_the_inspector_hint_goes_away(app, monkeypatch):
    from firstnote import studio_page
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    t.notes = []
    for k, pitch in enumerate([57, 60, 64, 62, 60, 59, 57, 64, 60, 57]):
        studio.toggle_note(t, k * 2, pitch, 2)
    labels = [i[0] for i in app.studio.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert any(x.startswith("Highlight the scale: A minor") for x in labels)
    app.studio.set_scale((9, 1))
    assert app.studio_scale == (9, 1)
    labels = [i[0] for i in app.studio.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert "Hide the scale highlight" in labels
    app.studio.set_scale(None)
    # the old "make the window wider" hint must not stay once the inspector opens
    app.studio_inspector = False
    app.show_page("studio")
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 100000)
    app.studio.toggle_inspector()
    app.root.update()
    assert "wider" in app.status_text.get()
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", 0)
    app.studio.toggle_inspector()
    app.root.update()
    assert "wider" not in app.status_text.get()
    app.studio_inspector = False
    app.studio_scale = None


def test_track_menu_offers_stems(app):
    app.show_page("studio")
    assert any(i and i[0].startswith("Save every track") for i in app.studio.track_menu(0))


def test_tapping_the_tempo_changes_it_with_one_undo(app):
    from firstnote import studio_page
    app.show_page("studio")
    app.root.update()
    page = app.studio
    app.studio_undo = []
    times = iter([100.0, 100.4, 100.8, 101.2])
    import time as _time
    real = _time.monotonic
    _time.monotonic = lambda: next(times)
    try:
        for _ in range(4):
            page.tap()
    finally:
        _time.monotonic = real
    assert page.p.bpm == 150 and page.bpm.get() == "150"
    assert len(app.studio_undo) == 1


def test_harmony_goes_on_a_new_track_with_one_undo(app):
    app.show_page("studio")
    t = app.project.tracks[0]
    t.notes = []
    for k, pitch in enumerate([60, 62, 64, 65, 67, 65, 64, 62]):
        studio.toggle_note(t, k * 2, pitch, 2)
    before, undo = len(app.project.tracks), len(app.studio_undo)
    app.studio.add_harmony()
    assert len(app.project.tracks) == before + 1 and len(app.studio_undo) == undo + 1
    new = app.project.tracks[-1]
    assert new.name.endswith("harmony") and len(new.notes) == 8 and new.notes[0][1] == 64
    texts = [i[0] for i in app.studio.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert "Play the notes backwards" in texts and "Make the notes flow (each lasts until the next)" in texts


def test_chord_menu_and_whole_song_key_change_in_the_studio(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    menu = page.roll_menu(types.SimpleNamespace(x=200, y=100))
    chords = [i for i in menu if i and i[0].startswith("Add a chord on")]
    assert chords and isinstance(chords[0][1], list) and len(chords[0][1]) == 5
    undo = len(app.studio_undo)
    chords[0][1][0][1]()
    assert len(t.notes) == 3 and len(app.studio_undo) == undo + 1
    before = sorted(n[1] for n in t.notes)
    keys = [i for i in page.sections_menu(types.SimpleNamespace(x=200, y=5)) if i and i[0].startswith("Move the whole song")]
    keys[0][1][0][1]()
    assert sorted(n[1] for n in t.notes) == [p + 2 for p in before]
    app.set_theme("forest")
    app.show_page("settings")
    app.root.update()
    app.set_theme("dark")
    page.popup = None
    app._build_menu(app.root, chords[0][1])      # builds a real menu with a sub-menu (never shown: on Windows a shown pop-up menu waits for a click and would hang the test)


def test_redo_puts_back_what_undo_took_away(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    app.studio_undo, app.studio_redo = [], []
    page.edit()
    studio.toggle_note(t, 0, 60, 2)
    page.draw()
    page.undo()
    app.root.update()
    assert app.project.tracks[0].notes == [] and len(app.studio_redo) == 1
    app.studio.redo()
    app.root.update()
    assert [n[1] for n in app.project.tracks[0].notes] == [60] and not app.studio_redo and len(app.studio_undo) == 1
    app.studio.undo()                                                 # undo again, then a fresh change ends the way forward
    app.root.update()
    app.studio.edit()
    assert app.studio_redo == []
    app.studio.redo()
    app._drain_ui_queue()
    assert "Nothing to redo" in app.status_text.get()
    app.studio_undo, app.studio_redo = [], []


def test_rows_can_be_made_taller_and_clicks_still_hit_the_right_note(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    app.studio_row_h = None
    del app.studio_row_h
    base = page.row_h
    page.roll_zoom(+1)
    app.root.update()
    page = app.studio
    assert page.row_h > base
    labels = [i[0] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert "Make the rows shorter" in labels
    t = app.project.tracks[0]
    t.notes = []
    steps, x0, sw = page.geometry()
    ev = types.SimpleNamespace(x=x0 + 3 * sw + 2, y=page.row_h * 5 + 3, x_root=0, y_root=0)
    page.click(ev)
    assert len(t.notes) == 1 and t.notes[0][1] == app.studio_low + 28 - 1 - 5
    for _ in range(6):
        page = app.studio
        page.roll_zoom(-1)
        app.root.update()
    assert app.studio.row_h == 10
    del app.studio_row_h
    page = app.studio
    page.roll_zoom(0)


def test_a_note_can_be_made_louder_or_softer_from_its_menu(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, app.studio_low + 5, 2)
    steps, x0, sw = page.geometry()
    ev = types.SimpleNamespace(x=x0 + 1, y=page.row_h * (28 - 1 - 5) + 2, x_root=0, y_root=0)
    items = {i[0]: i[1] for i in page.roll_menu(ev) if i}
    assert "Play this note louder" in items and "Play this note softer" in items
    items["Play this note softer"]()
    assert studio.note_velocity(t.notes[0]) == 84
    page.draw()
    labels = [i[0] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert "Accent the beats (louder on the beat, softer between)" in labels


def test_count_in_adds_one_bar_of_clicks_before_the_song(app, monkeypatch):
    from firstnote import notation
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 2)
    heard = []
    monkeypatch.setattr(notation, "play_samples", lambda y, *a, **k: heard.append(len(y)))
    page.play()
    page.stop()
    plain = heard[-1]
    app.studio_countin = True
    page.play()
    page.stop()
    bar = int(4 * 60.0 / app.project.bpm * studio.SR)
    assert abs((heard[-1] - plain) - bar) <= 2
    assert page.count_in > 1.0
    labels = [i[0] for i in page.sections_menu(types.SimpleNamespace(x=100, y=5)) if i]
    assert any(x.startswith("Count-in (one bar of clicks first): turn off") for x in labels)
    app.studio_countin = False


def test_notes_can_be_picked_copied_pasted_and_moved_in_the_roll(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, app.studio_low + 5, 2)
    studio.toggle_note(t, 4, app.studio_low + 7, 2)
    steps, x0, sw = page.geometry()
    y = page.row_h * (28 - 1 - 5) + 2
    page.click(types.SimpleNamespace(x=x0 + 1, y=y, state=1))          # Shift+click picks the note and changes nothing else
    assert app.studio_sel == {(0, app.studio_low + 5)} and len(t.notes) == 2
    page.draw()
    items = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=x0 + 8 * sw + 1, y=5)) if i}
    assert "Copy the picked notes" in items and "Pick every note" in items and "Paste notes here" not in items
    page.copy_picked()
    assert app.studio_clip == [[0, app.studio_low + 5, 2]]
    items = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=x0 + 8 * sw + 1, y=5)) if i}
    items["Paste notes here"]()
    assert len(t.notes) == 3 and [8, app.studio_low + 5, 2] in t.notes
    assert page.move_picked(1, 0) and [9, app.studio_low + 5, 2] in t.notes
    page.delete_picked()
    assert len(t.notes) == 2 and not app.studio_sel
    assert not page.move_picked(1, 0)                                   # nothing picked: the arrow keeps its usual job
    page.pick("all")
    assert len(app.studio_sel) == 2
    app.studio_sel = set()


def test_a_track_can_be_given_its_own_colour(app):
    from firstnote import studio_page
    app.show_page("studio")
    app.root.update()
    page = app.studio
    labels = {i[0]: i[1] for i in page.track_menu(0) if i}
    assert "Track colour" in labels and isinstance(labels["Track colour"], list)
    colours = {i[0].lstrip("• "): i[1] for i in labels["Track colour"] if i}
    colours["Orange"]()
    assert page.p.tracks[0].color == 6
    assert studio_page.track_color(0, page.p.tracks[0]) == "#ff8a3d" and studio_page.track_color(0) == "#2ee6a8"
    page.p.tracks[0].color = -1


def test_a_box_dragged_with_shift_picks_notes_and_ctrl_d_repeats_them(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    app.studio_sel = set()
    studio.toggle_note(t, 0, app.studio_low + 5, 2)
    studio.toggle_note(t, 4, app.studio_low + 6, 2)
    steps, x0, sw = page.geometry()
    rh = page.row_h
    top = rh * (28 - 1 - 7)
    page.click(types.SimpleNamespace(x=x0 + 8 * sw, y=top, state=1))              # Shift+press on an empty cell: a box starts, no note is added
    assert len(t.notes) == 2
    page.band_drag(types.SimpleNamespace(x=x0 + 2 * sw, y=rh * (28 - 1 - 4)))
    page.band_release(types.SimpleNamespace(x=x0 + 1 * sw, y=rh * (28 - 1 - 4), state=0))
    assert len(app.studio_sel) == 2
    page.duplicate_picked()
    assert len(t.notes) == 4
    app.studio_scale = (0, 0)
    labels = [i[0] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i]
    assert "New notes snap to the scale: turn on" in labels
    page.toggle_snap()
    t.notes = []
    page.click(types.SimpleNamespace(x=x0 + 1, y=rh * (28 - 1 - 1) + 2, state=0))   # pitch low+1 is not in C major when low is a C: it snaps
    assert studio.snap_to_scale(t.notes[0][1], (0, 0)) == t.notes[0][1]
    app.studio_scale, app.studio_snap, app.studio_sel = None, False, set()


def test_idea_bass_line_and_drum_fill_menu_items_work(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    labels = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i}
    assert "Give me a melody idea (a new tune in the scale)" in labels and not any(k.startswith("Add a bass line") for k in labels)
    labels["Give me a melody idea (a new tune in the scale)"]()
    page = app.studio
    assert app.project.tracks[0].notes
    labels = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i}
    before = len(app.project.tracks)
    labels["Add a bass line on a new track (follows your lowest notes)"]()
    assert len(app.project.tracks) == before + 1 and app.project.tracks[-1].notes
    drums = [i for i, x in enumerate(app.project.tracks) if x.kind == "drums"][0]
    app.studio_selected = drums
    app.show_page("studio")
    page = app.studio
    labels = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i}
    labels["Add a fill at the end of the first bar on show"]()
    assert app.project.tracks[drums].pattern["snare"][12] == 3
    app.studio_selected = 0
    app.studio_row_h = 18
    app.show_page("studio")
    app.root.update()
    assert app.studio.canvas is not None                               # tall rows write the note names inside the notes (the page drew without error)
    del app.studio_row_h


def test_fade_strum_and_crescendo_menu_items_work(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 4)
    studio.toggle_note(t, 0, 64, 4)
    studio.toggle_note(t, 8, 67, 2)
    labels = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i}
    labels["Strum the chords (notes of a chord start a little apart)"]()
    assert [0.5, 64, 3.5] in t.notes
    app.studio_sel = {(n[0], n[1]) for n in t.notes}
    labels = {i[0]: i[1] for i in page.roll_menu(types.SimpleNamespace(x=5, y=5)) if i}
    labels["Make the picked notes grow louder (crescendo)"]()
    assert studio.note_velocity(sorted(t.notes)[0]) == 50 and studio.note_velocity(sorted(t.notes)[-1]) == 112
    app.studio_sel = set()
    items = {i[0]: i[1] for i in page.sections_menu(types.SimpleNamespace(x=200, y=5)) if i}
    fade = [v for k, v in items.items() if k.startswith("Fade out at the end")][0]
    dict(fade)["Fade out over the last bar"]()
    assert app.project.fade == 1
    app.project.fade = 0


def test_shrinking_the_window_turns_the_inspector_off(app, monkeypatch):
    """The test machine's screen may be narrower than the real limit, so the limit is moved to just under / over the window's own width."""
    import time
    from firstnote import studio_page
    app.show_page("studio")
    app.root.update()
    width = app.root.winfo_width()
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", width - 40)
    app.studio_inspector = True
    app.show_page("studio")
    app.root.update()
    assert app.studio.inspector_box is not None
    monkeypatch.setattr(studio_page, "INSPECTOR_MIN_WINDOW", width + 40)          # now the window counts as too narrow
    app._root_resized(types.SimpleNamespace(widget=app.root))
    for _ in range(25):
        app.root.update()
        time.sleep(0.03)
    assert app.studio_inspector is False and app.studio.inspector_box is None


def test_the_roll_menu_folds_whole_track_tools_into_sub_menus(app):
    from firstnote.studio_page import group_menu
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 2)
    flat = page.roll_menu(types.SimpleNamespace(x=5, y=5))
    grouped = group_menu(flat)
    assert len(grouped) < len(flat) - 10
    subs = {i[0]: i[1] for i in grouped if i and isinstance(i[1], list)}
    assert {"Move all the notes", "Timing and feel", "Loudness of all the notes", "Make music from your notes"} <= set(subs)
    names = [x[0] for x in subs["Loudness of all the notes"] if x]
    assert names[0].startswith("Accent the beats") and len(names) == 3
    top = [i[0] for i in grouped if i]
    assert not any(x.startswith("Accent the beats") for x in top)                 # no longer on the main level
    app._build_menu(app.root, grouped)                                              # a real menu with sub-menus builds (never shown)


def test_one_bar_or_one_part_can_be_played_or_looped_on_its_own(app, monkeypatch):
    from firstnote import notation
    app.show_page("studio")
    app.root.update()
    page = app.studio
    app.project.bars = 4
    studio.set_bars(app.project, 4)
    app.project.sections = [[0, "Intro"], [2, "Verse"]]
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 2)
    studio.toggle_note(t, 20, 64, 2)
    heard = []
    monkeypatch.setattr(notation, "play_samples", lambda y, *a, **k: heard.append(len(y)))
    bar = int(16 * app.project.step_seconds * studio.SR)
    page.play(1, 2, False)
    page.stop()
    assert heard[-1] == bar and page.range_start > 0                     # exactly one bar of sound
    page.play(0, 2, False)
    page.stop()
    assert heard[-1] == 2 * bar
    page.play(2, 4, True)                                                 # looped: the part again and again
    page.stop()
    assert heard[-1] >= 4 * bar and abs(page.loop_len - 2 * bar / studio.SR) < 0.01
    page.play()                                                           # a plain Play is untouched
    page.stop()
    assert page.range_start == 0.0
    labels = [i[0] for i in page.sections_menu(types.SimpleNamespace(x=100, y=5)) if i]
    assert "Play only bar 1" in labels and "Loop bar 1 again and again" in labels
    assert any(x.startswith("Play only 'Intro' (bars 1 to 2)") for x in labels)


def test_shift_arrows_move_picked_notes_by_an_octave_or_a_beat(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 4, 60, 2)
    app.studio_sel = {(4, 60)}
    assert page.move_picked(0, 12) and t.notes[0][:2] == [4, 72]
    assert page.move_picked(4, 0) and t.notes[0][:2] == [8, 72]
    app.studio_sel = set()


def test_double_cut_and_clear_tools_and_the_note_count_label(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 4)
    studio.toggle_note(t, 20, 64, 1)
    app.studio_sel = {(0, 60), (20, 64)}
    sel, added = studio.double_octave(t, app.studio_sel, 12)
    assert added == 2 and {(0, 72), (20, 76)} <= sel and len(t.notes) == 4
    assert studio.double_octave(t, {(0, 60)}, 12)[1] == 0                    # already there
    assert studio.double_octave(t, {(0, 72)}, 60)[1] == 0                    # off the keyboard
    app.studio_sel = {(0, 60), (20, 64)}
    page.split_picked()
    assert sorted(n[2] for n in t.notes if n[1] == 60) == [2, 2]            # cut in two
    assert [n for n in t.notes if n[1] == 64][0][2] == 1                    # too short: stays
    page.clear_bar(1)
    assert all(n[0] < 16 for n in t.notes)
    assert studio.note_label(60) == "C4" and studio.note_label(73) == "C#5"
    from firstnote.studio_page import group_menu
    studio.toggle_note(t, 0, 60, 4)
    app.studio_sel = {(0, 60)}
    flat = page.roll_menu(types.SimpleNamespace(x=5, y=5))
    names = [i[0] for i in group_menu(flat) if i]
    assert "Repeat, double and cut" in names
    page.draw_track_list() if hasattr(page, "draw_track_list") else None


def test_arpeggio_styles_echo_and_stretch(app):
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    t.notes = []
    for pitch in (60, 64, 67):
        studio.toggle_note(t, 0, pitch, 4)
    assert studio.arpeggiate(t, 64, "down") == 1
    assert [n[1] for n in sorted(t.notes)] == [67, 64, 60]
    t.notes = []
    for pitch in (60, 64, 67):
        studio.toggle_note(t, 0, pitch, 4)
    assert studio.arpeggiate(t, 64, "updown") == 1
    assert [n[1] for n in sorted(t.notes)] == [60, 64, 67, 64]               # up, then back down without the top twice
    assert len({tuple(n[:2]) for n in t.notes}) == 4 and all(n[2] == 1 for n in t.notes)
    t.notes = []
    studio.toggle_note(t, 0, 60, 2)
    assert studio.echo_picked(t, {(0, 60)}, 64) == 2
    assert [n[0] for n in t.notes] == [0, 2, 4] and t.notes[1][3] < t.notes[0][3] if len(t.notes[0]) > 3 else t.notes[1][3] < 100
    assert studio.stretch_picked(t, {(0, 60)}, 2, 64) == 1 and t.notes[0][2] == 4
    assert studio.stretch_picked(t, {(0, 60)}, 0.5, 64) == 1 and t.notes[0][2] == 2
    assert studio.stretch_picked(t, {(0, 60)}, 100, 3) == 1 and t.notes[0][2] == 3     # never past the end of the song


def test_playing_in_the_mixer_view_does_not_trip_over_the_missing_parts_strip(app):
    """The random-click test found that Play drew the Parts strip even when another view had replaced it (an error box in 0.33.0)."""
    app.show_page("studio")
    app.root.update()
    page = app.studio
    page.sections.destroy()                                   # the strip's canvas no longer exists
    page.draw_sections()                                      # must simply do nothing
    page.play(0, 1, False)
    page.stop()


def test_the_note_count_above_the_sound_name_follows_every_edit(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    page.draw()
    assert "NOTES" not in page.group_label.cget("text")
    studio.toggle_note(t, 0, 62, 2)
    studio.toggle_note(t, 4, 67, 2)
    page.draw()
    assert page.group_label.cget("text").endswith("2 NOTES, D4 TO G4")
    page.clear_bar(0)
    assert "NOTES" not in page.group_label.cget("text")


def test_new_drum_patterns_and_busier_and_sparser_beats(app):
    app.show_page("studio")
    app.root.update()
    from firstnote import drums
    for name in ("Shuffle", "Garage", "Punk", "Motown", "Second line", "Samba"):
        rows = studio.DRUM_PRESETS[name]
        assert all(len(r) == 16 and set(r) <= set("xXo.") and pad in drums.DRUMS for pad, r in rows.items()), name
    t = next(x for x in app.project.tracks if x.kind == "drums")
    studio.apply_drum_preset(t, "Rock", app.project.steps)
    before = sum(1 for r in t.pattern.values() for v in r if v)
    busy = studio.busier_beat(t, seed=1)
    assert busy > 0 and sum(1 for r in t.pattern.values() for v in r if v) == before + busy
    gone = studio.sparser_beat(t)
    assert gone >= busy and all(v != 3 for r in t.pattern.values() for v in r)
    assert studio.sparser_beat(t) == 0


def test_touching_notes_of_the_same_pitch_can_be_joined(app):
    app.show_page("studio")
    app.root.update()
    t = app.project.tracks[0]
    t.notes = []
    studio.toggle_note(t, 0, 60, 2)
    studio.toggle_note(t, 2, 60, 2)
    studio.toggle_note(t, 4, 60, 1)
    studio.toggle_note(t, 8, 60, 2)          # a gap: stays separate
    studio.toggle_note(t, 2, 64, 2)          # another pitch: untouched
    assert studio.join_touching(t) == 2
    assert sorted((n[0], n[1], n[2]) for n in t.notes) == [(0, 60, 5), (2, 64, 2), (8, 60, 2)]
    assert studio.join_touching(t) == 0


def test_chord_names_song_facts_and_the_picked_chord_label(app):
    assert studio.chord_name([60, 64, 67]) == "C major"
    assert studio.chord_name([64, 67, 72]) == "C major"                     # an inversion
    assert studio.chord_name([57, 60, 64]) == "A minor"
    assert studio.chord_name([55, 59, 62, 65]) == "G 7th"
    assert studio.chord_name([62, 65, 69, 72]) == "D minor 7th"
    assert studio.chord_name([60, 63, 66]) == "C diminished"
    assert studio.chord_name([60, 67]) is None and studio.chord_name([60, 61, 62]) is None
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = app.project.tracks[0]
    t.notes = []
    for pitch in (60, 64, 67):
        studio.toggle_note(t, 0, pitch, 4)
    app.studio_sel = {(0, 60), (0, 64), (0, 67)}
    page.draw()
    assert page.group_label.cget("text").endswith("PICKED: C MAJOR")
    page.canvas.update_idletasks()
    assert page.group_label.winfo_reqwidth() <= page.group_label.master.winfo_reqwidth() + 1     # the line must not push the Sounds button out
    app.studio_sel = set()
    page.draw()
    assert "PICKED" not in page.group_label.cget("text") and "NOTES" in page.group_label.cget("text")
    for k, pitch in enumerate((60, 62, 64, 65, 67, 69, 71, 72)):
        studio.toggle_note(t, 8 + k * 2, pitch, 2)
    facts = studio.song_facts(app.project)
    assert "bar" in facts and "seconds" in facts and "C major" in facts and facts.endswith(".")
    items = page.sections_menu(types.SimpleNamespace(x=5, y=5))
    assert any(i and i[0].startswith("Song facts") for i in items)


def test_other_tracks_show_faintly_behind_the_notes_and_can_be_turned_off(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    if sum(1 for x in app.project.tracks if x.kind == "melody") < 2:
        studio.add_track(app.project, "melody", name="Second")
    melodies = [k for k, x in enumerate(app.project.tracks) if x.kind == "melody"]
    assert len(melodies) >= 2
    for k in melodies:
        app.project.tracks[k].notes = []
        app.project.tracks[k].mute = False
    app.studio_selected = melodies[0]
    studio.toggle_note(app.project.tracks[melodies[0]], 0, 60, 2)
    studio.toggle_note(app.project.tracks[melodies[1]], 0, 64, 2)
    studio.toggle_note(app.project.tracks[melodies[1]], 4, 67, 2)
    app.studio_ghost = True
    page.draw()
    with_ghosts = len(page.canvas.find_all())
    app.studio_ghost = False
    page.draw()
    without = len(page.canvas.find_all())
    assert with_ghosts == without + 2                                          # one faint bar for each note of the other track
    page.toggle_ghost()
    assert app.studio_ghost is True


def test_the_bars_of_the_picked_notes_can_be_looped(app):
    app.show_page("studio")
    app.root.update()
    page = app.studio
    app.project.bars = 4
    app.show_page("studio")
    app.root.update()
    page = app.studio
    t = next(x for x in app.project.tracks if x.kind == "melody")
    app.studio_selected = app.project.tracks.index(t)
    t.notes = []
    studio.toggle_note(t, 20, 60, 2)          # bar 2
    studio.toggle_note(t, 40, 64, 2)          # bar 3
    app.studio_sel = {(20, 60), (40, 64)}
    seen = []
    page.stop = lambda: None
    page.play = lambda f=0, to=None, loop=None: seen.append((f, to, loop))
    page.loop_picked()
    assert seen == [(1, 3, True)]
    app.studio_sel = set()
    page.loop_picked()
    assert len(seen) == 1


def test_autosave_and_recent_songs_menu(app, tmp_path):
    from firstnote import studio
    app.show_page("studio")
    app.root.update()
    page = app.studio
    assert page.recent_items() == []                      # nothing yet
    studio.toggle_note(app.project.tracks[0], 0, 60)
    app.project_dirty = True
    app.autosave_tick()                                   # the timer's job: copy unsaved work
    assert studio.autosave_time() is not None
    items = page.recent_items()
    assert items and "Recover" in items[-1][0]
    app._build_menu(app.root, items)                      # a real menu (never shown: pop-up menus wait for a click on Windows)
    app.project_path = str(tmp_path / "a.firstnote")
    assert page.save_song()                               # saving makes the autosave unneeded and puts the song in Recent
    assert studio.autosave_time() is None
    assert [n for n, _ in page.recent_items()] == ["a.firstnote"]
