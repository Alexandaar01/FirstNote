"""Paint the FirstNote icon in any two colours at any size while the app runs (numpy only, no image libraries).

The icon is drawn from exact shapes (a rounded tile, and a mark made of capsules and a circle) for exactly the size asked, with edges
that are anti-aliased from each pixel's distance to the shape, then handed to Tk as a small PNG. Nothing is stretched or shrunk.
"""

import base64
import struct
import zlib

import numpy as np


TILE = (80.0, 80.0, 944.0, 944.0)                 # the dark rounded square inside the 1024 grid (the margin is for the shadow Mac adds)
TILE_RADIUS = 215.0
TILE_TOP, TILE_BOTTOM = (22, 28, 48), (7, 9, 17)

# The mark (version 5, 0.25.0): a bold "F" that is also a note. Every part is an exact shape (capsules and a circle, joined with a smooth
# blend), worked out for each pixel at the size you ask for, so edges are crisp and smooth at 16 px and at 1024 px alike.
STEM = ((402.0, 268.0), (402.0, 716.0), 54.0)        # (from, to, half width)
FLAG = ((414.0, 260.0), (752.0, 238.0), 46.0)       # the top arm, slanted like a note's flag
ARM = ((452.0, 470.0), (650.0, 440.0), 46.0)        # the middle arm
HEAD = ((352.0, 716.0), 104.0)                       # the note head (a circle)
BLEND = 36.0                                         # how softly the parts melt into each other
MARK_BOX = (248.0, 190.0, 790.0, 830.0)


def _capsule(x, y, a, b, r):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - (ax + t * dx), y - (ay + t * dy)) - r


def _smooth_min(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def mark_distance(x, y):
    """How far each point is from the mark's edge (negative inside), in 1024-grid units."""
    d = _smooth_min(_capsule(x, y, *STEM), _capsule(x, y, *FLAG), 12.0)
    d = _smooth_min(d, _capsule(x, y, *ARM), BLEND)                    # the others melt in, their outer ends well inside the stem
    return _smooth_min(d, np.hypot(x - HEAD[0][0], y - HEAD[0][1]) - HEAD[1], BLEND)


def tile_distance(x, y):
    l, t, r, b = TILE
    cx, cy, hw, hh = (l + r) / 2, (t + b) / 2, (r - l) / 2 - TILE_RADIUS, (b - t) / 2 - TILE_RADIUS
    qx, qy = np.abs(x - cx) - hw, np.abs(y - cy) - hh
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - TILE_RADIUS


def _rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def render(accent, accent2, size=256, tile_only=False):
    """The icon as a size x size RGBA array (uint8), the mark painted in a gradient from accent to accent2.

    It is drawn for exactly this size (never a stretched or shrunk picture), with anti-aliased edges worked out from each pixel's distance to the
    shape, so it is sharp on a Retina screen too. tile_only crops away the empty margin round the tile (used for the logo in the top bar)."""
    lo, hi = (TILE[0], TILE[2]) if tile_only else (0.0, 1024.0)
    step = (hi - lo) / size
    axis = lo + (np.arange(size) + 0.5) * step
    x, y = np.meshgrid(axis, axis)
    px = 1.0 / step                                                   # pixels per grid unit
    cover = lambda d: np.clip(0.5 - d * px, 0.0, 1.0)
    body = cover(tile_distance(x, y))
    inner_rim = body * (1.0 - cover(tile_distance(x, y) + 7.0))     # a thin lit edge inside the tile
    mark = cover(mark_distance(x, y))
    ga, gb = np.array(_rgb(accent), float), np.array(_rgb(accent2), float)
    v = ((y - TILE[1]) / (TILE[3] - TILE[1]))[..., None]
    tile = (1 - v) * np.array(TILE_TOP, float) + v * np.array(TILE_BOTTOM, float)
    t = np.clip(((x - MARK_BOX[0]) / (MARK_BOX[2] - MARK_BOX[0]) + (y - MARK_BOX[1]) / (MARK_BOX[3] - MARK_BOX[1])) / 2, 0, 1)[..., None]
    t = t * t * (3 - 2 * t)
    colour = (1 - t) * ga + t * gb
    sheen = np.clip(1.0 - (y - TILE[1]) / 380.0, 0.0, 1.0)[..., None] ** 2 * 0.07                       # a faint sheen across the top of the tile
    rgb = tile * (1 - sheen) + 255.0 * sheen
    rt = np.clip(((x - TILE[0]) + (y - TILE[1])) / ((TILE[2] - TILE[0]) + (TILE[3] - TILE[1])), 0, 1)[..., None]
    rim_colour = (1 - rt) * ga + rt * gb                                   # the lit edge runs through the same gradient as the mark
    rgb = rgb * (1 - inner_rim[..., None] * 0.7) + rim_colour * inner_rim[..., None] * 0.7
    drop = np.exp(-np.maximum(mark_distance(x, y - 16.0), 0.0) / 20.0)[..., None] * 0.38 * body[..., None]     # a soft shadow just under the mark lifts it off the tile
    rgb = rgb * (1 - drop)
    bounce = np.clip((y - TILE[1]) / (TILE[3] - TILE[1]) - 0.62, 0.0, 1.0)[..., None] ** 2 * 0.22 * body[..., None]     # a little light bounced back up from the bottom of the tile
    rgb = rgb * (1 - bounce) + rim_colour * bounce
    top_edge = np.exp(-np.maximum(tile_distance(x, y) + 4.0, 0.0) / 6.0)[..., None] * (1.0 - np.clip((y - TILE[1]) / 260.0, 0.0, 1.0))[..., None] * 0.10 * body[..., None]   # a hairline of light along the top edge of the tile
    rgb = rgb * (1 - top_edge) + 255.0 * top_edge
    base_shade = np.clip((y - TILE[1]) / (TILE[3] - TILE[1]) - 0.9, 0.0, 1.0)[..., None] * 0.9 * body[..., None]       # a soft shade right at the foot of the tile, like a rounded edge turning away
    rgb = rgb * (1 - base_shade)
    ring = np.exp(-(((np.hypot(x - 512.0, y - 512.0) - 470.0) / 14.0) ** 2))[..., None] * 0.06 * body[..., None]      # a faint ring of light far out in the tile, like the edge of a lens
    rgb = rgb * (1 - ring) + rim_colour * ring
    cool = np.clip(1.0 - (x + y - 2 * TILE[0]) / 900.0, 0.0, 1.0)[..., None] ** 2 * 0.07 * body[..., None]      # the top-left corner of the tile leans a little cooler (bluer)
    rgb = rgb * (1 - cool) + np.array([70.0, 110.0, 200.0]) * cool
    streak = np.exp(-(((x + y * 0.9 - 520.0) / 55.0) ** 2))[..., None] * (1.0 - np.clip((y - TILE[1]) / 420.0, 0.0, 1.0))[..., None] * 0.05 * body[..., None]     # a soft diagonal reflection, like glass
    rgb = rgb * (1 - streak) + 255.0 * streak
    side = np.exp(-np.maximum(tile_distance(x, y) + 3.0, 0.0) / 7.0)[..., None] * np.clip(1.0 - (x - TILE[0]) / 140.0, 0.0, 1.0)[..., None] * 0.08 * body[..., None]     # a thin coloured light along the left edge, as if from a lamp beside the tile
    rgb = rgb * (1 - side) + rim_colour * side
    warm = np.clip((x + y - 1150.0) / 700.0, 0.0, 1.0)[..., None] ** 2 * 0.06 * body[..., None]      # the bottom-right corner of the tile leans a little warmer (rosier), the way the top-left leans cooler
    rgb = rgb * (1 - warm) + np.array([255.0, 150.0, 140.0]) * warm
    pearl = np.exp(-(((x - 700.0) ** 2 + (y - 300.0) ** 2) / (2 * 90.0 ** 2)))[..., None] * 0.035 * body[..., None]       # a very faint pearly glow in the upper right of the tile
    rgb = rgb * (1 - pearl) + 255.0 * pearl
    dusk = np.clip((y - 760.0) / 220.0, 0.0, 1.0)[..., None] * np.clip(1.0 - np.abs(x - 512.0) / 380.0, 0.0, 1.0)[..., None] * 0.05 * body[..., None]       # a faint cool glow low in the middle of the tile, like a horizon
    rgb = rgb * (1 - dusk) + np.array([60.0, 120.0, 220.0]) * dusk
    spark = np.exp(-(((x - 300.0) ** 2 + (y - 250.0) ** 2) / (2 * 36.0 ** 2)))[..., None] * 0.05 * body[..., None]       # a tiny soft spark of light near the top-left, like a lens flare
    rgb = rgb * (1 - spark) + 255.0 * spark
    vignette = np.clip(np.hypot(x - 512.0, y - 512.0) / 520.0 - 0.55, 0.0, 1.0)[..., None] * 0.18 * body[..., None]      # the tile's corners fall off a little darker, so the middle draws the eye
    rgb = rgb * (1 - vignette)
    glow = np.exp(-np.maximum(mark_distance(x, y), 0.0) / 55.0)[..., None] * 0.16 * body[..., None]     # a soft glow of the mark's colours on the tile round it
    rgb = rgb * (1 - glow) + colour * glow
    lit = mark * (1.0 - cover(mark_distance(x, y - 9.0)))                  # a thin light line along the top edges of the mark (lit from above)
    colour = colour * (1 - lit[..., None] * 0.30) + 255.0 * lit[..., None] * 0.30
    shine = (np.exp(-(((x - 316.0) / 56.0) ** 2 + ((y - 684.0) / 36.0) ** 2)) * mark)[..., None] * 0.30        # a soft spot of light on the note head
    colour = colour * (1 - shine) + 255.0 * shine
    rgb = rgb * (1 - mark[..., None]) + colour * mark[..., None]
    return np.dstack([np.clip(rgb, 0, 255), body * 255]).round().astype(np.uint8)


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
