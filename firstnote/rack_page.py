"""The plugin rack window: the effects on one track (or on the whole song), each with knobs you can tune."""

import tkinter as tk

import numpy as np

from . import rack
from .widgets import Knob

PER_ROW = 5            # knobs per row
GROUP_COLORS = {"Dynamics": "#f0a500", "Tone": "#4ea1f3", "Space": "#22b8a7", "Movement": "#f2709c", "Colour": "#7c6cff", "Vocal": "#e0a458"}


class RackWindow:
    def __init__(self, page, target):
        """`target` is a Track, or the word "master" for the effects on the whole song."""
        self.page, self.app, self.target = page, page.app, target
        self.index = 0
        a, c = self.app, self.app.c
        from .gui import FlatButton
        old = getattr(page, "rack_window", None)
        if old is not None:
            old.close(refresh=False)
        win = self.win = tk.Toplevel(a.root, bg=c["bg"])
        page.rack_window = self
        win.title("Effects rack: " + self.title_name())
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=16, pady=12)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        a.label(body, "Effects rack: " + self.title_name(), "h2").pack(anchor="w")
        a.label(body, "Effects run from the top down. Click one to tune it; the dot turns it on or off.", "small").pack(anchor="w", pady=(2, 8))
        cols = tk.Frame(body, bg=c["card"])
        cols.pack(fill="both", expand=True)
        self.slots = tk.Frame(cols, bg=c["card"], width=250)
        self.slots.pack(side="left", fill="y", padx=(0, 14))
        self.slots.pack_propagate(False)
        self.panel = tk.Frame(cols, bg=c["card"])
        self.panel.pack(side="left", fill="both", expand=True)
        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(10, 0))
        FlatButton(row, "+ Add effect", self.add_menu, a).pack(side="left")
        FlatButton(row, "Presets...", lambda: page.open_presets("chain" if self.target != "master" else "master"), a, kind="secondary").pack(side="left", padx=8)
        FlatButton(row, "Hear it", self.hear, a, kind="secondary").pack(side="left")
        FlatButton(row, "Hear without it", self.hear_dry, a, kind="secondary").pack(side="left", padx=8)
        FlatButton(row, "Done", self.close, a, kind="secondary").pack(side="right")
        self.refresh()
        win.protocol("WM_DELETE_WINDOW", self.close)

    # ---- what we are editing ----

    def title_name(self):
        return "the whole song (master)" if self.target == "master" else self.target.name

    def items(self):
        return self.page.p.master if self.target == "master" else self.target.rack

    def set_items(self, items):
        if self.target == "master":
            self.page.p.master = items
        else:
            self.target.rack = items
        self.app.project_dirty = True

    # ---- drawing ----

    def refresh(self):
        a, c = self.app, self.app.c
        items = self.items()
        for w in self.slots.winfo_children():
            w.destroy()
        for w in self.panel.winfo_children():
            w.destroy()
        if not items:
            a.label(self.slots, "Nothing here yet.\nPress + Add effect, or pick a chain\nfrom Presets...", "small").pack(anchor="w", pady=8)
            a.label(self.panel, "Add an effect to start.\nThere are %d to choose from:\n%s" % (len(rack.EFFECTS), ", ".join(e["name"] for e in rack.EFFECTS.values())),
                    "small", wraplength=360).pack(anchor="w", pady=8)
            return
        self.index = max(0, min(self.index, len(items) - 1))
        for i, e in enumerate(items):
            sel = i == self.index
            bg = c["card2"] if sel else c["card"]
            outer = tk.Frame(self.slots, bg=bg)
            outer.pack(fill="x", pady=2)
            tone = GROUP_COLORS.get(rack.EFFECTS[e["type"]]["group"], c["accent"])
            tk.Frame(outer, bg=tone if e["on"] else c["line"], width=5).pack(side="left", fill="y")
            row = tk.Frame(outer, bg=bg, padx=6, pady=7)
            row.pack(side="left", fill="x", expand=True)
            dot = tk.Label(row, text="●" if e["on"] else "○", font=a.f_button, cursor="hand2", bg=bg, fg=c["accent"] if e["on"] else c["muted"])
            dot.pack(side="left")
            dot.bind("<Button-1>", lambda ev, k=i: self.toggle(k))
            name = tk.Label(row, text=rack.EFFECTS[e["type"]]["name"], anchor="w", font=a.f_body, cursor="hand2", bg=bg, fg=c["text"] if e["on"] else c["muted"])
            name.pack(side="left", padx=6, fill="x", expand=True)
            name.bind("<Button-1>", lambda ev, k=i: self.select(k))
            for text, fn in (("x", self.remove), ("v", lambda k: self.move(k, +1)), ("^", lambda k: self.move(k, -1))):
                b = tk.Label(row, text=text, font=a.f_small, cursor="hand2", width=2, bg=c["entry"], fg=c["muted"])
                b.pack(side="right", padx=1)
                b.bind("<Button-1>", lambda ev, k=i, f=fn: f(k))
        self.draw_panel()

    def draw_panel(self):
        a, c = self.app, self.app.c
        e = self.items()[self.index]
        spec = rack.EFFECTS[e["type"]]
        a.label(self.panel, spec["name"], "h2").pack(anchor="w")
        tone = GROUP_COLORS.get(spec["group"], c["accent"])
        chip = tk.Label(self.panel, text=spec["group"].upper() + ("  (switched off)" if not e["on"] else ""), font=a.f_small, fg=tone, bg=c["card"])
        chip.pack(anchor="w")
        tags = tk.Frame(self.panel, bg=c["card"])
        tags.pack(anchor="w", pady=(6, 4))
        for name in spec["presets"]:
            t = tk.Label(tags, text=name, cursor="hand2", font=a.f_small, padx=8, pady=4, bg=c["card2"], fg=c["text"])
            t.pack(side="left", padx=(0, 5), pady=2)
            t.bind("<Button-1>", lambda ev, n=name: self.preset(n))
        self.knobs = {}
        grid = tk.Frame(self.panel, bg=c["card"])
        grid.pack(anchor="w")
        for k, prm in enumerate(spec["params"]):
            if k % PER_ROW == 0:
                row = tk.Frame(grid, bg=c["card"])
                row.pack(anchor="w")
            knob = Knob(row, a, prm.name, prm.lo, prm.hi, e["p"][prm.key], lambda v, key=prm.key: self.change(key, v), fmt=prm.fmt, default=prm.default,
                        whole=prm.whole, on_press=self.page.edit, show=prm.show if prm.names else None)
            knob.pack(side="left", padx=1)
            self.knobs[prm.key] = knob
        if e["type"] in ("autotune", "harmonizer"):
            from .gui import FlatButton
            self.key_note = a.label(self.panel, "", "small", wraplength=360)
            row = tk.Frame(self.panel, bg=c["card"])
            row.pack(anchor="w", pady=(8, 2))
            FlatButton(row, "Find the key", self.find_key, a, kind="secondary").pack(side="left")
            if e["type"] == "autotune":
                FlatButton(row, "Show pitch graph", self.show_graph, a, kind="secondary").pack(side="left", padx=8)
            self.key_note.pack(anchor="w")
            self.graph = tk.Canvas(self.panel, width=420, height=170, bg=c["entry"], highlightthickness=0)

    # ---- actions ----

    def select(self, k):
        self.index = k
        self.refresh()

    def toggle(self, k):
        self.page.edit()
        items = self.items()
        items[k]["on"] = not items[k]["on"]
        self.app.project_dirty = True
        self.refresh()

    def remove(self, k):
        self.page.edit()
        items = self.items()
        del items[k]
        self.index = max(0, min(self.index, len(items) - 1))
        self.app.project_dirty = True
        self.refresh()

    def move(self, k, direction):
        j = k + direction
        items = self.items()
        if not 0 <= j < len(items):
            return
        self.page.edit()
        items[k], items[j] = items[j], items[k]
        self.index = j
        self.app.project_dirty = True
        self.refresh()

    def change(self, key, value):
        e = self.items()[self.index]
        prm = next(x for x in rack.EFFECTS[e["type"]]["params"] if x.key == key)
        e["p"][key] = prm.clamp(value)
        self.app.project_dirty = True

    def preset(self, name):
        self.page.edit()
        e = self.items()[self.index]
        e["p"] = rack.new_effect(e["type"], name)["p"]
        self.app.project_dirty = True
        self.refresh()
        self.hear()

    def add_menu(self):
        a, c = self.app, self.app.c
        menu = tk.Menu(self.win, tearoff=0)
        for group in rack.GROUPS:
            sub = tk.Menu(menu, tearoff=0)
            for key, spec in rack.EFFECTS.items():
                if spec["group"] == group:
                    sub.add_command(label=spec["name"], command=lambda k=key: self.add(k))
            menu.add_cascade(label=group, menu=sub)
        self.menu = menu
        try:
            menu.tk_popup(self.win.winfo_pointerx(), self.win.winfo_pointery())
        finally:
            menu.grab_release()

    def add(self, kind):
        items = self.items()
        if len(items) >= rack.MAX_SLOTS:
            from tkinter import messagebox
            messagebox.showinfo("Effects rack", f"A rack holds up to {rack.MAX_SLOTS} effects. Remove one first.")
            return
        self.page.edit()
        items.append(rack.new_effect(kind))
        self.index = len(items) - 1
        self.app.project_dirty = True
        self.refresh()

    def show_graph(self):
        """Draw the pitch as sung (grey) and as corrected (colour) over the scale's notes."""
        from . import studio, vocal
        from .gui import mix
        a, c = self.app, self.app.c
        e = self.items()[self.index]
        if self.target == "master":
            audio = studio.render_project(self.page.p)
        else:
            t = self.target
            audio = t.audio if t.kind == "audio" and t.audio is not None else studio.render_track(self.page.p, t)
        cv = self.graph
        cv.pack(anchor="w", pady=(6, 0))
        cv.delete("all")
        if audio is None or len(audio) < 4096:
            cv.create_text(10, 10, anchor="nw", text="Nothing to show yet: record or play a voice on this track.", fill=c["muted"], font=a.f_small)
            return
        times, mi, mo = vocal.graph_data(audio, e["p"])
        ok = ~np.isnan(mi)
        if ok.sum() < 5:
            cv.create_text(10, 10, anchor="nw", text="No clear pitch was heard in this track.", fill=c["muted"], font=a.f_small)
            return
        lo, hi = float(np.nanmin(mi)) - 1.5, float(np.nanmax(mi)) + 1.5
        if hi - lo < 5:
            lo, hi = lo - 1.5, hi + 1.5
        W, H = 420, 170
        top = 26                                                      # a strip for the legend, above the notes
        X = lambda t: 6 + (W - 12) * (t - times[0]) / max(times[-1] - times[0], 1e-6)
        Y = lambda m: H - 6 - (H - 6 - top) * (m - lo) / max(hi - lo, 1e-6)
        allowed = set((int(e["p"]["key"]) + s) % 12 for s in vocal.SCALE_NOTES[vocal.SCALE_NAMES[int(e["p"]["scale"]) % len(vocal.SCALE_NAMES)]])
        last = -1e9
        for m in range(int(np.ceil(hi)), int(np.floor(lo)) - 1, -1):
            if m % 12 in allowed:
                strong = m % 12 == int(e["p"]["key"])
                cv.create_line(6, Y(m), W - 6, Y(m), fill=c["muted"] if strong else c["line"])
                if Y(m) - last >= 16 and 0 <= m < 128:                 # a label only where there is room for it
                    cv.create_text(W - 8, Y(m) - 1, anchor="se", text=vocal.NOTE_NAMES[m], fill=c["muted"], font=a.f_small)
                    last = Y(m)
        for series, colour, width in ((mi, mix(c["muted"], c["text"], 0.5), 2), (mo, c["accent2"], 2)):
            pts, prev = [], None
            for t, m in zip(times, series):
                if np.isnan(m):
                    if len(pts) >= 4:
                        cv.create_line(pts, fill=colour, width=width)
                    pts = []
                    continue
                pts += [X(t), Y(m)]
            if len(pts) >= 4:
                cv.create_line(pts, fill=colour, width=width)
        cv.create_rectangle(0, 0, W, top - 4, fill=c["entry"], outline="")
        cv.create_text(8, 6, anchor="nw", text="grey: as sung   colour: corrected", fill=c["muted"], font=a.f_small)

    def hear_dry(self):
        """A/B: play the same thing with the effect you are editing switched off."""
        from . import studio
        project = studio.copy_project(self.page.p)
        if self.target == "master":
            items, idx = project.master, None
        else:
            if not any(t is self.target for t in self.page.p.tracks):
                return                                           # the track was deleted or the song changed (Undo) while this window was open
            idx = next(i for i, t in enumerate(self.page.p.tracks) if t is self.target)
            items = project.tracks[idx].rack
        if 0 <= self.index < len(items):
            items[self.index]["on"] = False
        if idx is None:
            self.page.hear_song(project)
        else:
            self.page.hear_track(project.tracks[idx], project)

    def find_key(self):
        """Listen to the track and set the Key and Scale knobs of the effect."""
        from . import studio, vocal
        if self.target == "master":
            audio = studio.render_project(self.page.p)
        else:
            t = self.target
            audio = t.audio if t.kind == "audio" and t.audio is not None else studio.render_track(self.page.p, t)
        found = vocal.detect_key(audio) if audio is not None and len(audio) else None
        if found is None:
            self.key_note.config(text="Could not hear a clear pitch. Sing or play a little more, then try again.")
            return
        key, scale, sure = found
        self.page.edit()
        e = self.items()[self.index]
        e["p"]["key"], e["p"]["scale"] = key, 0 if scale == 0 else 1
        self.app.project_dirty = True
        word = "very likely" if sure > 0.6 else "probably" if sure > 0.3 else "maybe"
        name = f"{vocal.KEYS[key]} {'major' if scale == 0 else 'minor'}"
        self.refresh()
        self.key_note.config(text=f"It sounds {word} like {name}. (A song in C major and one in A minor use the same notes, so check by ear.)")

    def hear(self):
        if self.target == "master":
            self.page.hear_song()
        else:
            self.page.hear_track(self.target)

    def close(self, refresh=True):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if getattr(self.page, "rack_window", None) is self:
            self.page.rack_window = None
        if refresh:
            try:
                self.app.show_page("studio")
            except tk.TclError:
                pass
