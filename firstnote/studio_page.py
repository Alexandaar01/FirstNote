"""The Studio page: the screen for making a song (the engine is in studio.py).

The song lives on the App (app.project) so it is still there when you visit another page.
"""

import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox

from . import studio

VISIBLE_BARS = 2          # bars shown at once in the editor
ROWS = 24                 # two octaves of piano-roll rows
ROW_H = 14
KEY_W = 54
BLACK = {1, 3, 6, 8, 10}


class StudioPage:
    def __init__(self, app):
        self.app = app
        if getattr(app, "project", None) is None:
            app.project = studio.new_project()
            app.project_path = None
            app.project_dirty = False
            app.studio_undo = []
            app.studio_selected = 0
            app.studio_page_start = 0     # first bar shown
            app.studio_low = 60 - 12      # lowest pitch shown (C3)
            app.studio_len = tk.IntVar(value=1)
        self.play_started = None
        self.play_len = 0.0

    # ---- small helpers ----

    @property
    def p(self):
        return self.app.project

    def track(self):
        a = self.app
        a.studio_selected = min(a.studio_selected, len(self.p.tracks) - 1)
        return self.p.tracks[a.studio_selected]

    def edit(self):
        """Call before changing the song: remembers it for Undo and marks it as changed."""
        a = self.app
        a.studio_undo.append(studio.copy_project(self.p))
        del a.studio_undo[:-50]
        a.project_dirty = True

    def undo(self):
        a = self.app
        if a.studio_undo:
            a.project = a.studio_undo.pop()
            a.project_dirty = True
            self.app.show_page("studio")
        else:
            a.set_status("Nothing to undo.")

    # ---- the page ----

    def build(self):
        a, c, p = self.app, self.app.c, self.p
        top = a.card(a.main)
        a.label(top, "Studio", "h2").pack(anchor="w")
        a.label(top, "Make a song: click notes into the piano roll, add drums, mix the tracks, then play it or "
                     "send it to your DAW as a WAV or MIDI file. Everything here is made on your computer.",
                "small", wraplength=600).pack(anchor="w", pady=(4, 10))
        row = tk.Frame(top, bg=c["card"])
        row.pack(fill="x")
        a.label(row, "Tempo", "small").pack(side="left")
        self.bpm = tk.StringVar(value=f"{p.bpm:g}")
        e = a.entry(row, self.bpm, width=5)
        e.pack(side="left", padx=(6, 16), ipady=3)
        e.bind("<Return>", lambda ev: self.set_tempo())
        e.bind("<FocusOut>", lambda ev: self.set_tempo())
        a.label(row, "Bars", "small").pack(side="left")
        self.bars = tk.IntVar(value=p.bars)
        for n in studio.BAR_CHOICES:
            tk.Radiobutton(row, text=str(n), value=n, variable=self.bars, command=self.set_bars, font=a.f_small,
                           bg=c["card"], fg=c["text"], selectcolor=c["card2"], activebackground=c["card"],
                           activeforeground=c["text"], highlightthickness=0).pack(side="left")

        play = tk.Frame(top, bg=c["card"])
        play.pack(fill="x", pady=(10, 0))
        from .gui import FlatButton
        self.play_btn = FlatButton(play, "Play", self.play, a)
        self.play_btn.pack(side="left")
        FlatButton(play, "Stop", self.stop, a, kind="secondary").pack(side="left", padx=8)
        FlatButton(play, "Undo", self.undo, a, kind="secondary").pack(side="left")
        FlatButton(play, "Check my song", self.check_song, a).pack(side="right")

        files = tk.Frame(top, bg=c["card"])
        files.pack(fill="x", pady=(10, 0))
        for text, fn in [("New", self.new), ("Open...", self.open_song), ("Save", self.save_song),
                         ("WAV...", self.export_wav), ("MIDI...", self.export_midi)]:
            FlatButton(files, text, fn, a, kind="secondary").pack(side="left", padx=(0, 8))
        self.name_label = a.label(top, "", "small")
        self.name_label.pack(anchor="w", pady=(8, 0))
        self.update_name()

        self.build_tracks()
        self.editor_card = a.card(a.main)
        self.build_editor()

    def update_name(self):
        a = self.app
        name = os.path.basename(a.project_path) if a.project_path else "A new song (not saved yet)"
        self.name_label.config(text=name + ("  -  changes not saved" if a.project_dirty and a.project_path else ""))

    # ---- track list (mixer) ----

    def build_tracks(self):
        from .gui import FlatButton
        a, c = self.app, self.app.c
        box = a.card(a.main)
        head = tk.Frame(box, bg=c["card"])
        head.pack(fill="x")
        a.label(head, "Tracks", "h2").pack(side="left")
        FlatButton(head, "Record a take", a.open_recorder, a, kind="secondary").pack(side="right")
        FlatButton(head, "+ Melody", lambda: self.add("melody"), a, kind="secondary").pack(side="right", padx=8)
        if not any(t.kind == "drums" for t in self.p.tracks):
            FlatButton(head, "+ Drums", lambda: self.add("drums"), a, kind="secondary").pack(side="right")
        for i, t in enumerate(self.p.tracks):
            sel = i == a.studio_selected
            row = tk.Frame(box, bg=c["card2"] if sel else c["card"], padx=6, pady=4)
            row.pack(fill="x", pady=2)
            icon = {"melody": "Notes", "drums": "Drums", "audio": "Audio"}[t.kind]
            name = tk.Label(row, text=f"{t.name}  ({icon})", anchor="w", width=17, cursor="hand2", font=a.f_body,
                            bg=row["bg"], fg=c["text"] if sel else c["muted"])
            name.pack(side="left")
            name.bind("<Button-1>", lambda e, k=i: self.select(k))
            slot = tk.Frame(row, width=112, height=30, bg=row["bg"])
            slot.pack(side="left", padx=4)
            slot.pack_propagate(False)
            if t.kind == "melody":
                var = tk.StringVar(value=t.sound)
                menu = tk.OptionMenu(slot, var, *studio.SOUNDS, command=lambda v, tr=t: self.set_sound(tr, v))
                menu.config(font=a.f_small, bg=c["entry"], fg=c["text"], highlightthickness=0, relief="flat",
                            activebackground=c["card2"], activeforeground=c["text"])
                menu.pack(fill="both", expand=True)
            self.slider(row, t)
            for text, attr in (("M", "mute"), ("S", "solo")):
                on = getattr(t, attr)
                b = tk.Label(row, text=text, width=3, cursor="hand2", font=a.f_button,
                             bg=c["accent"] if on else c["entry"], fg="#ffffff" if on else c["muted"])
                b.pack(side="left", padx=2)
                b.bind("<Button-1>", lambda e, tr=t, at=attr: self.flip(tr, at))
            if len(self.p.tracks) > 1:
                x = tk.Label(row, text="Remove", cursor="hand2", font=a.f_small, bg=row["bg"], fg=c["muted"])
                x.pack(side="right", padx=4)
                x.bind("<Button-1>", lambda e, k=i: self.remove(k))

    def slider(self, parent, t):
        """A small flat volume slider (the built-in one looks different on every system)."""
        a, c = self.app, self.app.c
        w = 96
        cv = tk.Canvas(parent, width=w, height=24, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        cv.pack(side="left", padx=6)

        def draw():
            cv.delete("all")
            x = 8 + t.volume * (w - 16)
            cv.create_line(8, 12, w - 8, 12, fill=c["line"], width=4, capstyle="round")
            cv.create_line(8, 12, x, 12, fill=c["accent"], width=4, capstyle="round")
            cv.create_oval(x - 7, 5, x + 7, 19, fill=c["text"], outline=c["accent"], width=2)

        def move(e):
            self.set_volume(t, max(0, min(100, (e.x - 8) / (w - 16) * 100)))
            draw()
        cv.bind("<Button-1>", lambda e: (self.edit(), move(e)))
        cv.bind("<B1-Motion>", move)
        draw()

    # ---- editor for the selected track ----

    def build_editor(self):
        from .gui import FlatButton
        a, c = self.app, self.app.c
        for w in self.editor_card.winfo_children():
            w.destroy()
        t = self.track()
        head = tk.Frame(self.editor_card, bg=c["card"])
        head.pack(fill="x")
        a.label(head, t.name, "h2").pack(side="left")
        if t.kind == "audio":
            n = 0 if t.audio is None else len(t.audio) / studio.SR
            a.label(self.editor_card, f"A recording, {n:.0f} seconds long. It plays from the start of the song. "
                    "Use Turn into notes to change what you hummed into a melody track.", "small",
                    wraplength=600).pack(anchor="w", pady=(6, 8))
            FlatButton(self.editor_card, "Turn into notes", self.audio_to_notes, a).pack(anchor="w")
            self.canvas = None
            return
        self.bar_label = a.label(head, "", "small")
        self.bar_label.pack(side="right", padx=8)
        FlatButton(head, "Next", lambda: self.page(+1), a, kind="secondary").pack(side="right")
        FlatButton(head, "Earlier", lambda: self.page(-1), a, kind="secondary").pack(side="right", padx=6)
        opts = tk.Frame(self.editor_card, bg=c["card"])
        opts.pack(fill="x", pady=(8, 0))
        if t.kind == "melody":
            a.label(opts, "Length", "small").pack(side="left")
            for val, name in ((1, "1/16"), (2, "1/8"), (4, "1/4"), (8, "1/2"), (16, "whole")):
                tk.Radiobutton(opts, text=name, value=val, variable=a.studio_len, font=a.f_small, bg=c["card"],
                               fg=c["text"], selectcolor=c["card2"], activebackground=c["card"],
                               activeforeground=c["text"], highlightthickness=0).pack(side="left")
            FlatButton(opts, "Octave +", lambda: self.shift(12), a, kind="secondary").pack(side="right")
            FlatButton(opts, "Octave -", lambda: self.shift(-12), a, kind="secondary").pack(side="right", padx=6)
        else:
            a.label(opts, "Presets", "small").pack(side="left", padx=(0, 6))
            for name in studio.DRUM_PRESETS:
                tag = tk.Label(opts, text=name, cursor="hand2", font=a.f_small, padx=8, pady=4, bg=c["card2"], fg=c["text"])
                tag.pack(side="left", padx=(0, 6))
                tag.bind("<Button-1>", lambda e, n=name: self.drum_preset(n))
        if t.kind == "melody":
            FlatButton(opts, "Clear", self.clear_track, a, kind="secondary").pack(side="right", padx=(0, 6))
        else:
            FlatButton(head, "Clear", self.clear_track, a, kind="secondary").pack(side="right", padx=(0, 6))
        h = ROWS * ROW_H if t.kind == "melody" else len(studio.DRUMS) * 30
        self.canvas = tk.Canvas(self.editor_card, height=h, bg=c["card"], highlightthickness=0)
        self.canvas.pack(fill="x", pady=(10, 0))
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Button-1>", self.click)
        self.update_bar_label()

    def update_bar_label(self):
        a = self.app
        first = a.studio_page_start + 1
        last = min(self.p.bars, a.studio_page_start + VISIBLE_BARS)
        text = f"Bars {first}-{last} of {self.p.bars}" if last > first else f"Bar {first} of {self.p.bars}"
        self.bar_label.config(text=text)

    def geometry(self):
        a, p = self.app, self.p
        steps = min(VISIBLE_BARS, p.bars - a.studio_page_start) * 16
        w = max(self.canvas.winfo_width(), 200)
        return steps, KEY_W, (w - KEY_W - 2) / steps

    def draw(self):
        a, c, p = self.app, self.app.c, self.p
        cv = self.canvas
        if cv is None:
            return
        cv.delete("all")
        t = self.track()
        steps, x0, sw = self.geometry()
        base = a.studio_page_start * 16
        if t.kind == "melody":
            for r in range(ROWS):
                pitch = a.studio_low + ROWS - 1 - r
                y = r * ROW_H
                black = pitch % 12 in BLACK
                cv.create_rectangle(x0, y, x0 + steps * sw, y + ROW_H,
                                    fill=c["line"] if black else c["card2"], outline="")
                cv.create_rectangle(0, y, x0 - 2, y + ROW_H, fill=c["key_black"] if black else c["key_white"], outline=c["line"])
                if pitch % 12 == 0:
                    cv.create_text(x0 - 6, y + ROW_H / 2, text=f"C{pitch // 12 - 1}", anchor="e", font=a.f_small, fill=c["muted"])
            for n in t.notes:
                s, pitch, ln = n
                s -= base
                r = a.studio_low + ROWS - 1 - pitch
                if 0 <= r < ROWS and -ln < s < steps:
                    s0, s1 = max(s, 0), min(s + ln, steps)
                    from .gui import rounded
                    rounded(cv, x0 + s0 * sw + 1, r * ROW_H + 1, x0 + s1 * sw - 1, r * ROW_H + ROW_H - 1, 4,
                            fill=c["accent"], outline=c["accent2"])
            height = ROWS * ROW_H
        else:
            for r, d in enumerate(studio.DRUMS):
                y = r * 30
                cv.create_text(8, y + 15, text=d.capitalize(), anchor="w", font=a.f_small, fill=c["muted"])
                for s in range(steps):
                    on = t.pattern[d][base + s]
                    fill = c["accent"] if on else (c["card2"] if s // 4 % 2 == 0 else c["line"])
                    cv.create_rectangle(x0 + s * sw + 1, y + 2, x0 + (s + 1) * sw - 1, y + 28, fill=fill, outline="")
            height = len(studio.DRUMS) * 30
        for s in range(0, steps + 1, 4):   # a line for each beat, a stronger one for each bar
            strong = s % 16 == 0
            cv.create_line(x0 + s * sw, 0, x0 + s * sw, height, fill=c["muted"] if strong else c["line"])
        self.playhead = cv.create_line(-5, 0, -5, height, fill=c["accent2"], width=2)
        self.height = height

    def click(self, event):
        a = self.app
        t = self.track()
        steps, x0, sw = self.geometry()
        s = int((event.x - x0) // sw)
        if not 0 <= s < steps:
            return
        step = a.studio_page_start * 16 + s
        self.edit()
        if t.kind == "melody":
            r = int(event.y // ROW_H)
            if not 0 <= r < ROWS:
                return
            pitch = a.studio_low + ROWS - 1 - r
            added = studio.toggle_note(t, step, pitch, min(a.studio_len.get(), self.p.steps - step))
            if added:
                self.hear(pitch, t.sound)
        else:
            r = int(event.y // 30)
            if not 0 <= r < len(studio.DRUMS):
                return
            if studio.toggle_drum(t, studio.DRUMS[r], step):
                self.hear_drum(studio.DRUMS[r])
        self.draw()

    # ---- actions ----

    def hear(self, pitch, sound):
        if self.play_started is None:
            from .notation import play_samples
            play_samples(studio.synth_note(pitch, 0.35, sound) * 0.5, "firstnote_note.wav", stop_first=False)

    def hear_drum(self, name):
        if self.play_started is None:
            from .notation import play_samples
            play_samples(studio.synth_drum(name) * 0.7, "firstnote_note.wav", stop_first=False)

    def select(self, k):
        self.app.studio_selected = k
        self.app.show_page("studio")

    def add(self, kind):
        self.edit()
        t = studio.add_track(self.p, kind)
        if t is None:
            self.app.studio_undo.pop()
            messagebox.showinfo("Studio", f"A song can have up to {studio.MAX_TRACKS} tracks, and one drums track.")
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

    def set_volume(self, t, value):
        t.volume = int(float(value)) / 100
        self.app.project_dirty = True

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

    def set_bars(self):
        n = self.bars.get()
        if n == self.p.bars:
            return
        self.edit()
        studio.set_bars(self.p, n)
        self.app.studio_page_start = min(self.app.studio_page_start, max(0, n - VISIBLE_BARS))
        self.app.show_page("studio")

    def page(self, d):
        a = self.app
        a.studio_page_start = max(0, min(self.p.bars - 1, a.studio_page_start + d * VISIBLE_BARS))
        a.studio_page_start -= a.studio_page_start % VISIBLE_BARS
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

    def play(self):
        a = self.app
        if studio.is_empty(self.p):
            a.set_status("The song is empty. Click some notes or drum hits in first.")
            return
        from .notation import play_samples
        self.set_tempo()
        y = studio.render_project(self.p)
        play_samples(y)
        self.play_started = time.time()
        self.play_len = len(y) / studio.SR
        self.tick()

    def stop(self):
        from .notation import stop_playing
        stop_playing()
        self.play_started = None
        if self.canvas is not None and getattr(self, "playhead", None):
            try:
                self.canvas.coords(self.playhead, -5, 0, -5, 0)
            except tk.TclError:
                pass

    def tick(self):
        """Move the playhead while the song plays."""
        a = self.app
        if self.play_started is None or a.page_name != "studio" or self.canvas is None:
            self.play_started = None
            return
        now = time.time() - self.play_started
        if now > self.play_len:
            self.stop()
            return
        steps, x0, sw = self.geometry()
        s = now / self.p.step_seconds - a.studio_page_start * 16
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
        a.studio_undo, a.studio_selected, a.studio_page_start = [], 0, 0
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
        a.studio_undo, a.studio_selected, a.studio_page_start = [], 0, 0
        a.show_page("studio")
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
        a.set_status("Comparing your song with the library...")
        a.background(a._check_notes, notes, self.p.bpm, studio.drum_pattern(self.p), "Your Studio song")
