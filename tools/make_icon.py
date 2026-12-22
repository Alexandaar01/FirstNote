"""Draw the FirstNote icon in code (no copied artwork) and write every size the three systems need.

    python tools/make_icon.py        (needs Pillow, a developer-only tool; the app itself doesn't)

Writes assets/icon-masks.npz (the shapes, so the app can recolour the icon), assets/icon.png (1024), icon-256.png, icon.ico (Windows, 16-256), icon.icns (Mac, 16-1024)
and docs/icon.png for the website. The picture (version 4, 0.15.0): a dark glass tile with a thin lit rim and a bold "F" that is also a music note
(the stem ends in a note head, the arms are slanted beams), in the app's accent gradient. Earlier versions: a purple-to-teal tile with a white note (v1 to v3).
"""

import io
import os
import struct

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys  # noqa: E402
sys.path.insert(0, ROOT)
ACCENT, ACCENT2 = (46, 230, 168), (91, 140, 255)         # the same colours as the app's default scheme
S = 4096                                                 # draw big, then shrink: smooth edges


def bezier(points, steps=60):
    out = []
    for i in range(steps + 1):
        t = i / steps
        a = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3]
        out.append((sum(a[k] * points[k][0] for k in range(4)), sum(a[k] * points[k][1] for k in range(4))))
    return out


SHAPES = []                                              # the outline of the mark, filled in by layers() (see contours)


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


def _arr(im):
    import numpy as np
    return np.asarray(im.resize((1024, 1024), Image.LANCZOS), dtype=float) / 255


def layers():
    """The pieces of the icon as 1024-pixel float masks (see firstnote/icon.py for how they stack)."""
    u = S / 1024                                         # work in a 1024 grid
    p = lambda x, y: (x * u, y * u)
    L = lambda: Image.new("L", (S, S), 0)
    mask = L()
    ImageDraw.Draw(mask).rounded_rectangle([p(80, 80), p(944, 944)], radius=215 * u, fill=255)
    shade = ImageChops.offset(mask.filter(ImageFilter.GaussianBlur(26 * u)).point(lambda v: v * 0.5), 0, int(16 * u))

    # Version 4 (0.15.0): a bold "F" that is also a note, with three level bars beside it.
    art = L()
    d = ImageDraw.Draw(art)
    head = L()
    ImageDraw.Draw(head).ellipse([p(236, 628), p(500, 812)], fill=255)
    head = head.rotate(20, center=p(368, 720), resample=Image.BICUBIC)
    art.paste(255, (0, 0), head)
    d.rounded_rectangle([p(398, 232), p(496, 700)], radius=16 * u, fill=255)              # stem
    d.polygon([p(398, 232), p(790, 182), p(790, 308), p(398, 358)], fill=255)             # top beam
    d.polygon([p(398, 424), p(690, 388), p(690, 504), p(398, 540)], fill=255)             # middle beam
    # Version 4.1 (0.16.0): smooth it. Blurring and cutting again rounds every corner and puts a soft curve where the
    # stem meets the note head and the beams, so the mark has no sharp blocky corners at any size.
    soft = art.filter(ImageFilter.GaussianBlur(17 * u))
    art = soft.point(lambda v: 0 if v < 120 else 255 if v > 136 else int((v - 120) * 255 / 16))   # a crisp edge, just rounded
    d = ImageDraw.Draw(art)
    for x, top in ((556, 640), (618, 576), (680, 612), (742, 672)):                       # level bars (version 4.2: four of them, like a live meter)
        d.rounded_rectangle([p(x, top), p(x + 38, 760)], radius=19 * u, fill=255)
    d.ellipse([p(621, 530), p(655, 564)], fill=255)                                      # version 4.3: a peak-hold dot above the tallest bar, as on a real meter
    SHAPES[:] = contours(art)

    def edge(dx, dy, blur):
        moved = ImageChops.offset(art, int(dx * u), int(dy * u))
        return ImageChops.subtract(art, moved).filter(ImageFilter.GaussianBlur(blur * u))

    art_hi = ImageChops.lighter(edge(7, 9, 1.6).point(lambda v: min(255, v * 0.55)),
                                ImageChops.multiply(art, Image.linear_gradient("L").rotate(180).resize((S, S)).point(lambda v: max(0, v - 90) * 0.22)))
    art_lo = ImageChops.subtract(art, ImageChops.offset(art, int(-10 * u), int(-12 * u))).filter(ImageFilter.GaussianBlur(2.2 * u)).point(lambda v: v * 0.30)
    glow = art.filter(ImageFilter.GaussianBlur(70 * u)).point(lambda v: v * 0.40)
    # A coloured glow rising from the bottom corner of the tile, a thin lit rim and a soft gloss across the top.
    radial = Image.radial_gradient("L").resize((S * 2 // 2, S * 2 // 2))              # black in the middle, white at the edge
    corner = ImageChops.offset(ImageChops.invert(radial), int(S * 0.20), int(S * 0.24))
    glow_tile = ImageChops.multiply(corner.point(lambda v: v * 0.30), mask)
    shrunk = L()
    ImageDraw.Draw(shrunk).rounded_rectangle([p(93, 93), p(931, 931)], radius=202 * u, fill=255)
    rim = ImageChops.subtract(mask, shrunk).filter(ImageFilter.GaussianBlur(1.5 * u))
    sheen = L()
    ImageDraw.Draw(sheen).ellipse([p(-60, -420), p(1100, 330)], fill=255)
    sheen = ImageChops.multiply(sheen.filter(ImageFilter.GaussianBlur(40 * u)).point(lambda v: v * 0.10), mask)
    out = dict(body=mask, shade=shade, glow_tile=glow_tile, glow=glow, rim=rim, art=art, art_lo=art_lo, art_hi=art_hi, sheen=sheen)
    return {k: _arr(v) for k, v in out.items()}


def draw(accent=ACCENT, accent2=ACCENT2):
    """The finished icon (1024 px, transparent corners) in the given gradient colours."""
    from firstnote import icon
    hexcol = lambda c: "#%02x%02x%02x" % tuple(c)
    return Image.fromarray(icon.compose(layers(), hexcol(accent), hexcol(accent2)), "RGBA")


def save_masks(path, size=512):
    """The icon's masks at 512 px, so the app can paint the icon in any colours and any size at run time."""
    import numpy as np
    out = {k: np.asarray(Image.fromarray((v * 255).astype("uint8")).resize((size, size), Image.LANCZOS)) for k, v in layers().items()}
    np.savez_compressed(path, **out)


def save_shapes(path):
    """The mark's outlines as plain numbers (firstnote/logo_data.py), so a Mac can draw the logo with crisp vector lines."""
    lines = ['"""The FirstNote logo mark as outlines in a 1024 x 1024 grid (made by tools/make_icon.py, do not edit by hand)."""', "",
             "SHAPES = ["]
    for loop in SHAPES:
        lines.append("    [" + ", ".join("(%.1f, %.1f)" % (x, y) for x, y in loop) + "],")
    lines += ["]", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def png_bytes(img, size):
    buf = io.BytesIO()
    img.resize((size, size), Image.LANCZOS).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def icns(img):
    """Write a Mac .icns by hand: a list of PNG pictures, each tagged with its size."""
    kinds = [(b"icp4", 16), (b"icp5", 32), (b"icp6", 64), (b"ic07", 128), (b"ic08", 256), (b"ic09", 512),
             (b"ic10", 1024), (b"ic11", 32), (b"ic12", 64), (b"ic13", 256), (b"ic14", 512)]
    body = b"".join(k + struct.pack(">I", 8 + len(d)) + d for k, d in ((k, png_bytes(img, s)) for k, s in kinds))
    return b"icns" + struct.pack(">I", 8 + len(body)) + body


def main():
    img = draw()
    out = os.path.join(ROOT, "assets")
    os.makedirs(out, exist_ok=True)
    img.save(os.path.join(out, "icon.png"), optimize=True)
    img.resize((256, 256), Image.LANCZOS).save(os.path.join(out, "icon-256.png"), optimize=True)
    img.save(os.path.join(out, "icon.ico"), sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    with open(os.path.join(out, "icon.icns"), "wb") as f:
        f.write(icns(img))
    with open(os.path.join(ROOT, "docs", "icon.png"), "wb") as f:
        f.write(png_bytes(img, 512))
    save_masks(os.path.join(out, "icon-masks.npz"))
    save_shapes(os.path.join(ROOT, "firstnote", "logo_data.py"))
    print("Wrote", sorted(os.listdir(out)))


if __name__ == "__main__":
    main()
