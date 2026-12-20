"""The app window. Uses Tkinter, which ships with Python on Mac, Windows and Linux.

Slow work (listening, indexing, downloading) runs in a background thread so
the window stays responsive; results are passed back with `self.after`.
"""

import os
import queue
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
        self._ui_queue = queue.Queue()
        root.title(f"GonabMusik {__version__}")
        root.geometry("820x560")

        bar = ttk.Frame(root, padding=8)
        bar.pack(fill="x")
        self.check_btn = ttk.Button(bar, text="Check a beat or melody...", command=self.pick_and_check)
        self.check_btn.pack(side="left")
        ttk.Button(bar, text="Add song folder...", command=self.add_folder).pack(side="left", padx=6)
        ttk.Button(bar, text="Download free song library", command=self.download).pack(side="left")
        ttk.Button(bar, text="Self-check", command=self.selfcheck).pack(side="right")
        ttk.Button(bar, text="Check for updates", command=self.check_updates).pack(side="right", padx=6)

        # Web search row: type words (a matched song's name is filled in for you)
        # and search them on every engine you picked. Your melody's shape goes to melody engines.
        web = ttk.Frame(root, padding=(8, 0, 8, 8))
        web.pack(fill="x")
        ttk.Label(web, text="Search the web for:").pack(side="left")
        self.query = tk.StringVar()
        ttk.Entry(web, textvariable=self.query).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(web, text="Search", command=self.web_search).pack(side="left")
        ttk.Button(web, text="Search engines...", command=self.search_settings).pack(side="left", padx=6)
        self.contour = ""

        self.text = tk.Text(root, wrap="word", font=("Courier", 12), padx=10, pady=10)
        self.text.pack(fill="both", expand=True)
        self.status = ttk.Label(root, padding=6)
        self.status.pack(fill="x")
        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x")
        from . import settings
        self.auto_update = tk.BooleanVar(value=settings.load()["check_updates_on_start"])
        ttk.Checkbutton(root, text="Check for updates when the app starts (uses the internet)",
                        variable=self.auto_update, command=self.toggle_auto_update).pack(anchor="w", padx=8, pady=4)

        self.show(self.welcome())
        self._drain_ui_queue()
        self.background(self._startup)

    # ----- helpers -----

    def ui(self, fn):
        """Run fn on the window's own thread. Background work must use this:
        Tk crashes if another thread touches the window directly."""
        self._ui_queue.put(fn)

    def _drain_ui_queue(self):
        while True:
            try:
                fn = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            fn()
        self.root.after(50, self._drain_ui_queue)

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
        msg.append("")
        msg.append("Privacy: your music is analysed on this computer and is never uploaded anywhere.")
        msg.append("The app only goes online when you click Download, Search, or Check for updates.")
        return "\n".join(msg)

    def show(self, text):
        self.text.delete("1.0", "end")
        self.text.insert("end", text)

    def set_status(self, text):
        self.ui(lambda: self.status.config(text=text))

    def set_progress(self, done, total):
        def upd():
            self.progress.config(maximum=max(total, 1), value=done)
        self.ui(upd)

    def background(self, fn, *args):
        def wrapper():
            try:
                fn(*args)
            except Exception as e:
                msg = str(e)
                self.ui(lambda: messagebox.showerror("GonabMusik", msg))
                self.set_status("")
        threading.Thread(target=wrapper, daemon=True).start()

    # ----- actions -----

    def _startup(self):
        from .selfcheck import run
        problems = [m for ok, m in run(self.lib_path) if not ok]
        if problems:
            self.set_status("Self-check: " + "; ".join(problems))
        from . import settings
        if settings.load()["check_updates_on_start"]:  # off unless the user turned it on
            self._check_updates(quiet=True)

    def check_updates(self):
        self.background(self._check_updates, False)

    def _check_updates(self, quiet):
        from .updater import check
        try:
            found = check()
        except Exception as e:
            if not quiet:
                self.ui(lambda: messagebox.showinfo("Updates", f"Couldn't reach GitHub to check: {e}"))
            return
        if found:
            version, url = found
            def ask():
                if messagebox.askyesno("Update available", f"Version {version} is out. Download it now?"):
                    webbrowser.open(url)
            self.ui(ask)
        elif not quiet:
            self.ui(lambda: messagebox.showinfo("Updates", f"You have the latest version ({__version__})."))

    def toggle_auto_update(self):
        from . import settings
        values = settings.load()
        values["check_updates_on_start"] = self.auto_update.get()
        settings.save(values)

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
            self.ui(lambda: self.check_btn.config(state="normal"))
        from .notes import parsons
        self.contour = parsons(r["notes"])
        melody_hits = [h for h in r["hits"] if h.kind == "melody"]
        suggestion = melody_hits[0].title if melody_hits else ""
        report = format_report(r)
        self.ui(lambda: (self.show(report), self.query.set(suggestion)))
        self.set_status("Done.")

    def web_search(self):
        from . import websearch
        settings = websearch.load_settings()
        if settings is None:  # first time: let the user choose
            self.search_settings(then_search=True)
            return
        opened = websearch.search(settings, self.query.get(), self.contour)
        if opened:
            self.set_status("Searching on " + ", ".join(name for name, _ in opened))
        else:
            messagebox.showinfo("Search", "Type something to search for, or check a melody first.")

    def search_settings(self, then_search=False):
        SearchSettings(self.root, on_save=self.web_search if then_search else None)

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
        self.ui(lambda: self.show(self.welcome()))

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
        self.ui(lambda: self.show(self.welcome()))

    def selfcheck(self):
        from .selfcheck import run
        lines = [("OK    " if ok else "FIXED/NOTE  ") + m for ok, m in run(self.lib_path)]
        self.show("Self-check\n\n" + "\n".join(lines))


class SearchSettings:
    """Pick search engines (one or several), the browser, and add your own engines."""

    def __init__(self, parent, on_save=None):
        from . import websearch
        self.ws = websearch
        self.on_save = on_save
        self.settings = websearch.load_settings() or {"engines": list(websearch.DEFAULT_ENGINES),
                                                      "custom": {}, "browser": "System default"}
        self.win = tk.Toplevel(parent)
        self.win.title("Search engines")
        self.win.transient(parent)
        body = ttk.Frame(self.win, padding=14)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Search with (pick one or more; more engines find more):").pack(anchor="w")
        self.box = ttk.Frame(body)
        self.box.pack(fill="x", pady=(4, 10))
        self.vars = {}
        self._fill_engines()

        ttk.Label(body, text="Open results in:").pack(anchor="w")
        self.browser = tk.StringVar(value=self.settings.get("browser", "System default"))
        ttk.Combobox(body, textvariable=self.browser, state="readonly",
                     values=websearch.browsers_for_this_computer()).pack(anchor="w", pady=(4, 10))

        ttk.Label(body, text="Add your own engine (put {q} where the search words go):").pack(anchor="w")
        row = ttk.Frame(body)
        row.pack(fill="x", pady=4)
        self.new_name, self.new_url = tk.StringVar(), tk.StringVar(value="https://")
        ttk.Entry(row, textvariable=self.new_name, width=16).pack(side="left")
        ttk.Entry(row, textvariable=self.new_url, width=44).pack(side="left", padx=6)
        ttk.Button(row, text="Add", command=self._add).pack(side="left")

        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Save", command=self._save).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.win.destroy).pack(side="right", padx=6)

    def _fill_engines(self):
        for w in self.box.winfo_children():
            w.destroy()
        chosen = set(self.settings.get("engines", []))
        for k, name in enumerate(self.ws.all_engines(self.settings)):
            var = self.vars.get(name) or tk.BooleanVar(value=name in chosen)
            self.vars[name] = var
            ttk.Checkbutton(self.box, text=name, variable=var).grid(row=k // 2, column=k % 2, sticky="w", padx=(0, 16))

    def _add(self):
        try:
            self.ws.add_custom_engine(self.settings, self.new_name.get(), self.new_url.get())
        except ValueError as e:
            messagebox.showerror("Add engine", str(e), parent=self.win)
            return
        self.vars[self.new_name.get().strip()] = tk.BooleanVar(value=True)
        self.new_name.set("")
        self.new_url.set("https://")
        self._fill_engines()

    def _save(self):
        engines = [name for name, var in self.vars.items() if var.get()]
        if not engines:
            messagebox.showerror("Search engines", "Pick at least one search engine.", parent=self.win)
            return
        self.settings["engines"] = engines
        self.settings["browser"] = self.browser.get()
        self.ws.save_settings(self.settings)
        self.win.destroy()
        if self.on_save:
            self.on_save()


def run():
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0
