"""A quick end-to-end check of the Studio, run on GitHub's Windows computers (and handy anywhere).

Opens the real window, visits every page, clicks notes and drums into the Studio, plays, saves, opens,
exports WAV and MIDI, and checks the song. Prints STUDIO SMOKE OK, or stops with a message.
Run:  python tools/studio_smoke.py
"""

import os
import sys
import tempfile
import tkinter as tk

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

tmp = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_DATA_HOME"] = tmp      # keep this run away from real settings

from firstnote import gui, studio, studio_page  # noqa: E402
from firstnote.audio import load  # noqa: E402
from firstnote.midi import read_midi  # noqa: E402

studio_page.StudioPage.hear = lambda *a: None                 # no sound from the test machine
studio_page.StudioPage.hear_drum = lambda *a: None

root = tk.Tk()
app = gui.App(root)
root.geometry("1100x800")
root.update()
for page in ("check", "write", "studio", "library", "history", "help", "settings", "studio"):
    app.show_page(page)
    root.update()
    assert app.main.winfo_reqwidth() <= app.scroll.winfo_width(), f"{page} is wider than the window"

st = app.studio
steps, x0, sw = st.geometry()
for i, row in enumerate([5, 5, 4, 3, 3, 4, 5, 6]):
    st.canvas.event_generate("<Button-1>", x=x0 + (i * 2 + 0.5) * sw, y=row * studio_page.ROW_H + 3)
    root.update()
assert len(app.project.tracks[0].notes) == 8, "clicking the piano roll did not add notes"
st.select(1)
root.update()
steps, x0, sw = st.geometry()
for s in (0, 4, 8, 12):
    st.canvas.event_generate("<Button-1>", x=x0 + (s + 0.5) * sw, y=5)
    root.update()
assert sum(app.project.tracks[1].pattern["kick"]) == 4, "clicking the drum grid did not add hits"
st.drum_preset("Backbeat")

y = studio.render_project(app.project)
assert abs(y).max() > 0.5, "the song is silent"

song = os.path.join(tmp, "song.firstnote")
assert studio.save_project(app.project, song) is None
back = studio.load_project(song)
assert back.tracks[0].notes == app.project.tracks[0].notes, "a saved song came back different"
wav, mid = os.path.join(tmp, "song.wav"), os.path.join(tmp, "song.mid")
studio.export_wav(app.project, wav)
studio.to_midi(app.project, mid)
samples, _ = load(wav)
assert len(samples) > 22050, "the exported WAV is too short"
parts, rhythm = read_midi(mid)
assert parts and len(parts[0][1]) == 8 and rhythm is not None, "the exported MIDI is wrong"

app.project_dirty = False
root.destroy()
print("STUDIO SMOKE OK:", len(samples) / 22050, "seconds of sound,", len(parts[0][1]), "MIDI notes")
