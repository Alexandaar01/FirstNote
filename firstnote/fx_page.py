"""The "Tune" window: knobs for how a melody track's notes are tuned and how its instrument's attack, release and tone behave."""

import tkinter as tk

from . import effects
from .widgets import Knob


class TuneWindow:
    def __init__(self, page, track):
        self.page, self.app, self.track = page, page.app, track
        a, c = self.app, self.app.c
        from .gui import FlatButton
        old = getattr(page, "tune_window", None)
        if old is not None:
            old.close(refresh=False)
        win = self.win = tk.Toplevel(a.root, bg=c["bg"])
        page.tune_window = self
        win.title(f"Tune: {track.name}")
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=18, pady=14)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        a.label(body, f"Tune {track.name}", "h2").pack(anchor="w")
        a.label(body, "Drag a knob up or down (or use the mouse wheel). Double-click a knob to put it back.", "small").pack(anchor="w", pady=(2, 8))
        self.knobs = {}
        row = tk.Frame(body, bg=c["card"])
        row.pack(anchor="w", pady=(2, 8))
        self.add(row, "octave", "Octave", -3, 3, "{:+.0f}", whole=True)
        self.add(row, "semitones", "Semitones", -12, 12, "{:+.0f}", whole=True)
        self.add(row, "cents", "Fine tune", -100, 100, "{:+.0f} c", whole=True)
        self.add(row, "attack", "Attack", 0.2, 5.0, "x{:.1f}")
        self.add(row, "release", "Release", 0.2, 5.0, "x{:.1f}")
        self.add(row, "tone", "Tone", -1.0, 1.0, "{:+.1f}")
        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(8, 0))
        FlatButton(row, "Hear it", lambda: page.hear_track(track), a).pack(side="left")
        FlatButton(row, "Reset", self.reset, a, kind="secondary").pack(side="left", padx=8)
        FlatButton(row, "Effects rack...", lambda: (self.close(refresh=False), page.open_rack(track)), a, kind="secondary").pack(side="left")
        FlatButton(row, "Done", self.close, a, kind="secondary").pack(side="right")
        win.protocol("WM_DELETE_WINDOW", self.close)

    def add(self, parent, key, name, lo, hi, fmt, whole=False):
        v = effects.clean_tune(self.track.tune)[key]
        k = Knob(parent, self.app, name, lo, hi, v, lambda val, kk=key: self.change(kk, val), fmt=fmt, default=effects.TUNE_DEFAULTS[key],
                 whole=whole, on_press=self.page.edit)
        k.pack(side="left", padx=2)
        self.knobs[key] = k

    def change(self, key, value):
        current = effects.clean_tune(self.track.tune)
        current[key] = value
        self.track.tune = effects.clean_tune(current)
        self.app.project_dirty = True

    def reset(self):
        self.page.edit()
        self.track.tune = {}
        for key, knob in self.knobs.items():
            knob.set(effects.TUNE_DEFAULTS[key])

    def close(self, refresh=True):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if getattr(self.page, "tune_window", None) is self:
            self.page.tune_window = None
        if refresh:
            try:
                self.app.show_page("studio")
            except tk.TclError:
                pass
