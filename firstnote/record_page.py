"""The Record page: a recording desk with a mic setup panel on the right and your takes on the left.

Everything here follows the recording rules in record.py. The microphone is only opened by a click (Record or
Test the microphone), a red banner shows while it is open, and nothing is saved or sent anywhere unless you click Save.
Takes live in this app's memory until you delete them or close the app.
"""

import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np

from . import record, rack, studio

MAX_TAKES = 8
GAIN_RANGE = (-12, 24)
MAX_INPUTS = 8
CLICK_SECONDS = 180
MIC_CHAINS = ["Mic - Podcast voice", "Mic - Demo vocal", "Mic - Acoustic guitar", "Mic - Phone recording rescue", "Mic - Hum a melody"]


class RecordView:
    def __init__(self, app, parent):
        self.app, self.parent = app, parent
        s = app.rec_settings
        self.device_var = tk.StringVar(value=s["device"])
        self.mode_var = tk.StringVar(value=s["mode"])
        self.count_var = tk.StringVar(value=s["count"])
        self.click_var = tk.StringVar(value=s["click"])
        self.clean_var = tk.StringVar(value=s["clean"])
        self.monitor_var = tk.StringVar(value=s.get("monitor", "0"))
        self.bpm_var = tk.StringVar(value=str(s["bpm"]))
        self.arm = [tk.StringVar(value="1") for _ in range(MAX_INPUTS)]
        self.devices = record.devices() if record.available() else []
        self.ticks = 0
        self.after_id = None
        self.counting = None                         # after() id while a count-in is running
        self.build()
        if app.recorder is not None and app.recorder.recording:       # the page was rebuilt (new colours) while the microphone was on
            self.show_state()
            self.tick()

    # ---- layout ----

    def build(self):
        a, c = self.app, self.app.c
        top = a.card(self.parent)
        head = tk.Frame(top, bg=c["card"])
        head.pack(fill="x")
        a.label(head, "Record", "h2").pack(side="left")
        a.label(head, "Sing, hum or play. The microphone stays off until you click Record.", "small").pack(side="left", padx=14)
        row = tk.Frame(self.parent, bg=c["bg"])
        row.pack(fill="both", expand=True)
        right = tk.Frame(row, bg=c["bg"], width=316)
        right.pack(side="right", fill="y", padx=(12, 0))
        left = tk.Frame(row, bg=c["bg"])
        left.pack(side="left", fill="both", expand=True)

        desk = a.card(left)
        from .gui import FlatButton
        bar = tk.Frame(desk, bg=c["card"])
        bar.pack(fill="x")
        self.rec_btn = FlatButton(bar, "Record", self.toggle_record, a, glyph="record")
        self.rec_btn.pack(side="left")
        self.test_btn = FlatButton(bar, "Test the microphone", self.toggle_test, a, kind="secondary")
        self.test_btn.pack(side="left", padx=(8, 0))
        self.clock = tk.Label(bar, text="0:00", font=a.f_h2, bg=c["card"], fg=c["text"])
        self.clock.pack(side="right")
        self.state = tk.StringVar(value="Ready. The microphone is off.")
        self.state_label = tk.Label(desk, textvariable=self.state, font=a.f_button, bg=c["card"], fg=c["text"], anchor="w")
        self.state_label.pack(fill="x", pady=(12, 6))
        self.meter = tk.Canvas(desk, height=14, bg=c["entry"], highlightthickness=0)
        self.meter.pack(fill="x")
        self.advice = a.label(desk, "", "small")
        self.advice.pack(anchor="w", pady=(6, 0))
        if not record.available():
            a.label(desk, "Recording needs the free 'sounddevice' add-on.\nInstall it with:  pip install sounddevice\n"
                          "(on Linux also:  sudo apt install libportaudio2)", "small").pack(anchor="w", pady=(10, 0))
            self.rec_btn.configure(state="disabled")
            self.test_btn.configure(state="disabled")

        self.build_lyrics(left)                                   # built first so it is never pushed off the bottom of a small window
        self.takes_card = a.card(left, expand=True)
        self.draw_takes()
        self.side = a.card(right)
        self.build_setup()

    def build_lyrics(self, parent):
        """A notepad for words that sits beside the recording. It is saved inside the song file, never anywhere else."""
        a, c = self.app, self.app.c
        if a.project is None:
            a._studio()                                   # the song is made the first time anything needs it
        box = a.card(parent)
        a.caption(box, "Lyrics pad").pack(anchor="w")
        self.lyrics = tk.Text(box, height=4, wrap="word", font=a.f_body, bg=c["entry"], fg=c["text"], insertbackground=c["text"],
                              relief="flat", highlightthickness=1, highlightbackground=c["line"], highlightcolor=c["accent"], padx=8, pady=6)
        self.lyrics.pack(fill="x", pady=(6, 4))
        self.lyrics.insert("1.0", a.project.lyrics)
        for ev in ("<KeyRelease>", "<<Paste>>", "<<Cut>>", "<FocusOut>"):
            self.lyrics.bind(ev, self.lyrics_changed, add="+")
        self.lyrics.bind("<<Modified>>", self.lyrics_modified)
        a.label(box, "Words for your song, saved inside the song file only.", "small").pack(anchor="w")

    def lyrics_modified(self, event=None):
        """Any change at all (typing, pasting, dropping text) saves the words, so leaving the page can never lose them."""
        try:
            if self.lyrics.edit_modified():
                self.lyrics.edit_modified(False)
                self.lyrics_changed()
        except tk.TclError:
            pass

    def lyrics_changed(self, event=None):
        a = self.app
        text = self.lyrics.get("1.0", "end-1c")[:studio.MAX_LYRICS]
        if a.project is not None and text != a.project.lyrics:
            a.project.lyrics = text
            a.project_dirty = True

    def build_setup(self):
        a, c = self.app, self.app.c
        from .widgets import FlatSlider
        box = self.side
        for w in box.winfo_children():
            w.destroy()
        a.caption(box, "Mic setup").pack(anchor="w")
        tk.Frame(box, bg=c["accent"], height=2).pack(fill="x", pady=(2, 10))

        a.caption(box, "Input").pack(anchor="w")
        names = ["Default input"] + self.device_labels()
        if self.device_var.get() not in names:
            self.device_var.set("Default input")
        a.dropdown(box, names, self.device_var, lambda v: self.changed()).pack(anchor="w", pady=(3, 8))
        a.segment(box, [("one", "One mic"), ("multi", "Multi-input")], self.mode_var, self.changed).pack(anchor="w")
        n = self.channel_count()
        if self.mode_var.get() == "multi":
            if n < 2:
                a.label(box, "This input has one channel. Pick an audio interface with more inputs.", "small", wraplength=270).pack(anchor="w", pady=(6, 0))
            self.chan_meters = []
            for i in range(n):
                r = tk.Frame(box, bg=c["card"])
                r.pack(fill="x", pady=(6, 0))
                a.label(r, f"Input {i + 1}", "small").pack(side="left")
                a.segment(r, [("1", "On"), ("0", "Off")], self.arm[i]).pack(side="right")
                m = tk.Canvas(box, height=6, bg=c["entry"], highlightthickness=0)
                m.pack(fill="x", pady=(2, 0))
                self.chan_meters.append(m)
        else:
            self.chan_meters = []

        a.caption(box, "Input gain").pack(anchor="w", pady=(14, 0))
        row = tk.Frame(box, bg=c["card"])
        row.pack(fill="x")
        self.gain_label = a.label(row, self.gain_text(), "small")
        FlatSlider(row, a, GAIN_RANGE[0], GAIN_RANGE[1], a.rec_settings["gain"], self.set_gain, width=190).pack(side="left")
        self.gain_label.pack(side="left", padx=6)

        a.caption(box, "Hear yourself").pack(anchor="w", pady=(12, 0))
        a.segment(box, [("0", "Off"), ("1", "On")], self.monitor_var, self.changed).pack(anchor="w", pady=(3, 0))
        a.label(box, "Plays the microphone to your headphones while you record. Use headphones, or you will hear a loud squeal.", "small",
                wraplength=270).pack(anchor="w", pady=(4, 0))

        a.caption(box, "Tuner").pack(anchor="w", pady=(12, 0))
        self.tuner = tk.Canvas(box, width=270, height=44, bg=c["card"], highlightthickness=0)
        self.tuner.pack(anchor="w")
        self.draw_tuner(None)
        a.label(box, "Click Test the microphone, then sing or play one note.", "small", wraplength=270).pack(anchor="w")

        a.caption(box, "Count-in").pack(anchor="w", pady=(14, 0))
        a.segment(box, [("0", "Off"), ("4", "1 bar"), ("8", "2 bars")], self.count_var, self.changed).pack(anchor="w", pady=(3, 0))
        a.caption(box, "Click while recording").pack(anchor="w", pady=(10, 0))
        r = tk.Frame(box, bg=c["card"])
        r.pack(fill="x", pady=(3, 0))
        a.segment(r, [("0", "Off"), ("1", "On")], self.click_var, self.changed).pack(side="left")
        a.label(r, "  Tempo", "small").pack(side="left")
        e = a.entry(r, self.bpm_var, width=4, font=a.f_small)
        e.pack(side="left", padx=4, ipady=2)
        e.bind("<FocusOut>", lambda ev: self.changed())
        e.bind("<Return>", lambda ev: self.changed())
        a.label(box, "Use headphones, or the click is recorded too.", "small", wraplength=270).pack(anchor="w", pady=(4, 0))

        a.caption(box, "Clean up each take").pack(anchor="w", pady=(12, 0))
        a.segment(box, [("off", "Off"), ("Light", "Light"), ("Voice", "Voice")], self.clean_var, self.changed).pack(anchor="w", pady=(3, 0))
        a.label(box, "Takes out steady hiss and hum after you stop (the Denoise effect).", "small", wraplength=270).pack(anchor="w", pady=(4, 0))

    # ---- settings ----

    def device_labels(self):
        seen, out = {}, []
        for d in self.devices:
            seen[d["name"]] = seen.get(d["name"], 0) + 1
            out.append(d["name"] if seen[d["name"]] == 1 else f"{d['name']} ({seen[d['name']]})")
        return out

    def chosen_device(self):
        names = self.device_labels()
        v = self.device_var.get()
        if v in names:
            return self.devices[names.index(v)]
        return None

    def channel_count(self):
        d = self.chosen_device()
        if d is None:
            d = next((x for x in self.devices), None)
        return max(1, min(MAX_INPUTS, d["channels"])) if (d and self.mode_var.get() == "multi") else 1

    def gain_text(self):
        return f"{self.app.rec_settings['gain']:+.0f} dB"

    def set_gain(self, v):
        v = round(v)
        self.app.rec_settings["gain"] = v
        self.gain_label.config(text=self.gain_text())
        if self.app.recorder is not None:
            self.app.recorder.gain_db = v

    def changed(self, *_):
        s = self.app.rec_settings
        s.update(device=self.device_var.get(), mode=self.mode_var.get(), count=self.count_var.get(),
                 click=self.click_var.get(), clean=self.clean_var.get(), monitor=self.monitor_var.get())
        try:
            s["bpm"] = min(240, max(40, int(float(self.bpm_var.get()))))
        except ValueError:
            pass
        self.bpm_var.set(str(s["bpm"]))
        if self.app.recorder is None or not self.app.recorder.recording:
            self.build_setup()

    # ---- the microphone: record, test, stop ----

    def busy(self):
        return self.app.rec_mode is not None

    def toggle_record(self):
        a = self.app
        if a.rec_mode == "record":
            self.stop_record()
        elif a.rec_mode == "count":
            self.cancel_count()
        elif a.rec_mode is None:
            self.begin_record()

    def toggle_test(self):
        a = self.app
        if a.rec_mode == "listen":
            self.stop_test()
        elif a.rec_mode is None:
            self.open_mic(keep=False)

    def begin_record(self):
        a, s = self.app, self.app.rec_settings
        beats = int(s["count"])
        if beats or s["click"] == "1":
            try:
                from .notation import play_samples
                y = record.click_track(s["bpm"], CLICK_SECONDS if s["click"] == "1" else 0, beats)
                play_samples(y, name="firstnote_click.wav")
            except OSError:
                pass
        if beats:
            a.rec_mode = "count"
            self.show_state()
            ms = int(beats * 60000 / s["bpm"])
            self.count_left = beats
            self.counting = a.root.after(ms, self.after_count)
            self.count_tick(beats)
            return
        self.open_mic(keep=True)

    def count_tick(self, left):
        """Show the count-in: 4... 3... 2... 1..."""
        a = self.app
        if a.rec_mode != "count" or not self.alive():
            return
        beat = 60000 / a.rec_settings["bpm"]
        self.state.set(f"Count-in   {left}")
        if left > 1:
            a.root.after(int(beat), lambda: self.count_tick(left - 1))

    def alive(self):
        try:
            return bool(self.clock.winfo_exists())
        except tk.TclError:
            return False

    def after_count(self):
        self.counting = None
        if self.app.rec_mode == "count":
            self.open_mic(keep=True)

    def cancel_count(self):
        a = self.app
        if self.counting is not None:
            a.root.after_cancel(self.counting)
            self.counting = None
        from .notation import stop_playing
        stop_playing()
        a.rec_mode = None
        self.show_state()

    def open_mic(self, keep):
        a, s = self.app, self.app.rec_settings
        if a.recorder is None:
            a.recorder = record.Recorder()
        rec = a.recorder
        rec.gain_db = s["gain"]
        d = self.chosen_device()
        channels = self.channel_count()
        try:
            rec.start(device=d["index"] if d else None, channels=channels, keep=keep,
                      monitor=s.get("monitor") == "1")  # the microphone opens here, and only here
        except record.RecordError as e:
            a.rec_mode = None
            self.show_state()
            messagebox.showerror("Record", str(e))
            return
        a.rec_mode = "record" if keep else "listen"
        a.rec_active = True
        a.rec_listening = not keep
        a.root.title(("●  RECORDING" if keep else "●  MICROPHONE ON") + "  -  FirstNote Studio")
        a.draw_header()
        self.show_state()
        a.set_status("Recording from the microphone. Click Stop when you're done." if keep
                     else "The microphone is on to show your level. Nothing is being kept.")
        if rec.monitor_error:
            a.set_status(rec.monitor_error)
        self.tick()

    def stop_test(self):
        self.close_mic()
        self.state.set("Ready. The microphone is off.")
        self.draw_tuner(None)
        self.show_state()

    def stop_record(self):
        a = self.app
        rec = a.recorder
        y = rec.stop()                                  # the microphone closes here
        parts = list(rec.channel_audio)
        self.close_mic(already_stopped=True)
        from .notation import stop_playing
        stop_playing()
        if len(y) < studio.SR * 1.0:
            self.state.set("That was too short. Try again with a few notes.")
            self.show_state(keep_text=True)
            return
        if self.mode_var.get() == "multi" and len(parts) > 1:
            armed = [i for i in range(len(parts)) if self.arm[i].get() == "1"]
            for i in armed:
                self.add_take(parts[i], f"Input {i + 1}")
        else:
            self.add_take(y)
        self.show_state()
        a.set_status("Microphone off. Your recording is only in this app's memory.")

    def close_mic(self, already_stopped=False):
        a = self.app
        if a.recorder is not None and not already_stopped:
            a.recorder.discard()
        a.rec_mode = None
        a.rec_active = False
        a.rec_listening = False
        from . import __version__
        a.root.title(f"FirstNote Studio {__version__}")
        a.draw_header()

    def leave(self):
        """Called when you go to another page: the microphone must not stay on behind your back."""
        a = self.app
        try:
            self.lyrics_changed()                                 # the words are kept even if the box still had the cursor
        except tk.TclError:
            pass
        if self.counting is not None:
            self.cancel_count()
        if a.rec_mode == "record":
            self.stop_record()
        elif a.rec_mode == "listen":
            self.stop_test()

    # ---- live display ----

    def tick(self):
        a, rec = self.app, self.app.recorder
        if not self.alive() or rec is None or not rec.recording:
            return
        self.ticks += 1
        sec = int(rec.seconds)
        if a.rec_mode == "record":
            self.clock.config(text=f"{sec // 60}:{sec % 60:02d}")
        self.draw_meter(rec)
        if a.rec_mode == "listen" and self.ticks % 3 == 0:
            y, sr = rec.hearing()
            self.draw_tuner(record.tuner_reading(y, sr))
        if rec.truncated:
            self.stop_record()
            return
        self.after_id = a.root.after(80, self.tick)

    def draw_meter(self, rec):
        c = self.app.c
        cv = self.meter
        w = max(cv.winfo_width(), 2)
        cv.delete("all")
        cv.create_rectangle(0, 0, int(w * rec.level), 14, fill=c["bad"] if rec.level > 0.85 else c["accent"], outline="")
        x = int(w * min(1.0, rec.peak))
        cv.create_line(x, 0, x, 14, fill=c["text"], width=2)
        self.advice.config(text=record.level_advice(rec.peak, rec.clipped))
        for i, m in enumerate(self.chan_meters[:len(rec.levels)]):
            mw = max(m.winfo_width(), 2)
            m.delete("all")
            m.create_rectangle(0, 0, int(mw * rec.levels[i]), 6, fill=c["accent"], outline="")

    def draw_tuner(self, reading):
        a, c = self.app, self.app.c
        cv = self.tuner
        cv.delete("all")
        w = int(cv["width"])
        cv.create_line(8, 30, w - 8, 30, fill=c["line"], width=3, capstyle="round")
        cv.create_line(w / 2, 24, w / 2, 36, fill=c["accent"], width=2)
        if reading is None:
            cv.create_text(8, 10, anchor="w", text="--", fill=c["muted"], font=a.f_button)
            return
        name, cents, hz = reading
        in_tune = abs(cents) <= 8
        col = c["accent"] if in_tune else "#ffc145"
        cv.create_text(8, 10, anchor="w", text=name, fill=c["text"], font=a.f_h2)
        cv.create_text(w - 8, 10, anchor="e", text=f"{cents:+d} cents   {hz:.0f} Hz", fill=col, font=a.f_small)
        x = w / 2 + max(-50, min(50, cents)) / 50 * (w / 2 - 14)
        cv.create_oval(x - 6, 24, x + 6, 36, fill=col, outline="")

    def show_state(self, keep_text=False):
        a = self.app
        mode = a.rec_mode
        if not self.alive():
            return
        if mode == "record":
            self.rec_btn.configure(text="Stop", state="normal")
            self.test_btn.configure(state="disabled")
            self.state_label.config(fg=a.c["bad"])
            self.state.set("●  RECORDING")
        elif mode == "count":
            self.rec_btn.configure(text="Cancel", state="normal")
            self.test_btn.configure(state="disabled")
            self.state_label.config(fg=a.c["text"])
        elif mode == "listen":
            self.rec_btn.configure(state="disabled")
            self.test_btn.configure(text="Stop the test", state="normal")
            self.state_label.config(fg=a.c["bad"])
            self.state.set("●  MICROPHONE ON  -  not recording, nothing is kept")
        else:
            self.rec_btn.configure(text="Record", state="normal" if record.available() else "disabled")
            self.test_btn.configure(text="Test the microphone", state="normal" if record.available() else "disabled")
            self.state_label.config(fg=a.c["text"])
            self.clock.config(text="0:00")
            self.meter.delete("all")
            if not keep_text:
                n = len(a.takes)
                self.state.set("Ready. The microphone is off." if not n else f"Ready. The microphone is off. {n} take{'s' if n != 1 else ''} below.")
            self.advice.config(text="")

    # ---- takes ----

    def add_take(self, y, label=None):
        a = self.app
        s = a.rec_settings
        if s["clean"] != "off":
            e = rack.new_effect("denoise", s["clean"])
            y = rack.apply(y, [e])
        a.take_count += 1
        name = f"Take {a.take_count}" + (f" - {label}" if label else "")
        a.takes.append({"name": name, "audio": np.asarray(y, np.float32), "cleaned": s["clean"] != "off"})
        if len(a.takes) > MAX_TAKES:
            a.takes.pop(0)
            a.set_status(f"Kept the newest {MAX_TAKES} takes.")
        self.draw_takes()

    def draw_takes(self):
        a, c = self.app, self.app.c
        from .gui import FlatButton
        box = self.takes_card
        for w in box.winfo_children():
            w.destroy()
        a.caption(box, "Takes").pack(anchor="w")
        if not a.takes:
            a.label(box, "Your recordings appear here. Right-click a take for clean-up and more.", "small").pack(anchor="w", pady=(6, 0))
            return
        for i, t in enumerate(a.takes):
            row = tk.Frame(box, bg=c["entry"], padx=10, pady=6, highlightthickness=1, highlightbackground=c["line"])
            row.pack(fill="x", pady=(8, 0))
            top = tk.Frame(row, bg=c["entry"])
            top.pack(fill="x")
            name = tk.Label(top, text=t["name"], font=a.f_button, bg=c["entry"], fg=c["text"])
            name.pack(side="left")
            secs = len(t["audio"]) / studio.SR
            tk.Label(top, text=f"{secs:.1f} s" + ("  ·  cleaned" if t.get("cleaned") else ""), font=a.f_small, bg=c["entry"],
                     fg=c["muted"]).pack(side="left", padx=10)
            wave = tk.Canvas(row, height=34, bg=c["entry"], highlightthickness=0)
            wave.pack(fill="x", pady=(4, 6))
            wave.bind("<Configure>", lambda e, cv=wave, tk_=t: self.draw_wave(cv, tk_))
            btns = tk.Frame(row, bg=c["entry"])
            btns.pack(fill="x")
            FlatButton(btns, "Play", lambda tk_=t: self.play(tk_), a, kind="secondary", glyph="play").pack(side="left")
            FlatButton(btns, "Use in Studio", lambda tk_=t: a.rec_to_studio(False, tk_["audio"], tk_["name"]), a).pack(side="left", padx=6)
            FlatButton(btns, "Turn into notes", lambda tk_=t: a.rec_to_studio(True, tk_["audio"]), a, kind="secondary").pack(side="left")
            FlatButton(btns, "Check it", lambda tk_=t: a.rec_check(tk_["audio"]), a, kind="secondary").pack(side="left", padx=6)
            for w in (row, top, name, wave):
                a.bind_context(w, lambda e, k=i: self.take_menu(k))

    def draw_wave(self, cv, take):
        c = self.app.c
        w, h = max(cv.winfo_width(), 4), 34
        cv.delete("all")
        y = np.abs(take["audio"])
        if not len(y):
            return
        cols = max(2, w // 3)
        edges = np.linspace(0, len(y), cols + 1).astype(int)
        peaks = np.array([y[edges[i]:max(edges[i] + 1, edges[i + 1])].max() for i in range(cols)])
        top = max(float(peaks.max()), 1e-6)
        for i, p in enumerate(peaks):
            half = max(1, (p / top) * (h / 2 - 2))
            x = i * 3 + 1
            cv.create_line(x, h / 2 - half, x, h / 2 + half, fill=c["accent"], width=2)

    def play(self, take):
        from .notation import play_samples
        play_samples(take["audio"], name="firstnote_take.wav")

    def take_menu(self, k):
        a = self.app
        if k >= len(a.takes):
            return []
        return [("Play", lambda: self.play(a.takes[k])), None,
                ("Use in Studio", lambda: a.rec_to_studio(False, a.takes[k]["audio"], a.takes[k]["name"])),
                ("Turn into notes", lambda: a.rec_to_studio(True, a.takes[k]["audio"])),
                ("Check it", lambda: a.rec_check(a.takes[k]["audio"])), None,
                ("Denoise", lambda: self.edit(k, "denoise")), ("Normalize", lambda: self.edit(k, "normalize")),
                ("Fade in and out", lambda: self.edit(k, "fade")), ("Trim silence at the ends", lambda: self.edit(k, "trim")),
                None] + [(f"Chain: {name[6:]}", lambda n=name: self.chain(k, n)) for name in MIC_CHAINS] + [
                None, ("Save as WAV...", lambda: self.save(k)), ("Delete this take", lambda: self.delete(k))]

    def edit(self, k, what):
        t = self.app.takes[k]
        from types import SimpleNamespace
        box = SimpleNamespace(audio=t["audio"])
        if what == "denoise":
            box.audio = rack.apply(t["audio"], [rack.new_effect("denoise", "Voice")])
            t["cleaned"] = True
        elif what == "normalize":
            studio.audio_normalize(box)
        elif what == "fade":
            studio.audio_fade(box)
        elif what == "trim":
            studio.audio_trim_silence(box)
        t["audio"] = np.asarray(box.audio, np.float32)
        self.draw_takes()

    def chain(self, k, name):
        """Run a take through one of the factory mic chains (the same chains the Preset menu has)."""
        from . import presets_data
        t = self.app.takes[k]
        effects = presets_data.CHAINS[name][1]
        t["audio"] = np.asarray(rack.apply(t["audio"], effects), np.float32)
        t["cleaned"] = True
        self.app.set_status(f"Ran the take through {name}.")
        self.draw_takes()

    def save(self, k):
        from .audio import save_wav
        t = self.app.takes[k]
        path = filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("WAV audio", "*.wav")],
                                            initialfile=t["name"].lower().replace(" ", "-") + ".wav")
        if path:
            save_wav(path, t["audio"])
            import os
            self.app.set_status(f"Saved {os.path.basename(path)}.")

    def delete(self, k):
        if k < len(self.app.takes):
            del self.app.takes[k]
        self.draw_takes()
