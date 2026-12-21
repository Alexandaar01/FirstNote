"""The Preset menu: one list of every preset FirstNote Studio has, with search, tags, favourites and your own presets.

A preset is a small dict:  {"id", "kind", "name", "tags", "data", "mine"}.  Kinds:
  sound   an instrument preset (a track's sound)
  setup   a whole track: sound + tuning + effects rack
  chain   an effects rack for a track
  master  an effects rack for the whole song
  effect  one effect with its knobs (added to the track's rack)
  beat    a drum pattern
  kit     a drum kit
Everything factory-made here is original. Your own presets and favourites are kept in presets.json in the data folder.
"""

import functools
import json
import os

from . import drums, effects, instruments, presets_data, rack, studio

KINDS = {"sound": "Sounds", "setup": "Track setups", "chain": "Effect chains", "master": "Master chains",
         "effect": "Single effects", "beat": "Beats", "kit": "Drum kits"}
MAX_USER = 400


def _words(text):
    return [w for w in "".join(ch.lower() if ch.isalnum() else " " for ch in text).split() if w]


@functools.lru_cache(maxsize=1)
def factory():
    """Every preset that comes with the app (about 600)."""
    out = []
    for key, v in instruments.INSTRUMENTS.items():
        for pname in v["presets"]:
            sound = key if pname == "Default" else f"{key}/{pname}"
            label = v["name"] if pname == "Default" else f"{v['name']} - {pname}"
            out.append(dict(id=f"sound:{sound}", kind="sound", name=label, tags=[v["cat"].lower()] + _words(v["name"]) + _words(pname if pname != "Default" else ""),
                            data={"sound": sound}, mine=False))
    for name, (tags, chain) in presets_data.CHAINS.items():
        out.append(dict(id=f"chain:{name}", kind="chain", name=name, tags=tags, data={"rack": chain}, mine=False))
    for name, (tags, sound, tune, chain) in presets_data.SETUPS.items():
        out.append(dict(id=f"setup:{name}", kind="setup", name=name, tags=tags, data={"sound": sound, "tune": tune, "rack": presets_data.CHAINS[chain][1]}, mine=False))
    for name, (tags, chain) in presets_data.MASTER.items():
        out.append(dict(id=f"master:{name}", kind="master", name=name, tags=tags, data={"rack": chain}, mine=False))
    for etype, e in rack.EFFECTS.items():
        for pname in e["presets"]:
            if pname == "Default":
                continue
            out.append(dict(id=f"effect:{etype}/{pname}", kind="effect", name=f"{e['name']} - {pname}", tags=[e["group"].lower(), etype] + _words(pname),
                            data={"effect": rack.new_effect(etype, pname)}, mine=False))
    for name in studio.DRUM_PRESETS:
        out.append(dict(id=f"beat:{name}", kind="beat", name=name, tags=["drums", "beat", "pattern"] + _words(name), data={"beat": name}, mine=False))
    for kit in drums.KIT_NAMES:
        out.append(dict(id=f"kit:{kit}", kind="kit", name=f"{kit} kit", tags=["drums", "kit"] + _words(kit), data={"kit": kit}, mine=False))
    return out


# ---------------------------------------------------------------- your presets and favourites

def store_path():
    from .library import data_dir
    return os.path.join(data_dir(), "presets.json")


def load_store(path=None):
    """{"favorites": [ids], "mine": [presets]}. A missing or damaged file gives an empty store."""
    try:
        with open(path or store_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    favs = [str(x) for x in data.get("favorites", []) if isinstance(x, str)] if isinstance(data, dict) else []
    mine = []
    for p in (data.get("mine", []) if isinstance(data, dict) else [])[:MAX_USER]:
        item = _clean_user(p)
        if item:
            mine.append(item)
    return {"favorites": favs, "mine": mine}


def _clean_user(p):
    if not isinstance(p, dict) or p.get("kind") not in ("setup", "chain", "master", "sound") or not str(p.get("name", "")).strip():
        return None
    d = p.get("data") if isinstance(p.get("data"), dict) else {}
    data = {}
    if "sound" in d and instruments.valid(d["sound"]):
        data["sound"] = d["sound"]
    if "tune" in d and p["kind"] == "setup":
        data["tune"] = effects.clean_tune(d["tune"])
    if "rack" in d:
        data["rack"] = rack.clean_rack(d["rack"])
    name = str(p["name"]).strip()[:40]
    tags = [str(t)[:20] for t in p.get("tags", []) if isinstance(t, str)][:8] if isinstance(p.get("tags"), list) else []
    return dict(id=f"mine:{p['kind']}:{name}", kind=p["kind"], name=name, tags=tags + ["mine"], data=data, mine=True)


def save_store(store, path=None):
    path = path or store_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc = {"favorites": store["favorites"], "mine": [{"kind": p["kind"], "name": p["name"], "tags": [t for t in p["tags"] if t != "mine"], "data": p["data"]} for p in store["mine"]]}
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    os.replace(path + ".tmp", path)


def everything(store=None):
    store = store if store is not None else load_store()
    return store["mine"] + factory()


def toggle_favorite(store, preset_id):
    if preset_id in store["favorites"]:
        store["favorites"].remove(preset_id)
    else:
        store["favorites"].append(preset_id)
    return preset_id in store["favorites"]


def add_mine(store, kind, name, track=None, project=None):
    """Save the current track (or the song's master rack) as your own preset. Same name and kind replaces the old one."""
    if kind == "master":
        data = {"rack": rack.clean_rack(project.master)}
    elif kind == "chain":
        data = {"rack": rack.clean_rack(track.rack)}
    elif kind == "sound":
        data = {"sound": track.sound}
    elif kind == "setup":
        data = {"sound": track.sound, "tune": effects.clean_tune(track.tune), "rack": rack.clean_rack(track.rack)}
    else:
        raise ValueError("can't save that kind of preset")
    item = _clean_user(dict(kind=kind, name=name, tags=[], data=data))
    if item is None:
        raise ValueError("give the preset a name")
    store["mine"] = [p for p in store["mine"] if p["id"] != item["id"]] + [item]
    del store["mine"][:-MAX_USER]
    return item


def remove_mine(store, preset_id):
    store["mine"] = [p for p in store["mine"] if p["id"] != preset_id]
    if preset_id in store["favorites"]:
        store["favorites"].remove(preset_id)


# ---------------------------------------------------------------- finding and using presets

def search(items, text="", kind=None, favorites=None, only_favorites=False):
    """Presets whose name, tags or kind contain every word typed. Favourites float to the top."""
    words = _words(text)
    favs = set(favorites or [])
    found = []
    for p in items:
        if kind and p["kind"] != kind:
            continue
        if only_favorites and p["id"] not in favs:
            continue
        hay = " ".join([p["name"].lower(), " ".join(p["tags"]), KINDS[p["kind"]].lower()])
        if all(w in hay for w in words):
            found.append(p)
    return sorted(found, key=lambda p: (p["id"] not in favs,))


def all_tags(items):
    seen = {}
    for p in items:
        for t in p["tags"]:
            seen[t] = seen.get(t, 0) + 1
    return [t for t, _n in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))]


def apply(preset, project, track):
    """Put a preset onto a track (or the song). Returns a short plain sentence that says what changed."""
    kind, d = preset["kind"], preset["data"]
    if kind == "master":
        project.master = rack.clean_rack(d.get("rack"))
        return f"Master effects: {preset['name']}."
    if track is None:
        raise ValueError("pick a track first")
    if kind == "sound":
        if track.kind != "melody":
            raise ValueError("sounds go on melody tracks")
        track.sound = d["sound"] if instruments.valid(d.get("sound")) else track.sound
        return f"{track.name} now plays {instruments.label(track.sound)}."
    if kind == "setup":
        if track.kind != "melody":
            raise ValueError("track setups go on melody tracks")
        if instruments.valid(d.get("sound")):
            track.sound = d["sound"]
        track.tune = effects.clean_tune(d.get("tune", {})) if d.get("tune") else {}
        track.rack = rack.clean_rack(d.get("rack"))
        return f"{track.name} is set up as \"{preset['name']}\"."
    if kind == "chain":
        track.rack = studio.copy_rack(rack.clean_rack(d.get("rack")))
        return f"{track.name} effects: {preset['name']}."
    if kind == "effect":
        e = rack.clean_effect(d.get("effect"))
        if e is None:
            raise ValueError("that effect isn't available")
        if len(track.rack) >= rack.MAX_SLOTS:
            raise ValueError(f"a rack holds up to {rack.MAX_SLOTS} effects")
        track.rack = rack.clean_rack(track.rack) + [e]
        return f"Added {rack.EFFECTS[e['type']]['name']} to {track.name}."
    if kind == "beat":
        if track.kind != "drums":
            raise ValueError("beats go on the drums track")
        studio.apply_drum_preset(track, d["beat"], project.steps)
        return f"Beat: {preset['name']}."
    if kind == "kit":
        if track.kind != "drums":
            raise ValueError("kits go on the drums track")
        track.kit = d["kit"] if d.get("kit") in drums.KITS else track.kit
        return f"{track.name} uses the {track.kit} kit."
    raise ValueError("unknown preset")
