"""Draw the FirstNote logo with vector lines on a Tk canvas (used on the Mac).

A Mac with a sharp (Retina) screen stretches a small picture to twice its size, which makes it blurry. Lines and filled shapes
drawn by the canvas are drawn at the screen's real sharpness instead. The outlines come from firstnote/logo_data.py
(made together with the icon by tools/make_icon.py). Windows and Linux use icon.render, a picture made at exactly the size shown.
"""

import math

from .logo_data import SHAPES

TILE = (80, 80, 944, 944)           # the dark tile inside the 1024 grid the outlines are drawn in
TILE_RADIUS = 215


def _mix(a, b, t):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ca, cb))


def draw(cv, x, y, size, accent, accent2, tag="logo"):
    """Draw the logo with its top-left corner at (x, y), size x size pixels, in a gradient from accent to accent2."""
    k = size / (TILE[2] - TILE[0])

    def pt(px, py):
        return (x + (px - TILE[0]) * k, y + (py - TILE[1]) * k)

    r = TILE_RADIUS * k
    left, top, right, bottom = x, y, x + size, y + size
    # The tile: a rounded square drawn as one smooth polygon, with a thin lit edge.
    pts = []
    for cx, cy, a0 in ((right - r, top + r, -90), (right - r, bottom - r, 0), (left + r, bottom - r, 90), (left + r, top + r, 180)):
        for step in range(13):
            ang = math.radians(a0 + step * 7.5)
            pts += [cx + r * math.cos(ang), cy + r * math.sin(ang)]
    cv.create_polygon(pts, fill="#0d1019", outline=_mix(accent, accent2, 0.5), width=max(1.2, size / 70), tags=tag)
    for i, shape in enumerate(SHAPES):
        flat = [c for px, py in shape for c in pt(px, py)]
        shadow = [v + (0.9 if n % 2 == 0 else 1.2) * size / 100 for n, v in enumerate(flat)]     # a little depth: a darker copy just below
        cv.create_polygon(shadow, fill=_mix(accent, "#000000", 0.62), outline="", tags=tag)
        t = 0.30 if i == 0 else (0.62, 0.78, 0.9)[min(i - 1, 2)]       # the note in the first colour, the level bars towards the second
        cv.create_polygon(flat, fill=_mix(accent, accent2, t), outline="", tags=tag)
