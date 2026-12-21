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
ACCENT, ACCENT2 = (46, 230, 168), (91, 140, 255)         # the same colours as the app's default scheme
TILE_TOP, TILE_BOTTOM = (22, 26, 36), (8, 10, 14)                # the dark glass tile
S = 4096                                                 # draw big, then shrink: smooth edges


def bezier(points, steps=60):
    out = []
    for i in range(steps + 1):
        t = i / steps
        a = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3]
        out.append((sum(a[k] * points[k][0] for k in range(4)), sum(a[k] * points[k][1] for k in range(4))))
    return out


def layers():
    """The pieces of the icon as 1024-pixel greyscale masks: the dark tile, its shadow, the mark, a lit rim and a soft glow."""
    u = S / 1024                                         # work in a 1024 grid
    p = lambda x, y: (x * u, y * u)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([p(80, 80), p(944, 944)], radius=210 * u, fill=255)
    shade = mask.filter(ImageFilter.GaussianBlur(22 * u)).point(lambda v: v * 0.45)
    shade = ImageChops.offset(shade, 0, int(14 * u))

    # Version 4 (0.15.0): a bold "F" that is also a note. The stem ends in a note head, the two arms are slanted beams.
    art = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(art)
    head = Image.new("L", (S, S), 0)
    ImageDraw.Draw(head).ellipse([p(262, 645), p(492, 805)], fill=255)
    head = head.rotate(20, center=p(377, 725), resample=Image.BICUBIC)
    art.paste(255, (0, 0), head)
    d.rounded_rectangle([p(405, 245), p(497, 700)], radius=14 * u, fill=255)             # stem
    d.polygon([p(405, 245), p(795, 200), p(795, 322), p(405, 367)], fill=255)             # top beam
    d.polygon([p(405, 430), p(690, 397), p(690, 509), p(405, 542)], fill=255)             # middle beam
    # A thin lit rim round the tile, and a soft glow behind the mark.
    inner = mask.filter(ImageFilter.GaussianBlur(2 * u)).point(lambda v: 255 if v >= 250 else 0)
    inner = inner.resize((S, S))
    shrunk = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shrunk).rounded_rectangle([p(94, 94), p(930, 930)], radius=196 * u, fill=255)
    rim = ImageChops.subtract(mask, shrunk).filter(ImageFilter.GaussianBlur(1.5 * u))
    glow = art.filter(ImageFilter.GaussianBlur(60 * u)).point(lambda v: v * 0.45)
    small = lambda im: im.resize((1024, 1024), Image.LANCZOS)
    return small(mask), small(shade), small(art), small(rim), small(glow)


def draw(accent=ACCENT, accent2=ACCENT2):
    """The finished icon (1024 px, transparent corners) in the given gradient colours."""
    mask, shade, art, rim, glow = layers()
    grad = Image.linear_gradient("L").rotate(45).resize((1024, 1024))
    ga = Image.composite(Image.new("RGB", (1024, 1024), accent2), Image.new("RGB", (1024, 1024), accent), grad)
    tile = Image.linear_gradient("L").resize((1024, 1024))                                  # black at the top, white at the bottom
    dark = Image.composite(Image.new("RGB", (1024, 1024), TILE_BOTTOM), Image.new("RGB", (1024, 1024), TILE_TOP), tile)
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    black = Image.new("RGBA", (1024, 1024), (0, 0, 0, 255))
    black.putalpha(shade)
    img.alpha_composite(black)
    img.paste(dark, (0, 0), mask)
    for colour_layer, m in ((ga, glow), (ga, rim), (ga, art)):
        layer = colour_layer.convert("RGBA")
        layer.putalpha(m)
        img.alpha_composite(layer)
    return img


def save_masks(path):
    """The icon's three shapes at 256 px, so the app can paint the icon in any colours at run time."""
    import numpy as np
    mask, shade, art, rim, glow = (np.asarray(m.resize((256, 256), Image.LANCZOS)) for m in layers())
    np.savez_compressed(path, body=mask, shade=shade, art=art, rim=rim, glow=glow)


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
