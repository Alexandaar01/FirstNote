import numpy as np

from firstnote import icon, settings


def test_icon_is_painted_in_the_chosen_colours():
    violet = icon.render("#7c6cff", "#22c1c3")
    sunset = icon.render("#ff6a88", "#ffb347")
    assert violet.shape == (256, 256, 4) and violet.dtype == np.uint8
    assert violet[0, 0, 3] == 0                                    # transparent corner
    assert violet[128, 30, 3] == 255                               # solid inside the rounded square
    assert not np.array_equal(violet, sunset)
    tile = violet[100, 40, :3].astype(int)                           # the dark glass tile
    assert tile.max() < 90
    mark_top, mark_low = violet[72, 150, :3].astype(int), violet[181, 92, :3].astype(int)    # the "F" arm and the note head
    assert mark_top.max() > 140 and mark_low.max() > 120             # the bright mark is there
    assert not np.array_equal(mark_top, mark_low)                    # and it fades through the gradient
    other = sunset[72, 150, :3].astype(int)
    assert other[0] > violet[72, 150, 0] and other[2] < violet[72, 150, 2]      # recoloured: orange-pink instead of violet


def test_png_has_the_right_signature_and_size():
    data = icon.png(icon.render("#000000", "#ffffff"))
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(data[16:20], "big") == 256 and int.from_bytes(data[20:24], "big") == 256
    assert len(data) < 60000


def test_palette_choice_falls_back_safely():
    assert settings.palette_colors({"palette": "ocean"}) == settings.PALETTES["ocean"][1:]
    assert settings.palette_colors({"palette": "nonsense"}) == settings.PALETTES["signal"][1:]
    assert settings.palette_colors({"palette": "custom", "custom_accent": "red", "custom_accent2": "#fff"}) == settings.PALETTES["signal"][1:]
    assert settings.palette_colors({"palette": "custom", "custom_accent": "#010203", "custom_accent2": "#a0b0c0"}) == ("#010203", "#a0b0c0")


def test_logo_is_made_at_its_real_size_and_stays_smooth():
    import numpy as np
    from firstnote import icon
    small = icon.render("#2ee6a8", "#5b8cff", 52, tile_only=True)
    assert small.shape == (52, 52, 4)
    assert small[26, 26, 3] == 255 and small[0, 0, 3] < 40                      # the tile fills the picture; its corner is see-through
    edge = small[..., 3][(small[..., 3] > 0) & (small[..., 3] < 255)]
    assert len(set(edge.tolist())) > 8                                          # soft anti-aliased edges, not a stair of 0 and 255
    big = icon.render("#2ee6a8", "#5b8cff", 400, tile_only=True)
    assert big.shape == (400, 400, 4)


def test_area_resize_averages_instead_of_dropping_pixels():
    import numpy as np
    from firstnote import icon
    a = np.zeros((4, 4, 4), np.uint8)
    a[:, :2] = (200, 0, 0, 255)
    out = icon.area_resize(a, 2)
    assert out[0, 0].tolist() == [200, 0, 0, 255] and out[0, 1, 3] == 0
    a[:, 1:3] = (200, 0, 0, 255)                                                # a 2 px wide stripe, half in each output pixel
    out = icon.area_resize(a, 2)
    assert out[0, 0, 3] == 255 and out[0, 1, 3] == 128 and out[0, 1, 0] == 200  # colour is not darkened by the see-through half


def test_vector_logo_outlines_are_closed_smooth_shapes():
    from firstnote import logo_data
    assert len(logo_data.BANDS) >= 20                                           # the gradient is a stack of exact shapes
    assert [t for t, _ in logo_data.BANDS] == sorted(t for t, _ in logo_data.BANDS)
    assert all(len(shape) >= 12 for _, shape in logo_data.BANDS)
    assert all(0 <= x <= 1024 and 0 <= y <= 1024 for _, shape in logo_data.BANDS for x, y in shape)
    first = logo_data.BANDS[0][1]                                               # the whole mark: many points, so every curve is smooth
    assert len(first) > 150


def test_icon_is_drawn_for_each_size_with_narrow_crisp_edges():
    """Version 5 draws the icon for exactly the size asked, so the edge of the mark is about one pixel wide at every size (no blur)."""
    for size in (32, 64, 128, 512):
        pic = icon.render("#2ee6a8", "#5b8cff", size)
        assert pic.shape == (size, size, 4)
        row = pic[size * 3 // 8, :, :3].astype(int)                           # a row across the stem and arms
        bright = row.max(axis=1) > 110
        edges = np.abs(np.diff(bright.astype(int))).sum()
        assert edges >= 2                                                        # the mark is found
        grad = np.abs(np.diff(row.max(axis=1))).max()
        assert grad > 60                                                         # and goes from dark to bright in a step, not a slow blur
    a = icon.render("#2ee6a8", "#5b8cff", 64)
    b = icon.render("#2ee6a8", "#5b8cff", 64)
    assert np.array_equal(a, b)
    assert 2 <= len(set(icon.render("#2ee6a8", "#5b8cff", 16)[..., 3].ravel().tolist())) <= 256


def test_no_logo_is_ever_shrunk_or_stretched_from_another_size():
    """Alex saw a pixelated logo again in an update: a 256 px picture was shrunk with subsample(8), which throws pixels away (and a
    Retina screen doubles it again). Every logo must be drawn for exactly the size it is shown at (icon.render) or as vector shapes
    (logo.draw), so no source file may resize a picture with PhotoImage.subsample or .zoom."""
    import glob
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for path in glob.glob(os.path.join(root, "firstnote", "*.py")):
        text = open(path, encoding="utf-8").read()
        assert ".subsample(" not in text and ".zoom(" not in text.replace("self.zoom(", "").replace("def zoom(", ""), \
            f"{os.path.basename(path)} resizes a picture; draw the logo at its real size instead (App.logo_canvas)"


def test_the_studio_bar_logo_is_drawn_at_exactly_its_size():
    import sys
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        import pytest
        pytest.skip("no display available")
    try:
        from firstnote import gui
        app = gui.App.__new__(gui.App)
        app.root = root
        app.prefs = {}
        cv = gui.App.logo_canvas(app, root, 32, "#000000")
        assert int(cv["width"]) == 32 and int(cv["height"]) == 32
        if sys.platform != "darwin":
            assert cv.logo_image.width() == 32 and cv.logo_image.height() == 32       # made for 32 px, not 256 px shrunk
        else:
            assert len(cv.find_all()) > 10                                            # vector shapes
    finally:
        root.destroy()
