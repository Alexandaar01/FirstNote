"""Small drawn controls that look the same on every system (the built-in sliders do not)."""

import tkinter as tk


class FlatSlider(tk.Canvas):
    """A flat slider. `command(value)` is called while you drag; value runs from lo to hi."""

    def __init__(self, parent, app, lo, hi, value, command, width=120, on_press=None):
        super().__init__(parent, width=width, height=24, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        self.app, self.lo, self.hi, self.value, self.command, self.on_press, self.w = app, lo, hi, value, command, on_press, width
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.draw()

    def set(self, value):
        self.value = min(self.hi, max(self.lo, value))
        self.draw()

    def get(self):
        return self.value

    def draw(self):
        c = self.app.c
        self.delete("all")
        frac = 0 if self.hi == self.lo else (self.value - self.lo) / (self.hi - self.lo)
        x = 8 + frac * (self.w - 16)
        self.create_line(8, 12, self.w - 8, 12, fill=c["line"], width=4, capstyle="round")
        self.create_line(8, 12, x, 12, fill=c["accent"], width=4, capstyle="round")
        self.create_oval(x - 7, 5, x + 7, 19, fill=c["text"], outline=c["accent"], width=2)

    def _press(self, e):
        if self.on_press:
            self.on_press()
        self._move(e)

    def _move(self, e):
        frac = min(1.0, max(0.0, (e.x - 8) / (self.w - 16)))
        self.value = self.lo + frac * (self.hi - self.lo)
        self.draw()
        self.command(self.value)


def _mix(a, b, t):
    """Blend two #rrggbb colours (t=0 gives a, t=1 gives b)."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


class Knob(tk.Canvas):
    """A round knob drawn in code. Drag up or down (or use the mouse wheel) to turn it; double-click to reset.

    `command(value)` is called while the value changes. `whole=True` makes the value snap to whole numbers.
    """

    SIZE = 64

    def __init__(self, parent, app, name, lo, hi, value, command, fmt="{:.0f}", default=None, whole=False, color=None, on_press=None, show=None):
        super().__init__(parent, width=self.SIZE + 16, height=self.SIZE + 44, bg=parent["bg"], highlightthickness=0, cursor="sb_v_double_arrow")
        self.app, self.name, self.lo, self.hi, self.fmt, self.command = app, name, lo, hi, fmt, command
        self.whole, self.color, self.on_press, self.show = whole, color, on_press, show
        self.default = value if default is None else default
        self.value = min(hi, max(lo, value))
        self._y0 = self._v0 = 0
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<Double-Button-1>", self._reset)
        self.bind("<MouseWheel>", lambda e: self._nudge(1 if e.delta > 0 else -1))
        self.bind("<Button-4>", lambda e: self._nudge(1))
        self.bind("<Button-5>", lambda e: self._nudge(-1))
        self.draw()

    def set(self, value, call=False):
        v = min(self.hi, max(self.lo, value))
        self.value = round(v) if self.whole else v
        self.draw()
        if call:
            self.command(self.value)

    def get(self):
        return self.value

    def draw(self):
        c = self.app.c
        col = self.color or c["accent"]
        self.delete("all")
        s, pad = self.SIZE, 8
        cx, cy, r = pad + s / 2, 6 + s / 2, s / 2 - 4
        frac = 0 if self.hi == self.lo else (self.value - self.lo) / (self.hi - self.lo)
        self.create_oval(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3, fill=c["card2"], outline="")
        self.create_arc(cx - r, cy - r, cx + r, cy + r, start=225, extent=-270, style="arc", outline=c["line"], width=5)
        if frac > 0.004:
            self.create_arc(cx - r, cy - r, cx + r, cy + r, start=225, extent=-270 * frac, style="arc", outline=col, width=5)
        ri = r - 10
        self.create_oval(cx - ri, cy - ri, cx + ri, cy + ri, fill=_mix(c["card2"], c["text"], 0.12), outline=_mix(c["card2"], c["text"], 0.3))
        import math
        ang = math.radians(225 - 270 * frac)
        self.create_line(cx + math.cos(ang) * ri * 0.3, cy - math.sin(ang) * ri * 0.3, cx + math.cos(ang) * (ri - 2), cy - math.sin(ang) * (ri - 2),
                         fill=c["text"], width=3, capstyle="round")
        self.create_text(cx, 6 + s + 10, text=self.show(self.value) if self.show else self.fmt.format(self.value), font=self.app.f_small, fill=c["text"])
        self.create_text(cx, 6 + s + 27, text=self.name, font=self.app.f_small, fill=c["muted"])

    def _press(self, e):
        if self.on_press:
            self.on_press()
        self._y0, self._v0 = e.y, self.value

    def _drag(self, e):
        span = self.hi - self.lo
        self.set(self._v0 + (self._y0 - e.y) / 160.0 * span, call=True)

    def _nudge(self, direction):
        if self.on_press:
            self.on_press()
        step = 1 if self.whole else (self.hi - self.lo) / 50
        self.set(self.value + direction * step, call=True)

    def _reset(self, e):
        if self.on_press:
            self.on_press()
        self.set(self.default, call=True)


class LevelMeter(tk.Canvas):
    """A little horizontal loudness bar made of segments (green, then yellow, then red)."""

    SEGMENTS = 10

    def __init__(self, parent, app, width=96, height=14):
        super().__init__(parent, width=width, height=height, bg=parent["bg"], highlightthickness=0)
        self.app, self.w, self.h, self.level = app, width, height, 0.0
        self.draw()

    def set(self, level):
        level = min(1.0, max(0.0, level))
        if abs(level - self.level) > 0.01 or level == 0:
            self.level = level
            self.draw()

    def draw(self):
        c = self.app.c
        self.delete("all")
        gap = 2
        seg = (self.w - gap * (self.SEGMENTS - 1)) / self.SEGMENTS
        lit = int(round(self.level * self.SEGMENTS))
        for i in range(self.SEGMENTS):
            x = i * (seg + gap)
            hot = i >= self.SEGMENTS - 2
            warm = i >= self.SEGMENTS - 5
            on = ("#ff5a5f" if hot else "#ffc145" if warm else "#35d6a0") if i < lit else c["entry"]
            self.create_rectangle(x, 1, x + seg, self.h - 1, fill=on, outline="")


class VFader(tk.Canvas):
    """A tall fader for the mixer: drag the cap (or click the groove) to set a level from 0 to 100."""

    def __init__(self, parent, app, value, command, height=170, color=None, on_press=None):
        super().__init__(parent, width=44, height=height, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        self.app, self.value, self.command, self.h, self.color, self.on_press = app, value, command, height, color, on_press
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<Double-Button-1>", lambda e: self.set(80, call=True))
        self.draw()

    def set(self, value, call=False):
        self.value = min(100, max(0, value))
        self.draw()
        if call:
            self.command(self.value)

    def draw(self):
        c, h = self.app.c, self.h
        self.delete("all")
        top, bottom = 10, h - 10
        y = bottom - (bottom - top) * self.value / 100
        for mark in (0, 20, 40, 60, 80, 100):                      # little ticks on the left
            ty = bottom - (bottom - top) * mark / 100
            self.create_line(6, ty, 11, ty, fill=c["line"])
        self.create_line(22, top, 22, bottom, fill=c["entry"], width=8, capstyle="round")
        self.create_line(22, top, 22, bottom, fill=c["line"], width=2, capstyle="round")
        self.create_line(22, y, 22, bottom, fill=self.color or c["accent"], width=4, capstyle="round")
        self.create_rectangle(8, y - 7, 36, y + 7, fill=c["card2"], outline=self.color or c["accent"], width=1)
        self.create_line(11, y, 33, y, fill=c["text"], width=2)

    def _press(self, e):
        if self.on_press:
            self.on_press()
        self._move(e)

    def _move(self, e):
        top, bottom = 10, self.h - 10
        self.value = min(100, max(0, 100 * (bottom - e.y) / (bottom - top)))
        self.draw()
        self.command(self.value)


class VMeter(tk.Canvas):
    """A tall level meter made of segments (green, then yellow, then red)."""

    SEGMENTS = 16

    def __init__(self, parent, app, height=170, width=10):
        super().__init__(parent, width=width, height=height, bg=parent["bg"], highlightthickness=0)
        self.app, self.w, self.h, self.level = app, width, height, 0.0
        self.draw()

    def set(self, level):
        level = min(1.0, max(0.0, level))
        if abs(level - self.level) > 0.02 or level == 0:
            self.level = level
            self.draw()

    def draw(self):
        c = self.app.c
        self.delete("all")
        gap = 2
        seg = (self.h - 20 - gap * (self.SEGMENTS - 1)) / self.SEGMENTS
        lit = int(round(self.level * self.SEGMENTS))
        for i in range(self.SEGMENTS):
            y = self.h - 10 - (i + 1) * seg - i * gap
            hot, warm = i >= self.SEGMENTS - 2, i >= self.SEGMENTS - 5
            on = ("#ff5a5f" if hot else "#ffc145" if warm else "#35d6a0") if i < lit else c["entry"]
            self.create_rectangle(0, y, self.w, y + seg, fill=on, outline="")
