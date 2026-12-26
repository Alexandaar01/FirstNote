"""Take the screenshots for a release's notes (developer tool; needs a display such as Xvfb and ImageMagick's `import`).

    DISPLAY=:9 python tools/shots.py 0.12.0
Writes docs/shots/<version>-studio.png, -sounds.png and -effects.png using a made-up demo song.
"""

import os
import subprocess
import sys
import tempfile
import tkinter as tk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
home = tempfile.mkdtemp()
os.environ.update(HOME=home, XDG_DATA_HOME=home, APPDATA=home)

from firstnote import gui, studio  # noqa: E402
from firstnote import notation  # noqa: E402

notation.play_samples = lambda *a, **k: None
version = sys.argv[1] if len(sys.argv) > 1 else "dev"
out = os.path.join(ROOT, "docs", "shots")


def shot(name, root):
    root.update_idletasks()
    root.update()
    subprocess.run(["import", "-window", "root", "-crop", f"{root.winfo_width()}x{root.winfo_height()}+0+0", os.path.join(out, f"{version}-{name}.png")], check=True)


root = tk.Tk()
root.geometry("1100x760+0+0")
app = gui.App(root)
root.update()
p = studio.new_project()
p.bpm, p.bars = 96, 2
p.sections = [[0, "Intro"], [1, "Verse"]]
lead = p.tracks[0]
lead.name, lead.sound = "Guitar", "steel_guitar/Fingerpicked"
for i, (pitch) in enumerate([60, 64, 67, 72, 71, 67, 64, 62, 60, 64, 67, 69, 67, 64, 62, 60]):
    studio.toggle_note(lead, i * 2, pitch, 2)
from firstnote import rack
lead.rack = [rack.new_effect("compressor", "Gentle"), rack.new_effect("chorus", "Subtle"), rack.new_effect("reverb", "Warm room")]
drums = p.tracks[1]
studio.apply_drum_preset(drums, "Backbeat", p.steps)
bass = studio.add_track(p, "melody", "Bass")
bass.sound = "finger_bass"
for i, pitch in enumerate([36, 36, 43, 36, 41, 41, 43, 43]):
    studio.toggle_note(bass, i * 4, pitch, 3)
pad = studio.add_track(p, "melody", "Strings")
pad.sound = "quartet/Slow"
for i, pitch in enumerate([55, 57, 55, 53]):
    studio.toggle_note(pad, i * 8, pitch, 8)
app.show_page("studio")                 # this sets the Studio up; then the demo song replaces the empty one
app.project, app.project_path, app.project_dirty = p, None, False
app.studio_selected = 0
p.fade = 1                              # the song fades out over its last bar (shows a FADE OUT tag)
bass.color = 6                          # Orange, picked from the track menu
pad.color = 8                           # Magenta
app.studio_sel = {(n[0], n[1]) for n in lead.notes if n[0] < 8}     # the first notes picked (Shift+click) to show the pick
app.show_page("studio")
root.update()
app.studio.levels = studio.loudness_curve(studio.render_project(p))
app.studio.meter.set(0.78)
shot("studio", root)
p.tracks[0].pan = -0.35
p.tracks[2].pan = 0.5                           # spread the tracks so the mixer shows its new pan sliders
# the same Studio with the volume lane open (a fade in, a dip and a swell)
p.tracks[0].auto = [[0, 0.0], [16, 1.0], [40, 1.0], [48, 0.45], [56, 1.0]]
p.bars = 4
p.sections = [[0, "Intro"], [1, "Verse"], [3, "Chorus"]]
app.studio_lane = True
app.show_page("studio")
for _ in range(15):
    root.update()
    import time as _t
    _t.sleep(0.03)
shot("lane", root)
app.studio_lane = False
p.tracks[0].auto = []
# a long song: 16 bars with named parts and the overview strip (0.22.0)
studio.set_bars(p, 16)
for first, count, dest in ((0, 2, 2), (0, 4, 4), (4, 4, 8), (0, 4, 12)):
    studio.copy_bars(p, first, count, dest)
p.sections = [[0, "Intro"], [2, "Verse"], [6, "Chorus"], [10, "Verse"], [12, "Chorus"], [15, "Outro"]]
app.show_page("studio")
for _ in range(15):
    root.update()
    import time as _t
    _t.sleep(0.03)
shot("overview", root)
studio.set_bars(p, 2)
p.sections = [[0, "Intro"], [1, "Verse"]]
app.show_page("studio")
root.update()
# the mixer, with the meters caught mid-song
import numpy as np  # noqa: E402
app.studio_mode = "mixer"
app.studio.mode.set("mixer")
app.studio.set_mode()
stems = []
studio.render_project(p, stems=stems)
app.studio.stem_levels = {id(t): studio.loudness_curve(x) for t, x in stems}
root.update()
app.studio.mixer.set_levels(1.6)
root.update()
shot("mixer", root)
app.studio_mode = "edit"
app.studio.mode.set("edit")
app.studio.set_mode()
root.update()
# the Write notes page with a drums part and a second sound
from firstnote import write_page  # noqa: E402
app.write_parts = [write_page.Part("notes", "Lead", "flute", "E4 G4 B4:2 A4 G4 E4:2 | C4+E4+G4:2 D4+F#4+A4:2"),
                   write_page.Part("notes", "Bass", "synth_bass", "C2:2 G2:2 A2:2 E2:2"), write_page.Part("drums")]
studio.apply_drum_preset(app.write_parts[2].track, "Backbeat", 16)
app.write_active, app.write_bound = 0, None
app.write_scale.set("Major") if hasattr(app, "write_scale") else None
app.show_page("write")
root.update()
app.write_scale.set("Major")
app.show_page("write")
root.update()
shot("write", root)
app.show_page("studio")
root.update()
app.studio.open_sounds(lead)
root.update()
win = app.studio.browser
win.geometry("+60+40")
root.update()
subprocess.run(["import", "-window", "root", os.path.join(out, f"{version}-sounds.png")], check=True)
win.destroy()
app.studio.open_rack(lead)
root.update()
app.studio.rack_window.win.geometry("+60+60")
root.update()
subprocess.run(["import", "-window", "root", os.path.join(out, f"{version}-effects.png")], check=True)

# the auto-tune window with its pitch graph, on a made-up singing voice
app.studio.rack_window.close(refresh=False)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from test_vocal import make_voice  # noqa: E402
voice = make_voice([(60.4, 0.7), (62.3, 0.6), (63.65, 0.7), (65.4, 0.6), (67.0, 0.8), (65.2, 0.6), (64.3, 0.7)], vib_cents=18)
vox = studio.add_track(p, "audio", "Lead vocal", audio=voice)
vox.rack = [rack.new_effect("autotune", "Pop"), rack.new_effect("compressor", "Vocal"), rack.new_effect("reverb", "Vocal plate")]
app.studio_selected = len(p.tracks) - 1
app.show_page("studio")
root.update()
app.studio.open_rack(vox)
root.update()
w = app.studio.rack_window
w.win.geometry("+60+30")
w.show_graph()
root.update()
subprocess.run(["import", "-window", "root", os.path.join(out, f"{version}-autotune.png")], check=True)
app.studio.rack_window.close(refresh=False)

# Check my song: a tune changed in a few places (melody match) that also shares the rhythm of another song (rhythm-only match), with the timeline
from firstnote.checker import check_notes  # noqa: E402
from firstnote.library import Library  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
import accuracy  # noqa: E402
from firstnote.notes import Note  # noqa: E402
lib = Library(app.lib_path)
ode = notation.parse_melody(accuracy.TUNES["Ode to Joy"], 120)
jb = notation.parse_melody(accuracy.TUNES["Jingle Bells"], 120)
lib.add("Ode to Joy (public domain)", ode)
lib.add("Jingle Bells (public domain)", jb)
lib.db.commit()
mine = [Note(n.pitch + 5, n.start, n.duration) for n in ode[:14]] + [Note(60 + (i * 5) % 9, 9 + k * 0.5, 0.4) for k, i in enumerate(range(8))]
mine += [Note((70 + (i * 3) % 7), 14 + n.start, n.duration) for i, n in enumerate(jb[:20])]
r = check_notes(mine, None, 120, lib, "My new song")
lib.close()
app.show_page("check")
app.show_results(r)
root.update()
shot("check", root)

# the Studio with the inspector open, a recording picked, and Denoise in its rack
import numpy as np  # noqa: E402
root.geometry("1320x780+0+0")
root.update()
app.project = p
app.studio_selected = len(p.tracks) - 1
vox.rack = [rack.new_effect("denoise", "Voice"), rack.new_effect("compressor", "Vocal")]
app.studio_inspector = True
app.show_page("studio")
for w in root.winfo_children():              # no pop-up window may be left lying over the page
    if isinstance(w, tk.Toplevel):
        w.destroy()
root.lift()
import time  # noqa: E402
end = time.time() + 0.8
while time.time() < end:                    # let the cards settle their size
    root.update()
    time.sleep(0.02)
shot("inspector", root)

# the Record page with a few takes and the mic setup panel
t = np.arange(22050 * 4) / 22050
rng = np.random.default_rng(3)
for n, f in enumerate((220, 262, 330), 1):
    env = np.minimum(1, t / 0.2) * np.exp(-t * 0.4) * (0.6 + 0.4 * np.sin(t * (3 + n)))
    app.takes.append({"name": f"Take {n}", "audio": (np.sin(2 * np.pi * f * t) * env * 0.5 + rng.normal(0, 0.004, len(t))).astype(np.float32),
                      "cleaned": n == 3})
app.take_count = 3
app.rec_settings.update(count="4", click="1", clean="Light")
root.geometry("1180x800+0+0")
app.show_page("record")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
shot("record", root)

# the Learn page after a few answers
from firstnote import learn  # noqa: E402
for ok in (True, True, True, False, True, True, True, True, False, True, True, True):
    learn.record_answer(app.prefs, "scale", 2, ok)
app.prefs["learn_kind"], app.prefs["learn_level"] = "scale", 2
app.show_page("learn")
end = time.time() + 0.6
while time.time() < end:
    root.update()
    time.sleep(0.02)
v = app.learn_view
v.show_cheat_sheet()
root.update()
shot("learn", root)
app.prefs["learn"] = {}

# the new Studio grey look
app.set_theme("studio")
app.studio_selected = 0
root.geometry("1180x800+0+0")
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
shot("studiogrey", root)

# the Midnight look (0.23.0)
app.set_theme("midnight")
app.studio_selected = 0
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
shot("midnight", root)

# the Forest look (0.26.0)
app.set_theme("forest")
app.studio_selected = 0
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
shot("forest", root)

# taller rows write the note names inside the notes (0.31.0)
app.set_theme("dark")
app.studio_row_h = 18
app.studio_selected = 0
app.show_page("studio")
root.update()
shot("names", root)
del app.studio_row_h

# the Dusk and Sand looks (0.29.0 and 0.30.0)
for look in ("dusk", "sand", "ocean", "rose", "contrast", "mint", "sky", "peach", "lavender", "copper"):
    app.set_theme(look)
    app.studio_selected = 0
    app.show_page("studio")
    end = time.time() + 0.8
    while time.time() < end:
        root.update()
        time.sleep(0.02)
    shot(look, root)

# the scale highlight (0.24.0): the notes of the key stay light, the others sink into the dark
app.set_theme("dark")
app.studio_selected = 0
t0 = app.project.tracks[0]
t0.notes = []
for k, pitch in enumerate([62, 66, 69, 67, 66, 64, 62, 69, 66, 62, 61, 64, 67, 66]):
    studio.toggle_note(t0, k * 2 + 1, pitch, 2)
app.studio_low = 48
app.studio_scale = studio.guess_key(t0)
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
shot("scale", root)

# a picked chord is named above the sound name (0.37.0)
app.set_theme("dark")
t0.notes = []
for k, pitch in enumerate((60, 64, 67)):
    studio.toggle_note(t0, 0, pitch, 4)
studio.toggle_note(t0, 6, 62, 2)
studio.add_track(app.project, "melody", name="Strings 2") if sum(1 for x in app.project.tracks if x.kind == "melody") < 3 else None
app.studio_ghost = True
app.studio_sel = {(0, 60), (0, 64), (0, 67)}
app.studio_scale = None
app.studio_low = 48
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
app.studio.draw()
shot("chord", root)
app.studio_sel = set()

# the logo on the Studio page, zoomed in 4 times, so every release's notes can show it is sharp (Alex saw a pixelated one in 0.13.1 to 0.33.0)
app.set_theme("dark")
app.show_page("studio")
end = time.time() + 0.8
while time.time() < end:
    root.update()
    time.sleep(0.02)
logo = app.studio.bar_icon
if logo is not None:
    from PIL import Image
    x, y = logo.winfo_rootx() - root.winfo_rootx(), logo.winfo_rooty() - root.winfo_rooty()
    w, h = logo.winfo_width(), logo.winfo_height()
    shot("studio-full", root)
    im = Image.open(os.path.join(out, f"{version}-studio-full.png")).crop((x - 6, y - 6, x + w + 40, y + h + 6))
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(os.path.join(out, f"{version}-studio-logo-zoom.png"))
    os.remove(os.path.join(out, f"{version}-studio-full.png"))
root.destroy()
