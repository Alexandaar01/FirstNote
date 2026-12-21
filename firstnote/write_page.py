"""The Write notes page: write a whole piece by hand, with any studio sound, and use it in the Studio.

A piece is a few parts. A notes part is a line of text (C4 E4:0.5 C4+E4+G4:2 R, see notation.py) played by any of the
studio's instruments. A drums part is a one-bar grid of pads that repeats. `to_project` turns the piece into a Studio
song and `from_project` goes the other way, so a piece can be written here, finished in the Studio, and brought back.
"""

import copy
import os
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np

from . import drums, instruments, notation, studio, vocal
from .notation import NotationError

MAX_PARTS = studio.MAX_TRACKS


class Part:
    """One part of a piece: a notes part (text and a sound) or a drums part (a one-bar grid and a kit)."""

    def __init__(self, kind="notes", name=None, sound="piano", text=""):
        self.kind = kind
        self.name = name or ("Melody" if kind == "notes" else "Drums")
        self.sound = sound
        self.tune = {}
        self.text = text
        self.track = studio.drums_track(16) if kind == "drums" else None     # drums: the one-bar pattern, kit and pad settings

    def label(self):
        if self.kind == "drums":
            return f"{self.track.kit.capitalize()} kit"
        return instruments.label(self.sound)


def new_piece():
    """A starting piece: a melody in the piano, ready to type into."""
    return [Part("notes", "Melody", "piano", "E4 E4 F4 G4 | G4 F4 E4 D4 | C4 C4 D4 E4 | E4:1.5 D4:0.5 D4:2")]


def _bpm(text):
    try:
        bpm = float(text)
    except (TypeError, ValueError):
        raise NotationError("Tempo must be a number between 40 and 300.")
    if not 40 <= bpm <= 300:
        raise NotationError("The Studio's tempo goes from 40 to 300 beats a minute.")
    return bpm


def to_project(parts, bpm_text):
    """The piece as a Studio song (a studio.Project). Raises NotationError with a plain message if it cannot be made."""
    bpm = _bpm(bpm_text)
    if len(parts) > MAX_PARTS:
        raise NotationError(f"The Studio holds up to {MAX_PARTS} tracks.")
    beat = 60.0 / bpm
    tracks, longest = [], 0.0
    for part in parts:
        if part.kind != "notes":
            continue
        notes = notation.parse_melody(part.text, bpm)
        if notes:
            longest = max(longest, max(n.start + n.duration for n in notes) / beat * 4)
    bars = next((b for b in studio.BAR_CHOICES if b * 16 >= longest - 1e-6), None)
    if bars is None:
        raise NotationError(f"The Studio fits up to {studio.BAR_CHOICES[-1]} bars. Your piece is about {longest / 16:.1f} bars long; "
                            "shorten it, or save it as MIDI.")
    p = studio.Project(bpm=bpm, bars=bars)
    for part in parts:
        if part.kind == "notes":
            t = studio.Track(part.name, "melody", part.sound, tune=copy.deepcopy(part.tune))
            for n in notation.parse_melody(part.text, bpm):
                step = round(n.start / beat * 16) / 4
                length = max(0.25, round(n.duration / beat * 16) / 4)
                t.notes.append([studio._num(step), n.pitch, studio._num(length)])
            t.notes.sort()
        else:
            if any(x.kind == "drums" for x in tracks):
                continue                                        # the Studio has one drums track
            t = studio.Track(part.name, "drums", kit=part.track.kit, pads=copy.deepcopy(part.track.pads))
            t.pattern = {d: (list(part.track.pattern.get(d, [0] * 16)[:16]) * bars)[:bars * 16] for d in studio.DRUMS}
        tracks.append(t)
    p.tracks = tracks
    return p


def from_project(p):
    """A Studio song as a piece. Returns (parts, bpm text, how many audio recordings were left out)."""
    parts, skipped = [], 0
    for t in p.tracks:
        if t.kind == "melody":
            notes = [notation.Note(n[1], n[0] * p.step_seconds, n[2] * p.step_seconds) for n in t.notes]
            part = Part("notes", t.name, t.sound, notation.format_melody(notes, p.bpm))
            part.tune = copy.deepcopy(t.tune)
            parts.append(part)
        elif t.kind == "drums":
            part = Part("drums", t.name)
            part.track.kit = t.kit
            part.track.pads = copy.deepcopy(t.pads)
            part.track.pattern = {d: (list(t.pattern.get(d, []))[:16] + [0] * 16)[:16] for d in studio.DRUMS}
            parts.append(part)
        else:
            skipped += 1
    return parts[:MAX_PARTS], f"{p.bpm:g}", skipped


def render_piece(parts, bpm_text):
    """The whole piece as samples, made with the Studio's sound engine."""
    return studio.render_project(to_project(parts, bpm_text))


def lead(parts):
    """The part checked for originality: the first notes part with something in it."""
    return next((p for p in parts if p.kind == "notes" and p.text.strip()), None)


def beat_of(parts):
    """The drums part as one bar of hits (for the originality check), or None."""
    for part in parts:
        if part.kind == "drums":
            hits = np.zeros(16)
            for row in part.track.pattern.values():
                hits += np.array([1.0 if v else 0.0 for v in row[:16]])
            return hits / hits.max() if hits.any() else None
    return None


class SoundHost:
    """Lets the Studio's sound browser pick a sound for a part of the piece."""

    can_design = False

    def __init__(self, app, after):
        from .studio_page import StudioPage
        self.app, self.after, self.play_started, self.browser = app, after, None, None
        self._open, self._hear = StudioPage.open_sounds, StudioPage.hear_phrase

    def open_sounds(self, part):
        self._open(self, part)

    def hear_phrase(self, sound, tune=None):
        self._hear(self, sound, tune)

    def set_sound_silently(self, part, value):
        part.sound = value

    def after_sound(self, part):
        self.after()


# ---------------------------------------------------------------- the page

def build(app):
    """Draw the Write notes page on app.main."""
    from .gui import FlatButton
    from .studio_page import track_color
    c = app.c
    app.piano = None                                       # set again below when this part has a keyboard
    if not hasattr(app, "melody_text"):
        app.write_parts = new_piece()
        app.write_active = 0
        app.melody_text = tk.StringVar(value=app.write_parts[0].text)
        app.write_bound = app.write_parts[0]
        app.bpm = tk.StringVar(value="120")
        app.note_len = tk.StringVar(value="1")
        app.write_chord = tk.StringVar(value="off")
        app.write_key = tk.StringVar(value="C")
        app.write_scale = tk.StringVar(value="Off")
        app.octave = 4
        app.redo_stack = []
        app.taps = []
        app.melody_text.trace_add("write", lambda *_: setattr(app.write_bound, "text", app.melody_text.get()) if app.write_bound is not None else None)
    parts = app.write_parts
    app.write_active = min(app.write_active, len(parts) - 1)
    part = parts[app.write_active]
    if part.kind == "notes" and app.write_bound is not part:         # show this part's text in the box
        app.write_bound = None
        app.melody_text.set(part.text)
        app.write_bound = part
    host = SoundHost(app, lambda: app.show_page("write"))

    def select(i):
        app.write_active = i
        app.show_page("write")

    def add(kind):
        if len(parts) >= MAX_PARTS:
            messagebox.showinfo("Write notes", f"A piece can have up to {MAX_PARTS} parts (the Studio holds that many tracks).")
            return
        if kind == "drums" and any(p.kind == "drums" for p in parts):
            messagebox.showinfo("Write notes", "A piece has one drums part. Pick it from the list to change it.")
            return
        n = sum(1 for p in parts if p.kind == kind) + 1
        part = Part(kind, None if n == 1 else f"{'Melody' if kind == 'notes' else 'Drums'} {n}",
                    ("piano", "synth_bass", "strings", "square_lead", "bell", "pluck")[(len(parts)) % 6])
        parts.append(part)
        select(len(parts) - 1)

    def remove(i):
        if len(parts) <= 1:
            messagebox.showinfo("Write notes", "A piece needs at least one part.")
            return
        del parts[i]
        app.write_bound = None
        select(min(app.write_active, len(parts) - 1))

    # ---- the card with the parts ----
    top = app.card(app.main)
    head = tk.Frame(top, bg=c["card"])
    head.pack(fill="x")
    app.label(head, "Write notes", "h2").pack(side="left")
    FlatButton(head, "Save to the Studio", lambda: save_to_studio(app), app).pack(side="right")
    FlatButton(head, "From the Studio", lambda: from_studio(app), app, kind="secondary").pack(side="right", padx=8)
    app.label(top, "Write each part as text (C4 D4 E4:0.5, C4+E4+G4:2 for a chord, R for a rest), click the piano, or play it with your "
                   "computer keyboard (A S D F G H J = white keys, W E T Y U = black keys). Every Studio instrument works here.",
              "small", wraplength=640).pack(anchor="w", pady=(4, 10))
    row = tk.Frame(top, bg=c["card"])
    row.pack(fill="x")
    app.caption(row, "Parts").pack(side="left", padx=(0, 10))
    for i, pt in enumerate(parts):
        on = i == app.write_active
        chip = tk.Frame(row, bg=c["card2"] if on else c["entry"], highlightthickness=1,
                        highlightbackground=track_color(i) if on else c["line"], cursor="hand2")
        chip.pack(side="left", padx=(0, 6))
        tk.Frame(chip, bg=track_color(i), width=4).pack(side="left", fill="y")
        lab = tk.Label(chip, text=pt.name, font=app.f_small, padx=8, pady=4, bg=chip["bg"], fg=c["text"] if on else c["muted"])
        lab.pack(side="left")
        for w in (chip, lab):
            w.bind("<Button-1>", lambda e, k=i: select(k))
    FlatButton(row, "+ Notes", lambda: add("notes"), app, kind="secondary").pack(side="left", padx=(4, 6))
    FlatButton(row, "+ Drums", lambda: add("drums"), app, kind="secondary").pack(side="left")

    srow = tk.Frame(top, bg=c["card"])
    srow.pack(fill="x", pady=(12, 0))
    app.caption(srow, "Sound" if part.kind == "notes" else "Kit").pack(side="left", padx=(0, 10))
    if len(parts) > 1:
        FlatButton(srow, "Remove part", lambda: remove(app.write_active), app, kind="ghost").pack(side="right")
    if part.kind == "notes":
        FlatButton(srow, part.label() + "   >", lambda: host.open_sounds(part), app, kind="secondary").pack(side="left")
        FlatButton(srow, "Hear it", lambda: host.hear_phrase(part.sound, part.tune), app, kind="ghost").pack(side="left", padx=6)
        name = tk.StringVar(value=part.name)
        e = app.entry(srow, name, width=14)
        e.pack(side="right", ipady=3, padx=(0, 6))
        e.bind("<FocusOut>", lambda ev: setattr(part, "name", name.get().strip() or part.name))
        e.bind("<Return>", lambda ev: (setattr(part, "name", name.get().strip() or part.name), app.show_page("write")))
    else:
        kit = tk.StringVar(value=part.track.kit)
        app.segment(srow, [(k, k) for k in drums.KIT_NAMES], kit, lambda: (setattr(part.track, "kit", kit.get()), draw_grid(app, part))).pack(side="left")

    if part.kind == "notes":
        notes_editor(app, top, part)
    else:
        drum_editor(app, top, part)
    actions(app, parts)
    if part.kind == "notes":
        keys = app.card(app.main)
        piano_card(app, keys, part)


def notes_editor(app, top, part):
    """The text box and the tools for a notes part."""
    from .gui import FlatButton
    c = app.c
    box = app.entry(top, app.melody_text, width=20, font=app.f_mono)
    box.pack(fill="x", ipady=8, pady=(12, 0))
    box.bind("<Return>", lambda e: app.check_typed())
    app.summary = app.label(top, "", "small")
    app.summary.pack(anchor="w", pady=(6, 0))
    if getattr(app, "_summary_trace", None):
        try:
            app.melody_text.trace_remove("write", app._summary_trace)
        except tk.TclError:
            pass
    app._summary_trace = app.melody_text.trace_add("write", lambda *a: app.update_summary())
    app.bpm.trace_add("write", lambda *a: app.update_summary())
    app.update_summary()

    opts = tk.Frame(top, bg=c["card"])
    opts.pack(fill="x", pady=(12, 0))
    app.caption(opts, "Tempo").pack(side="left", padx=(0, 8))
    app.entry(opts, app.bpm, width=5).pack(side="left", ipady=3)
    FlatButton(opts, "Tap", app.tap_tempo, app, kind="secondary").pack(side="left", padx=(6, 18))
    app.caption(opts, "Note length").pack(side="left", padx=(0, 8))
    app.segment(opts, [("0.25", "1/16"), ("0.5", "1/8"), ("1", "1/4"), ("2", "1/2"), ("4", "whole")], app.note_len).pack(side="left")

    chords = tk.Frame(top, bg=c["card"])
    chords.pack(fill="x", pady=(12, 0))
    app.caption(chords, "Chords").pack(side="left", padx=(0, 8))
    app.segment(chords, [("off", "Off")] + [(k, k.capitalize()) for k in notation.CHORDS], app.write_chord,
                app.draw_piano).pack(side="left")
    scale = tk.Frame(top, bg=c["card"])
    scale.pack(fill="x", pady=(12, 0))
    app.caption(scale, "Scale").pack(side="left", padx=(0, 8))
    keys = [n for n in ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")]
    for var, values in ((app.write_key, keys), (app.write_scale, ["Off"] + vocal.SCALE_NAMES)):
        m = tk.OptionMenu(scale, var, *values, command=lambda _v: app.draw_piano())
        m.config(font=app.f_small, bg=c["entry"], fg=c["text"], activebackground=c["card2"], activeforeground=c["text"],
                 highlightthickness=1, highlightbackground=c["line"], bd=0, relief="flat")
        m["menu"].config(font=app.f_small, bg=c["entry"], fg=c["text"])
        m.pack(side="left", padx=(0, 6))
    app.label(top, "Keys outside the scale are dimmed; a click on one moves to the nearest note inside it.", "small").pack(anchor="w", pady=(6, 0))

    edit = tk.Frame(top, bg=c["card"])
    edit.pack(fill="x", pady=(12, 0))
    app.caption(edit, "Move everything").pack(side="left", padx=(0, 8))
    for text, step in [("Octave down", -12), ("Down 1", -1), ("Up 1", 1), ("Octave up", 12)]:
        FlatButton(edit, text, lambda st=step: app.transpose(st), app, kind="secondary").pack(side="left", padx=(0, 6))
    edit2 = tk.Frame(top, bg=c["card"])
    edit2.pack(fill="x", pady=(10, 0))
    for text, fn in [("Rest", lambda: app.add_token("R")), ("Undo", app.undo_note), ("Redo", app.redo_note), ("Clear", app.clear_notes)]:
        FlatButton(edit2, text, fn, app, kind="secondary").pack(side="left", padx=(0, 8))


def drum_editor(app, top, part):
    """The one-bar pad grid for a drums part."""
    from .gui import FlatButton
    c = app.c
    row = tk.Frame(top, bg=c["card"])
    row.pack(fill="x", pady=(12, 0))
    app.caption(row, "Patterns").pack(side="left", padx=(0, 8))
    r2 = tk.Frame(top, bg=c["card"])
    names = list(studio.DRUM_PRESETS)
    for k, name in enumerate(names):
        host = row if k < 5 else r2
        tag = tk.Label(host, text=name, cursor="hand2", font=app.f_small, padx=8, pady=4, bg=c["card2"], fg=c["text"])
        tag.pack(side="left", padx=(0, 6))
        tag.bind("<Button-1>", lambda e, n=name: (studio.apply_drum_preset(part.track, n, 16), draw_grid(app, part)))
    r2.pack(fill="x", pady=(6, 0))
    FlatButton(row, "Clear", lambda: (setattr(part.track, "pattern", {d: [0] * 16 for d in studio.DRUMS}), draw_grid(app, part)),
               app, kind="ghost").pack(side="right")
    app.write_grid = tk.Canvas(top, height=len(studio.DRUMS) * 22 + 2, bg=c["entry"], highlightthickness=0)
    app.write_grid.pack(fill="x", pady=(12, 0))
    app.write_grid.bind("<Configure>", lambda e: draw_grid(app, part))
    app.write_grid.bind("<Button-1>", lambda e: grid_click(app, part, e))
    app.label(top, "One bar that repeats for the whole piece. Click a square to add or remove a hit; click a name to hear it.",
              "small").pack(anchor="w", pady=(8, 0))


GRID_LABEL = 84


def draw_grid(app, part):
    from .gui import mix
    cv, c = getattr(app, "write_grid", None), app.c
    if cv is None or not cv.winfo_exists() or app.page_name != "write":
        return
    cv.delete("all")
    sw = max((cv.winfo_width() - GRID_LABEL - 4) / 16, 4)
    for r, d in enumerate(studio.DRUMS):
        y = r * 22
        cv.create_text(8, y + 11, text=drums.PADS[d][0], anchor="w", font=app.f_small, fill=c["muted"])
        for s in range(16):
            x = GRID_LABEL + s * sw
            on = part.track.pattern.get(d, [0] * 16)[s]
            fill = c["accent"] if on else (c["card2"] if s // 4 % 2 == 0 else mix(c["card2"], c["card"], 0.5))
            cv.create_rectangle(x + 1, y + 2, x + sw - 1, y + 20, fill=fill, outline="")


def grid_click(app, part, event):
    sw = max((app.write_grid.winfo_width() - GRID_LABEL - 4) / 16, 4)
    r = int(event.y // 22)
    if not 0 <= r < len(studio.DRUMS):
        return
    pad = studio.DRUMS[r]
    if event.x < GRID_LABEL:
        hear_pad(part, pad)
        return
    s = int((event.x - GRID_LABEL) // sw)
    if 0 <= s < 16:
        if studio.toggle_drum(part.track, pad, s, 1):
            hear_pad(part, pad)
        draw_grid(app, part)


def hear_pad(part, pad):
    from .notation import play_samples
    try:
        play_samples(studio.synth_drum(pad, part.track.kit) * 0.8, "firstnote_note.wav")
    except Exception:
        pass                                                       # sound is an extra; never block writing


def piano_card(app, keys, part):
    from .gui import FlatButton
    c = app.c
    head = tk.Frame(keys, bg=c["card"])
    head.pack(fill="x")
    app.octave_label = app.label(head, "", "small")
    app.octave_label.pack(side="left")
    FlatButton(head, "Octave +", lambda: app.shift_octave(1), app, kind="secondary").pack(side="right")
    FlatButton(head, "Octave -", lambda: app.shift_octave(-1), app, kind="secondary").pack(side="right", padx=6)
    app.piano = tk.Canvas(keys, height=104, bg=c["card"], highlightthickness=0)
    app.piano.pack(fill="x", pady=(10, 0))
    app.piano.bind("<Configure>", lambda e: app.draw_piano())


def actions(app, parts):
    from .gui import FlatButton
    c = app.c
    row = tk.Frame(app.main, bg=c["bg"])
    row.pack(fill="x", pady=(0, 8), padx=(0, 14))
    FlatButton(row, "Play", app.play_typed, app).pack(side="left")
    FlatButton(row, "Stop", lambda: notation.stop_playing(), app, kind="secondary").pack(side="left", padx=8)
    FlatButton(row, "Check this melody", app.check_typed, app, kind="secondary").pack(side="left")
    row2 = tk.Frame(app.main, bg=c["bg"])
    row2.pack(fill="x", pady=(0, 14), padx=(0, 14))
    app.caption(row2, "Save and open").pack(side="left", padx=(2, 10))
    for text, fn in (("Save piece...", lambda: save_piece(app)), ("Save MIDI...", app.save_midi), ("Save WAV...", app.save_wav),
                     ("Open MIDI...", app.load_midi)):
        FlatButton(row2, text, fn, app, kind="secondary").pack(side="left", padx=(0, 8))


# ---------------------------------------------------------------- moving a piece between this page and the Studio

def make_project(app):
    """The piece as a Studio song, or None after telling you what is wrong."""
    try:
        return to_project(app.write_parts, app.bpm.get())
    except NotationError as e:
        messagebox.showerror("Write notes", str(e))
        return None


def save_to_studio(app):
    p = make_project(app)
    if p is None:
        return
    if not p.tracks or all(not t.notes and not any(any(r) for r in t.pattern.values()) for t in p.tracks):
        messagebox.showinfo("Write notes", "Write some notes first.")
        return
    studio_page = app._studio()
    if getattr(app, "project", None) is not None and getattr(app, "project_dirty", False) and not studio.is_empty(app.project):
        if not messagebox.askyesno("Replace your Studio song?", "The Studio already has a song with changes that are not saved. "
                                   "Replace it with this piece? (You can save that song first from the Studio.)"):
            return
    studio_page.stop() if hasattr(studio_page, "stop") and getattr(studio_page, "play_started", None) is not None else None
    app.project, app.project_path, app.project_dirty = p, None, True
    app.studio_undo, app.studio_selected, app.studio_page_start = [], 0, 0
    app.studio_low, app.studio_view = 48, min(2, p.bars)
    app.show_page("studio")
    app.set_status(f"Your piece is in the Studio: {len(p.tracks)} track{'s' if len(p.tracks) != 1 else ''}, {p.bars} bar{'s' if p.bars != 1 else ''}.")


def from_studio(app):
    p = getattr(app, "project", None)
    if p is None or studio.is_empty(p):
        messagebox.showinfo("Write notes", "The Studio has no song with notes yet.")
        return
    parts, bpm, skipped = from_project(p)
    if not parts:
        messagebox.showinfo("Write notes", "The Studio song has no notes or drums to bring here.")
        return
    app.write_parts, app.write_active = parts, 0
    app.write_bound = None
    app.bpm.set(bpm)
    first = next((i for i, x in enumerate(parts) if x.kind == "notes"), 0)
    app.write_active = first
    app.show_page("write")
    note = f" ({skipped} recording{'s' if skipped != 1 else ''} stayed in the Studio)" if skipped else ""
    app.set_status(f"Brought {len(parts)} part{'s' if len(parts) != 1 else ''} from the Studio{note}.")


def save_piece(app):
    p = make_project(app)
    if p is None:
        return
    path = filedialog.asksaveasfilename(defaultextension=studio.EXTENSION, filetypes=[("FirstNote song", "*" + studio.EXTENSION)],
                                        initialfile="my piece" + studio.EXTENSION)
    if path:
        studio.save_project(p, path)
        app.set_status(f"Saved {os.path.basename(path)}. Open it in the Studio with Open... or drop it on the app.")


def load_midi_parts(app, path):
    """Open a MIDI file as parts of the piece (every melody line becomes a notes part)."""
    from .audio import AudioError
    from .midi import read_all_notes
    try:
        found, bpm = read_all_notes(path)
    except AudioError as e:
        messagebox.showerror("Open MIDI", str(e))
        return
    if not found:
        messagebox.showinfo("Open MIDI", "That MIDI file has no melody part.")
        return
    parts = []
    for i, (name, notes) in enumerate(found[:MAX_PARTS]):
        parts.append(Part("notes", (str(name).strip() or f"Melody {i + 1}")[:18], ("piano", "synth_bass", "strings", "square_lead", "bell", "pluck")[i % 6],
                          notation.format_melody(notes, bpm)))
    app.write_parts, app.write_active, app.write_bound = parts, 0, None
    app.bpm.set(f"{min(300, max(40, bpm)):.0f}")
    app.show_page("write")
    app.set_status(f"Opened {os.path.basename(path)}: {len(parts)} part{'s' if len(parts) != 1 else ''}.")
