"""Paint the FirstNote icon in any two colours while the app runs (numpy only, no image libraries).

assets/icon-masks.npz holds the icon's three shapes (made by tools/make_icon.py). We stack the dark tile, glows, the mark with lit and shaded edges and a gloss (see compose), the
colourful parts in a diagonal gradient from your accent colours, and hand Tk a small PNG.
"""

import base64
import os
import struct
import sys
import zlib

import numpy as np


LAYERS = ("body", "shade", "glow_tile", "glow", "rim", "art", "art_lo", "art_hi", "sheen")


def _masks():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with np.load(os.path.join(base, "assets", "icon-masks.npz")) as z:
        return {k: z[k].astype(float) / 255 for k in LAYERS}


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


TILE_TOP, TILE_BOTTOM = (20, 24, 38), (6, 8, 13)


def compose(m, accent, accent2):
    """Stack the masks into the finished icon: shadow, dark tile, tile glow, mark glow, rim, mark, its edges, and a gloss on top.

    m is a dict of float arrays (0..1) with the names in LAYERS. Returns an RGBA uint8 array."""
    n = m["body"].shape[0]
    t = (np.add.outer(np.arange(n), np.arange(n)) / (2.0 * (n - 1)))[..., None]
    ga, gb = np.array(_rgb(accent), float), np.array(_rgb(accent2), float)
    grad = (1 - t) * ga + t * gb                                   # across the whole tile (rim, glow)
    tm = np.clip((t - 0.30) / 0.42, 0, 1)                         # across the mark itself, so it shows the full gradient
    grad_mark = (1 - tm) * ga + tm * gb
    v = (np.arange(n) / (n - 1))[:, None, None]
    tile = np.broadcast_to((1 - v) * np.array(TILE_TOP, float) + v * np.array(TILE_BOTTOM, float), (n, n, 3))
    # The mark is brighter at the top, so it reads as lit from above.
    mark = np.clip(grad_mark * (1.10 - 0.22 * v) + 255 * 0.08 * (1 - v), 0, 255)
    white, black = np.full((n, n, 3), 255.0), np.zeros((n, n, 3))
    stack = ((tile, m["body"]), (grad, m["glow_tile"]), (grad_mark, m["glow"]), (grad, m["rim"]), (mark, m["art"]),
             (black, m["art_lo"]), (white, m["art_hi"]), (white, m["sheen"]))
    a = m["shade"]
    rgb = np.zeros((n, n, 3))
    for layer_rgb, layer_a in stack:
        out_a = layer_a + a * (1 - layer_a)
        with np.errstate(invalid="ignore", divide="ignore"):
            rgb = np.where(out_a[..., None] > 0,
                           (layer_rgb * layer_a[..., None] + rgb * (a * (1 - layer_a))[..., None]) / out_a[..., None], 0)
        a = out_a
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)


def area_resize(rgba, size):
    """Shrink an RGBA picture to size x size by averaging every pixel it covers (smooth, no jagged or blocky edges).

    Colours are averaged with their opacity so a see-through edge does not turn dark or light."""
    h = rgba.shape[0]
    if h == size:
        return rgba
    r = h / size
    weights = np.zeros((size, h))
    for i in range(size):
        lo, hi = i * r, (i + 1) * r
        for j in range(int(lo), min(h, int(np.ceil(hi)))):
            weights[i, j] = (min(hi, j + 1) - max(lo, j)) / r
    f = rgba.astype(float)
    a = f[..., 3:] / 255
    premul = np.concatenate([f[..., :3] * a, f[..., 3:]], axis=2)
    out = np.einsum("ij,jkc->ikc", weights, np.einsum("kl,jlc->jkc", weights, premul))
    alpha = out[..., 3:] / 255
    with np.errstate(invalid="ignore", divide="ignore"):
        rgb = np.where(alpha > 0, out[..., :3] / alpha, 0)
    return np.dstack([np.clip(rgb, 0, 255), out[..., 3:]]).round().astype(np.uint8)


def render(accent, accent2, size=256, tile_only=False):
    """The icon as a size x size RGBA array (uint8), painted in a gradient from accent to accent2.

    tile_only crops away the empty margin round the tile (used for the logo in the top bar). It is always made from the 512 px
    pictures and shrunk once, so it stays smooth at any size."""
    full = compose(_masks(), accent, accent2)
    if tile_only:
        n = full.shape[0]
        full = full[round(n * 80 / 1024):round(n * 944 / 1024), round(n * 80 / 1024):round(n * 944 / 1024)]
        full = full[:min(full.shape[:2]), :min(full.shape[:2])]
    return area_resize(full, size)


def png(rgba):
    """Encode an RGBA array as PNG bytes (the format Tk reads)."""
    h, w = rgba.shape[:2]
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def tk_data(accent, accent2, size=256, tile_only=False):
    """The icon as base64 PNG text, ready for tk.PhotoImage(data=...)."""
    return base64.b64encode(png(render(accent, accent2, size, tile_only)))
