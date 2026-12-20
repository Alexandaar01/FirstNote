import pytest

from gonabmusik import websearch as ws


def settings(engines, browser="System default", custom=None):
    return {"engines": engines, "browser": browser, "custom": custom or {}}


def test_first_launch_has_no_choice_yet(tmp_path):
    assert ws.load_settings(str(tmp_path / "none.json")) is None


def test_settings_are_saved_and_loaded(tmp_path):
    path = str(tmp_path / "s.json")
    ws.save_settings(settings(["Bing", "DuckDuckGo"], "Firefox"), path)
    s = ws.load_settings(path)
    assert s["engines"] == ["Bing", "DuckDuckGo"] and s["browser"] == "Firefox"


def test_several_engines_give_one_search_each():
    urls = ws.build_urls(settings(["Google", "Bing", "WhoSampled (samples & covers)"]), "Ben E. King - Stand By Me")
    assert [n for n, _ in urls] == ["Google", "Bing", "WhoSampled (samples & covers)"]
    assert urls[0][1] == "https://www.google.com/search?q=Ben+E.+King+-+Stand+By+Me"


def test_melody_engine_gets_the_tune_shape_not_words():
    urls = ws.build_urls(settings(["Google", "Musipedia (melody shape)"]), "", "UDDURU")
    assert urls == [("Musipedia (melody shape)", "https://www.musipedia.org/contour/UDDURU")]


def test_custom_engine():
    s = ws.add_custom_engine(settings(["Google"]), "My Engine", "https://example.org/find?term={q}")
    assert ws.build_urls(s, "hello world")[-1] == ("My Engine", "https://example.org/find?term=hello+world")
    s = ws.add_custom_engine(s, "Tune finder", "https://example.org/tune/{contour}")
    assert ws.all_engines(s)["Tune finder"][0] == "melody"


@pytest.mark.parametrize("name,url", [("", "https://x.org/{q}"), ("X", "ftp://x.org/{q}"), ("X", "https://x.org/")])
def test_bad_custom_engine_is_refused(name, url):
    with pytest.raises(ValueError):
        ws.add_custom_engine(settings([]), name, url)


def test_unknown_engine_is_ignored():
    assert ws.build_urls(settings(["Gone Engine", "Bing"]), "x")[0][0] == "Bing"


def test_browser_commands_per_system():
    url = "https://example.org"
    assert ws.browser_command("Opera", url, "mac") == ["open", "-a", "Opera", url]
    assert ws.browser_command("Google Chrome", url, "win") == ["cmd", "/c", "start", "", "chrome", url]
    assert ws.browser_command("System default", url, "mac") is None
    assert ws.browser_command("Safari", url, "win") is None  # no Safari on Windows: use the default


def test_search_opens_each_url_in_chosen_browser(monkeypatch):
    opened = []
    monkeypatch.setattr(ws, "open_url", lambda url, browser: opened.append((url, browser)))
    ws.search(settings(["Google", "Bing"], "Firefox"), "my song")
    assert len(opened) == 2 and all(b == "Firefox" for _, b in opened)


def test_every_built_in_engine_has_a_placeholder():
    for name, (kind, template) in ws.ENGINES.items():
        assert ("{contour}" if kind == "melody" else "{q}") in template, name
