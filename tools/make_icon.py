"""Draw the FirstNote icon in code (no copied artwork) and write every size the three systems need.

    python tools/make_icon.py        (needs Pillow, a developer-only tool; the app itself doesn't)

Writes assets/icon-masks.npz (the shapes, so the app can recolour the icon), assets/icon.png (1024), icon-256.png, icon.ico (Windows, 16-256), icon.icns (Mac, 16-1024)
and docs/icon.png for the website. The picture: a clean rounded square in the app's purple-to-teal
gradient with a soft gloss and a lit edge (version 2, 0.12.0), with a white music note, two sound-wave arcs and a small row of level bars (version 3, 0.14.0).
"""

import io
import os
import struct

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCENT, ACCENT2 = (124, 108, 255), (34, 193, 195)       # the same colours as the app header
S = 4096                                                 # draw big, then shrink: smooth edges


def bezier(points, steps=60):
    out = []
    for i in range(steps + 1):
        t = i / steps
        a = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3]
        out.append((sum(a[k] * points[k][0] for k in range(4)), sum(a[k] * points[k][1] for k in range(4))))
    return out


def layers():
    """The three pieces of the icon as 1024-pixel greyscale masks: the rounded square, its shadow, the white artwork."""
    u = S / 1024                                         # work in a 1024 grid
    p = lambda x, y: (x * u, y * u)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([p(80, 80), p(944, 944)], radius=200 * u, fill=255)
    shade = mask.filter(ImageFilter.GaussianBlur(22 * u)).point(lambda v: v * 0.35)
    shade = ImageChops.offset(shade, 0, int(14 * u))

    # The music note (white), slightly left of centre so the waves have room.
    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    head = Image.new("L", (S, S), 0)
    ImageDraw.Draw(head).ellipse([p(300, 600), p(470, 730)], fill=255)
    head = head.rotate(22, center=p(385, 665), resample=Image.BICUBIC)
    art.paste((255, 255, 255, 255), (0, 0), head)
    d.rounded_rectangle([p(440, 270), p(480, 665)], radius=20 * u, fill="white")        # stem
    top = bezier([(460, 270), (560, 330), (690, 380), (655, 540)])                       # flag, upper edge
    low = bezier([(655, 540), (672, 420), (570, 400), (460, 400)])                       # flag, lower edge
    d.polygon([p(*q) for q in top + low], fill="white")
    # Two sound-wave arcs, softer than the note.
    for r, a in ((125, 235), (205, 150)):
        box = [p(560 - r + 120, 600 - r), p(560 + r + 120, 600 + r)]
        d.arc(box, -42, 42, fill=(255, 255, 255, a), width=int(30 * u))
    # Version 3 (0.14.0): a little row of level bars under the note, like a studio meter.
    for i, h in enumerate((54, 92, 132, 84, 46)):
        x = 352 + i * 62
        d.rounded_rectangle([p(x, 868 - h), p(x + 30, 868)], radius=15 * u, fill=(255, 255, 255, 170))
    # Version 2 polish (0.12.0): a soft gloss across the top and a thin lit edge, so the icon looks like glass.
    top = Image.linear_gradient("L").rotate(180).resize((S, S))                          # white at the top, black at the bottom
    top = top.point(lambda v: max(0, v - 120) * 0.55)                                    # only the top half glows
    inner = mask.filter(ImageFilter.GaussianBlur(9 * u)).point(lambda v: 255 if v >= 252 else 0)     # the square, shrunk a little
    rim = ImageChops.subtract(mask, inner).filter(ImageFilter.GaussianBlur(3 * u)).point(lambda v: v * 0.45)
    gloss = ImageChops.lighter(ImageChops.multiply(top, mask), rim)
    small = lambda im: im.resize((1024, 1024), Image.LANCZOS)
    return small(mask), small(shade), small(art.getchannel("A")), small(gloss)


def draw(accent=ACCENT, accent2=ACCENT2):
    """The finished icon (1024 px, transparent corners) in the given gradient colours."""
    mask, shade, art, gloss = layers()
    grad = Image.linear_gradient("L").rotate(45).resize((1024, 1024))
    bg = Image.composite(Image.new("RGB", (1024, 1024), accent2), Image.new("RGB", (1024, 1024), accent), grad)
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    black = Image.new("RGBA", (1024, 1024), (0, 0, 0, 255))
    black.putalpha(shade)
    img.alpha_composite(black)
    img.paste(bg, (0, 0), mask)
    shine = Image.new("RGBA", (1024, 1024), (255, 255, 255, 255))
    shine.putalpha(gloss)
    img.alpha_composite(shine)
    white = Image.new("RGBA", (1024, 1024), (255, 255, 255, 255))
    white.putalpha(art)
    img.alpha_composite(white)
    return img


def save_masks(path):
    """The icon's three shapes at 256 px, so the app can paint the icon in any colours at run time."""
    import numpy as np
    mask, shade, art, gloss = (np.asarray(m.resize((256, 256), Image.LANCZOS)) for m in layers())
    np.savez_compressed(path, body=mask, shade=shade, art=art, gloss=gloss)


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
