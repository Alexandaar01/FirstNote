"""The mixer: one vertical strip for every track and a master strip, in the Studio's right-hand panel.

Each strip has the track's name and sound, a Rack button, a tall fader, a level meter that moves while the song plays,
and Mute and Solo. Changes are the same ones the track list makes (volume, mute, solo), so both stay in step.
"""

import tkinter as tk

from . import instruments, rack, studio

STRIP_W = 96
FADER_H = 250
STRIP_H = 468


class MixerView:
    def __init__(self, page, parent):
        self.page, self.app, self.parent = page, page.app, parent
        self.meters, self.faders, self.pans = {}, {}, {}    # id(track) -> VMeter / VFader / pan slider
        self.master_meter = None
        self.build()

    def build(self):
        from .studio_page import track_color
        from .widgets import FlatSlider, VFader, VMeter
        a, c, page = self.app, self.app.c, self.page
        head = tk.Frame(self.parent, bg=c["card"])
        head.pack(fill="x")
        a.caption(head, "Mixer").pack(side="left")
        a.label(head, "Drag a fader; double-click it to reset. The small slider above it places the track left or right. Meters move while it plays.",
                "small").pack(side="left", padx=12)
        row = tk.Frame(self.parent, bg=c["card"])
        row.pack(fill="both", expand=True, pady=(10, 0))
        for i, t in enumerate(page.p.tracks):
            sel = i == a.studio_selected
            col = track_color(i)
            strip = tk.Frame(row, bg=c["card2"] if sel else c["entry"], width=STRIP_W, height=STRIP_H, highlightthickness=1,
                             highlightbackground=col if sel else c["line"])
            strip.pack(side="left", fill="y", padx=(0, 6))
            strip.pack_propagate(False)
            tk.Frame(strip, bg=col, height=4).pack(fill="x")
            name = tk.Label(strip, text=t.name if len(t.name) <= 11 else t.name[:10] + "…", font=a.f_button, bg=strip["bg"],
                            fg=c["text"], cursor="hand2")
            name.pack(pady=(6, 0))
            kind = {"melody": instruments.label(t.sound), "drums": t.kit.capitalize() + " kit", "audio": "Recording"}[t.kind]
            sound = tk.Label(strip, text=kind if len(kind) <= 13 else kind[:12] + "…", font=a.f_small, bg=strip["bg"], fg=c["muted"],
                             cursor="hand2")
            sound.pack()
            for w in (strip, name, sound):
                w.bind("<Button-1>", lambda e, k=i: page.select(k))
                a.bind_context(w, lambda e, k=i: page.track_menu(k))
            n = len(rack.active(t.rack))
            self.small_button(strip, "Rack" + (f" ({n})" if n else ""), lambda tr=t: page.open_rack(tr)).pack(pady=(8, 6))
            pan = tk.Frame(strip, bg=strip["bg"])
            pan.pack(pady=(0, 4))
            tk.Label(pan, text="L", font=a.f_small, bg=strip["bg"], fg=c["muted"]).pack(side="left")
            sl = FlatSlider(pan, a, -100, 100, t.pan * 100, lambda v, tr=t: page.set_pan(tr, v), width=60, on_press=page.edit)
            sl.pack(side="left")
            sl.bind("<Double-Button-1>", lambda e, tr=t, w=sl: (page.set_pan(tr, 0), w.set(0)), add="+")
            tk.Label(pan, text="R", font=a.f_small, bg=strip["bg"], fg=c["muted"]).pack(side="left")
            self.pans[id(t)] = sl
            body = tk.Frame(strip, bg=strip["bg"])
            body.pack()
            fader = VFader(body, a, t.volume * 100, lambda v, tr=t: page.set_volume(tr, v), height=FADER_H, color=col, on_press=page.edit)
            fader.pack(side="left")
            self.faders[id(t)] = fader
            meter = VMeter(body, a, height=FADER_H)
            meter.pack(side="left", padx=(2, 0))
            self.meters[id(t)] = meter
            chips = tk.Frame(strip, bg=strip["bg"])
            chips.pack(pady=(8, 6))
            for text, attr in (("M", "mute"), ("S", "solo")):
                on = getattr(t, attr)
                b = tk.Label(chips, text=text, width=3, cursor="hand2", font=a.f_button, pady=2,
                             bg=(c["warn"] if attr == "solo" else c["bad"]) if on else c["card"], fg=c["on_accent"] if on else c["muted"])
                b.pack(side="left", padx=2)
                b.bind("<Button-1>", lambda e, tr=t, at=attr: page.flip(tr, at))
        master = tk.Frame(row, bg=c["entry"], width=STRIP_W, height=STRIP_H, highlightthickness=1, highlightbackground=c["accent2"])
        master.pack(side="left", fill="y")
        master.pack_propagate(False)
        tk.Frame(master, bg=c["accent2"], height=4).pack(fill="x")
        tk.Label(master, text="Master", font=a.f_button, bg=master["bg"], fg=c["text"]).pack(pady=(6, 0))
        tk.Label(master, text="whole song", font=a.f_small, bg=master["bg"], fg=c["muted"]).pack()
        n = len(rack.active(page.p.master))
        self.small_button(master, "Effects" + (f" ({n})" if n else ""), lambda: page.open_rack("master")).pack(pady=(8, 6))
        body = tk.Frame(master, bg=master["bg"])
        body.pack()
        self.master_meter = VMeter(body, a, height=FADER_H, width=16)
        self.master_meter.pack()
        tk.Label(master, text="level", font=a.f_small, bg=master["bg"], fg=c["muted"]).pack(pady=(8, 0))

    def small_button(self, parent, text, command):
        c = self.app.c
        b = tk.Label(parent, text=text, font=self.app.f_small, padx=10, pady=3, cursor="hand2", bg=c["card2"], fg=c["text"],
                     highlightthickness=1, highlightbackground=c["line"])
        b.bind("<Button-1>", lambda e: command())
        return b

    def set_levels(self, now):
        """Move the meters to the sound at `now` seconds into the song (called while it plays)."""
        page = self.page
        curves = getattr(page, "stem_levels", None)
        if not curves:
            return
        idx = int(now / studio.LEVEL_HOP)
        for key, meter in self.meters.items():
            curve = curves.get(key)
            meter.set(0 if curve is None else float(curve[min(len(curve) - 1, idx)]))
        mix = getattr(page, "levels", None)
        if mix is not None and len(mix):
            self.master_meter.set(float(mix[min(len(mix) - 1, idx)]))

    def silence(self):
        for m in list(self.meters.values()) + [self.master_meter]:
            try:
                m.set(0)
            except (tk.TclError, AttributeError):
                pass
