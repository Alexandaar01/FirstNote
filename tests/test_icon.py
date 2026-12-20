import numpy as np

from firstnote import icon, settings


def test_icon_is_painted_in_the_chosen_colours():
    violet = icon.render("#7c6cff", "#22c1c3")
    sunset = icon.render("#ff6a88", "#ffb347")
    assert violet.shape == (256, 256, 4) and violet.dtype == np.uint8
    assert violet[0, 0, 3] == 0                                    # transparent corner
    assert violet[128, 30, 3] == 255                               # solid inside the rounded square
    top_left, bottom_right = violet[40, 40, :3].astype(int), violet[215, 215, :3].astype(int)
    assert top_left[0] > bottom_right[0] and bottom_right[1] > top_left[1]    # purple fading to teal
    assert not np.array_equal(violet, sunset)
    assert (violet[..., :3][violet[..., 3] == 255] == 255).all(axis=1).sum() > 500   # the white note is there


def test_png_has_the_right_signature_and_size():
    data = icon.png(icon.render("#000000", "#ffffff"))
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(data[16:20], "big") == 256 and int.from_bytes(data[20:24], "big") == 256
    assert len(data) < 60000


def test_palette_choice_falls_back_safely():
    assert settings.palette_colors({"palette": "ocean"}) == settings.PALETTES["ocean"][1:]
    assert settings.palette_colors({"palette": "nonsense"}) == settings.PALETTES["violet"][1:]
    assert settings.palette_colors({"palette": "custom", "custom_accent": "red", "custom_accent2": "#fff"}) == settings.PALETTES["violet"][1:]
    assert settings.palette_colors({"palette": "custom", "custom_accent": "#010203", "custom_accent2": "#a0b0c0"}) == ("#010203", "#a0b0c0")
