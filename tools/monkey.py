"""Random clicking and typing, to shake out bugs that a normal test would not think of.

Opens the real window, then for N rounds clicks random spots on random pages, presses random keys, rebuilds pages, saves and opens
songs, and so on. Dialog boxes and sound are replaced by quiet stand-ins so nothing waits for a person.
Every error that the app reports is collected and printed at the end.

Run:  python tools/monkey.py [rounds] [seed]
"""

import os
import random
import sys
import tempfile
import tkinter as tk
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
tmp = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_DATA_HOME"] = os.environ["HOME"] = tmp

from tkinter import filedialog, messagebox, simpledialog  # noqa: E402

from firstnote import gui, notation, studio, studio_page  # noqa: E402

rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 600
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
rnd = random.Random(seed)

for mod, names in ((messagebox, ("showinfo", "showerror", "showwarning")), ):
    for n in names:
        setattr(mod, n, lambda *a, **k: "ok")
messagebox.askyesno = lambda *a, **k: rnd.random() < 0.5
messagebox.askyesnocancel = lambda *a, **k: rnd.choice([True, False, None])
filedialog.asksaveasfilename = lambda **k: os.path.join(tmp, rnd.choice(["a", "b"]) + (k.get("defaultextension") or ".x"))
filedialog.askopenfilename = lambda **k: rnd.choice(["", os.path.join(tmp, "a.firstnote"), os.path.join(tmp, "nothing.mid")])
filedialog.askdirectory = lambda **k: ""
from tkinter import colorchooser  # noqa: E402

colorchooser.askcolor = lambda *a, **k: rnd.choice([(None, None), ((10, 200, 120), "#0ac878")])      # no real colour picker
simpledialog.askstring = lambda *a, **k: rnd.choice(["", "Name", "x" * 50])
notation.play_samples = lambda *a, **k: None
notation.stop_playing = lambda: None
studio_page.StudioPage.hear = lambda *a: None
studio_page.StudioPage.hear_drum = lambda *a: None
studio_page.StudioPage.hear_phrase = lambda *a: None

# a pretend sound library, so random clicks on the Record page never open a real microphone
import types as _types  # noqa: E402
import numpy as _np  # noqa: E402


class _FakeStream:
    def __init__(self, samplerate, channels, dtype, callback, device=None):
        self.cb, self.ch = callback, channels

    def start(self):
        pass

    def stop(self):
        pass

    def close(self):
        pass


_devs = [{"name": "Pretend mic", "max_input_channels": 1, "default_samplerate": 22050},
         {"name": "Pretend interface", "max_input_channels": 4, "default_samplerate": 22050}]
sys.modules["sounddevice"] = _types.SimpleNamespace(
    InputStream=_FakeStream, query_devices=lambda *a, **k: _devs if not a and not k else (_devs[a[0]] if a and isinstance(a[0], int) else _devs[0]))

errors = []
root = tk.Tk()
root.geometry("1100x800+0+0")
app = gui.App(root)
root.report_callback_exception = lambda k, v, tb: errors.append("".join(traceback.format_exception(k, v, tb)))
app.on_error = root.report_callback_exception
root.update()


def widgets(w):
    out = []
    for ch in w.winfo_children():
        out.append(ch)
        out += widgets(ch)
    return out


def pick(top=None):
    ws = [w for w in widgets(top or root) if w.winfo_viewable() and w.winfo_width() > 4 and w.winfo_height() > 4
          and w.winfo_class() not in ("Listbox",)]
    return rnd.choice(ws) if ws else None


KEYS = ["space", "Left", "Right", "Up", "Down", "Return", "Escape", "a", "s", "d", "f", "g", "w", "e", "1", "2", "3", "4", "5", "6", "7",
        "Control-z", "Control-s", "Control-o", "Control-3", "Control-1", "Command-z", "Command-3", "Delete", "BackSpace"]
PAGES = ["check", "write", "studio", "record", "learn", "library", "history", "help", "settings"]


def step():
    r = rnd.random()
    top = rnd.choice([root] + [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)])
    if r < 0.45:
        w = pick(top)
        if w is not None:
            w.event_generate("<Button-1>", x=rnd.randrange(max(1, w.winfo_width())), y=rnd.randrange(max(1, w.winfo_height())))
            w.event_generate("<ButtonRelease-1>")
    elif r < 0.60:
        w = pick(top)
        if w is not None:
            w.event_generate("<Button-1>", x=2, y=2)
            w.event_generate("<B1-Motion>", x=rnd.randrange(max(1, w.winfo_width())), y=rnd.randrange(max(1, w.winfo_height())))
    elif r < 0.78:
        target = top.focus_get() or top
        target.event_generate(f"<{rnd.choice(KEYS)}>")
    elif r < 0.85:
        app.show_page(rnd.choice(PAGES))
    elif r < 0.88 and app.studio is not None:
        app.studio.select(rnd.randrange(len(app.project.tracks)))
    elif r < 0.91 and app.studio is not None:
        w = getattr(app.studio, "canvas", None)          # the Studio exists but may not have been shown yet
        if w is not None:
            w.event_generate("<MouseWheel>", delta=rnd.choice([-120, 120]))
    elif r < 0.93:
        w = pick(root)
        if w is not None:
            w.event_generate("<Configure>")
    elif r < 0.955 and app.studio is not None:
        tr = app.project.tracks[rnd.randrange(len(app.project.tracks))]
        rnd.choice([lambda: app.studio.open_tune(tr), lambda: app.studio.open_rack(tr), lambda: app.studio.open_rack("master"),
                    lambda: app.studio.open_presets(), lambda: app.studio.open_sounds(tr)])()
    elif r < 0.958 and app.studio is not None:
        # the right-click menus: build one and run one of its actions (not the ones that ask a question in a pop-up)
        import types
        studio_page = app.studio
        if rnd.random() < 0.6:
            menu = studio_page.track_menu(rnd.randrange(len(app.project.tracks)))
        else:
            menu = studio_page.roll_menu(types.SimpleNamespace(x=rnd.randrange(0, 900), y=rnd.randrange(0, 600)))
        flat = [j for i in menu if i for j in (i[1] if isinstance(i[1], list) else [i])]            # sub-menus (chords) count too
        acts = [i for i in flat if i and not i[0].startswith(("Rename", "Delete track"))]
        if acts:
            rnd.choice(acts)[1]()
        if rnd.random() < 0.15:
            app.studio_inspector = not getattr(app, "studio_inspector", False)
            app.show_page("studio")
        if rnd.random() < 0.25 and getattr(app.studio, "sections", None) is not None:      # the named parts strip, and longer songs
            sev = types.SimpleNamespace(x=rnd.randrange(0, 1000), y=5, x_root=0, y_root=0)
            sacts = [j for i in app.studio.sections_menu(sev) if i for j in (i[1] if isinstance(i[1], list) else [i]) if not j[0].startswith(("Name it", "Play from"))]
            rnd.choice(sacts)[1]()
            if rnd.random() < 0.3:
                from firstnote import studio as studio_mod
                app.studio.bars.set(rnd.choice(studio_mod.BAR_CHOICES))
                app.studio.set_bars()
        if rnd.random() < 0.15:                                  # tap the tempo a few times
            for _ in range(rnd.randint(1, 5)):
                app.studio.tap()
        if rnd.random() < 0.2:                                   # the scale highlight: guess a key, show it, hide it
            app.show_page("studio")
            roll = getattr(app.studio, "canvas", None)
            if roll is not None:
                ev = types.SimpleNamespace(x=rnd.randrange(0, 900), y=rnd.randrange(0, 300), x_root=0, y_root=0)
                picks = [i for i in app.studio.roll_menu(ev) if i and ("scale" in i[0].lower())]
                if picks:
                    rnd.choice(picks)[1]()
        if rnd.random() < 0.2:                                   # the volume lane: show it, click, drag and use its menu
            app.studio_lane = True
            app.show_page("studio")
            lane = getattr(app.studio, "lane", None)
            if lane is not None:
                ev = types.SimpleNamespace(x=rnd.randrange(0, 900), y=rnd.randrange(0, 60), x_root=0, y_root=0)
                app.studio.lane_press(ev)
                app.studio.lane_drag(types.SimpleNamespace(x=rnd.randrange(0, 900), y=rnd.randrange(0, 60)))
                app.studio.lane_release(None)
                lane_acts = [i for i in app.studio.lane_menu(ev) if i]
                rnd.choice(lane_acts)[1]()
    elif r < 0.96:
        root.geometry(f"{rnd.choice([1040, 1100, 1300])}x{rnd.choice([740, 800, 900])}")
    else:
        app.set_theme(rnd.choice(["dark", "studio", "midnight", "forest", "light"]))
    root.update()


for i in range(rounds):
    try:
        step()
    except tk.TclError:
        pass                      # a widget vanished between choosing and clicking it; that is expected
    if len(errors) > 12:
        break
for w in root.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
app.project_dirty = False
app.studio_undo = []
root.update()
if errors:
    seen = {}
    for e in errors:
        seen.setdefault(e.strip().splitlines()[-1], e)
    print(f"MONKEY FOUND {len(seen)} KIND(S) OF ERROR in {i + 1} rounds (seed {seed}):")
    for e in seen.values():
        print(e)
    sys.exit(1)
print(f"MONKEY OK: {rounds} random actions (seed {seed}), no errors")
