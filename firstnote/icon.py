"""Paint the FirstNote icon in any two colours while the app runs (numpy only, no image libraries).

assets/icon-masks.npz holds the icon's three shapes (made by tools/make_icon.py). We draw the dark tile, then the mark, rim and glow in a
diagonal gradient from your accent colours, and hand Tk a small PNG.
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
        f = lambda k: z[k].astype(float) / 255
        return f("body"), f("shade"), f("art"), f("rim"), f("glow")


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


TILE_TOP, TILE_BOTTOM = (22, 26, 36), (8, 10, 14)


def render(accent, accent2):
    """The icon as a 256 x 256 RGBA array (uint8): a dark tile, with the mark, a rim and a glow in a gradient from accent to accent2."""
    body, shade, art, rim, glow = _masks()
    n = body.shape[0]
    t = (np.add.outer(np.arange(n), np.arange(n)) / (2.0 * (n - 1)))[..., None]
    grad = (1 - t) * np.array(_rgb(accent), float) + t * np.array(_rgb(accent2), float)
    v = (np.arange(n) / (n - 1))[:, None, None]
    tile = (1 - v) * np.array(TILE_TOP, float) + v * np.array(TILE_BOTTOM, float)
    tile = np.broadcast_to(tile, (n, n, 3))
    # Shadow (black) first, then the dark tile, then glow, rim and mark in the gradient.
    a = shade
    rgb = np.zeros((n, n, 3))
    for layer_rgb, layer_a in ((tile, body), (grad, glow), (grad, rim), (grad, art)):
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
