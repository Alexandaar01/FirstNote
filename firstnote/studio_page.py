"""The Studio page: the screen for making a song (the engine is in studio.py).

The song lives on the App (app.project) so it is still there when you visit another page.
"""

import os
import time
import types
import tkinter as tk
from tkinter import filedialog, messagebox

from . import drums, effects, instruments, rack, studio

ZOOMS = (1, 2, 4, 8)      # how many bars the editor can show at once
ROWS = 28                 # two and a third octaves of piano-roll rows
ROW_H = 14
KEY_W = 54
PAD_KEY_W = 82            # room for the pad names in the drum editor
PAD_H = 19                # height of a drum row
BLACK = {1, 3, 6, 8, 10}
# Each track has its own colour (by its place in the list). They are our own picks, bright enough for dark and light themes.
TRACK_COLORS = ("#2ee6a8", "#5b8cff", "#ff6b8b", "#ffc24a", "#b17dff", "#4adbe8", "#ff8a3d", "#9be15d", "#e86bd8", "#8f9bb3")
COLOR_NAMES = ("Mint", "Blue", "Rose", "Gold", "Violet", "Sky", "Orange", "Lime", "Magenta", "Slate")
USUAL_COLORS = 6                # tracks without a chosen colour cycle through the first six


def track_color(i, t=None):
    """The colour of track number i. A track the user gave a colour (t.color) keeps it; the rest go by position."""
    if t is not None and 0 <= getattr(t, "color", -1) < len(TRACK_COLORS):
        return TRACK_COLORS[t.color]
    return TRACK_COLORS[i % USUAL_COLORS]


INSPECTOR_W = 230               # the side panel about the picked track
OVER_H = 34                      # height of the whole-song overview strip
SECT_H = 28                      # height of the strip with bar numbers and the named parts of the song
LANE_H = 60                      # height of the volume lane above the piano roll
INSPECTOR_MIN_WINDOW = 1240     # it only opens when the window is wide enough to keep the piano roll roomy


def clean_menu(items):
    """Drop left-out entries (False) and tidy the lines: none at the ends, none twice in a row."""
    out = []
    for item in items:
        if item is False:
            continue
        if item is None and (not out or out[-1] is None):
            continue
        out.append(item)
    while out and out[-1] is None:
        out.pop()
    return out


# The roll's right-click menu has many whole-track tools; on a short screen it ran off the bottom. These are folded into sub-menus.
MENU_GROUPS = (("Move all the notes", ("Move all notes", "Keep notes in the scale", "Turn the tune upside down", "Slide the tune later")),
               ("Timing and feel", ("Humanize", "Quantize", "Join notes that touch", "Play the notes backwards", "Make the notes flow", "Make the notes short")),
               ("Loudness of all the notes", ("Accent the beats", "Vary the loudness", "Give every note the same loudness")),
               ("Repeat, double and cut", ("Repeat the picked", "Add the picked", "Cut the picked", "Loop the bars", "Echo the picked", "Make the picked notes twice", "Make the picked notes half", "Take the notes out of bar")),
               ("Make music from your notes", ("Give me a melody idea", "Add a bass line", "Add a harmony", "Turn chords into an arpeggio", "Strum the chords")))


def group_menu(items):
    """Fold the whole-track tools of a menu into the MENU_GROUPS sub-menus (each sub-menu sits where its first tool was)."""
    out, subs = [], {}
    for item in items:
        if item and not isinstance(item[1], list):
            name = next((n for n, prefixes in MENU_GROUPS if item[0].startswith(prefixes)), None)
            if name is not None:
                if name not in subs:
                    subs[name] = []
                    out.append((name, subs[name]))
                subs[name].append(item)
                continue
        out.append(item)
    return clean_menu(out)


class StudioPage:
    def __init__(self, app):
        self.app = app
        self.taps = []
        self.canvas = None            # there is no piano roll until the page is built (menus and measuring must cope with that)
        if getattr(app, "project", None) is None:
            app.project = studio.new_project()
            app.project_path = None
            app.project_dirty = False
            app.studio_undo = []
            app.studio_redo = []
            app.studio_selected = 0
            app.studio_page_start = 0     # first bar shown
            app.studio_low = 48           # lowest pitch shown (C3)
            app.studio_view = 2           # bars shown at once
            app.studio_brush = tk.IntVar(value=1)   # drum step strength: 1 normal, 2 accent, 3 ghost
            app.studio_pad = "kick"       # the pad whose settings are shown
            app.studio_len = tk.IntVar(value=1)
        self.play_started = None
        self.play_len = 0.0
        self.loop_len = None

    # ---- small helpers ----

    @property
    def p(self):
        return self.app.project

    @property
    def view(self):
        """How many bars the editor shows right now."""
        return min(self.app.studio_view, self.p.bars)

    def track(self):
        a = self.app
        a.studio_selected = min(a.studio_selected, len(self.p.tracks) - 1)
        return self.p.tracks[a.studio_selected]

    @property
    def row_h(self):
        """How tall each piano-roll row is (the Zoom up/down choice in the roll menu)."""
        return getattr(self.app, "studio_row_h", ROW_H)

    def roll_zoom(self, delta):
        a = self.app
        sizes = (10, 12, 14, 16, 18, 22)
        now = min(sizes, key=lambda v: abs(v - self.row_h))
        a.studio_row_h = sizes[max(0, min(len(sizes) - 1, sizes.index(now) + delta))]
        a.set_status(f"Rows are {a.studio_row_h} pixels tall." if a.studio_row_h != ROW_H else "Rows are back to the normal height.")
        a.show_page("studio")

    def edit(self):
        """Call before changing the song: remembers it for Undo and marks it as changed."""
        a = self.app
        a.studio_undo.append(studio.copy_project(self.p))
        del a.studio_undo[:-50]
        a.studio_redo = []                                         # a new change ends the way forward
        a.project_dirty = True

    def undo(self):
        a = self.app
        if a.studio_undo:
            a.studio_redo = getattr(a, "studio_redo", []) + [studio.copy_project(self.p)]
            a.project = a.studio_undo.pop()
            a.project_dirty = True
            self.app.show_page("studio")
        else:
            a.set_status("Nothing to undo.")

    def redo(self):
        """Put back what Undo took away (Ctrl+Shift+Z, or Ctrl+Y; Cmd on a Mac)."""
        a = self.app
        if getattr(a, "studio_redo", None):
            a.studio_undo.append(studio.copy_project(self.p))
            a.project = a.studio_redo.pop()
            a.project_dirty = True
            self.app.show_page("studio")
        else:
            a.set_status("Nothing to redo.")

    # ---- the page ----

    def build(self):
        from .gui import FlatButton
        a, c, p = self.app, self.app.c, self.p
        # a slim bar on top: the way back, the song's name, and the files
        bar = tk.Frame(a.main, bg=c["bg"])
        bar.pack(fill="x", pady=(0, 8), padx=(0, 6))
        FlatButton(bar, "< Back", a.leave_studio, a, kind="ghost").pack(side="left")
        try:
            self.bar_icon = a.logo_canvas(bar, 32, c["bg"])             # drawn at exactly 32 px (vector on a Mac), never a shrunk big picture
            self.bar_icon.pack(side="left", padx=(10, 0))
        except Exception:                                               # no icon file: the title is enough
            self.bar_icon = None
        a.label(bar, "FirstNote Studio", "h2").pack(side="left", padx=(8, 12))
        self.name_label = a.label(bar, "", "small")
        self.name_label.pack(side="left")
        for text, fn in reversed([("New", self.new), ("Open...", self.open_song), ("Recent", None), ("Save", self.save_song)]):
            btn = FlatButton(bar, text, fn or (lambda: None), a, kind="secondary")
            btn.pack(side="right", padx=(6, 0))
            if fn is None:                                           # the Recent button opens a menu where it was pressed
                btn.command = lambda b=btn: self.recent_menu(b)
        tk.Frame(bar, bg=c["line"], width=1, height=26).pack(side="right", padx=(12, 6))
        for text, fn in reversed([("WAV...", self.export_wav), ("MIDI...", self.export_midi)]):
            FlatButton(bar, text, fn, a, kind="secondary").pack(side="right", padx=(6, 0))
        self.update_name()

        # the transport: play, tempo, length
        top = a.card(a.main, pady=(0, 10))
        row = tk.Frame(top, bg=c["card"])
        row.pack(fill="x")
        self.play_btn = FlatButton(row, "Play", self.toggle_play, a, glyph="play")
        self.play_btn.pack(side="left")
        FlatButton(row, "Stop", self.stop, a, kind="secondary").pack(side="left", padx=4)
        undo_box = tk.Frame(row, bg=c["entry"], padx=2, pady=2)               # Undo and Redo side by side as one small control
        undo_box.pack(side="left")
        for text, fn in (("Undo", self.undo), ("Redo", self.redo)):
            chip = tk.Label(undo_box, text=text, width=4, cursor="hand2", font=a.f_small, pady=4, bg=c["card2"], fg=c["text"])
            chip.pack(side="left", padx=1)
            chip.bind("<Button-1>", lambda e, f=fn: f())
        self.clock = tk.Label(row, text="1 . 1", width=5, font=a.f_lcd, bg=c["entry"], fg=c["accent"], pady=5, highlightthickness=1, highlightbackground=c["line"])
        self.clock.pack(side="left", padx=(8, 4))
        from .widgets import LevelMeter
        self.meter = LevelMeter(row, a, width=20)
        self.meter.pack(side="left", padx=(0, 8))
        tempo_label = a.label(row, "Tempo", "small", cursor="hand2")
        tempo_label.pack(side="left")
        tempo_label.bind("<Button-1>", lambda ev: self.tap())          # click the word (or press T) in time with the beat
        self.bpm = tk.StringVar(value=f"{p.bpm:g}")
        e = a.entry(row, self.bpm, width=4)
        e.pack(side="left", padx=(4, 6), ipady=3)
        self.tempo_entry = e
        e.bind("<Return>", lambda ev: (self.set_tempo(), a.root.focus_set()))
        e.bind("<FocusOut>", lambda ev: self.set_tempo())
        a.label(row, "Bars", "small").pack(side="left")
        self.bars = tk.IntVar(value=p.bars)
        seg = tk.Frame(row, bg=c["entry"], padx=2, pady=2)
        seg.pack(side="left", padx=(6, 0))
        self.bar_chips = {}
        for n in studio.BAR_CHOICES:
            chip = tk.Label(seg, text=str(n), width=2, cursor="hand2", font=a.f_small, pady=3)
            chip.pack(side="left", padx=0)
            chip.bind("<Button-1>", lambda e, k=n: (self.bars.set(k), self.set_bars()))
            self.bar_chips[n] = chip
        self.bars.trace_add("write", lambda *_: self.paint_bar_chips())
        self.paint_bar_chips()
        a.label(row, "Swing", "small").pack(side="left", padx=(8, 0))
        from .widgets import FlatSlider
        self.swing_label = tk.Label(row, text=f"{p.swing * 100:.0f}%", width=3, font=a.f_small, bg=c["card"], fg=c["muted"])
        FlatSlider(row, a, 0, 50, p.swing * 100, self.set_swing, width=34, on_press=self.edit).pack(side="left", padx=(4, 0))
        self.swing_label.pack(side="left")
        self.mode = tk.StringVar(value=getattr(a, "studio_mode", "edit"))
        a.segment(row, (("edit", "Edit"), ("mixer", "Mixer")), self.mode, self.set_mode).pack(side="right")

        cols = tk.Frame(a.main, bg=c["bg"])
        cols.pack(fill="both", expand=True)
        left = tk.Frame(cols, bg=c["bg"], width=280)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        self.inspector_box = None
        if getattr(a, "studio_inspector", False) and a.root.winfo_width() < INSPECTOR_MIN_WINDOW:
            a.studio_inspector = False                            # the window shrank: the button must not say "on" with no panel
        if getattr(a, "studio_inspector", False) and getattr(a, "studio_mode", "edit") == "edit":
            self.inspector_box = tk.Frame(cols, bg=c["bg"], width=INSPECTOR_W)
            self.inspector_box.pack(side="right", fill="y", padx=(10, 0))
            self.inspector_box.pack_propagate(False)
        right = tk.Frame(cols, bg=c["bg"])
        right.pack(side="left", fill="both", expand=True)
        self.left = left
        self.build_tracks()
        self.fit_left()
        for ms in (20, 120):                                     # the cards settle their size a moment after they are built
            left.after(ms, self.fit_left)
        self.editor_card = a.card(right, pady=(0, 0))
        self.build_editor()
        if self.inspector_box is not None:
            self.build_inspector()

    def fit_left(self):
        """Keep the track list as tall as its cards need, so a short editor beside it (a recording) never cuts it short."""
        try:
            left = self.left
            left.update_idletasks()
            kids = left.winfo_children()
            if kids:
                want = max(kids[0].winfo_reqheight(), 10)
                if int(left["height"]) != want:
                    left.configure(height=want)
        except tk.TclError:
            pass                                                  # the page was rebuilt meanwhile

    def toggle_inspector(self):
        a = self.app
        if not getattr(a, "studio_inspector", False) and a.root.winfo_width() < INSPECTOR_MIN_WINDOW:
            a.set_status(f"Make the window wider (at least {INSPECTOR_MIN_WINDOW} pixels) to show the inspector.")
            return
        a.studio_inspector = self.inspector_box is None            # follow what is really on screen
        a.set_status("Ready. Your music stays on this computer.")   # the old 'make the window wider' hint must not stay
        a.show_page("studio")

    def build_inspector(self):
        """A side panel about the picked track (the idea of a 'channel inspector'): name, sound, level, effects in order, quick actions."""
        from .gui import FlatButton
        a, c = self.app, self.app.c
        t, k = self.track(), a.studio_selected
        box = a.card(self.inspector_box, pady=(0, 0))
        a.caption(box, "Inspector").pack(anchor="w")
        tk.Frame(box, bg=track_color(k, t), height=3).pack(fill="x", pady=(6, 8))
        name = tk.Label(box, text=t.name, anchor="w", cursor="hand2", font=a.f_h2, bg=c["card"], fg=c["text"])
        name.pack(fill="x")
        name.bind("<Button-1>", lambda e: self.rename(k))
        kind = {"melody": "Notes", "drums": "Drums", "audio": "Recording"}[t.kind]
        a.label(box, f"{kind}  ·  click the name to rename", "small", wraplength=INSPECTOR_W - 40).pack(anchor="w", pady=(0, 8))
        if t.kind == "melody":
            a.caption(box, "Sound").pack(anchor="w")
            FlatButton(box, instruments.label(t.sound)[:22], lambda: self.open_sounds(t), a, kind="secondary").pack(fill="x", pady=(4, 8))
        a.caption(box, "Volume").pack(anchor="w")
        vol = tk.Frame(box, bg=c["card"])
        vol.pack(fill="x", pady=(2, 0))
        self.slider(vol, t)
        a.caption(box, "Pan").pack(anchor="w", pady=(6, 0))
        pan = tk.Frame(box, bg=c["card"])
        pan.pack(fill="x", pady=(2, 0))
        from .widgets import FlatSlider
        sl = FlatSlider(pan, a, -100, 100, t.pan * 100, lambda v: self.set_pan(t, v), width=84, on_press=self.edit)
        sl.pack(side="left", padx=6)
        sl.bind("<Double-Button-1>", lambda e: (self.set_pan(t, 0), sl.set(0)), add="+")
        self.pan_text = a.label(pan, "centre" if not t.pan else f"{abs(t.pan) * 100:.0f}% {'left' if t.pan < 0 else 'right'}", "small")
        self.pan_text.pack(side="left")
        row = tk.Frame(box, bg=c["card"])
        row.pack(fill="x", pady=(10, 4))
        for text, attr in (("Mute", "mute"), ("Solo", "solo")):
            on = getattr(t, attr)
            FlatButton(row, text, lambda at=attr: self.flip(t, at), a, kind="primary" if on else "secondary").pack(side="left", padx=(0, 6))
        a.caption(box, "Effects, in order").pack(anchor="w", pady=(10, 2))
        effects_on = rack.clean_rack(t.rack)
        if not effects_on:
            a.label(box, "None yet", "small").pack(anchor="w")
        for e in effects_on:
            line = tk.Frame(box, bg=c["card"])
            line.pack(fill="x", pady=1)
            dot = tk.Label(line, text="●", font=a.f_small, bg=c["card"], fg=c["accent"] if e["on"] else c["muted"])
            dot.pack(side="left")
            lab = tk.Label(line, text=rack.EFFECTS[e["type"]]["name"], font=a.f_small, bg=c["card"], fg=c["text"] if e["on"] else c["muted"], cursor="hand2")
            lab.pack(side="left", padx=4)
            for w in (dot, lab):
                w.bind("<Button-1>", lambda ev, tr=t: self.open_rack(tr))
        add = FlatButton(box, "+ Add effect", lambda: None, a, kind="secondary")
        add.pack(fill="x", pady=(8, 4))
        add.command = lambda: self.add_effect_menu(t, add)
        if t.kind == "audio" and t.audio is not None and not any(e["type"] == "denoise" for e in t.rack):
            FlatButton(box, "Denoise this recording", lambda: self.add_denoise(t), a).pack(fill="x", pady=(4, 0))
        FlatButton(box, "Open effects rack...", lambda: self.open_rack(t), a, kind="ghost").pack(fill="x", pady=(8, 0))

    def add_effect_menu(self, t, button):
        """A menu of every effect, grouped; picking one puts it at the end of the track's rack."""
        a = self.app
        menu = tk.Menu(a.root, tearoff=0, font=a.f_small)
        groups = {}
        for key, e in rack.EFFECTS.items():
            groups.setdefault(e["group"], []).append((e["name"], key))
        for group in sorted(groups):
            sub = tk.Menu(menu, tearoff=0, font=a.f_small)
            for name, key in sorted(groups[group]):
                sub.add_command(label=name, command=lambda key=key: self.add_effect(t, key))
            menu.add_cascade(label=group, menu=sub)
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def add_effect(self, t, key):
        if len(t.rack) >= rack.MAX_SLOTS:
            self.app.set_status("That track already has the most effects it can hold.")
            return
        self.edit()
        t.rack.append(rack.new_effect(key))
        a = self.app
        a.show_page("studio")

    def set_mode(self):
        """Switch the right-hand panel between the note editor and the mixer."""
        self.app.studio_mode = self.mode.get()
        self.build_editor()

    def paint_bar_chips(self):
        c = self.app.c
        for n, chip in self.bar_chips.items():
            on = n == self.bars.get()
            chip.config(bg=c["accent"] if on else c["entry"], fg=c["on_accent"] if on else c["muted"])

    def update_name(self):
        a = self.app
        name = os.path.basename(a.project_path) if a.project_path else "New song"
        self.name_label.config(text=name + ("  -  not saved" if a.project_dirty else ""))

    # ---- track list (mixer) ----

    def build_tracks(self):
        from .gui import FlatButton
        a, c = self.app, self.app.c
        box = a.card(self.left, pady=(0, 0))
        head = tk.Frame(box, bg=c["card"])
        head.pack(fill="x")
        a.caption(head, "Tracks").pack(side="left")
        FlatButton(head, "+ Melody", lambda: self.add("melody"), a, kind="secondary").pack(side="right")
        more = tk.Frame(box, bg=c["card"])
        more.pack(fill="x", pady=(6, 4))
        FlatButton(more, "Record a take", a.open_recorder, a, kind="secondary", glyph="record").pack(side="left")
        if not any(t.kind == "drums" for t in self.p.tracks):
            FlatButton(more, "+ Drums", lambda: self.add("drums"), a, kind="secondary").pack(side="left", padx=6)
        for i, t in enumerate(self.p.tracks):
            sel = i == a.studio_selected
            outer = tk.Frame(box, bg=c["card2"] if sel else c["card"])
            outer.pack(fill="x", pady=3)
            tk.Frame(outer, bg=track_color(i, t), width=6).pack(side="left", fill="y")
            strip = tk.Frame(outer, bg=outer["bg"], padx=8, pady=6)
            strip.pack(side="left", fill="x", expand=True)
            l1 = tk.Frame(strip, bg=strip["bg"])
            l1.pack(fill="x")
            kind = {"melody": "notes", "drums": "drums", "audio": "audio"}[t.kind]
            name = tk.Label(l1, text=t.name if len(t.name) <= 9 else t.name[:8] + "…", anchor="w", cursor="hand2", font=a.f_button,
                            bg=strip["bg"], fg=c["text"] if sel else c["muted"])
            name.pack(side="left")
            tk.Label(l1, text=kind, font=a.f_small, bg=strip["bg"], fg=c["muted"]).pack(side="left", padx=6)
            if len(self.p.tracks) > 1:
                x = tk.Label(l1, text="x", cursor="hand2", font=a.f_button, bg=strip["bg"], fg=c["muted"])
                x.pack(side="right")
                x.bind("<Button-1>", lambda e, k=i: self.remove(k))
            for text, attr in (("S", "solo"), ("M", "mute")):
                on = getattr(t, attr)
                b = tk.Label(l1, text=text, width=3, cursor="hand2", font=a.f_button,
                             bg=(c["warn"] if attr == "solo" else c["bad"]) if on else c["entry"], fg=c["on_accent"] if on else c["muted"])
                b.pack(side="right", padx=2)
                b.bind("<Button-1>", lambda e, tr=t, at=attr: self.flip(tr, at))
            for w in (strip, l1, name):
                w.bind("<Button-1>", lambda e, k=i: self.select(k))
            for w in (outer, strip, l1, name):
                a.bind_context(w, lambda e, k=i: self.track_menu(k))
            l2 = tk.Frame(strip, bg=strip["bg"])
            l2.pack(fill="x", pady=(4, 0))
            if t.kind == "melody":
                short = instruments.label(t.sound)
                short = short if len(short) <= 13 else short[:12] + "…"
                pick = tk.Label(l2, text=short, width=10, anchor="w", padx=6, pady=3, cursor="hand2",
                                font=a.f_small, bg=c["entry"], fg=c["text"])
                pick.pack(side="left", padx=(0, 6))
                pick.bind("<Button-1>", lambda e, tr=t: self.open_sounds(tr))
            else:
                tk.Label(l2, text=(t.kit.capitalize() + " kit") if t.kind == "drums" else "Recording", width=10, anchor="w", padx=6, pady=3,
                         font=a.f_small, bg=strip["bg"], fg=c["muted"]).pack(side="left", padx=(0, 6))
            self.slider(l2, t)
        n = len(rack.active(self.p.master))
        FlatButton(box, "Presets...", lambda: self.open_presets(), a, kind="secondary").pack(fill="x", pady=(10, 4))
        FlatButton(box, "Master effects" + (f" ({n})" if n else ""), lambda: self.open_rack("master"), a, kind="secondary").pack(fill="x", pady=(0, 4))
        if sum(1 for t in self.p.tracks if t.kind == "audio" and t.audio is not None) >= 2:
            FlatButton(box, "Comp takes...", self.open_comp, a, kind="secondary").pack(fill="x", pady=(0, 4))
        FlatButton(box, "Inspector " + ("on" if self.inspector_box is not None else "off"), self.toggle_inspector, a, kind="secondary").pack(fill="x", pady=(0, 4))
        FlatButton(box, "Volume lane " + ("on" if getattr(a, "studio_lane", False) else "off"), self.toggle_lane, a, kind="secondary").pack(fill="x", pady=(0, 4))
        FlatButton(box, "Check this project", self.check_song, a).pack(fill="x", pady=(2, 2))

    def slider(self, parent, t):
        """A small volume slider for a track."""
        from .widgets import FlatSlider
        sl = FlatSlider(parent, self.app, 0, 100, t.volume * 100, lambda v: self.set_volume(t, v), width=84, on_press=self.edit)
        sl.pack(side="left", padx=6)

    # ---- editor for the selected track ----

    def build_editor(self):
        from .gui import FlatButton
        a, c = self.app, self.app.c
        for w in self.editor_card.winfo_children():
            w.destroy()
        t = self.track()
        self.mixer = None
        if getattr(a, "studio_mode", "edit") == "mixer":
            from .mixer_page import MixerView
            self.canvas = None
            self.mixer = MixerView(self, self.editor_card)
            return
        head = tk.Frame(self.editor_card, bg=c["card"])
        head.pack(fill="x")
        a.label(head, t.name, "h2").pack(side="left")
        if t.kind != "audio":
            self.instrument_card(t)
        if t.kind == "audio":
            n = 0 if t.audio is None else len(t.audio) / studio.SR
            a.label(self.editor_card, f"A recording, {n:.0f} seconds long. It plays from the start of the song. "
                    "Use Turn into notes to change what you hummed into a melody track.", "small",
                    wraplength=600).pack(anchor="w", pady=(6, 8))
            row = tk.Frame(self.editor_card, bg=c["card"])
            row.pack(anchor="w")
            FlatButton(row, "Turn into notes", self.audio_to_notes, a).pack(side="left")
            FlatButton(row, "Rack" + (f" ({len(rack.active(t.rack))})" if rack.active(t.rack) else ""), lambda: self.open_rack(t), a, kind="secondary").pack(side="left", padx=8)
            self.canvas = None
            return
        self.bar_label = a.label(head, "", "small")
        self.bar_label.pack(side="right", padx=8)
        FlatButton(head, "Next", lambda: self.page(+1), a, kind="secondary").pack(side="right")
        FlatButton(head, "Zoom +", lambda: self.zoom(-1), a, kind="secondary").pack(side="right", padx=(0, 14))
        FlatButton(head, "Zoom -", lambda: self.zoom(+1), a, kind="secondary").pack(side="right", padx=(0, 6))
        FlatButton(head, "Earlier", lambda: self.page(-1), a, kind="secondary").pack(side="right", padx=6)
        opts = tk.Frame(self.editor_card, bg=c["card"])
        opts.pack(fill="x", pady=(8, 0))
        if t.kind == "melody":
            a.caption(opts, "Length").pack(side="left", padx=(0, 8))
            a.segment(opts, ((1, "1/16"), (2, "1/8"), (4, "1/4"), (8, "1/2"), (16, "whole")), a.studio_len).pack(side="left")
            FlatButton(opts, "Oct +", lambda: self.shift(12), a, kind="secondary").pack(side="right")
            FlatButton(opts, "Oct -", lambda: self.shift(-12), a, kind="secondary").pack(side="right", padx=6)
        else:
            a.label(opts, "Kit", "small").pack(side="left", padx=(0, 6))
            for kit in drums.KIT_NAMES:
                on = kit == t.kit
                tag = tk.Label(opts, text=kit, cursor="hand2", font=a.f_small, padx=8, pady=4,
                               bg=c["accent"] if on else c["card2"], fg=c["on_accent"] if on else c["text"])
                tag.pack(side="left", padx=(0, 6))
                tag.bind("<Button-1>", lambda e, k=kit: self.set_kit(k))
            hit = tk.Frame(self.editor_card, bg=c["card"])
            hit.pack(fill="x", pady=(4, 0))
            a.caption(hit, "Hit strength").pack(side="left", padx=(0, 8))
            a.segment(hit, ((1, "normal"), (2, "accent (loud)"), (3, "ghost (soft)")), a.studio_brush).pack(side="left")
            row2 = tk.Frame(self.editor_card, bg=c["card"])
            row2.pack(fill="x", pady=(6, 0))
            a.label(row2, "Presets", "small").pack(side="left", padx=(0, 6))
            names = list(studio.DRUM_PRESETS)
            rows = [row2]
            for k, name in enumerate(names):
                if k // 6 >= len(rows):                                  # six to a line, so the window never has to be wider
                    rows.append(tk.Frame(self.editor_card, bg=c["card"]))
                    rows[-1].pack(fill="x", pady=(4, 0))
                tag = tk.Label(rows[k // 6], text=name, cursor="hand2", font=a.f_small, padx=8, pady=4,
                               bg=c["card2"], fg=c["text"])
                tag.pack(side="left", padx=(0, 6))
                tag.bind("<Button-1>", lambda e, n=name: self.drum_preset(n))
        lane_on = getattr(a, "studio_lane", False) and t.kind != "audio"
        if t.kind == "melody":
            FlatButton(opts, "Clear", self.clear_track, a, kind="secondary").pack(side="right", padx=(0, 6))
        else:
            FlatButton(head, "Clear", self.clear_track, a, kind="secondary").pack(side="right", padx=(0, 6))
        h = ROWS * self.row_h if t.kind == "melody" else len(studio.DRUMS) * PAD_H
        self.canvas = tk.Canvas(self.editor_card, height=h, bg=c["entry"], highlightthickness=0)
        self.canvas.pack(fill="x", pady=(6, 0))
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<B1-Motion>", self.band_drag)
        self.canvas.bind("<ButtonRelease-1>", self.band_release)
        a.bind_context(self.canvas, lambda e: group_menu(self.roll_menu(e)))
        self.overview = None
        if t.kind != "audio" and self.p.bars >= 4:
            self.overview = tk.Canvas(self.editor_card, height=OVER_H, bg=c["entry"], highlightthickness=0, cursor="hand2")
            self.overview.pack(fill="x", pady=(10, 0), before=self.canvas)            # the whole song at a glance, click to jump
            self.overview.bind("<Configure>", lambda e: self.draw_overview())
            self.overview.bind("<Button-1>", self.overview_click)
            self.overview.bind("<B1-Motion>", self.overview_click)
        self.sections = None
        if t.kind != "audio":
            self.sections = tk.Canvas(self.editor_card, height=SECT_H, bg=c["entry"], highlightthickness=0, cursor="hand2")
            self.sections.pack(fill="x", pady=(6 if self.overview is not None else 10, 0), before=self.canvas)          # bar numbers and the named parts, right above the notes
            self.sections.bind("<Configure>", lambda e: self.draw_sections())
            self.sections.bind("<Button-1>", lambda e: self.app.popup_menu(self.sections_menu(e), e))
            a.bind_context(self.sections, self.sections_menu)
        self.lane = None
        if lane_on:
            self.lane = tk.Canvas(self.editor_card, height=LANE_H, bg=c["entry"], highlightthickness=0, cursor="crosshair")
            self.lane.pack(fill="x", pady=(8, 0), before=self.canvas)        # above the roll, so it is never pushed off the bottom
            self.lane.bind("<Configure>", lambda e: self.draw_lane())
            self.lane.bind("<Button-1>", self.lane_press)
            self.lane.bind("<B1-Motion>", self.lane_drag)
            self.lane.bind("<ButtonRelease-1>", self.lane_release)
            a.bind_context(self.lane, self.lane_menu)
        self.lane_drag_index = None
        self.pad_box = None
        if t.kind == "drums":
            self.pad_box = tk.Frame(self.editor_card, bg=c["card"])
            self.pad_box.pack(fill="x", pady=(8, 0))
            self.build_pad_panel()
        self.update_bar_label()

    # ---- the strip with bar numbers and the named parts of the song (Intro, Verse, Chorus...) ----

    def draw_overview(self):
        """The whole song in one strip: a row per note or drum track, a block per bar (brighter when busier), and the bars on screen outlined."""
        cv = getattr(self, "overview", None)
        if cv is None:
            return
        a, c, p = self.app, self.app.c, self.p
        from .gui import mix
        cv.delete("all")
        w = max(cv.winfo_width(), 200)
        cv.create_text(6, OVER_H / 2, text="Song", anchor="w", fill=c["muted"], font=a.f_small)
        x0 = KEY_W if self.track().kind != "drums" else PAD_KEY_W
        cw = (w - x0 - 2) / p.bars
        rows = [i for i, t in enumerate(p.tracks) if t.kind in ("melody", "drums")]
        rh = (OVER_H - 8) / max(1, len(rows))
        for b in range(p.bars):
            for r, (i, n) in enumerate(x for x in studio.bar_density(p, b)):
                level = min(1.0, n / 8)
                if level > 0:
                    cv.create_rectangle(x0 + b * cw + 1, 4 + r * rh, x0 + (b + 1) * cw - 1, 4 + (r + 1) * rh - 1,
                                        fill=mix(track_color(i, p.tracks[i]), c["entry"], 0.25 + 0.75 * level), outline="")
        first, shown = a.studio_page_start, self.view
        cv.create_rectangle(x0 + first * cw, 1, x0 + min(p.bars, first + shown) * cw, OVER_H - 1, outline=c["accent"], width=2)

    def overview_click(self, event):
        a, p = self.app, self.p
        x0 = KEY_W if self.track().kind != "drums" else PAD_KEY_W
        cw = (max(self.overview.winfo_width(), 200) - x0 - 2) / p.bars
        bar = max(0, min(p.bars - 1, int((event.x - x0) // cw)))
        a.studio_page_start = bar - bar % self.view
        self.update_bar_label()
        self.draw()

    def section_bar(self, x):
        steps, x0, sw = self.geometry()
        bar = self.app.studio_page_start + int((x - x0) // (sw * 16))
        return max(0, min(self.p.bars - 1, bar))

    def draw_sections(self):
        cv = getattr(self, "sections", None)
        if cv is None or not cv.winfo_exists():                    # the strip is gone (another view is showing): nothing to draw
            return
        a, c, p = self.app, self.app.c, self.p
        from .gui import mix
        cv.delete("all")
        steps, x0, sw = self.geometry()
        w = max(cv.winfo_width(), 200)
        first = a.studio_page_start
        shown = steps // 16
        cv.create_rectangle(0, 0, x0, SECT_H, fill=c["card2"], outline="")
        cv.create_text(6, SECT_H / 2, text="Parts", anchor="w", fill=c["muted"], font=a.f_small)
        marks = p.sections + [[p.bars, ""]]
        for (b, name), (nb, _) in zip(marks, marks[1:]):
            lo, hi = max(b, first), min(nb, first + shown)
            if lo >= hi:
                continue
            colour = track_color(studio.SECTION_NAMES.index(name) if name in studio.SECTION_NAMES else len(name))
            xa, xb = x0 + (lo - first) * 16 * sw, x0 + (hi - first) * 16 * sw
            cv.create_rectangle(xa + 1, 3, xb - 1, SECT_H - 3, fill=mix(colour, c["entry"], 0.72), outline=mix(colour, c["entry"], 0.4))
            cv.create_text(xa + 7, SECT_H / 2, text=name if b >= first else "< " + name, anchor="w", fill=c["text"], font=a.f_small)
        for i in range(shown):
            x = x0 + i * 16 * sw
            cv.create_line(x, SECT_H - 7, x, SECT_H, fill=c["muted"])
            cv.create_text(x + 3, SECT_H - 3, text=str(first + i + 1), anchor="sw", fill=c["muted"], font=a.f_small) if not any(first + i == b for b, _ in p.sections) else None
        rb = getattr(self, "range_bars", None)
        if rb:                                                       # only some bars are playing: a bright line under them
            xa = x0 + max(0, rb[0] - first) * 16 * sw
            xb = x0 + min(shown, max(0, rb[1] - first)) * 16 * sw
            if xb > xa:
                cv.create_rectangle(xa, SECT_H - 4, xb, SECT_H - 1, fill=c["accent"], outline="")
        tags = [t for t, on in (("LOOP", getattr(a, "studio_loop", False)), ("CLICK", getattr(a, "studio_click", False)), ("COUNT-IN", getattr(a, "studio_countin", False)), ("FADE OUT", bool(p.fade))) if on]
        if tags:
            cv.create_text(w - 8, SECT_H / 2, text="  ".join(tags), anchor="e", fill=c["accent"], font=a.f_small)
        if not p.sections:
            cv.create_text(x0 + 10, SECT_H / 2, text="Click here to name a part of the song (Intro, Verse, Chorus...)", anchor="w", fill=c["muted"], font=a.f_small)

    def sections_menu(self, event):
        bar = self.section_bar(event.x)
        here = next((n for b, n in self.p.sections if b == bar), None)
        items = [(f"{n} starts at bar {bar + 1}", lambda n=n: self.section_edit("set", bar, n)) for n in studio.SECTION_NAMES]
        items.append((f"Name it myself (bar {bar + 1})...", lambda: self.section_edit("ask", bar)))
        part = None
        for k, (b0, nm) in enumerate(self.p.sections):
            if b0 <= bar:
                part = (b0, self.p.sections[k + 1][0] if k + 1 < len(self.p.sections) else self.p.bars, nm)
        copies = [("Play the whole song again, straight after (twice as long)", self.double_song),
                  (f"Copy bar {bar + 1} to the next bar", lambda: self.copy_edit(bar, 1, bar + 1)),
                  (f"Fill the rest of the song with bar {bar + 1}", lambda: self.copy_edit(bar, 1, "fill"))]
        if part is not None:
            copies.insert(0, (f"Repeat '{part[2]}' (bars {part[0] + 1} to {part[1]}) right after it", lambda: self.copy_edit(part[0], part[1] - part[0], part[1])))
        a = self.app
        switches = [("Loop the song: " + ("turn off" if getattr(a, "studio_loop", False) else "turn on"), lambda: self.switch("studio_loop", "Loop")),
                    ("Click (metronome) while playing: " + ("turn off" if getattr(a, "studio_click", False) else "turn on"), lambda: self.switch("studio_click", "Click")),
                    ("Count-in (one bar of clicks first): " + ("turn off" if getattr(a, "studio_countin", False) else "turn on"), lambda: self.switch("studio_countin", "Count-in"))]
        keys = [("Move the whole song to another key", [("Up a step (2 semitones)", lambda: self.song_key(2)),
                                                          ("Down a step (2 semitones)", lambda: self.song_key(-2)),
                                                          ("Up a fifth (7 semitones)", lambda: self.song_key(7)),
                                                          ("Down a fifth (7 semitones)", lambda: self.song_key(-7))])]
        fades = [("Fade out at the end: " + {0: "off", 1: "the last bar", 2: "the last two bars"}[self.p.fade],
                  [(label, lambda v=v: self.set_fade(v)) for v, label in ((0, "No fade"), (1, "Fade out over the last bar"), (2, "Fade out over the last two bars"))])]
        only = [(f"Play only bar {bar + 1}", lambda: (self.stop(), self.play(bar, bar + 1, False))),
                (f"Loop bar {bar + 1} again and again", lambda: (self.stop(), self.play(bar, bar + 1, True)))]
        if part is not None:
            only = [(f"Play only '{part[2]}' (bars {part[0] + 1} to {part[1]})", lambda: (self.stop(), self.play(part[0], part[1], False))),
                    (f"Loop '{part[2]}' again and again", lambda: (self.stop(), self.play(part[0], part[1], True)))] + only
        facts = [("Song facts (length, tracks, notes, key)", lambda: self.app.set_status(studio.song_facts(self.p)))]
        items = [(f"Play from bar {bar + 1}", lambda: (self.stop(), self.play(bar)))] + only + switches + fades + [None] + facts + copies + [None] + keys + [None] + items
        if here is not None:
            items += [None, (f"Remove '{here}' at bar {bar + 1}", lambda: self.section_edit("remove", bar))]
        if self.p.sections:
            items += [None, ("Remove all parts", lambda: self.section_edit("clear", bar))]
        return items

    def double_song(self):
        self.edit()
        n = studio.double_song(self.p)
        if not n:
            self.app.studio_undo.pop()
            self.app.set_status("The song is empty or already as long as it can be (32 bars).")
            return
        self.app.show_page("studio")
        self.app.set_status(f"The song now plays twice over: {n} bars.")

    def set_fade(self, bars):
        self.edit()
        self.p.fade = bars
        self.app.set_status("The song fades out over its last %s." % {1: "bar", 2: "two bars"}[bars] if bars else "No fade at the end.")
        self.draw_sections()

    def set_scale(self, key):
        a = self.app
        a.studio_scale = key
        a.set_status("Notes of the scale are light, the others dark." if key else "Scale highlight off.")
        self.draw()

    def switch(self, name, label):
        a = self.app
        setattr(a, name, not getattr(a, name, False))
        a.set_status(f"{label} is {'on' if getattr(a, name) else 'off'}. It starts with the next Play.")
        self.draw_sections()

    def copy_edit(self, first, count, dest):
        self.edit()
        if dest == "fill":
            done = 0
            for d in range(first + 1, self.p.bars):
                done += studio.copy_bars(self.p, first, 1, d)
        else:
            done = studio.copy_bars(self.p, first, count, dest)
        if not done:
            self.app.studio_undo.pop()
            self.app.set_status("There is no room: make the song longer first (the Bars switch).")
            return
        self.app.project_dirty = True
        self.app.set_status(f"Copied {done} bar{'s' if done != 1 else ''}.")
        self.draw()

    def section_edit(self, what, bar, name=None):
        p = self.p
        if what == "ask":
            from tkinter import simpledialog
            name = simpledialog.askstring("Name a part", "Name of the part that starts here:", parent=self.app.root)
            if not name or not name.strip():
                return
            what = "set"
        self.edit()
        try:
            if what == "set":
                studio.section_set(p, bar, name)
            elif what == "remove":
                studio.section_remove(p, bar)
            else:
                p.sections = []
        except ValueError as err:
            self.app.studio_undo.pop()
            self.app.set_status(str(err))
            return
        self.app.project_dirty = True
        self.draw_sections()

    # ---- the volume lane (automation of the track's volume along the song) ----

    def toggle_lane(self):
        a = self.app
        a.studio_lane = not getattr(a, "studio_lane", False)
        a.show_page("studio")

    def lane_x(self, step):
        steps, x0, sw = self.geometry()
        return x0 + (step - self.app.studio_page_start * 16) * sw

    def lane_step(self, x):
        steps, x0, sw = self.geometry()
        return self.app.studio_page_start * 16 + (x - x0) / sw

    def draw_lane(self):
        cv = getattr(self, "lane", None)
        if cv is None:
            return
        a, c = self.app, self.app.c
        from .gui import mix
        cv.delete("all")
        t = self.track()
        steps, x0, sw = self.geometry()
        w = max(cv.winfo_width(), 200)
        top, bot = 8, LANE_H - 8
        y_of = lambda lv: bot - lv * (bot - top)
        for lv in (0, 0.5, 1.0):
            cv.create_line(x0, y_of(lv), w, y_of(lv), fill=mix(c["card2"], c["line"], 0.6))
        for s in range(0, steps + 1, 16):
            cv.create_line(x0 + s * sw, 0, x0 + s * sw, LANE_H, fill=mix(c["line"], c["muted"], 0.55))
        cv.create_text(6, LANE_H / 2, text="Volume", anchor="w", fill=c["muted"], font=a.f_small)
        col = track_color(a.studio_selected, self.track())
        if not t.auto:
            cv.create_text(x0 + 12, LANE_H / 2, text="Click to place volume points. They draw a line the track follows.", anchor="w",
                           fill=c["muted"], font=a.f_small)
            return
        pts = [(self.lane_x(pt[0]), y_of(pt[1])) for pt in t.auto]
        line = [(x0, pts[0][1])] + pts + [(w, pts[-1][1])]
        cv.create_line([v for xy in line for v in xy], fill=col, width=2)
        for x, y in pts:
            cv.create_oval(x - 5, y - 5, x + 5, y + 5, fill=c["card"], outline=col, width=2)

    def lane_hit(self, x, y):
        t = self.track()
        for i, pt in enumerate(t.auto):
            px, py = self.lane_x(pt[0]), (LANE_H - 8) - pt[1] * (LANE_H - 16)
            if abs(px - x) <= 8 and abs(py - y) <= 9:
                return i
        return None

    def lane_level(self, y):
        return min(1.0, max(0.0, ((LANE_H - 8) - y) / (LANE_H - 16)))

    def lane_press(self, event):
        t = self.track()
        steps, x0, sw = self.geometry()
        if event.x < x0:
            return
        self.edit()
        i = self.lane_hit(event.x, event.y)
        if i is None:
            snap = round(self.lane_step(event.x) * 2) / 2                   # half-step grid
            i = studio.auto_set(t, snap, self.lane_level(event.y), self.p.steps)
        self.lane_drag_index = i
        self.draw_lane()

    def lane_drag(self, event):
        t, i = self.track(), self.lane_drag_index
        if i is None or i >= len(t.auto):
            return
        step = min(self.p.steps, max(0.0, round(self.lane_step(event.x) * 2) / 2))
        lo = t.auto[i - 1][0] + 0.5 if i > 0 else 0.0                       # a point stays between its neighbours
        hi = t.auto[i + 1][0] - 0.5 if i + 1 < len(t.auto) else float(self.p.steps)
        t.auto[i] = [round(min(max(step, lo), hi), 3), round(self.lane_level(event.y), 3)]
        self.app.project_dirty = True
        self.draw_lane()

    def lane_release(self, event):
        self.lane_drag_index = None

    def lane_menu(self, event):
        t = self.track()
        i = self.lane_hit(event.x, event.y)
        bar = 16
        items = []
        if i is not None:
            items.append(("Remove this point", lambda: self.lane_edit("remove", i)))
        items += [("Fade in over the first bar", lambda: self.lane_edit("fade_in")),
                  ("Fade out over the last bar", lambda: self.lane_edit("fade_out")),
                  ("Duck to half from here", lambda: self.lane_edit("duck", self.lane_step(event.x)))]
        if t.auto:
            items += [None, ("Clear the volume lane", lambda: self.lane_edit("clear"))]
        return items

    def lane_edit(self, what, arg=None):
        t = self.track()
        self.edit()
        if what == "remove":
            if arg < len(t.auto):
                del t.auto[arg]
        elif what == "fade_in":
            studio.auto_fade(t, self.p.steps, 16, True)
        elif what == "fade_out":
            studio.auto_fade(t, self.p.steps, 16, False)
        elif what == "duck":
            step = max(0.5, min(float(self.p.steps), round(arg * 2) / 2))
            before = np_interp(t, step - 0.5)
            studio.auto_set(t, step - 0.5, before, self.p.steps)          # hold the old level, then drop to half
            studio.auto_set(t, step, 0.5, self.p.steps)
        else:
            t.auto = []
        self.draw_lane()

    def update_bar_label(self):
        a = self.app
        first = a.studio_page_start + 1
        last = min(self.p.bars, a.studio_page_start + self.view)
        text = f"Bars {first}-{last} of {self.p.bars}" if last > first else f"Bar {first} of {self.p.bars}"
        self.bar_label.config(text=text)

    def geometry(self):
        a, p = self.app, self.p
        if a.studio_page_start >= p.bars:                     # a song with fewer bars was opened or picked: go back to its start
            a.studio_page_start = 0
        steps = max(1, min(self.view, p.bars - a.studio_page_start)) * 16
        w = max(self.canvas.winfo_width(), 200) if self.canvas is not None else 600      # a recording has no piano roll to measure
        kw = PAD_KEY_W if self.track().kind == "drums" else KEY_W
        return steps, kw, (w - kw - 2) / steps

    @staticmethod
    def note_count_text(t):
        """'   -   5 NOTES, D4 TO G4' for the line above the sound name (nothing for an empty track)."""
        if not t.notes:
            return ""
        lo, hi = min(n[1] for n in t.notes), max(n[1] for n in t.notes)
        return f"   -   {len(t.notes)} NOTES, {studio.note_label(lo)} TO {studio.note_label(hi)}"

    def refresh_note_count(self):
        """Keep the note count in step with edits (it is drawn once with the track card, so every redraw of the roll updates it)."""
        label = getattr(self, "group_label", None)
        t = self.track()
        if label is None or t.kind != "melody":
            return
        try:
            chord = studio.chord_name([n[1] for n in studio.picked_notes(t, getattr(self.app, "studio_sel", set()))])
            tail = f"   -   PICKED: {chord.upper()}" if chord else self.note_count_text(t)          # the chord replaces the count, so the line never grows wider
            label.configure(text=self.group_name.upper() + tail)
        except tk.TclError:
            self.group_label = None

    def draw(self):
        a, c, p = self.app, self.app.c, self.p
        cv = self.canvas
        if cv is None:
            return
        self.refresh_note_count()
        self.draw_sections()
        self.draw_overview()
        cv.delete("all")
        t = self.track()
        from .gui import mix
        col = track_color(a.studio_selected, self.track())
        steps, x0, sw = self.geometry()
        base = a.studio_page_start * 16
        if t.kind == "melody":
            for r in range(ROWS):
                pitch = a.studio_low + ROWS - 1 - r
                y = r * self.row_h
                black = pitch % 12 in BLACK
                row_fill = mix(c["entry"], c["bg"], 0.6) if black else mix(c["entry"], c["card2"], 0.5)
                scale = getattr(a, "studio_scale", None)
                if scale is not None:                       # the notes of the picked scale stay light, the rest sink into the dark, the root is tinted
                    rel = (pitch - scale[0]) % 12
                    if rel not in studio.SCALE_STEPS[scale[1]]:
                        row_fill = mix(row_fill, "#000000", 0.55)
                    elif rel == 0:
                        row_fill = mix(row_fill, col, 0.30)
                    else:
                        row_fill = mix(row_fill, "#ffffff", 0.07)
                for bar in range((steps + 15) // 16):       # every other bar a little lighter, so the bars are easy to follow
                    shade = mix(row_fill, c["card2"], 0.75) if (a.studio_page_start + bar) % 2 else row_fill
                    cv.create_rectangle(x0 + bar * 16 * sw, y, min(x0 + steps * sw, x0 + (bar + 1) * 16 * sw), y + self.row_h, fill=shade, outline="")
                cv.create_rectangle(0, y, x0 - 2, y + self.row_h, fill=c["key_white"], outline=c["line"])
                if black:                                   # a short dark key on top of the white one
                    cv.create_rectangle(0, y + 1, (x0 - 2) * 0.62, y + self.row_h - 1, fill=c["key_black"], outline="")
                if pitch % 12 == 0:
                    cv.create_text(x0 - 6, y + self.row_h / 2, text=f"C{pitch // 12 - 1}", anchor="e", font=a.f_small, fill=c["muted"])
            if getattr(a, "studio_ghost", True):             # the other tracks' notes sit faintly behind this track's, so you can write against them
                for k, other in enumerate(p.tracks):
                    if k == a.studio_selected or other.kind != "melody" or other.mute:
                        continue
                    faint = mix(track_color(k, other), c["entry"], 0.78)
                    for n in other.notes:
                        gs, gr = n[0] - base, a.studio_low + ROWS - 1 - n[1]
                        if 0 <= gr < ROWS and -n[2] < gs < steps:
                            cv.create_rectangle(x0 + max(gs, 0) * sw + 1, gr * self.row_h + 3, x0 + min(gs + n[2], steps) * sw - 1, gr * self.row_h + self.row_h - 3,
                                                fill=faint, outline="")
            for n in t.notes:
                s, pitch, ln = n[0], n[1], n[2]
                s -= base
                r = a.studio_low + ROWS - 1 - pitch
                if 0 <= r < ROWS and -ln < s < steps:
                    s0, s1 = max(s, 0), min(s + ln, steps)
                    from .gui import rounded
                    nx0, nx1, ny = x0 + s0 * sw + 1, x0 + s1 * sw - 1, r * self.row_h
                    rounded(cv, nx0 - 2, ny - 1, nx1 + 2, ny + self.row_h + 1, 6, fill=mix(col, c["entry"], 0.62), outline="")     # a soft glow round the note
                    soft = max(0.0, (100 - studio.note_velocity(n)) / 100.0)          # a softer note is drawn fainter, a louder one brighter
                    body = mix(col, "#000000", 0.12) if studio.note_velocity(n) <= 100 else mix(col, "#ffffff", min(0.35, (studio.note_velocity(n) - 100) / 80.0))
                    picked = (n[0], n[1]) in getattr(a, "studio_sel", ())
                    rounded(cv, nx0, ny + 1, nx1, ny + self.row_h - 1, 4, fill=mix(body, c["entry"], min(0.6, soft * 0.9)) if not picked else mix(col, "#ffffff", 0.55),
                            outline=mix(col, "#ffffff", 0.25) if not picked else "#ffffff")
                    if self.row_h >= 16 and nx1 - nx0 > 30:     # tall rows: write the note's name inside it
                        cv.create_text(nx0 + 6, ny + self.row_h / 2 + 1, text=studio.NOTE_NAMES[pitch % 12] + str(pitch // 12 - 1), anchor="w",
                                       font=a.f_small, fill="#101010" if picked else c["on_accent"])
                    if nx1 - nx0 > 10:                          # a soft highlight along the top
                        cv.create_line(nx0 + 4, ny + 3, nx1 - 4, ny + 3, fill=mix(col, "#ffffff", 0.5))
            height = ROWS * self.row_h
        else:
            for r, d in enumerate(studio.DRUMS):
                y = r * PAD_H
                picked = d == a.studio_pad
                cv.create_rectangle(0, y, x0 - 3, y + PAD_H - 1, fill=c["card2"] if picked else c["card"], outline="")
                cv.create_text(6, y + PAD_H / 2, text=drums.PADS[d][0], anchor="w", font=a.f_small,
                               fill=c["text"] if picked else c["muted"])
                for s in range(steps):
                    on = t.pattern[d][base + s]
                    left, right = x0 + s * sw + 1, x0 + (s + 1) * sw - 1
                    cv.create_rectangle(left, y + 1, right, y + PAD_H - 2, outline="",
                                        fill=c["card2"] if s // 4 % 2 == 0 else c["line"])
                    if on == 1:
                        cv.create_rectangle(left, y + 1, right, y + PAD_H - 2, fill=col, outline="")
                    elif on == 2:
                        cv.create_rectangle(left, y + 1, right, y + PAD_H - 2, fill=mix(col, "#ffffff", 0.45), outline="")
                    elif on == 3:
                        cv.create_rectangle(left, y + 6, right, y + PAD_H - 7, fill=mix(col, c["card"], 0.35), outline="")
            height = len(studio.DRUMS) * PAD_H
        for s in range(0, steps + 1, 4):   # a line for each beat, a stronger one for each bar
            strong = s % 16 == 0
            cv.create_line(x0 + s * sw, 0, x0 + s * sw, height, fill=mix(c["line"], c["muted"], 0.55) if strong else mix(c["card2"], c["line"], 0.6))
        for bar in range((steps + 15) // 16):          # the number of each bar, small, in its top corner
            cv.create_text(x0 + bar * 16 * sw + 5, 2, text=str(a.studio_page_start + bar + 1), anchor="nw", font=a.f_small,
                           fill=mix(c["muted"], c["card2"], 0.35))
        self.playhead = cv.create_line(-5, 0, -5, height, fill=c["accent2"], width=2)
        self.height = height
        self.draw_lane()

    def click(self, event):
        a = self.app
        t = self.track()
        steps, x0, sw = self.geometry()
        if t.kind == "drums" and event.x < x0:                      # a pad name: pick it and hear it
            r = int(event.y // PAD_H)
            if 0 <= r < len(studio.DRUMS):
                a.studio_pad = studio.DRUMS[r]
                self.hear_drum(a.studio_pad)
                self.draw()
                self.build_pad_panel()
            return
        s = int((event.x - x0) // sw)
        if not 0 <= s < steps:
            return
        step = a.studio_page_start * 16 + s
        self.last_step = step
        if t.kind == "melody":
            r = int(event.y // self.row_h)
            if not 0 <= r < ROWS:
                return
            pitch = a.studio_low + ROWS - 1 - r
            hit = studio.note_at(t, step, pitch)
            if getattr(event, "state", 0) & 0x1 and hit is None:       # Shift+press on an empty cell starts a box: drag to pick what it touches
                self.band = (event.x, event.y)
                return
            if getattr(event, "state", 0) & 0x1 and hit is not None:                   # Shift+click picks a note (or lets go of it)
                a.studio_sel = set(getattr(a, "studio_sel", ())) ^ {(hit[0], hit[1])}
                self.draw()
                return
            a.studio_sel = set()
            if getattr(a, "studio_snap", False):
                pitch = studio.snap_to_scale(pitch, getattr(a, "studio_scale", None))
            self.edit()
            added = studio.toggle_note(t, step, pitch, min(a.studio_len.get(), self.p.steps - step))
            if added:
                self.hear(pitch, t.sound)
        else:
            r = int(event.y // PAD_H)
            if not 0 <= r < len(studio.DRUMS):
                return
            self.edit()
            pad = studio.DRUMS[r]
            if studio.toggle_drum(t, pad, step, a.studio_brush.get()):
                a.studio_pad = pad
                self.hear_drum(pad)
                self.build_pad_panel()
        self.draw()

    def band_drag(self, event):
        """Dragging with Shift held draws a box over the roll."""
        start = getattr(self, "band", None)
        if start is None or self.canvas is None:
            return
        self.canvas.delete("band")
        self.canvas.create_rectangle(start[0], start[1], event.x, event.y, outline=self.app.c["accent"], dash=(3, 3), width=2, tags="band")

    def band_release(self, event):
        start = getattr(self, "band", None)
        self.band = None
        if start is None:
            return
        self.canvas.delete("band")
        a, t = self.app, self.track()
        steps, x0, sw = self.geometry()
        base = a.studio_page_start * 16
        xa, xb = sorted((start[0], event.x))
        ya, yb = sorted((start[1], event.y))
        if xb - xa < 4 and yb - ya < 4:
            return
        first, last = base + (xa - x0) / sw, base + (xb - x0) / sw
        top = a.studio_low + ROWS - 1 - int(ya // self.row_h)
        low = a.studio_low + ROWS - 1 - int(yb // self.row_h)
        got = studio.pick_box(t, first, last, low, top)
        a.studio_sel = got | (set(getattr(a, "studio_sel", ())) if getattr(event, "state", 0) & 0x1 else set())
        a.set_status("Picked %d note%s. Ctrl+C copies, Ctrl+D duplicates, Delete removes, the arrow keys move them." % (len(a.studio_sel), "" if len(a.studio_sel) == 1 else "s")
                     if a.studio_sel else "The box touched no notes.")
        self.draw()

    def drum_fills(self, every=None):
        a, t = self.app, self.track()
        self.edit()
        if every:
            n = studio.fill_every(t, self.p.steps, every)
        else:
            n = studio.drum_fill(t, a.studio_page_start, self.p.steps)
            n = 1 if n else 0
        if not n:
            a.studio_undo.pop()
            a.set_status("There is no room for a fill there (the last four steps of the bar must be inside the song).")
            return
        a.set_status("Added %d fill%s: a short roll round the toms, ending with a crash." % (n, "" if n == 1 else "s"))
        self.draw()

    def add_bass_line(self):
        src = self.track()
        self.edit()
        notes = studio.bass_line(src, self.p.steps)
        t = studio.add_track(self.p, "melody", name=f"{src.name} bass") if notes else None
        if t is None:
            self.app.studio_undo.pop()
            self.app.set_status("A bass line follows your notes, so write some first." if not notes else f"A song can have up to {studio.MAX_TRACKS} tracks. Remove one first.")
            return
        t.sound, t.notes, t.volume = "synth_bass", notes, 0.8
        self.app.studio_selected = len(self.p.tracks) - 1
        self.app.set_status("Added a bass line on a new track: the lowest note of each bar, on beats one and three.")
        self.app.show_page("studio")

    def melody_idea(self):
        import random
        a, t = self.app, self.track()
        key = studio.guess_key(t) or getattr(a, "studio_scale", None)
        self.edit()
        notes = studio.make_idea(random.Random(), key, self.p.steps)
        if t.notes:                                                    # never overwrite: put the idea on a new track
            t = studio.add_track(self.p, "melody", name="Idea")
            if t is None:
                a.studio_undo.pop()
                a.set_status(f"A song can have up to {studio.MAX_TRACKS} tracks. Remove one first.")
                return
            a.studio_selected = len(self.p.tracks) - 1
        t.notes = notes
        name = studio.NOTE_NAMES[(key or (0, 0))[0]] + (" minor" if key and key[1] else " major")
        a.set_status(f"Here is a new tune in {name}. Press Play, and choose Give me a melody idea again for another one.")
        a.show_page("studio")

    def ramp_picked(self, start, end):
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        self.edit()
        n = studio.ramp_picked(t, sel, start, end)
        a.set_status("The %d picked notes now %s." % (n, "grow louder, one after another" if end > start else "grow softer, one after another"))
        self.draw()

    def duplicate_picked(self):
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        if t.kind != "melody" or not sel:
            a.set_status("Pick some notes first (Shift+click, or Shift+drag a box), then press Ctrl+D to repeat them.")
            return
        self.edit()
        a.studio_sel = studio.duplicate_picked(t, sel, self.p.steps)
        a.set_status("Repeated the picked notes right after themselves.")
        self.draw()

    def echo_picked(self):
        a, t = self.app, self.track()
        self.edit()
        n = studio.echo_picked(t, getattr(a, "studio_sel", set()), self.p.steps)
        a.set_status(f"Added {n} softer echo notes after the picked notes." if n else "No room for an echo after those notes.")
        self.draw()

    def stretch_picked(self, factor):
        a, t = self.app, self.track()
        self.edit()
        n = studio.stretch_picked(t, getattr(a, "studio_sel", set()), factor, self.p.steps)
        a.set_status(f"Made {n} picked notes {'longer' if factor > 1 else 'shorter'}." if n else "Those notes cannot get any " + ("longer." if factor > 1 else "shorter."))
        self.draw()

    def double_picked(self, shift):
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        self.edit()
        a.studio_sel, n = studio.double_octave(t, sel, shift)
        a.set_status(f"Added {n} notes {'an octave above' if shift > 0 else 'an octave below'} the picked ones." if n else "Nothing added: those places are off the keyboard or already hold a note.")
        self.draw()

    def split_picked(self):
        a, t = self.app, self.track()
        self.edit()
        a.studio_sel, n = studio.split_picked(t, getattr(a, "studio_sel", set()))
        a.set_status(f"Cut {n} long notes in half." if n else "The picked notes are too short to cut (a note needs at least two steps).")
        self.draw()

    def clear_bar(self, bar):
        a, t = self.app, self.track()
        self.edit()
        n = studio.clear_bar(t, bar)
        a.studio_sel = set()
        a.set_status(f"Took {n} notes out of bar {bar + 1}." if n else f"Bar {bar + 1} has no notes on this track.")
        self.draw()

    def loop_picked(self):
        """Play the bars that the picked notes are in, again and again (the first bar they touch to the last)."""
        a, t = self.app, self.track()
        got = studio.picked_notes(t, getattr(a, "studio_sel", set()))
        if not got:
            a.set_status("Pick some notes first (Shift+click), then loop their bars.")
            return
        first = int(min(n[0] for n in got) // 16)
        last = int(max(n[0] + n[2] - 1e-6 for n in got) // 16) + 1
        self.stop()
        self.play(first, min(last, self.p.bars), True)
        a.set_status(f"Looping bar {first + 1}" + (f" to {last}" if last - first > 1 else "") + " (press Stop to end).")

    def toggle_ghost(self):
        a = self.app
        a.studio_ghost = not getattr(a, "studio_ghost", True)
        a.set_status("The other tracks' notes show faintly behind this track's." if a.studio_ghost else "Only this track's notes show.")
        self.draw()

    def toggle_snap(self):
        a = self.app
        a.studio_snap = not getattr(a, "studio_snap", False)
        a.set_status("New notes now snap to the highlighted scale." if a.studio_snap else "New notes land exactly where you click.")

    def build_pad_panel(self):
        """Volume, pitch and chance for the picked pad (under the drum grid)."""
        from .widgets import FlatSlider
        a, c = self.app, self.app.c
        box = getattr(self, "pad_box", None)
        if box is not None:
            for w in box.winfo_children():
                w.destroy()
        t = self.track()
        if t.kind != "drums" or box is None:
            return
        pad = a.studio_pad
        a.label(box, f"Pad: {drums.PADS[pad][0]}", "small").pack(side="left", padx=(0, 14))
        for key, text, lo, hi, fmt in (("vol", "Volume", 0, 150, "{:.0f}%"), ("pitch", "Pitch", -12, 12, "{:+.0f}"),
                                       ("chance", "Chance", 0, 100, "{:.0f}%")):
            scale = 100 if key in ("vol", "chance") else 1
            tk.Label(box, text=text, font=a.f_small, bg=c["card"], fg=c["muted"]).pack(side="left")
            lab = tk.Label(box, width=4, font=a.f_small, bg=c["card"], fg=c["text"])

            def move(v, k=key, sc=scale, lab=lab, fmt=fmt):
                studio.set_pad(t, pad, **{k: v / sc})
                lab.config(text=fmt.format(v))
                a.project_dirty = True

            sl = FlatSlider(box, a, lo, hi, studio.pad_setting(t, pad, key) * scale, move, width=68, on_press=self.edit)
            sl.pack(side="left", padx=(2, 0))
            lab.config(text=fmt.format(studio.pad_setting(t, pad, key) * scale))
            lab.pack(side="left", padx=(0, 10))

    # ---- actions ----

    def hear(self, pitch, sound):
        if self.play_started is None:
            from .notation import play_samples
            play_samples(studio.synth_note(pitch, 0.35, sound, tune=self.track().tune) * 0.5, "firstnote_note.wav", stop_first=False)

    def hear_track(self, t, project=None):
        """A short phrase (or the drum pattern) played through the track's tuning and effects."""
        if self.play_started is not None:
            return
        from .notation import play_samples
        p = project or self.p
        if t.kind == "melody":
            demo = studio.Track(t.name, "melody", t.sound, 0.8, notes=[[0, 60, 2], [2, 64, 2], [4, 67, 2], [6, 72, 6]], tune=dict(t.tune),
                                rack=studio.copy_rack(t.rack))
            song = studio.Project(p.bpm, 1, [demo], p.swing)
        else:
            demo = studio.copy_project(studio.Project(p.bpm, 1, [t])).tracks[0]
            song = studio.Project(p.bpm, 1 if t.kind == "drums" else 2, [demo], p.swing)
        play_samples(studio.render_stereo(song, tail=1.5), "firstnote_note.wav")

    def hear_song(self, project=None):
        """The first seconds of the whole song (used to hear master effects)."""
        if self.play_started is not None:
            return
        from .notation import play_samples
        p = project or self.p
        if studio.is_empty(p):
            self.app.set_status("The song is empty. Click some notes or drum hits in first.")
            return
        play_samples(studio.render_stereo(p)[:int(8 * studio.SR)], "firstnote_note.wav")

    def open_tune(self, t):
        from .fx_page import TuneWindow
        TuneWindow(self, t)

    def open_rack(self, target):
        from .rack_page import RackWindow
        RackWindow(self, target)

    def open_comp(self):
        from .comp_page import CompWindow
        CompWindow(self)

    def open_presets(self, kind=None):
        from .presets_page import PresetWindow
        PresetWindow(self, kind)

    def instrument_card(self, t):
        """The strip above the editor: which instrument this track plays, plus the buttons to change or tune it."""
        from .gui import FlatButton
        a, c = self.app, self.app.c
        card = tk.Frame(self.editor_card, bg=c["card2"])
        card.pack(fill="x", pady=(8, 0))
        tk.Frame(card, bg=track_color(a.studio_selected, self.track()), width=6).pack(side="left", fill="y")
        info = tk.Frame(card, bg=c["card2"], padx=12, pady=7)
        info.pack(side="left")
        if t.kind == "melody":
            if instruments.is_custom(t.sound):
                group, name, preset = "My sounds", instruments.label(t.sound), ""
            else:
                inst, preset = instruments.split(t.sound)
                group, name = instruments.INSTRUMENTS[inst]["cat"], instruments.INSTRUMENTS[inst]["name"]
                preset = "" if preset == "Default" else preset
            self.group_name = group
            self.group_label = tk.Label(info, text=group.upper() + self.note_count_text(t), font=a.f_small, bg=c["card2"], fg=c["muted"])
            self.group_label.pack(anchor="w")
            tk.Label(info, text=name + (f"  -  {preset}" if preset else ""), font=a.f_button, bg=c["card2"], fg=c["text"]).pack(anchor="w")
        else:
            tk.Label(info, text="DRUM MACHINE", font=a.f_small, bg=c["card2"], fg=c["muted"]).pack(anchor="w")
            tk.Label(info, text=f"{t.kit} kit", font=a.f_button, bg=c["card2"], fg=c["text"]).pack(anchor="w")
        right = tk.Frame(card, bg=c["card2"], padx=8)
        right.pack(side="right")
        slots = len(rack.active(t.rack))
        FlatButton(right, "Rack" + (f" ({slots})" if slots else ""), lambda: self.open_rack(t), a, kind="secondary").pack(side="right", pady=6)
        if t.kind == "melody":
            tuned = effects.clean_tune(t.tune) != effects.TUNE_DEFAULTS
            FlatButton(right, "Tune" + (" *" if tuned else ""), lambda: self.open_tune(t), a, kind="secondary").pack(side="right", padx=(0, 6), pady=6)
            FlatButton(right, "Sounds...", lambda: self.open_sounds(t), a).pack(side="right", padx=(0, 6), pady=6)


    def hear_drum(self, name):
        if self.play_started is None:
            from .notation import play_samples
            t = self.track()
            kit = t.kit if t.kind == "drums" else "Classic"
            play_samples(drums.pitched(name, kit, studio.pad_setting(t, name, "pitch")) * 0.7, "firstnote_note.wav", stop_first=False)

    def set_kit(self, kit):
        self.edit()
        self.track().kit = kit
        self.build_editor()
        self.hear_drum(self.app.studio_pad)

    # ---- right-click menus ----

    def track_menu(self, k):
        """The menu for a track (right-click, or Control-click on a Mac). Returns [(label, command or None for a line)]."""
        t = self.p.tracks[k]
        items = [("Rename...", lambda: self.rename(k)),
                 ("Duplicate track", lambda: self.duplicate(k)) if t.kind != "drums" else False,
                 None,
                 ("Unmute" if t.mute else "Mute", lambda: self.flip(t, "mute")),
                 ("Unsolo" if t.solo else "Solo", lambda: self.flip(t, "solo")),
                 ("Reset volume", lambda: self.reset_volume(t)),
                 ("Track colour", clean_menu([(("• " if t.color == j else "") + COLOR_NAMES[j], lambda j=j: self.set_color(t, j)) for j in range(len(TRACK_COLORS))]
                                             + [None, ("The usual colour", lambda: self.set_color(t, -1)) if t.color >= 0 else False])),
                 ("Pan left", lambda: self.pan_to(t, -1.0)) if t.pan > -0.99 else False,
                 ("Pan to the centre", lambda: self.pan_to(t, 0.0)) if abs(t.pan) > 0.01 else False,
                 ("Pan right", lambda: self.pan_to(t, 1.0)) if t.pan < 0.99 else False,
                 None,
                 ("Freeze into a recording (the original is muted)", lambda: self.freeze(k)) if t.kind in ("melody", "drums") else False,
                 ("Move up", lambda: self.move(k, -1)) if k > 0 else False,
                 ("Move down", lambda: self.move(k, +1)) if k < len(self.p.tracks) - 1 else False,
                 None]
        if t.kind == "melody":
            items += [("Choose sound...", lambda: self.open_sounds(t)), ("Effects rack...", lambda: self.open_rack(t))]
        elif t.kind == "audio" and t.audio is not None:
            items += [("Denoise (clean up background noise)", lambda: self.add_denoise(t)),
                      ("Normalize (make it as loud as it can be)", lambda: self.audio_edit(t, "normalize")),
                      ("Fade in and out", lambda: self.audio_edit(t, "fade")),
                      ("Trim silence at the ends", lambda: self.audio_edit(t, "trim")),
                      ("Shorten long pauses", lambda: self.audio_edit(t, "gaps")),
                      ("Silence the quiet bits (noise gate)", lambda: self.audio_edit(t, "gate")),
                      ("Reverse", lambda: self.audio_edit(t, "reverse")),
                      ("Fit to the song (same pitch, stretched to the song's length)", lambda: self.audio_edit(t, "fit")),
                      ("Speed and pitch", [("Slower, same pitch (25% longer)", lambda: self.audio_edit(t, "stretch_long")),
                                           ("Faster, same pitch (20% shorter)", lambda: self.audio_edit(t, "stretch_short")),
                                           ("Pitch up a semitone", lambda: self.audio_edit(t, "pitch_up")),
                                           ("Pitch down a semitone", lambda: self.audio_edit(t, "pitch_down")),
                                           None,
                                           ("Twice as fast (higher, like a tape)", lambda: self.audio_edit(t, "fast")),
                                           ("Half as fast (lower, like a tape)", lambda: self.audio_edit(t, "slow"))]),
                      ("Remove a steady offset", lambda: self.audio_edit(t, "offset")),
                      ("Louder (+3 dB)", lambda: self.audio_edit(t, "louder")),
                      ("Quieter (-3 dB)", lambda: self.audio_edit(t, "quieter")),
                      ("Repeat to fill the song", lambda: self.audio_edit(t, "loop")),
                      ("Split in the middle (two tracks)", lambda: self.audio_edit(t, "split")),
                      ("Turn into notes", lambda: self.app.audio_track_to_notes(t)),
                      ("Effects rack...", lambda: self.open_rack(t))]
        else:
            items += [("Effects rack...", lambda: self.open_rack(t))]
        items += [None, ("Save every track as its own WAV file (stems)...", self.export_stems),
                  ("Delete track", lambda: self.remove(k)) if len(self.p.tracks) > 1 else False]
        return clean_menu(items)

    def roll_menu(self, event):
        """The menu for the piano roll or drum grid: what is under the pointer, and the whole track."""
        t = self.track()
        steps, x0, sw = self.geometry()
        s = int((event.x - x0) // sw)
        step = self.app.studio_page_start * 16 + s
        items = []
        if t.kind == "melody":
            r = int(event.y // self.row_h)
            pitch = self.app.studio_low + ROWS - 1 - r
            n = studio.note_at(t, step, pitch) if 0 <= s < steps and 0 <= r < ROWS else None
            if n is not None:
                items += [("Delete note", lambda: self.note_edit(t, n, "delete")),
                          ("Note up a step", lambda: self.note_edit(t, n, "up")), ("Note down a step", lambda: self.note_edit(t, n, "down")),
                          ("Note up an octave", lambda: self.note_edit(t, n, "oct_up")), ("Note down an octave", lambda: self.note_edit(t, n, "oct_down")),
                          ("Make note longer", lambda: self.note_edit(t, n, "longer")), ("Make note shorter", lambda: self.note_edit(t, n, "shorter")),
                          ("Play this note louder", lambda: self.note_edit(t, n, "louder")), ("Play this note softer", lambda: self.note_edit(t, n, "softer")),
                          None]
            if 0 <= s < steps:
                self.last_step = step
            picked = getattr(self.app, "studio_sel", set())
            items += [("Pick every note", lambda: self.pick("all")), ("Pick the notes in the first bar on show", lambda: self.pick("bar")),
                      ("Pick some of the notes", [("The high notes (upper half)", lambda: self.pick("high")), ("The low notes (lower half)", lambda: self.pick("low")),
                                                  ("The notes on the beat", lambda: self.pick("beats")), ("Every second note", lambda: self.pick("alternate"))]),
                      ("Make the picked notes grow louder (crescendo)", lambda: self.ramp_picked(50, 112)) if picked else False,
                      ("Make the picked notes grow softer (decrescendo)", lambda: self.ramp_picked(112, 50)) if picked else False,
                      ("Copy the picked notes", lambda: self.copy_picked()) if picked else False,
                      ("Cut the picked notes", lambda: self.copy_picked(cut=True)) if picked else False,
                      ("Paste notes here", lambda: self.paste_picked(step)) if getattr(self.app, "studio_clip", None) and 0 <= s < steps else False,
                      ("Delete the picked notes", self.delete_picked) if picked else False,
                      ("Let go of the pick", lambda: self.pick("none")) if picked else False, None]
            if n is None and 0 <= s < steps and 0 <= r < ROWS:
                name = studio.NOTE_NAMES[pitch % 12]
                items += [(f"Add a chord on {name}", [(f"{name} {kind}", lambda kind=kind: self.add_chord(t, step, pitch, kind)) for kind in studio.CHORDS]), None]
            scale = getattr(self.app, "studio_scale", None)
            guess = studio.guess_key(t)
            items += [(f"Highlight the scale: {studio.NOTE_NAMES[guess[0]]} {'minor' if guess[1] else 'major'} (best guess)", lambda: self.set_scale(guess)) if guess else False,
                      ("Hide the scale highlight", lambda: self.set_scale(None)) if scale is not None else False,
                      None]
            if scale is not None:
                items += [("New notes snap to the scale: turn off" if getattr(self.app, "studio_snap", False) else "New notes snap to the scale: turn on", self.toggle_snap)]
            items += [("Repeat the picked notes right after themselves", self.duplicate_picked) if picked else False,
                      ("Add the picked notes an octave higher too", lambda: self.double_picked(12)) if picked else False,
                      ("Add the picked notes an octave lower too", lambda: self.double_picked(-12)) if picked else False,
                      ("Cut the picked notes in half", self.split_picked) if picked else False,
                      ("Loop the bars of the picked notes", self.loop_picked) if picked else False,
                      ("Echo the picked notes (softer copies after them)", self.echo_picked) if picked else False,
                      ("Make the picked notes twice as long", lambda: self.stretch_picked(2)) if picked else False,
                      ("Make the picked notes half as long", lambda: self.stretch_picked(0.5)) if picked else False,
                      (f"Take the notes out of bar {s // 16 + 1}", lambda: self.clear_bar(s // 16)) if 0 <= s < steps else False, None]
            items += [("Show the other tracks' notes faintly behind these: " + ("turn off" if getattr(self.app, "studio_ghost", True) else "turn on"), self.toggle_ghost), None]
            items += [("Make the rows taller", lambda: self.roll_zoom(+1)) if self.row_h < 22 else False,
                      ("Make the rows shorter", lambda: self.roll_zoom(-1)) if self.row_h > 10 else False, None]
            items += [("Move all notes up a step", lambda: self.track_notes(t, "up")), ("Move all notes down a step", lambda: self.track_notes(t, "down")),
                      ("Move all notes up an octave", lambda: self.track_notes(t, "oct_up")), ("Move all notes down an octave", lambda: self.track_notes(t, "oct_down")),
                      ("Keep notes in the scale of the Write page", lambda: self.track_notes(t, "scale")) if getattr(self.app, "write_scale", None) is not None and self.app.write_scale.get() != "Off" else False,
                      None, ("Humanize timing (a little off the grid)", lambda: self.track_notes(t, "humanize")),
                      ("Quantize (snap to the grid)", lambda: self.track_notes(t, "quantize")),
                      ("Join notes that touch (same note, one right after another)", lambda: self.track_notes(t, "join")),
                      ("Play the notes backwards", lambda: self.track_notes(t, "reverse")),
                      ("Turn the tune upside down (high becomes low)", lambda: self.track_notes(t, "invert")),
                      ("Slide the tune later by a beat (wraps round)", lambda: self.track_notes(t, "rotate")),
                      ("Make the notes flow (each lasts until the next)", lambda: self.track_notes(t, "legato")),
                      ("Make the notes short and detached", lambda: self.track_notes(t, "staccato")),
                      ("Accent the beats (louder on the beat, softer between)", lambda: self.track_notes(t, "accent")),
                      ("Vary the loudness a little (sounds played)", lambda: self.track_notes(t, "vary")),
                      ("Give every note the same loudness", lambda: self.track_notes(t, "even")),
                      ("Give me a melody idea (a new tune in the scale)", self.melody_idea),
                      ("Add a bass line on a new track (follows your lowest notes)", self.add_bass_line) if t.notes else False,
                      ("Add a harmony on a new track (a third above)", self.add_harmony),
                      ("Turn chords into an arpeggio (notes one after another)", lambda: self.track_notes(t, "arpeggio")),
                      ("Turn chords into an arpeggio going down", lambda: self.track_notes(t, "arp_down")),
                      ("Turn chords into an arpeggio going up and down", lambda: self.track_notes(t, "arp_updown")),
                      ("Strum the chords (notes of a chord start a little apart)", lambda: self.track_notes(t, "strum")),
                      None, ("Clear all notes", lambda: self.track_notes(t, "clear"))]
        else:
            items += [("Add a fill at the end of the first bar on show", lambda: self.drum_fills()),
                      ("Add a fill at the end of every fourth bar", lambda: self.drum_fills(4)) if self.p.bars >= 4 else False, None,
                      ("Move every hit one step later", lambda: self.track_notes(t, "later")),
                      ("Move every hit one step earlier", lambda: self.track_notes(t, "earlier")),
                      ("Add a few quiet hi-hat hits (ghost notes)", lambda: self.track_notes(t, "ghost")),
                      ("Make the beat busier (fill the gaps with quiet hits)", lambda: self.track_notes(t, "busier")),
                      ("Make the beat sparser (take out quiet and off-beat hits)", lambda: self.track_notes(t, "sparser")),
                      None, ("Clear all drum hits", lambda: self.track_notes(t, "clear"))]
        return clean_menu(items)

    def rename(self, k):
        from tkinter import simpledialog
        name = simpledialog.askstring("Rename track", "Name:", initialvalue=self.p.tracks[k].name, parent=self.app.root)
        if name and name.strip():
            self.edit()
            self.p.tracks[k].name = name.strip()[:24]
            self.app.show_page("studio")

    def duplicate(self, k):
        self.edit()
        if studio.duplicate_track(self.p, k) is None:
            self.app.studio_undo.pop()
            self.app.set_status(f"A song can have up to {studio.MAX_TRACKS} tracks. Remove one first.")
            return
        self.app.studio_selected = k + 1
        self.app.show_page("studio")

    def move(self, k, delta):
        self.edit()
        self.app.studio_selected = studio.move_track(self.p, k, delta)
        self.app.show_page("studio")

    def freeze(self, k):
        """Make a recording of how a melody or drums track sounds, on a new track after it; the original is muted."""
        self.edit()
        new = studio.freeze_track(self.p, k)
        if new is None:
            self.app.studio_undo.pop()
            self.app.set_status("This track can't be frozen (it has no sound yet, or the song already has the most tracks it can hold).")
            return
        self.app.studio_selected = k + 1
        self.app.set_status("Froze the track into a recording right after it. The original is muted; un-mute it to hear the notes again.")
        self.app.show_page("studio")

    def reset_volume(self, t):
        self.edit()
        t.volume = 0.8
        self.app.show_page("studio")

    def add_denoise(self, t):
        """Put the Denoise effect first in the track's rack (a recording is cleaned when you play or export; the recording itself is not changed)."""
        if any(e["type"] == "denoise" for e in t.rack):
            self.app.set_status("This track already has Denoise in its rack. Open Effects rack to change how strong it is.")
            return
        self.edit()
        t.rack.insert(0, rack.new_effect("denoise", "Voice"))
        self.app.set_status("Denoise added at the start of the rack. Press Play to hear it; Undo takes it off.")
        self.app.show_page("studio")

    def audio_edit(self, t, what):
        self.edit()
        if what == "normalize":
            gain = studio.audio_normalize(t)
            self.app.set_status(f"Normalized: made {gain:+.1f} dB louder." if gain >= 0 else f"Normalized: made {-gain:.1f} dB quieter.")
        elif what == "fade":
            studio.audio_fade(t)
            self.app.set_status("Added a short fade in and a longer fade out.")
        elif what == "trim":
            cut = studio.audio_trim_silence(t)
            self.app.set_status(f"Trimmed {cut:.1f} seconds of quiet from the ends." if cut > 0.01 else "Nothing quiet enough to trim.")
        elif what in ("fast", "slow"):
            secs = studio.audio_speed(t, 2.0 if what == "fast" else 0.5)
            self.app.set_status(f"The recording is now {secs:.1f} seconds long and sounds an octave {'higher' if what == 'fast' else 'lower'}.")
        elif what in ("stretch_long", "stretch_short"):
            secs = studio.audio_time_stretch(t, 1.25 if what == "stretch_long" else 0.8)
            self.app.set_status(f"The recording is now {secs:.1f} seconds long and still the same pitch.")
        elif what in ("pitch_up", "pitch_down"):
            studio.audio_pitch_shift(t, 1 if what == "pitch_up" else -1)
            self.app.set_status("Moved the recording a semitone " + ("up" if what == "pitch_up" else "down") + ". It is the same length.")
        elif what == "fit":
            f = studio.audio_fit_to_song(self.p, t)
            self.app.set_status("The recording already lasts as long as the song." if abs(f - 1) < 0.01 else f"Stretched the recording to the song's length ({f:.2f} times as long), same pitch.")
        elif what == "gaps":
            cut = studio.audio_shorten_gaps(t)
            self.app.set_status(f"Cut {cut:.1f} seconds out of the long pauses." if cut > 0.01 else "There are no long pauses to shorten.")
        elif what == "gate":
            share = studio.audio_gate(t)
            self.app.set_status(f"Silenced the quiet bits ({share * 100:.0f}% of the recording)." if share > 0.001 else "Nothing was quiet enough to silence.")
        elif what == "offset":
            shift = studio.audio_remove_offset(t)
            self.app.set_status("Took a steady shift off the recording." if abs(shift) > 1e-4 else "The recording had no steady shift to take off.")
        elif what in ("louder", "quieter"):
            studio.audio_gain(t, 3 if what == "louder" else -3)
            self.app.set_status("Made the recording 3 dB " + what + ".")
        elif what == "loop":
            n = studio.audio_loop(self.p, t)
            self.app.set_status(f"Repeated the recording to fill the song ({n} times)." if n > 1 else "The recording already fills the song.")
        elif what == "split":
            k = self.p.tracks.index(t)
            new = studio.audio_split(self.p, k)
            if new is None:
                self.app.studio_undo.pop()
                self.app.set_status("This recording can't be split (too short, or the song has the most tracks it can hold).")
            else:
                self.app.set_status("Split the recording in two tracks. Both still start where they did.")
        else:
            studio.audio_reverse(t)
            self.app.set_status("Reversed the recording.")
        self.app.show_page("studio")

    def note_edit(self, t, n, what):
        self.edit()
        if what == "delete":
            t.notes.remove(n)
        elif what in ("up", "down", "oct_up", "oct_down"):
            studio.transpose_notes(t, {"up": 1, "down": -1, "oct_up": 12, "oct_down": -12}[what], only=n)
        elif what == "longer":
            n[2] = min(self.p.steps - n[0], n[2] * 2)
        elif what == "shorter":
            n[2] = max(0.25, n[2] / 2)
        elif what in ("louder", "softer"):
            studio.set_note_velocity(n, studio.note_velocity(n) + (16 if what == "louder" else -16))
            self.app.set_status(f"This note is now at loudness {studio.note_velocity(n)} of 127 (the usual is 100).")
        t.notes.sort()
        self.draw()

    # ---- pick notes, then copy, cut, paste, delete or move them ----

    def pick(self, what):
        """Choose notes: 'all', 'bar' (the first bar on show) or 'none'."""
        a, t = self.app, self.track()
        if t.kind != "melody":
            return
        start = a.studio_page_start * 16
        if what in ("high", "low", "beats", "alternate"):
            a.studio_sel = studio.pick_some(t, what)
        else:
            a.studio_sel = (studio.pick_where(t) if what == "all" else studio.pick_where(t, start, start + 16) if what == "bar" else set())
        n = len(a.studio_sel)
        a.set_status("Picked %d note%s. Ctrl+C copies, Ctrl+X cuts, Delete removes, the arrow keys move them." % (n, "" if n == 1 else "s")
                     if n else "No notes picked. Shift+click a note to pick it.")
        self.draw()

    def copy_picked(self, cut=False):
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        clip = studio.copy_notes(t, sel) if t.kind == "melody" else []
        if not clip:
            a.set_status("Pick some notes first: Shift+click a note, or choose Pick every note in the roll menu.")
            return
        a.studio_clip = clip
        if cut:
            self.edit()
            studio.delete_picked(t, sel)
            a.studio_sel = set()
        a.set_status("%s %d note%s. Right-click the roll and choose Paste notes here (or press Ctrl+V)." % ("Cut" if cut else "Copied", len(clip), "" if len(clip) == 1 else "s"))
        self.draw()

    def paste_picked(self, step=None):
        a, t = self.app, self.track()
        clip = getattr(a, "studio_clip", [])
        if t.kind != "melody" or not clip:
            a.set_status("Nothing to paste yet. Pick notes and copy them first (Ctrl+C).")
            return
        if step is None:
            step = getattr(self, "last_step", a.studio_page_start * 16)
        self.edit()
        a.studio_sel = studio.paste_notes(t, clip, step, self.p.steps)
        a.set_status("Pasted %d note%s at step %d." % (len(clip), "" if len(clip) == 1 else "s", step + 1))
        self.draw()

    def delete_picked(self):
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        if t.kind == "melody" and sel:
            self.edit()
            n = studio.delete_picked(t, sel)
            a.studio_sel = set()
            a.set_status("Removed %d note%s." % (n, "" if n == 1 else "s"))
            self.draw()

    def move_picked(self, dstep, dpitch):
        """Arrow keys: move the picked notes. Returns False when nothing is picked (so the arrow can do its usual job)."""
        a, t = self.app, self.track()
        sel = getattr(a, "studio_sel", set())
        if t.kind != "melody" or not sel:
            return False
        self.edit()
        a.studio_sel = studio.move_picked(t, sel, dstep, dpitch, self.p.steps)
        self.draw()
        return True

    def track_notes(self, t, what):
        self.edit()
        if what == "clear":
            t.notes.clear()
            for row in t.pattern.values():
                row[:] = [0] * len(row)
        elif what == "humanize":
            studio.humanize_notes(t, steps=self.p.steps)
        elif what == "quantize":
            studio.quantize_track(t)
        elif what in ("later", "earlier"):
            studio.shift_pattern(t, 1 if what == "later" else -1)
        elif what == "join":
            n = studio.join_touching(t)
            self.app.set_status(f"Joined {n} notes into the notes before them." if n else "No notes touch end to start on the same pitch.")
        elif what == "busier":
            n = studio.busier_beat(t)
            self.app.set_status(f"Made the beat busier: {n} quiet hits added." if n else "The beat is already as busy as it gets.")
        elif what == "sparser":
            n = studio.sparser_beat(t)
            self.app.set_status(f"Made the beat sparser: {n} hits taken out." if n else "There are no quiet or off-beat hi-hat hits to take out.")
        elif what == "ghost":
            n = studio.ghost_hits(t)
            self.app.set_status(f"Added {n} quiet hi-hat hit{'s' if n != 1 else ''}." if n else "There was no room for ghost hits (or no hi-hat steps free).")
        elif what == "strum":
            n = studio.strum_notes(t)
            if not n:
                self.app.studio_undo.pop()
                self.app.set_status("There are no chords to strum (notes that start together).")
                return
            self.app.set_status(f"Strummed {n} notes: each chord now starts a little apart, lowest note first.")
        elif what == "accent":
            studio.accent_beats(t)
        elif what == "even":
            studio.even_out_notes(t)
        elif what == "vary":
            studio.vary_velocity(t)
        elif what in ("arpeggio", "arp_down", "arp_updown"):
            n = studio.arpeggiate(t, self.p.steps, {"arpeggio": "up", "arp_down": "down", "arp_updown": "updown"}[what])
            self.app.set_status(f"Turned {n} chord{'s' if n != 1 else ''} into arpeggios." if n else "There are no chords (three or more notes at the same moment) to turn into arpeggios.")
        elif what == "reverse":
            studio.reverse_notes(t, self.p.steps)
        elif what == "rotate":
            studio.rotate_notes(t, 4, self.p.steps)
            self.app.set_status("Slid every note a beat later. Notes that ran off the end came round to the start.")
        elif what == "invert":
            n = studio.invert_notes(t)
            self.app.set_status(f"Turned the tune upside down ({n} notes changed pitch)." if n else "The notes are all the same pitch, so there is nothing to turn.")
        elif what in ("legato", "staccato"):
            studio.articulate_notes(t, what, self.p.steps)
        elif what == "scale":
            for n in t.notes:
                n[1] = self.app.snap_to_scale(n[1])
        else:
            studio.transpose_notes(t, {"up": 1, "down": -1, "oct_up": 12, "oct_down": -12}[what])
        self.draw()

    def add_chord(self, t, step, pitch, kind):
        self.edit()
        n = studio.add_chord(t, step, pitch, kind, self.app.studio_len.get() if self.app.studio_len.get() > 1 else 4, self.p.steps)
        if not n:
            self.app.studio_undo.pop()
            self.app.set_status("There is no room for that chord there.")
            return
        self.app.set_status(f"Added a {studio.NOTE_NAMES[pitch % 12]} {kind} chord ({n} notes). Click a note to remove it.")
        self.draw()

    def song_key(self, semitones):
        self.edit()
        n = studio.transpose_song(self.p, semitones)
        if not n:
            self.app.studio_undo.pop()
            self.app.set_status("There are no notes to move yet.")
            return
        self.app.set_status(f"Moved {n} track{'s' if n != 1 else ''} {'up' if semitones > 0 else 'down'} {abs(semitones)} semitone{'s' if abs(semitones) != 1 else ''}. Drums stay as they are.")
        self.draw()

    def add_harmony(self):
        """A new melody track that sings a third above the picked one."""
        src = self.track()
        self.edit()
        t = studio.add_track(self.p, "melody", name=f"{src.name} harmony")
        if t is None:
            self.app.studio_undo.pop()
            self.app.set_status(f"A song can have up to {studio.MAX_TRACKS} tracks. Remove one first.")
            return
        t.sound, t.notes = src.sound, studio.harmony_notes(src, studio.guess_key(src))
        t.volume = src.volume * 0.8
        self.app.studio_selected = len(self.p.tracks) - 1
        self.app.set_status("Added a harmony a third above. It follows the key your notes seem to be in; check it by ear.")
        self.app.show_page("studio")

    def select(self, k):
        self.app.studio_selected = k
        self.app.studio_sel = set()
        self.app.show_page("studio")

    def add(self, kind):
        self.edit()
        t = studio.add_track(self.p, kind)
        if t is None:
            self.app.studio_undo.pop()
            messagebox.showinfo("FirstNote Studio", f"A song can have up to {studio.MAX_TRACKS} tracks, and one drums track.")
            return
        self.app.studio_selected = len(self.p.tracks) - 1
        self.app.show_page("studio")

    def remove(self, k):
        t = self.p.tracks[k]
        has_content = bool(t.notes) or t.audio is not None or any(any(r) for r in t.pattern.values())
        if has_content and not messagebox.askyesno("Remove track", f"Remove \"{t.name}\" and everything in it?\n(Undo brings it back.)"):
            return
        self.edit()
        del self.p.tracks[k]
        self.app.studio_selected = max(0, min(self.app.studio_selected, len(self.p.tracks) - 1))
        self.app.show_page("studio")

    def set_sound(self, t, value):
        self.edit()
        t.sound = value
        self.hear(60, value)

    def open_sounds(self, t):
        """The sound browser: group, instrument and preset side by side (plus your own sounds)."""
        a, c = self.app, self.app.c
        from .gui import FlatButton
        if getattr(self, "browser", None) is not None:
            self.browser.destroy()
        win = self.browser = tk.Toplevel(a.root, bg=c["bg"])
        win.title(f"Sound for {t.name}")
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=18, pady=16)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        a.label(body, "Choose a sound", "h2").pack(anchor="w")
        a.label(body, "Click a preset to hear it. Press Use this sound (or double-click) to keep it.", "small").pack(anchor="w", pady=(2, 10))
        srow = tk.Frame(body, bg=c["card"])
        srow.pack(fill="x", pady=(0, 8))
        a.label(srow, "Search", "small").pack(side="left", padx=(0, 6))
        self.browser_search = search = tk.StringVar()
        a.entry(srow, search, width=26).pack(side="left", ipady=3)
        self.browser_count = a.label(srow, "", "small")
        self.browser_count.pack(side="left", padx=10)
        cols = tk.Frame(body, bg=c["card"])
        cols.pack(fill="both", expand=True)
        boxes = []
        for title, width in (("Group", 19), ("Instrument", 28), ("Preset", 16)):
            col = tk.Frame(cols, bg=c["card"])
            col.pack(side="left", padx=(0, 10))
            a.label(col, title, "small").pack(anchor="w")
            lb = tk.Listbox(col, width=width, height=14, exportselection=False, font=a.f_body, bg=c["entry"], fg=c["text"],
                            selectbackground=c["accent"], selectforeground=c["on_accent"], highlightthickness=0, relief="flat", activestyle="none")
            lb.pack()
            boxes.append(lb)
        groups, insts, presets = boxes
        mine = instruments.load_my_sounds()
        group_names = list(instruments.CATEGORIES) + (["My sounds"] if mine else [])
        for g in group_names:
            groups.insert("end", g)
        state = {"sound": t.sound, "ids": [], "presets": []}

        def ids_in(group):
            if group == "My sounds":
                return [(f"my:{n}", n) for n in mine]
            return [(k, v["name"]) for k, v in instruments.INSTRUMENTS.items() if v["cat"] == group]

        def presets_of(inst_id):
            if inst_id.startswith("my:"):
                return [("Default", instruments.encode(mine[inst_id[3:]]))]
            return [(p, inst_id if p == "Default" else f"{inst_id}/{p}") for p in instruments.INSTRUMENTS[inst_id]["presets"]]

        def matches(text):
            """Every instrument whose name, or one of whose presets, contains the text."""
            text = text.strip().lower()
            found = []
            for k, v in instruments.INSTRUMENTS.items():
                if text in v["name"].lower() or text in v["cat"].lower() or any(text in p.lower() for p in v["presets"]):
                    found.append((k, f"{v['name']} ({v['cat'].split(' and ')[0]})"))
            for n in mine:
                if text in n.lower():
                    found.append((f"my:{n}", f"{n}  (My sounds)"))
            return found

        def fill_instruments(_=None):
            sel = groups.curselection()
            query = search.get().strip()
            if query:
                state["ids"] = matches(query)
                self.browser_count.config(text=f"{len(state['ids'])} found")
            else:
                self.browser_count.config(text=f"{sum(len(v['presets']) for v in instruments.INSTRUMENTS.values())} presets in {len(instruments.INSTRUMENTS)} instruments")
                if not sel:
                    return
                state["ids"] = ids_in(group_names[sel[0]])
            insts.delete(0, "end")
            for _id, label in state["ids"]:
                insts.insert("end", label)
            presets.delete(0, "end")

        def fill_presets(_=None):
            sel = insts.curselection()
            if not sel:
                return
            state["presets"] = presets_of(state["ids"][sel[0]][0])
            presets.delete(0, "end")
            for name, _s in state["presets"]:
                presets.insert("end", name)
            presets.selection_set(0)
            choose()

        def choose(_=None):
            sel = presets.curselection()
            if sel:
                state["sound"] = state["presets"][sel[0]][1]
                self.hear_phrase(state["sound"], t.tune)

        def use(_=None):
            self.set_sound_silently(t, state["sound"])
            win.destroy()
            self.after_sound(t)

        def design():
            win.destroy()
            from .designer_page import SoundDesigner
            SoundDesigner(self, t)

        groups.bind("<<ListboxSelect>>", fill_instruments)
        search.trace_add("write", lambda *_: fill_instruments())
        insts.bind("<<ListboxSelect>>", fill_presets)
        presets.bind("<<ListboxSelect>>", choose)
        presets.bind("<Double-Button-1>", use)
        self.browser_use, self.browser_state = use, state
        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(12, 0))
        FlatButton(row, "Use this sound", use, a).pack(side="left")
        FlatButton(row, "Hear it again", lambda: self.hear_phrase(state["sound"], t.tune), a, kind="secondary").pack(side="left", padx=8)
        if getattr(self, "can_design", True):
            FlatButton(row, "Design a sound...", design, a, kind="secondary").pack(side="left")
        FlatButton(row, "Cancel", win.destroy, a, kind="secondary").pack(side="right")
        # start on the sound the track has now
        if instruments.is_custom(t.sound):
            label = instruments.label(t.sound)
            gi = group_names.index("My sounds") if label in mine else 0
            groups.selection_set(gi)
            fill_instruments()
            if label in mine:
                insts.selection_set([n for _i, n in state["ids"]].index(label))
                state["presets"] = presets_of(f"my:{label}")
                presets.insert("end", "Default")
                presets.selection_set(0)
        else:
            name, preset = instruments.split(t.sound)
            groups.selection_set(instruments.CATEGORIES.index(instruments.INSTRUMENTS[name]["cat"]))
            fill_instruments()
            insts.selection_set([k for k, _n in state["ids"]].index(name))
            state["presets"] = presets_of(name)
            for p, _s in state["presets"]:
                presets.insert("end", p)
            presets.selection_set([p for p, _s in state["presets"]].index(preset))

    def after_sound(self, t):
        self.app.show_page("studio")

    def set_sound_silently(self, t, value):
        self.edit()
        t.sound = value

    def hear_phrase(self, sound, tune=None):
        """A short arpeggio so you can judge a sound."""
        if self.play_started is not None:
            return
        import numpy as np
        from .notation import play_samples
        notes = [60, 64, 67, 72]
        y = np.zeros(int(1.6 * studio.SR), np.float32)
        for i, pitch in enumerate(notes):
            snd = studio.synth_note(pitch, 0.5, sound, tune=tune)
            at = int(i * 0.28 * studio.SR)
            m = min(len(snd), len(y) - at)
            y[at:at + m] += 0.45 * snd[:m]
        play_samples(y, "firstnote_note.wav")

    def set_volume(self, t, value):
        t.volume = int(float(value)) / 100
        self.app.project_dirty = True
        mixer = getattr(self, "mixer", None)
        if mixer is not None and id(t) in mixer.faders:
            mixer.faders[id(t)].set(t.volume * 100)

    def set_pan(self, t, value):
        t.pan = round(float(value)) / 100
        self.app.project_dirty = True
        mixer = getattr(self, "mixer", None)
        if mixer is not None and id(t) in mixer.pans:
            mixer.pans[id(t)].set(t.pan * 100)

    def set_color(self, t, j):
        self.edit()
        t.color = j
        self.app.show_page("studio")

    def pan_to(self, t, value):
        self.edit()
        t.pan = value
        self.app.show_page("studio")

    def flip(self, t, attr):
        self.edit()
        setattr(t, attr, not getattr(t, attr))
        self.app.show_page("studio")

    def set_tempo(self):
        try:
            bpm = float(self.bpm.get())
            if not 40 <= bpm <= 300:
                raise ValueError
        except ValueError:
            self.bpm.set(f"{self.p.bpm:g}")
            self.app.set_status("Tempo must be a number between 40 and 300.")
            return
        if bpm != self.p.bpm:
            self.edit()
            self.p.bpm = bpm

    def tap(self):
        """Tap the tempo: click the word Tempo, or press T, in time with the beat."""
        import time
        bpm = studio.tap_tempo(self.taps, time.monotonic())
        if bpm is None:
            self.app.set_status("Keep tapping (click the word Tempo, or press T) in time with the beat...")
            return
        if bpm != self.p.bpm:
            if len(self.taps) <= 3:
                self.edit()                                 # one Undo step for a whole round of tapping
            self.p.bpm = float(bpm)
            self.app.project_dirty = True
        self.bpm.set(f"{bpm}")
        self.app.set_status(f"Tempo {bpm}. Keep tapping to follow the beat, or stop and it stays.")

    def set_swing(self, value):
        self.p.swing = round(value / 100, 3)
        self.swing_label.config(text=f"{value:.0f}%")
        self.app.project_dirty = True

    def set_bars(self):
        n = self.bars.get()
        if n == self.p.bars:
            return
        self.edit()
        studio.set_bars(self.p, n)
        self.app.studio_page_start = min(self.app.studio_page_start, max(0, n - self.view))
        self.app.show_page("studio")

    def page(self, d):
        a = self.app
        a.studio_page_start = max(0, min(self.p.bars - 1, a.studio_page_start + d * self.view))
        a.studio_page_start -= a.studio_page_start % self.view
        if self.canvas is None:
            return
        self.update_bar_label()
        self.draw()

    def zoom(self, d):
        a = self.app
        i = max(0, min(len(ZOOMS) - 1, ZOOMS.index(a.studio_view) + d))
        a.studio_view = ZOOMS[i]
        a.studio_page_start -= a.studio_page_start % self.view
        self.update_bar_label()
        self.draw()

    def shift(self, semitones):
        a = self.app
        a.studio_low = max(0, min(127 - ROWS, a.studio_low + semitones))
        self.draw()

    def clear_track(self):
        t = self.track()
        self.edit()
        t.notes = []
        t.pattern = {d: [0] * self.p.steps for d in studio.DRUMS} if t.kind == "drums" else t.pattern
        self.draw()

    def drum_preset(self, name):
        self.edit()
        studio.apply_drum_preset(self.track(), name, self.p.steps)
        self.draw()

    def audio_to_notes(self):
        self.app.audio_track_to_notes(self.track())

    # ---- playing ----

    def play(self, from_bar=0, to_bar=None, loop=None):
        """Play the song from a bar; with to_bar, only the bars from from_bar up to (not including) to_bar. loop=True or False overrides the
        Loop switch (used by 'Loop this part')."""
        a = self.app
        if studio.is_empty(self.p):
            a.set_status("The song is empty. Click some notes or drum hits in first.")
            return
        from .notation import play_samples
        self.set_tempo()
        stems = []
        y = studio.render_stereo(self.p, stems=stems)
        loop = getattr(a, "studio_loop", False) if loop is None else loop
        self.levels = studio.loudness_curve(y.mean(axis=1))
        self.stem_levels = {id(t): studio.loudness_curve(x) for t, x in stems}
        self.loop_len = None
        self.range_start = 0.0
        ranged = to_bar is not None and 0 <= from_bar < to_bar <= self.p.bars
        self.range_bars = (from_bar, to_bar) if ranged else None
        self.draw_sections()
        if ranged:                                                   # only some bars: the counters still show the song's own bar numbers
            bar_n = int(16 * self.p.step_seconds * studio.SR)
            y = y[from_bar * bar_n:to_bar * bar_n]
            self.range_start = from_bar * bar_n / studio.SR
        if loop:                                                     # the song again and again, without its reverb tail, for up to three minutes
            import numpy as np
            one = len(y) if ranged else int(self.p.bars * 16 * self.p.step_seconds * studio.SR)
            y = y[:one]
            self.loop_len = len(y) / studio.SR
            y = np.tile(y, (max(2, min(60, int(180 * studio.SR // max(1, len(y))))), 1))
        if getattr(a, "studio_click", False):                        # a metronome under the song: a louder click on the first beat of each bar
            from . import record
            click = record.click_track(self.p.bpm, len(y) / studio.SR, 0, 4, studio.SR)[:len(y)]
            y = y.copy()
            y[:len(click)] += (click * 0.5)[:, None]
        skip = 0 if ranged else int(max(0, min(from_bar, self.p.bars - 1)) * 16 * self.p.step_seconds * studio.SR)
        out = y[skip:] if skip else y
        self.count_in = 0.0
        if getattr(a, "studio_countin", False):                       # one bar of clicks (four beats, the first one louder) before the song starts
            import numpy as np
            from . import record
            bar = 4 * 60.0 / self.p.bpm
            cin = record.click_track(self.p.bpm, bar, 0, 4, studio.SR)[:int(bar * studio.SR)]
            out = np.concatenate([np.repeat((cin * 0.6)[:, None], out.shape[1], axis=1).astype(out.dtype), out])
            self.count_in = len(cin) / studio.SR
        play_samples(out)
        self.play_started = time.time() - skip / studio.SR              # the counters and meters keep the whole song's time
        self.play_len = len(y) / studio.SR
        self.tick()

    def toggle_play(self):
        if self.play_started is None:
            self.play()
        else:
            self.stop()

    def stop(self):
        from .notation import stop_playing
        stop_playing()
        self.play_started = None
        if getattr(self, "range_bars", None):
            self.range_bars = None
            try:
                self.draw_sections()
            except (AttributeError, tk.TclError):
                pass
        try:
            self.clock.config(text="1 . 1")
            self.meter.set(0)
            if getattr(self, "mixer", None) is not None:
                self.mixer.silence()
        except (AttributeError, tk.TclError):
            pass
        if self.canvas is not None and getattr(self, "playhead", None):
            try:
                self.canvas.coords(self.playhead, -5, 0, -5, 0)
            except tk.TclError:
                pass

    def tick(self):
        """Move the playhead and the bar counter while the song plays."""
        a = self.app
        if self.play_started is None:
            return
        if a.page_name != "studio":              # leaving the Studio stops the sound
            self.stop()
            return
        now = time.time() - self.play_started - getattr(self, "count_in", 0.0)
        if now < 0:                                                 # the count-in is playing: the song has not started yet
            self.clock.config(text="count")
            a.root.after(40, self.tick)
            return
        if now > self.play_len:
            self.stop()
            return
        if getattr(self, "loop_len", None):
            now %= self.loop_len                                    # looping: the counters start over with each round
        now += getattr(self, "range_start", 0.0)                    # (when only some bars play, the counters start at the first of them)
        whole = now / self.p.step_seconds
        lv = getattr(self, "levels", None)
        if lv is not None and len(lv):
            self.meter.set(float(lv[min(len(lv) - 1, int(now / studio.LEVEL_HOP))]))
        if getattr(self, "mixer", None) is not None:
            self.mixer.set_levels(now)
        self.clock.config(text=f"{int(whole // 16) + 1} . {int(whole % 16 // 4) + 1}")
        if self.canvas is not None:
            steps, x0, sw = self.geometry()
            s = whole - a.studio_page_start * 16
            if 0 <= s < steps:
                x = x0 + s * sw
                self.canvas.coords(self.playhead, x, 0, x, self.height)
        a.root.after(40, self.tick)

    # ---- files ----

    def new(self):
        a = self.app
        if not self.ok_to_leave("start a new song"):
            return
        self.stop()
        a.project, a.project_path, a.project_dirty = studio.new_project(), None, False
        a.studio_undo, a.studio_redo, a.studio_selected, a.studio_page_start = [], [], 0, 0
        a.show_page("studio")

    def ok_to_leave(self, doing):
        a = self.app
        if not a.project_dirty or studio.is_empty(self.p):
            return True
        answer = messagebox.askyesnocancel("Unsaved song", f"Save your song before you {doing}?")
        if answer is None:
            return False
        if answer:
            return self.save_song()
        return True

    def open_song(self):
        path = filedialog.askopenfilename(filetypes=[("FirstNote song", "*" + studio.EXTENSION)])
        if path:
            self.open_path(path)

    def recent_items(self):
        """The menu behind the Recent button: the songs opened or saved lately that are still there, and the autosaved work if there is any."""
        a = self.app
        items = []
        for f in [f for f in a.prefs.get("studio_recent", []) if os.path.isfile(f)][:8]:
            items.append((os.path.basename(f), lambda f=f: self.open_path(f)))
        stamp = studio.autosave_time()
        if stamp is not None and a.project_dirty is not None:
            import time
            if items:
                items.append(None)
            items.append((f"Recover the unsaved work from {time.strftime('%H:%M', time.localtime(stamp))}", self.recover))
        return items

    def recent_menu(self, widget):
        items = self.recent_items()
        if not items:
            self.app.set_status("No songs yet. Songs you open or save show up here, and so does unsaved work after a crash.")
            return
        self.app.popup_menu(items, types.SimpleNamespace(x_root=widget.winfo_rootx(), y_root=widget.winfo_rooty() + widget.winfo_height()))

    def recover(self):
        """Open the autosaved copy as a new, unsaved song."""
        from .audio import AudioError
        a = self.app
        if not self.ok_to_leave("recover the autosaved work"):
            return
        try:
            proj = studio.load_project(studio.autosave_path())
        except (AudioError, OSError) as e:
            messagebox.showerror("Recover", f"The autosaved work could not be opened: {e}")
            return
        self.stop()
        a.project, a.project_path, a.project_dirty = proj, None, True
        a.studio_undo, a.studio_redo, a.studio_selected, a.studio_page_start = [], [], 0, 0
        a.show_page("studio")
        a.set_status("Recovered the autosaved work. Save it to keep it.")

    def open_path(self, path):
        from .audio import AudioError
        a = self.app
        if not self.ok_to_leave("open another one"):
            return
        try:
            proj = studio.load_project(path)
        except AudioError as e:
            messagebox.showerror("Open song", str(e))
            return
        self.stop()
        a.project, a.project_path, a.project_dirty = proj, path, False
        a.studio_undo, a.studio_redo, a.studio_selected, a.studio_page_start = [], [], 0, 0
        a.show_page("studio")
        a.remember_studio_recent(path)
        a.set_status(f"Opened {os.path.basename(path)}.")

    def save_song(self):
        a = self.app
        path = a.project_path
        if not path:
            path = filedialog.asksaveasfilename(defaultextension=studio.EXTENSION, initialfile="my song" + studio.EXTENSION,
                                                filetypes=[("FirstNote song", "*" + studio.EXTENSION)])
        if not path:
            return False
        try:
            studio.save_project(self.p, path)
        except OSError as e:
            messagebox.showerror("Save song", f"The song could not be saved: {e.strerror or e}")
            return False
        a.project_path, a.project_dirty = path, False
        a.remember_studio_recent(path)
        studio.clear_autosave()
        self.update_name()
        a.set_status(f"Saved {os.path.basename(path)}.")
        return True

    def export_wav(self):
        if studio.is_empty(self.p):
            self.app.set_status("The song is empty, so there is nothing to export yet.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("WAV audio", "*.wav")], initialfile="my song.wav")
        if path:
            studio.export_wav(self.p, path)
            self.app.set_status(f"Saved {os.path.basename(path)}. Drag it into your DAW or music app.")

    def export_stems(self):
        if studio.is_empty(self.p):
            self.app.set_status("The song is empty, so there is nothing to export yet.")
            return
        folder = filedialog.askdirectory(title="Choose a folder for the track files")
        if folder:
            paths = studio.export_stems(self.p, folder)
            self.app.set_status(f"Saved {len(paths)} track file{'s' if len(paths) != 1 else ''} in {os.path.basename(folder) or folder}. Drag them into your DAW.")

    def export_midi(self):
        if studio.is_empty(self.p):
            self.app.set_status("The song is empty, so there is nothing to export yet.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".mid", filetypes=[("MIDI file", "*.mid")], initialfile="my song.mid")
        if path:
            studio.to_midi(self.p, path)
            self.app.set_status(f"Saved {os.path.basename(path)}. Drag it into your DAW (GarageBand, Logic, FL Studio, BandLab...).")

    def check_song(self):
        a = self.app
        notes = studio.lead_notes(self.p)
        if len(notes) < 5:
            messagebox.showinfo("Check my song", "Add at least 5 notes to a melody track so there is a phrase to compare.")
            return
        a.show_page("check")
        a.set_status("Comparing each track and the whole song with the library...")
        a.background(a._check_project, studio.copy_project(self.p))


def np_interp(t, step):
    """The volume lane's level at a step (1.0 when it has no points)."""
    if not t.auto:
        return 1.0
    xs, ys = [pt[0] for pt in t.auto], [pt[1] for pt in t.auto]
    import numpy as np
    return float(np.interp(step, xs, ys))
