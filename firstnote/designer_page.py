"""The sound designer window: shape your own instrument, hear it, and keep it.

Changing a slider only changes the settings; press "Hear it" to play a short phrase with them.
"Use this sound" puts the sound on the track (and stores it inside the song), and
"Save to My sounds" also keeps it in your list so you can use it in any song.
"""

import tkinter as tk
from tkinter import simpledialog

from . import instruments
from .widgets import FlatSlider

# (key, label, hint, number format)
SLIDERS = [
    ("Tone", [("bright", "Brightness fade", "0 = stays bright, higher = overtones die away fast", "{:.2f}"),
              ("decay", "Fade out", "0 = holds its volume, higher = dies away", "{:.1f}"),
              ("floor", "Held level", "how loud it stays while you hold the note", "{:.2f}")]),
    ("Shape", [("attack", "Attack", "seconds to fade in", "{:.3f}"),
               ("release", "Release", "seconds to fade out after the note ends", "{:.2f}")]),
    ("Movement", [("vib_depth", "Vibrato depth", "wobble in the pitch (cents)", "{:.0f}"),
                  ("vib_rate", "Vibrato speed", "wobbles per second", "{:.1f}"),
                  ("vib_delay", "Vibrato delay", "seconds before the wobble starts", "{:.2f}")]),
    ("Width", [("voices", "Voices", "how many copies play together", "{:.0f}"),
               ("spread", "Detune", "how far apart the copies are (cents)", "{:.0f}")]),
    ("Texture", [("noise", "Breath / pluck noise", "a little noise at the start", "{:.2f}")]),
    ("FM bell tone", [("fm_ratio", "Ratio", "pitch of the second wave", "{:.1f}"),
                      ("fm_index", "Amount", "how much it bends the sound", "{:.1f}"),
                      ("fm_decay", "Amount fades", "how fast the bend dies away", "{:.1f}")]),
]


class SoundDesigner:
    def __init__(self, page, track):
        self.page, self.app, self.track = page, page.app, track
        self.design = instruments.design_from(track.sound)
        self.win = None
        self.open()

    def open(self):
        a, c = self.app, self.app.c
        from .gui import FlatButton
        win = self.win = tk.Toplevel(a.root, bg=c["bg"])
        win.title("Sound designer")
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=18, pady=14)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        a.label(body, "Sound designer", "h2").pack(anchor="w")
        a.label(body, "Start from the sound on this track, then shape it. Hear it plays a short phrase.", "small").pack(anchor="w", pady=(2, 8))

        top = tk.Frame(body, bg=c["card"])
        top.pack(fill="x")
        a.label(top, "Name", "small").pack(side="left")
        self.name = tk.StringVar(value=self.design["name"])
        a.entry(top, self.name, width=18).pack(side="left", padx=(6, 18), ipady=2)
        a.label(top, "Wave", "small").pack(side="left")
        self.wave = tk.StringVar(value=self.design["wave"])
        for w in instruments.WAVES:
            tk.Radiobutton(top, text=w, value=w, variable=self.wave, command=self.changed, font=a.f_small, bg=c["card"], fg=c["text"],
                           selectcolor=c["card2"], activebackground=c["card"], activeforeground=c["text"], highlightthickness=0).pack(side="left")
        self.fm_on = tk.BooleanVar(value=self.design["fm_on"])
        tk.Checkbutton(top, text="FM", variable=self.fm_on, command=self.changed, font=a.f_small, bg=c["card"], fg=c["text"],
                       selectcolor=c["card2"], activebackground=c["card"], activeforeground=c["text"],
                       highlightthickness=0).pack(side="left", padx=(10, 0))

        grid = tk.Frame(body, bg=c["card"])
        grid.pack(fill="x", pady=(10, 0))
        self.sliders, self.value_labels = {}, {}
        col = 0
        for group, items in SLIDERS:
            box = tk.Frame(grid, bg=c["card"])
            box.grid(row=0 if col < 3 else 1, column=col % 3, sticky="n", padx=(0, 18), pady=(0, 8))
            col += 1
            a.label(box, group, "small").pack(anchor="w")
            for key, text, hint, fmt in items:
                lo, hi = instruments.RANGES[key]
                line = tk.Frame(box, bg=c["card"])
                line.pack(fill="x", pady=1)
                tk.Label(line, text=text, width=17, anchor="w", font=a.f_small, bg=c["card"], fg=c["text"]).pack(side="left")
                sl = FlatSlider(line, a, lo, hi, self.design[key], lambda v, k=key: self.slide(k, v), width=110)
                sl.pack(side="left")
                lab = tk.Label(line, text=fmt.format(self.design[key]), width=6, font=a.f_small, bg=c["card"], fg=c["muted"])
                lab.pack(side="left")
                self.sliders[key], self.value_labels[key] = sl, (lab, fmt)

        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(8, 0))
        FlatButton(row, "Hear it", self.hear, a).pack(side="left")
        FlatButton(row, "Use this sound", self.use, a).pack(side="left", padx=8)
        FlatButton(row, "Save to My sounds", self.save, a, kind="secondary").pack(side="left")
        FlatButton(row, "Cancel", self.win.destroy, a, kind="secondary").pack(side="right")

    # ---- reading and changing the settings ----

    def slide(self, key, value):
        self.design[key] = value
        lab, fmt = self.value_labels[key]
        lab.config(text=fmt.format(value if key != "voices" else round(value)))

    def changed(self):
        self.design["wave"] = self.wave.get()
        self.design["fm_on"] = self.fm_on.get()

    def current(self):
        self.changed()
        d = dict(self.design)
        d["name"] = (self.name.get().strip() or "My sound")[:30]
        return instruments.clean_design(d)

    def sound(self):
        return instruments.encode(self.current())

    # ---- buttons ----

    def hear(self):
        self.page.hear_phrase(self.sound())

    def use(self):
        self.page.set_sound_silently(self.track, self.sound())
        self.win.destroy()
        self.app.show_page("studio")

    def save(self):
        d = self.current()
        name = simpledialog.askstring("Save to My sounds", "Name for this sound:", initialvalue=d["name"], parent=self.win)
        if not name or not name.strip():
            return
        saved = instruments.save_my_sound(name.strip(), d)
        self.page.set_sound_silently(self.track, instruments.encode(saved))
        self.win.destroy()
        self.app.set_status(f"Saved \"{saved['name']}\" to My sounds.")
        self.app.show_page("studio")
