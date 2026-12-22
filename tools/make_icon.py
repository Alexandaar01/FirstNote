"""Draw the FirstNote icon in code (no copied artwork) and write every size the three systems need.

    python tools/make_icon.py        (needs Pillow, a developer-only tool; the app itself doesn't)

Writes assets/icon.png (1024), icon-256.png, icon.ico (Windows, 16-256), icon.icns (Mac, 16-1024), docs/icon.png for the website, and
firstnote/logo_data.py (the mark as outlines, so a Mac can draw the logo with crisp vector shapes). Version 5 (0.25.0): the picture is drawn from
exact shapes (firstnote/icon.py: a rounded tile, and a bold "F" that is also a note, made of capsules and a circle) separately for EVERY size,
never shrunk or stretched from one big picture, so edges are smooth and sharp at 16 px and at 1024 px. Earlier versions were bitmaps with
blurred glows (v1 to v4).
"""

import io
import os
import struct

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys  # noqa: E402
sys.path.insert(0, ROOT)
ACCENT, ACCENT2 = (46, 230, 168), (91, 140, 255)         # the same colours as the app's default scheme
BANDS = 28                                               # the logo's gradient is drawn as this many overlapping vector shapes


def contours(mask, level=128, grid=1024, tolerance=0.5):
    """Trace the edges of a drawn shape into closed outlines (marching squares, then Douglas-Peucker), in a 1024 grid.

    The app uses them to draw the logo with vector lines at any size (see firstnote/logo.py)."""
    import numpy as np
    a = np.asarray(mask.resize((grid, grid), Image.LANCZOS), dtype=float)
    inside = a >= level
    h, w = a.shape
    tl, tr, br, bl = inside[:-1, :-1], inside[:-1, 1:], inside[1:, 1:], inside[1:, :-1]
    case = tl * 1 + tr * 2 + br * 4 + bl * 8
    table = {1: [("L", "T")], 2: [("T", "R")], 3: [("L", "R")], 4: [("R", "B")], 5: [("L", "T"), ("R", "B")], 6: [("T", "B")],
             7: [("L", "B")], 8: [("L", "B")], 9: [("T", "B")], 10: [("T", "R"), ("L", "B")], 11: [("R", "B")],
             12: [("L", "R")], 13: [("T", "R")], 14: [("L", "T")]}

    def point(edge, i, j):                                # where the outline crosses a cell edge, as (key, x, y)
        if edge == "T":
            v0, v1, key, (y, x0) = a[i, j], a[i, j + 1], ("h", i, j), (i, j)
            t = (level - v0) / (v1 - v0)
            return key, x0 + t, y
        if edge == "B":
            v0, v1, key, (y, x0) = a[i + 1, j], a[i + 1, j + 1], ("h", i + 1, j), (i + 1, j)
            t = (level - v0) / (v1 - v0)
            return key, x0 + t, y
        if edge == "L":
            v0, v1, key, (y0, x) = a[i, j], a[i + 1, j], ("v", i, j), (i, j)
            t = (level - v0) / (v1 - v0)
            return key, x, y0 + t
        v0, v1, key, (y0, x) = a[i, j + 1], a[i + 1, j + 1], ("v", i, j + 1), (i, j + 1)
        t = (level - v0) / (v1 - v0)
        return key, x, y0 + t

    links, coords = {}, {}
    for i, j in zip(*np.nonzero((case > 0) & (case < 15))):
        for e1, e2 in table[int(case[i, j])]:
            k1, x1, y1 = point(e1, i, j)
            k2, x2, y2 = point(e2, i, j)
            coords[k1], coords[k2] = (x1, y1), (x2, y2)
            links.setdefault(k1, []).append(k2)
            links.setdefault(k2, []).append(k1)
    seen, loops = set(), []
    for start in links:
        if start in seen:
            continue
        loop, prev, cur = [], None, start
        while cur not in seen:
            seen.add(cur)
            loop.append(coords[cur])
            nxt = [k for k in links[cur] if k != prev and k not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
        if len(loop) > 20:
            loops.append(_simplify_closed(loop, tolerance))
    return loops


def _simplify_closed(loop, tolerance):
    """Simplify a closed outline: cut it in two at the point farthest from its start (a closed loop has no 'line' to measure from)."""
    x0, y0 = loop[0]
    mid = max(range(len(loop)), key=lambda k: (loop[k][0] - x0) ** 2 + (loop[k][1] - y0) ** 2)
    first = _simplify(loop[:mid + 1], tolerance)
    second = _simplify(loop[mid:] + [loop[0]], tolerance)
    return first[:-1] + second[:-1]


def _simplify(points, tolerance):
    """Douglas-Peucker: drop points that sit within `tolerance` of the straight line between their neighbours."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-9
    far, index = 0.0, 0
    for k in range(1, len(points) - 1):
        dist = abs(dy * (points[k][0] - x1) - dx * (points[k][1] - y1)) / norm
        if dist > far:
            far, index = dist, k
    if far <= tolerance:
        return [points[0], points[-1]]
    return _simplify(points[:index + 1], tolerance)[:-1] + _simplify(points[index:], tolerance)


def mark_outline_mask(cut=None):
    """The mark as a picture whose value crosses 128 exactly at its edge (linear in the distance, so the traced outline is exact)."""
    import numpy as np
    from firstnote import icon
    axis = (np.arange(1024) + 0.5)
    x, y = np.meshgrid(axis, axis)
    d = icon.mark_distance(x, y)
    if cut is not None:
        d = np.maximum(d, cut(x, y))
    return Image.fromarray(np.clip(128 - 32 * d, 0, 255).astype("uint8"), "L")


def band_value(x, y):
    from firstnote import icon
    b = icon.MARK_BOX
    t = ((x - b[0]) / (b[2] - b[0]) + (y - b[1]) / (b[3] - b[1])) / 2
    return t


def save_shapes(path):
    """The mark's outlines as plain numbers (firstnote/logo_data.py): BANDS shapes, each the part of the mark beyond a step of the diagonal
    gradient, to be drawn in order in growing colour, so a Mac draws the logo with crisp vector shapes at the screen's real sharpness."""
    lines = ['"""The FirstNote logo mark as outlines in a 1024 x 1024 grid (made by tools/make_icon.py, do not edit by hand).',
             '', 'BANDS lists (position along the gradient 0..1, outline); draw them in order, each in the colour of its position."""', "",
             "BANDS = ["]
    for k in range(BANDS):
        t0 = k / BANDS
        loops = contours(mark_outline_mask(lambda x, y, t0=t0: (t0 - band_value(x, y)) * 800), tolerance=0.12)
        for loop in loops:
            lines.append("    (%.4f, [" % t0 + ", ".join("(%.1f, %.1f)" % (px, py) for px, py in loop) + "]),")
    lines += ["]", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def draw_at(size):
    """The icon made for exactly this size (see firstnote/icon.py)."""
    from firstnote import icon
    return Image.fromarray(icon.render("#%02x%02x%02x" % ACCENT, "#%02x%02x%02x" % ACCENT2, size), "RGBA")


def png_bytes(img_or_size):
    buf = io.BytesIO()
    draw_at(img_or_size).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def icns():
    """Write a Mac .icns by hand: a list of PNG pictures, each tagged with its size and each drawn for exactly that size."""
    kinds = [(b"icp4", 16), (b"icp5", 32), (b"icp6", 64), (b"ic07", 128), (b"ic08", 256), (b"ic09", 512),
             (b"ic10", 1024), (b"ic11", 32), (b"ic12", 64), (b"ic13", 256), (b"ic14", 512)]
    body = b"".join(k + struct.pack(">I", 8 + len(d)) + d for k, d in ((k, png_bytes(s)) for k, s in kinds))
    return b"icns" + struct.pack(">I", 8 + len(body)) + body


def ico(sizes):
    """Write a Windows .ico by hand: one PNG picture per size, each drawn for exactly that size."""
    pics = [png_bytes(n) for n in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for n, data in zip(sizes, pics):
        entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return head + entries + b"".join(pics)


def main():
    out = os.path.join(ROOT, "assets")
    os.makedirs(out, exist_ok=True)
    draw_at(1024).save(os.path.join(out, "icon.png"), optimize=True)
    draw_at(256).save(os.path.join(out, "icon-256.png"), optimize=True)
    sizes = (16, 24, 32, 48, 64, 128, 256)
    with open(os.path.join(out, "icon.ico"), "wb") as f:
        f.write(ico(sizes))
    with open(os.path.join(out, "icon.icns"), "wb") as f:
        f.write(icns())
    with open(os.path.join(ROOT, "docs", "icon.png"), "wb") as f:
        f.write(png_bytes(512))
    save_shapes(os.path.join(ROOT, "firstnote", "logo_data.py"))
    if os.path.exists(os.path.join(out, "icon-masks.npz")):
        os.remove(os.path.join(out, "icon-masks.npz"))
    print("Wrote", sorted(os.listdir(out)))


if __name__ == "__main__":
    main()
