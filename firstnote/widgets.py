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
