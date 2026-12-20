"""Web search: look your melody and its matches up on the engines you choose.

You pick one or more search engines (and which web browser opens them) the
first time you use the app. A search opens one tab per engine, so using
several gives wider coverage. You can add any other engine by giving its
search address with {q} where the search words go.

Two kinds of engine:
  - "text" engines search words, e.g. a matched song's name (Google, Bing...).
  - "melody" engines search by the tune's shape, written as a Parsons code
    (U = up, D = down, R = repeat), e.g. Musipedia. They use {contour}.

Nothing here runs a server or sends data anywhere except the searches you open.
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import webbrowser

# name -> (kind, address template)
ENGINES = {
    "Google": ("text", "https://www.google.com/search?q={q}"),
    "Bing": ("text", "https://www.bing.com/search?q={q}"),
    "DuckDuckGo": ("text", "https://duckduckgo.com/?q={q}"),
    "Brave Search": ("text", "https://search.brave.com/search?q={q}"),
    "Yahoo": ("text", "https://search.yahoo.com/search?p={q}"),
    "Startpage": ("text", "https://www.startpage.com/do/search?query={q}"),
    "Ecosia": ("text", "https://www.ecosia.org/search?q={q}"),
    "Yandex": ("text", "https://yandex.com/search/?text={q}"),
    "YouTube": ("text", "https://www.youtube.com/results?search_query={q}"),
    "WhoSampled (samples & covers)": ("text", "https://www.whosampled.com/search/?q={q}"),
    "Musipedia (melody shape)": ("melody", "https://www.musipedia.org/contour/{contour}"),
}

DEFAULT_ENGINES = ["Google", "Musipedia (melody shape)"]

# Browsers people can choose. "System default" uses whatever the computer normally opens.
BROWSERS = {
    "System default": {},
    "Google Chrome": {"mac": "Google Chrome", "win": "chrome", "linux": ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]},
    "Safari": {"mac": "Safari"},
    "Firefox": {"mac": "Firefox", "win": "firefox", "linux": ["firefox"]},
    "Microsoft Edge": {"mac": "Microsoft Edge", "win": "msedge", "linux": ["microsoft-edge", "microsoft-edge-stable"]},
    "Opera": {"mac": "Opera", "win": "opera", "linux": ["opera"]},
    "Brave": {"mac": "Brave Browser", "win": "brave", "linux": ["brave-browser", "brave"]},
    "Vivaldi": {"mac": "Vivaldi", "win": "vivaldi", "linux": ["vivaldi", "vivaldi-stable"]},
}


def platform_key():
    if sys.platform == "darwin":
        return "mac"
    return "win" if os.name == "nt" else "linux"


def browsers_for_this_computer():
    key = platform_key()
    return [name for name, cmds in BROWSERS.items() if not cmds or key in cmds]


# ----- settings -----

def settings_path():
    from .library import data_dir
    return os.path.join(data_dir(), "search_settings.json")


def load_settings(path=None):
    """Return the saved settings, or None if the user hasn't chosen yet."""
    path = path or settings_path()
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        return None
    s.setdefault("engines", list(DEFAULT_ENGINES))
    s.setdefault("custom", {})
    s.setdefault("browser", "System default")
    return s


def save_settings(settings, path=None):
    path = path or settings_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def all_engines(settings):
    engines = dict(ENGINES)
    for name, template in (settings or {}).get("custom", {}).items():
        engines[name] = ("melody" if "{contour}" in template else "text", template)
    return engines


def add_custom_engine(settings, name, template):
    """Add an engine by its search address, e.g. https://example.com/search?q={q}"""
    name, template = name.strip(), template.strip()
    if not name:
        raise ValueError("Give the search engine a name.")
    if not template.startswith(("https://", "http://")):
        raise ValueError("The address must start with https://")
    if "{q}" not in template and "{contour}" not in template:
        raise ValueError("Put {q} in the address where the search words go (or {contour} for a melody search).")
    settings.setdefault("custom", {})[name] = template
    if name not in settings.setdefault("engines", []):
        settings["engines"].append(name)
    return settings


# ----- searching -----

def build_urls(settings, query="", contour=""):
    """One address per chosen engine that can use what we have."""
    engines = all_engines(settings)
    urls = []
    for name in settings.get("engines", []):
        if name not in engines:
            continue
        kind, template = engines[name]
        if kind == "melody":
            if contour and len(contour) >= 4:
                urls.append((name, template.replace("{contour}", urllib.parse.quote(contour[:24]))))
        elif query.strip():
            urls.append((name, template.replace("{q}", urllib.parse.quote_plus(query.strip()))))
    return urls


def browser_command(browser, url, key=None):
    """The command that opens url in the chosen browser, or None for the system default."""
    key = key or platform_key()
    target = BROWSERS.get(browser, {}).get(key)
    if not target:
        return None
    if key == "mac":
        return ["open", "-a", target, url]
    if key == "win":
        return ["cmd", "/c", "start", "", target, url]
    for exe in target:  # Linux: first one that is installed
        if shutil.which(exe):
            return [exe, url]
    return None


def open_url(url, browser="System default"):
    cmd = browser_command(browser, url)
    if cmd:
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass  # browser missing: fall back to the default one
    webbrowser.open(url)


def search(settings, query="", contour=""):
    """Open the search on every chosen engine. Returns the addresses opened."""
    urls = build_urls(settings, query, contour)
    for _, url in urls:
        open_url(url, settings.get("browser", "System default"))
    return urls
