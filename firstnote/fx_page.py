"""The "Tune and effects" window: knobs for a track's tuning (melody tracks) and effects (melody and drum tracks)."""

import tkinter as tk

from . import effects, studio
from .widgets import Knob


class FxWindow:
    def __init__(self, page, track):
        self.page, self.app, self.track = page, page.app, track
        a, c = self.app, self.app.c
        from .gui import FlatButton
        if getattr(page, "fx_window", None) is not None:
            try:
                page.fx_window.destroy()
            except tk.TclError:
                pass
        win = self.win = tk.Toplevel(a.root, bg=c["bg"])
        page.fx_window = self
        win.title(f"Tune and effects: {track.name}")
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=18, pady=14)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        self.body = body
        melody = track.kind == "melody"
        a.label(body, "Tune and effects", "h2").pack(anchor="w")
        a.label(body, "Drag a knob up or down (or use the mouse wheel). Double-click a knob to put it back.", "small").pack(anchor="w", pady=(2, 8))
        self.knobs = {}
        if melody:
            a.label(body, "Tuning", "small").pack(anchor="w")
            row = tk.Frame(body, bg=c["card"])
            row.pack(anchor="w", pady=(2, 8))
            self.add(row, "tune", "octave", "Octave", -3, 3, "{:+.0f}", whole=True)
            self.add(row, "tune", "semitones", "Semitones", -12, 12, "{:+.0f}", whole=True)
            self.add(row, "tune", "cents", "Fine tune", -100, 100, "{:+.0f} c", whole=True)
            self.add(row, "tune", "attack", "Attack", 0.2, 5.0, "x{:.1f}")
            self.add(row, "tune", "release", "Release", 0.2, 5.0, "x{:.1f}")
            self.add(row, "tune", "tone", "Tone", -1.0, 1.0, "{:+.1f}")
        a.label(body, "Effects", "small").pack(anchor="w")
        row = tk.Frame(body, bg=c["card"])
        row.pack(anchor="w", pady=(2, 4))
        self.add(row, "fx", "drive", "Drive", 0, 1, "{:.0%}")
        self.add(row, "fx", "chorus", "Chorus", 0, 1, "{:.0%}")
        self.add(row, "fx", "delay", "Echo", 0, 1, "{:.0%}")
        self.add(row, "fx", "delay_steps", "Echo time", 1, 16, "{:.0f} st", whole=True)
        self.add(row, "fx", "feedback", "Repeats", 0, 0.85, "{:.0%}")
        self.add(row, "fx", "reverb", "Reverb", 0, 1, "{:.0%}")
        self.add(row, "fx", "room", "Room", 0, 1, "{:.0%}")
        a.label(body, "Effect presets", "small").pack(anchor="w", pady=(6, 2))
        tags = tk.Frame(body, bg=c["card"])
        tags.pack(anchor="w")
        for name in effects.FX_PRESETS:
            tag = tk.Label(tags, text=name, cursor="hand2", font=a.f_small, padx=8, pady=4, bg=c["card2"], fg=c["text"])
            tag.pack(side="left", padx=(0, 6))
            tag.bind("<Button-1>", lambda e, n=name: self.preset(n))
        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(12, 0))
        FlatButton(row, "Hear it", self.hear, a).pack(side="left")
        FlatButton(row, "Reset all", self.reset, a, kind="secondary").pack(side="left", padx=8)
        FlatButton(row, "Done", self.destroy, a, kind="secondary").pack(side="right")
        win.protocol("WM_DELETE_WINDOW", self.destroy)

    # ---- the values live on the track (tune and fx dicts) ----

    def values(self, group):
        if group == "tune":
            return effects.clean_tune(self.track.tune)
        return effects.clean_fx(self.track.fx)

    def add(self, parent, group, key, name, lo, hi, fmt, whole=False):
        v = self.values(group)[key]
        default = (effects.TUNE_DEFAULTS if group == "tune" else effects.FX_DEFAULTS)[key]
        k = Knob(parent, self.app, name, lo, hi, v, lambda val, g=group, kk=key: self.change(g, kk, val), fmt=fmt, default=default,
                 whole=whole, on_press=self.page.edit)
        k.pack(side="left", padx=2)
        self.knobs[(group, key)] = k

    def change(self, group, key, value):
        current = self.values(group)
        current[key] = value
        clean = effects.clean_tune(current) if group == "tune" else effects.clean_fx(current)
        if group == "tune":
            self.track.tune = clean
        else:
            self.track.fx = clean
        self.app.project_dirty = True

    def preset(self, name):
        self.page.edit()
        self.track.fx = effects.clean_fx(effects.FX_PRESETS[name])
        for (group, key), knob in self.knobs.items():
            if group == "fx":
                knob.set(self.track.fx[key])
        self.hear()

    def reset(self):
        self.page.edit()
        self.track.fx = {}
        self.track.tune = {}
        for (group, key), knob in self.knobs.items():
            knob.set((effects.TUNE_DEFAULTS if group == "tune" else effects.FX_DEFAULTS)[key])

    def hear(self):
        self.page.hear_track(self.track)

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if getattr(self.page, "fx_window", None) is self:
            self.page.fx_window = None
        try:
            self.app.show_page("studio")
        except tk.TclError:
            pass
