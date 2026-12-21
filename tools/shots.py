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
app.show_page("studio")
root.update()
app.studio.levels = studio.loudness_curve(studio.render_project(p))
app.studio.meter.set(0.78)
shot("studio", root)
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
root.destroy()
