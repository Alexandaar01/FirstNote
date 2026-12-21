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
