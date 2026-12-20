"""The app window. Uses Tkinter, which ships with Python on Mac, Windows and Linux.

Slow work (listening, indexing, downloading) runs in a background thread so
the window stays responsive; results are passed back with `self.after`.
"""

import os
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import __version__


class App:
    def __init__(self, root):
        from .library import Library
        self.root = root
        self.lib_path = Library().path
        self.musipedia = None
        root.title(f"GonabMusik {__version__}")
        root.geometry("820x560")

        bar = ttk.Frame(root, padding=8)
        bar.pack(fill="x")
        self.check_btn = ttk.Button(bar, text="Check a beat or melody...", command=self.pick_and_check)
        self.check_btn.pack(side="left")
        ttk.Button(bar, text="Add song folder...", command=self.add_folder).pack(side="left", padx=6)
        ttk.Button(bar, text="Download free song library", command=self.download).pack(side="left")
        self.web_btn = ttk.Button(bar, text="Search Musipedia", command=self.open_musipedia, state="disabled")
        self.web_btn.pack(side="left", padx=6)
        ttk.Button(bar, text="Self-check", command=self.selfcheck).pack(side="right")

        self.text = tk.Text(root, wrap="word", font=("Courier", 12), padx=10, pady=10)
        self.text.pack(fill="both", expand=True)
        self.status = ttk.Label(root, padding=6)
        self.status.pack(fill="x")
        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x")

        self.show(self.welcome())
        self.background(self._startup)

    # ----- helpers -----

    def welcome(self):
        from .library import Library
        lib = Library(self.lib_path)
        n, mb = lib.count(), lib.size_mb()
        lib.close()
        msg = [f"Welcome to GonabMusik. Your library has {n} songs ({mb:.1f} MB on disk).", ""]
        if n == 0:
            msg.append("Start by clicking 'Download free song library' (about 17,000 popular songs)")
            msg.append("or 'Add song folder...' to add your own MIDI or audio files.")
        msg.append("")
        msg.append("Then click 'Check a beat or melody...' and pick your file (WAV, MP3, MIDI...).")
        return "\n".join(msg)

    def show(self, text):
        self.text.delete("1.0", "end")
        self.text.insert("end", text)

    def set_status(self, text):
        self.root.after(0, lambda: self.status.config(text=text))

    def set_progress(self, done, total):
        def upd():
            self.progress.config(maximum=max(total, 1), value=done)
        self.root.after(0, upd)

    def background(self, fn, *args):
        def wrapper():
            try:
                fn(*args)
            except Exception as e:
                msg = str(e)
                self.root.after(0, lambda: messagebox.showerror("GonabMusik", msg))
                self.set_status("")
        threading.Thread(target=wrapper, daemon=True).start()

    # ----- actions -----

    def _startup(self):
        from .selfcheck import run
        problems = [m for ok, m in run(self.lib_path) if not ok]
        if problems:
            self.set_status("Self-check: " + "; ".join(problems))
        try:
            from .updater import check
            found = check()
        except Exception:
            return  # offline is fine
        if found:
            version, url = found
            def ask():
                if messagebox.askyesno("Update available", f"Version {version} is out. Download it now?"):
                    webbrowser.open(url)
            self.root.after(0, ask)

    def pick_and_check(self):
        path = filedialog.askopenfilename(title="Pick your beat or melody")
        if path:
            self.check_btn.config(state="disabled")
            self.set_status(f"Listening to {os.path.basename(path)}...")
            self.background(self._check, path)

    def _check(self, path):
        from .checker import check, format_report
        from .library import Library
        lib = Library(self.lib_path)
        try:
            r = check(path, lib)
        finally:
            lib.close()
            self.root.after(0, lambda: self.check_btn.config(state="normal"))
        self.musipedia = r["musipedia"]
        report = format_report(r)
        self.root.after(0, lambda: (self.show(report),
                                    self.web_btn.config(state="normal" if self.musipedia else "disabled")))
        self.set_status("Done.")

    def open_musipedia(self):
        if self.musipedia:
            webbrowser.open(self.musipedia)

    def add_folder(self):
        folder = filedialog.askdirectory(title="Pick a folder of songs")
        if folder:
            self.background(self._index, folder)

    def _index(self, folder):
        from .library import Library
        lib = Library(self.lib_path)
        def prog(done, total, f):
            self.set_progress(done, total)
            self.set_status(f"Adding {done}/{total}: {os.path.basename(f)}")
        added, failed = lib.add_folder(folder, progress=prog)
        lib.compact()
        lib.close()
        self.set_status(f"Added {added} files" + (f", {len(failed)} could not be read." if failed else "."))
        self.root.after(0, lambda: self.show(self.welcome()))

    def download(self):
        if not messagebox.askyesno("Download song library",
                                   "Download the free Lakh MIDI song set (about 17,000 songs) and add it to your library? "
                                   "The download is deleted afterwards; only small fingerprints are kept. "
                                   "It is shared under CC-BY 4.0 by Colin Raffel."):
            return
        self.background(self._download)

    def _download(self):
        from .library import OPEN_LIBRARY_URL, Library
        from .online import download_open_library
        lib = Library(self.lib_path)
        def prog(done, total):
            self.set_progress(done, total)
            self.set_status(f"Downloading... {done >> 20} MB")
        def iprog(k, _total, name):
            self.set_status(f"Adding song {k}: {os.path.basename(name)}")
        try:
            added, _ = download_open_library(lib, OPEN_LIBRARY_URL, prog, iprog)
            self.set_status(f"Added {added} songs. Library uses {lib.size_mb():.0f} MB; the download was deleted.")
        finally:
            lib.close()
        self.root.after(0, lambda: self.show(self.welcome()))

    def selfcheck(self):
        from .selfcheck import run
        lines = [("OK    " if ok else "FIXED/NOTE  ") + m for ok, m in run(self.lib_path)]
        self.show("Self-check\n\n" + "\n".join(lines))


def run():
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0
