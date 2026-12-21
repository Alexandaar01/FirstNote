import json

import numpy as np
import pytest

from firstnote import presets, rack, studio


def items():
    return presets.factory()


def test_factory_has_hundreds_of_presets_of_every_kind():
    f = items()
    kinds = {p["kind"] for p in f}
    assert kinds == set(presets.KINDS)
    assert len(f) >= 590
    ids = [p["id"] for p in f]
    assert len(ids) == len(set(ids))
    for p in f:
        assert p["name"] and p["tags"] and not p["mine"]


def test_every_chain_setup_and_master_preset_is_valid_and_renders_clean():
    y = np.sin(np.arange(22050 * 2) * 0.05).astype(np.float32) * 0.5
    for p in items():
        if p["kind"] in ("chain", "master"):
            r = p["data"]["rack"]
            assert 1 <= len(r) <= rack.MAX_SLOTS and r == rack.clean_rack(r), p["name"]
            out = rack.apply(y, r, 0.15)
            assert np.isfinite(out).all() and np.abs(out).max() < 12, p["name"]
        if p["kind"] == "setup":
            from firstnote import instruments
            assert instruments.valid(p["data"]["sound"]) and p["data"]["rack"], p["name"]


def test_search_matches_words_in_names_tags_and_kinds():
    f = items()
    assert presets.search(f, "vocal pop")[0]["name"].startswith("Vocal")
    assert all("guitar" in (p["name"].lower() + " ".join(p["tags"])) for p in presets.search(f, "guitar"))
    assert presets.search(f, "", "kit") and all(p["kind"] == "kit" for p in presets.search(f, "", "kit"))
    assert presets.search(f, "zzzz nothing") == []
    assert len(presets.search(f, "")) == len(f)
    assert presets.search(f, "master")[0]["kind"] in ("master", "chain", "sound", "setup", "effect")
    assert "vocal" in presets.all_tags(f) and "lo-fi" in presets.all_tags(f)


def test_favourites_rise_to_the_top_and_can_be_filtered():
    f = items()
    chosen = presets.search(f, "", "chain")[5]
    favs = [chosen["id"]]
    assert presets.search(f, "", "chain", favs)[0]["id"] == chosen["id"]
    assert [p["id"] for p in presets.search(f, "", None, favs, only_favorites=True)] == favs


def test_using_each_kind_of_preset_changes_the_right_thing():
    p = studio.new_project()
    melody, drums = p.tracks[0], p.tracks[1]
    f = items()
    pick = lambda kind, text="": presets.search(f, text, kind)[0]           # noqa: E731
    presets.apply(pick("sound", "ukulele"), p, melody)
    assert melody.sound.startswith("ukulele")
    presets.apply(pick("setup", "808"), p, melody)
    assert melody.sound.startswith("sub_bass") and melody.tune["octave"] == -1 and melody.rack
    presets.apply(pick("chain", "vocal"), p, melody)
    assert melody.rack[0]["type"] == "gate" or melody.rack
    n = len(melody.rack)
    presets.apply(pick("effect", "eq"), p, melody)
    assert len(melody.rack) == n + 1
    presets.apply(pick("master"), p, melody)
    assert p.master
    presets.apply(pick("beat", "backbeat"), p, drums)
    assert drums.pattern["snare"][4]
    presets.apply(pick("kit", "808"), p, drums)
    assert drums.kit == "808"


def test_presets_that_do_not_fit_say_so_in_plain_words():
    p = studio.new_project()
    f = items()
    with pytest.raises(ValueError):
        presets.apply(presets.search(f, "", "beat")[0], p, p.tracks[0])           # a beat on a melody track
    with pytest.raises(ValueError):
        presets.apply(presets.search(f, "", "sound")[0], p, p.tracks[1])          # a sound on the drums
    p.tracks[0].rack = [rack.new_effect("gain")] * rack.MAX_SLOTS
    with pytest.raises(ValueError):
        presets.apply(presets.search(f, "", "effect")[0], p, p.tracks[0])
    with pytest.raises(ValueError):
        presets.apply(presets.search(f, "", "chain")[0], p, None)


def test_applying_a_preset_copies_it_so_the_factory_list_is_never_changed():
    p = studio.new_project()
    chain = presets.search(items(), "", "chain")[0]
    presets.apply(chain, p, p.tracks[0])
    p.tracks[0].rack[0]["p"].clear()
    assert presets.search(items(), "", "chain")[0]["data"]["rack"][0]["p"]


def test_your_own_presets_and_favourites_are_kept_in_a_file(tmp_path):
    path = str(tmp_path / "presets.json")
    store = presets.load_store(path)
    assert store == {"favorites": [], "mine": []}
    p = studio.new_project()
    t = p.tracks[0]
    t.sound, t.tune, t.rack = "cello/Warm", {"octave": 1}, [rack.new_effect("chorus")]
    p.master = [rack.new_effect("limiter")]
    presets.add_mine(store, "setup", "My cello", t, p)
    presets.add_mine(store, "chain", "My chorus", t, p)
    presets.add_mine(store, "master", "My master", t, p)
    presets.add_mine(store, "chain", "My chorus", t, p)                           # same name: replaced, not doubled
    presets.toggle_favorite(store, "mine:chain:My chorus")
    presets.save_store(store, path)
    again = presets.load_store(path)
    assert [x["name"] for x in again["mine"]] == ["My cello", "My master", "My chorus"] and again["favorites"] == ["mine:chain:My chorus"]
    assert all(x["mine"] and "mine" in x["tags"] for x in again["mine"])
    q = studio.new_project()
    presets.apply(again["mine"][0], q, q.tracks[0])
    assert q.tracks[0].sound == "cello/Warm" and q.tracks[0].tune["octave"] == 1 and q.tracks[0].rack[0]["type"] == "chorus"
    assert presets.everything(again)[0]["mine"]
    presets.remove_mine(again, "mine:chain:My chorus")
    assert not any(x["name"] == "My chorus" for x in again["mine"]) and again["favorites"] == []
    with pytest.raises(ValueError):
        presets.add_mine(again, "chain", "   ", t, p)


def test_a_damaged_presets_file_is_ignored(tmp_path):
    path = tmp_path / "presets.json"
    path.write_text("{not json")
    assert presets.load_store(str(path)) == {"favorites": [], "mine": []}
    path.write_text(json.dumps({"favorites": [1, "ok"], "mine": [{"kind": "chain", "name": "x", "data": {"rack": [{"type": "nope"}, {"type": "eq"}]}}, "junk", {"kind": "zzz"}]}))
    s = presets.load_store(str(path))
    assert s["favorites"] == ["ok"] and len(s["mine"]) == 1 and len(s["mine"][0]["data"]["rack"]) == 1
