"""The 'License' card in Settings and the Activate-key window. Only shown once LICENSE_REQUIRED is on."""

import tkinter as tk
import webbrowser

from . import license as lic
from .gui import FlatButton


def add_card(app):
    """Add the License card to the settings page. Does nothing while the license system is off."""
    if not lic.LICENSE_REQUIRED:
        return
    card = app.card(app.main)
    app.label(card, "License", "body").pack(anchor="w")
    state = app.label(card, lic.status_text(), "small", wraplength=640)
    state.pack(anchor="w", pady=(2, 8))
    row = tk.Frame(card, bg=app.c["card"])
    row.pack(anchor="w")
    FlatButton(row, "Activate key...", lambda: activate_window(app, state), app, kind="secondary").pack(side="left")
    FlatButton(row, f"Buy (${lic.PRICE_USD})", lambda: buy(app), app, kind="secondary").pack(side="left", padx=8)


def buy(app):
    if lic.BUY_URL:
        webbrowser.open(lic.BUY_URL)          # opens only when the person clicks Buy
    else:
        app.set_status("The shop is not open yet. Purchase keys start at version 1.0.")


def gate(app):
    """With purchase keys on and no valid key saved, ask for one before anything else. True if the app may go on."""
    if lic.is_unlocked():
        return True
    activate_window(app, required=True)
    return lic.is_unlocked()


def activate_window(app, state_label=None, required=False):
    win = tk.Toplevel(app.root)
    win.title("Activate FirstNote Studio")
    win.configure(bg=app.c["card"])
    if required:
        win.transient(app.root)
        win.protocol("WM_DELETE_WINDOW", lambda: (win.destroy(), app.root.destroy()))   # closing = quit
        tk.Label(win, text=f"FirstNote Studio needs a license key (${lic.PRICE_USD}, one key for every version).\n"
                           "Paste the key from your email to start.", font=app.f_body, bg=app.c["card"], fg=app.c["text"]).pack(padx=16, pady=(16, 0))
    tk.Label(win, text="Paste your key from your receipt:", font=app.f_body, bg=app.c["card"], fg=app.c["text"]).pack(padx=16, pady=(16, 6))
    var = tk.StringVar()
    app.entry(win, var, width=56).pack(padx=16)
    msg = tk.Label(win, text="", font=app.f_small, bg=app.c["card"], fg=app.c["muted"])
    msg.pack(pady=8)

    def go():
        if lic.activate(var.get()):
            msg.configure(text="Activated. Thank you!")
            if required:
                win.after(600, win.destroy)
            if state_label is not None:
                state_label.configure(text=lic.status_text())
        else:
            msg.configure(text="That key isn't valid. Check it was copied completely.")

    row = tk.Frame(win, bg=app.c["card"])
    row.pack(pady=(0, 16))
    FlatButton(row, "Activate", go, app).pack(side="left")
    if required:
        FlatButton(row, f"Buy (${lic.PRICE_USD})", lambda: buy(app), app, kind="secondary").pack(side="left", padx=8)
        win.grab_set()
        app.root.wait_window(win)
