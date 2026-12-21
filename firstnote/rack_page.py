"""The plugin rack window: the effects on one track (or on the whole song), each with knobs you can tune."""

import tkinter as tk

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
