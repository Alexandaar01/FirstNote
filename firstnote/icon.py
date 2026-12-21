"""Paint the FirstNote icon in any two colours while the app runs (numpy only, no image libraries).

assets/icon-masks.npz holds the icon's three shapes (made by tools/make_icon.py). We fill the rounded square with a
diagonal gradient from your accent colours, lay the white note on top, and hand Tk a small PNG.
"""

import base64
import os
import struct
import sys
import zlib

import numpy as np


def _masks():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with np.load(os.path.join(base, "assets", "icon-masks.npz")) as z:
        gloss = z["gloss"].astype(float) / 255 if "gloss" in z.files else np.zeros(z["body"].shape)
        return z["body"].astype(float) / 255, z["shade"].astype(float) / 255, z["art"].astype(float) / 255, gloss


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def render(accent, accent2):
    """The icon as a 256 x 256 RGBA array (uint8) with a diagonal gradient from accent to accent2."""
    body, shade, art, gloss = _masks()
    n = body.shape[0]
    t = (np.add.outer(np.arange(n), np.arange(n)) / (2.0 * (n - 1)))[..., None]
    grad = (1 - t) * np.array(_rgb(accent), float) + t * np.array(_rgb(accent2), float)
    # Shadow (black) first, then the coloured square, then the white artwork on top.
    a = shade
    rgb = np.zeros((n, n, 3))
    for layer_rgb, layer_a in ((grad, body), (np.full((n, n, 3), 255.0), gloss), (np.full((n, n, 3), 255.0), art)):
        out_a = layer_a + a * (1 - layer_a)
        with np.errstate(invalid="ignore", divide="ignore"):
            rgb = np.where(out_a[..., None] > 0,
                           (layer_rgb * layer_a[..., None] + rgb * (a * (1 - layer_a))[..., None]) / out_a[..., None], 0)
        a = out_a
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)


def png(rgba):
    """Encode an RGBA array as PNG bytes (the format Tk reads)."""
    h, w = rgba.shape[:2]
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def tk_data(accent, accent2):
    """The icon as base64 PNG text, ready for tk.PhotoImage(data=...)."""
    return base64.b64encode(png(render(accent, accent2)))
