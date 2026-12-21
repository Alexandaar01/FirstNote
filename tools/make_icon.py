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
    ImageDraw.Draw(head).ellipse([p(250, 640), p(490, 808)], fill=255)
    head = head.rotate(20, center=p(370, 724), resample=Image.BICUBIC)
    art.paste(255, (0, 0), head)
    d.rounded_rectangle([p(398, 232), p(496, 700)], radius=16 * u, fill=255)              # stem
    d.polygon([p(398, 232), p(790, 182), p(790, 308), p(398, 358)], fill=255)             # top beam
    d.polygon([p(398, 424), p(690, 388), p(690, 504), p(398, 540)], fill=255)             # middle beam
    for x, top in ((590, 600), (656, 540), (722, 628)):                                   # level bars
        d.rounded_rectangle([p(x, top), p(x + 40, 760)], radius=20 * u, fill=255)

    def edge(dx, dy, blur):
        moved = ImageChops.offset(art, int(dx * u), int(dy * u))
        return ImageChops.subtract(art, moved).filter(ImageFilter.GaussianBlur(blur * u))

    art_hi = ImageChops.lighter(edge(8, 10, 5).point(lambda v: min(255, v * 0.5)),
                                ImageChops.multiply(art, Image.linear_gradient("L").rotate(180).resize((S, S)).point(lambda v: max(0, v - 90) * 0.22)))
    art_lo = ImageChops.subtract(art, ImageChops.offset(art, int(-10 * u), int(-12 * u))).filter(ImageFilter.GaussianBlur(9 * u)).point(lambda v: v * 0.3)
    glow = art.filter(ImageFilter.GaussianBlur(70 * u)).point(lambda v: v * 0.55)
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


def save_masks(path):
    """The icon's masks at 256 px, so the app can paint the icon in any colours at run time."""
    import numpy as np
    out = {k: np.asarray(Image.fromarray((v * 255).astype("uint8")).resize((256, 256), Image.LANCZOS)) for k, v in layers().items()}
    np.savez_compressed(path, **out)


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
        f.write(png_bytes(img, 256))
    save_masks(os.path.join(out, "icon-masks.npz"))
    print("Wrote", sorted(os.listdir(out)))


if __name__ == "__main__":
    main()
