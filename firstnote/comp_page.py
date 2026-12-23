"""The comping window: pick the best bar from each take and combine them into one recording ("Comp")."""

import tkinter as tk

import numpy as np

from . import studio

CELL_W, CELL_H = 70, 46
LABEL_W = 120


class CompWindow:
    def __init__(self, page):
        self.page, self.app = page, page.app
        a, c = self.app, self.app.c
        from .gui import FlatButton
        old = getattr(page, "comp_window", None)
        if old is not None:
            old.close()
        self.takes = [i for i, t in enumerate(page.p.tracks) if t.kind == "audio" and t.audio is not None and len(t.audio)]
        bars = page.p.bars
        self.picks = [self.takes[0] if self.takes else None] * bars
        win = self.win = tk.Toplevel(a.root, bg=c["bg"])
        page.comp_window = self
        win.title("Combine takes")
        win.transient(a.root)
        body = tk.Frame(win, bg=c["card"], padx=16, pady=12)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        a.label(body, "Combine takes (comping)", "h2").pack(anchor="w")
        a.label(body, "Each row is one take, each column is one bar. Click the take you like best for every bar, then press Make comp.", "small",
                wraplength=560).pack(anchor="w", pady=(2, 8))
        w = LABEL_W + CELL_W * bars + 4
        self.canvas = tk.Canvas(body, width=min(w, 900), height=CELL_H * max(len(self.takes), 1) + 26, bg=c["card"], highlightthickness=0, cursor="hand2")
        self.canvas.pack(anchor="w")
        self.canvas.bind("<Button-1>", self.click)
        self.peaks = {k: self.bar_peaks(k) for k in self.takes}
        row = tk.Frame(body, bg=c["card"])
        row.pack(fill="x", pady=(10, 0))
        FlatButton(row, "Make comp", self.make, a).pack(side="left")
        FlatButton(row, "Hear comp", self.hear, a, kind="secondary").pack(side="left", padx=8)
        FlatButton(row, "Done", self.close, a, kind="secondary").pack(side="right")
        self.draw()
        win.protocol("WM_DELETE_WINDOW", self.close)

    def bar_peaks(self, k):
        """A few peak readings per bar for drawing a small waveform of each take."""
        p = self.page.p
        bar = int(round(p.step_seconds * 16 * studio.SR))
        a = np.abs(np.asarray(p.tracks[k].audio, np.float32))
        out = []
        for b in range(p.bars):
            seg = a[b * bar:(b + 1) * bar]
            if len(seg) == 0:
                out.append(np.zeros(16))
                continue
            chunks = np.array_split(seg, 16)
            out.append(np.array([ch.max() if len(ch) else 0.0 for ch in chunks]))
        top = max((pk.max() for pk in out), default=0) or 1.0
        return [pk / top for pk in out]

    def draw(self):
        a, c = self.app, self.app.c
        from .gui import mix, rounded
        from .studio_page import track_color
        cv = self.canvas
        cv.delete("all")
        for b in range(self.page.p.bars):
            cv.create_text(LABEL_W + b * CELL_W + CELL_W / 2, 10, text=f"Bar {b + 1}", font=a.f_small, fill=c["muted"])
        for r, k in enumerate(self.takes):
            y = 22 + r * CELL_H
            col = track_color(k, self.page.p.tracks[k])
            cv.create_text(4, y + CELL_H / 2, text=self.page.p.tracks[k].name, anchor="w", font=a.f_small, fill=c["text"], width=LABEL_W - 8)
            for b in range(self.page.p.bars):
                x = LABEL_W + b * CELL_W
                chosen = self.picks[b] == k
                rounded(cv, x + 2, y + 2, x + CELL_W - 2, y + CELL_H - 2, 6, fill=mix(c["card2"], col, 0.35) if chosen else c["card2"],
                        outline=col if chosen else c["line"])
                pk = self.peaks[k][b]
                mid = y + CELL_H / 2
                for i, v in enumerate(pk):
                    xx = x + 6 + i * (CELL_W - 12) / 16
                    h = max(1, v * (CELL_H / 2 - 7))
                    cv.create_line(xx, mid - h, xx, mid + h, fill=col if chosen else c["muted"], width=2)
        if not self.takes:
            cv.create_text(4, 30, text="There are no recordings yet. Record a take first.", anchor="w", font=a.f_small, fill=c["muted"])

    def click(self, e):
        if not self.takes:
            return
        b = (e.x - LABEL_W) // CELL_W
        r = (e.y - 22) // CELL_H
        if 0 <= b < len(self.picks) and 0 <= r < len(self.takes):
            self.picks[b] = self.takes[r]
            self.draw()

    def comp_project(self):
        return self.page.p

    def make(self):
        page = self.page
        page.edit()
        t = None
        try:
            t = studio.add_comp(page.p, self.picks)
        except ValueError as err:
            page.app.studio_undo.pop()
            page.app.set_status(str(err))
            return
        if t is None:
            page.app.studio_undo.pop()
            from tkinter import messagebox
            messagebox.showinfo("FirstNote Studio", f"A song can have up to {studio.MAX_TRACKS} tracks.")
            return
        page.app.studio_selected = len(page.p.tracks) - 1
        self.close()
        page.app.show_page("studio")
        page.app.set_status("Made a new track, Comp, from your best bars.")

    def hear(self):
        from .notation import play_samples
        play_samples(studio.comp(self.page.p, self.picks), "firstnote_note.wav")

    def close(self):
        if getattr(self.page, "comp_window", None) is self:
            self.page.comp_window = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass
