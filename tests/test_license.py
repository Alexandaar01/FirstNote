"""License keys: genuine keys pass, edited/foreign keys fail, the system is off, and nothing uses the network."""

import datetime
import socket

import pytest

from firstnote import ed25519, license as lic

SEED = bytes(range(32))
PUB = ed25519.public_key(SEED)


def test_ed25519_matches_rfc8032_vector():
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    assert ed25519.public_key(seed).hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig = ed25519.sign(seed, b"")
    assert sig.hex().startswith("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155")
    assert ed25519.verify(ed25519.public_key(seed), b"", sig)
    assert not ed25519.verify(ed25519.public_key(seed), b"x", sig)


def test_ed25519_agrees_with_cryptography_if_installed():
    crypto = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    k = crypto.Ed25519PrivateKey.from_private_bytes(SEED)
    assert k.sign(b"hello") == ed25519.sign(SEED, b"hello")


def test_made_key_checks_out():
    key = lic.make_key(SEED, b"12345678", datetime.date(2027, 3, 1))
    assert key.startswith("FNS1-")
    info = lic.check_key(key, PUB)
    assert info == {"creator": False, "buyer": "3132333435363738", "issued": datetime.date(2027, 3, 1)}


def test_key_survives_spaces_and_lowercase():
    key = lic.make_key(SEED)
    assert lic.check_key("  " + key.lower().replace("-", " ") + "\n", PUB) is not None


def test_edited_or_foreign_keys_fail():
    key = lic.make_key(SEED)
    flipped = key[:-3] + ("A" if key[-3] != "A" else "B") + key[-2:]
    assert lic.check_key(flipped, PUB) is None
    assert lic.check_key(key[:-6], PUB) is None
    assert lic.check_key("", PUB) is None and lic.check_key(None, PUB) is None
    assert lic.check_key("hello world", PUB) is None
    other = ed25519.public_key(bytes(32))
    assert lic.check_key(key, other) is None


def test_off_switch_lets_everyone_in(monkeypatch):
    monkeypatch.setattr(lic, "LICENSE_REQUIRED", False)
    assert lic.is_unlocked(file="/nonexistent/license.json")
    assert "Purchase keys start" in lic.status_text("/nonexistent/license.json")


def test_when_on_a_key_is_needed(monkeypatch, tmp_path):
    monkeypatch.setattr(lic, "LICENSE_REQUIRED", True)
    monkeypatch.setattr(lic, "PUBLIC_KEY_HEX", PUB.hex())
    f = str(tmp_path / "license.json")
    assert not lic.is_unlocked(f)
    assert not lic.activate("FNS1-NOPE", f)
    assert not lic.is_unlocked(f)
    assert lic.activate(lic.make_key(SEED), f)
    assert lic.is_unlocked(f)
    assert "Licensed" in lic.status_text(f)


def test_shipped_public_key_is_valid():
    assert len(bytes.fromhex(lic.PUBLIC_KEY_HEX)) == 32


def test_checking_a_key_is_offline(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    assert lic.check_key(lic.make_key(SEED), PUB) is not None


def test_tool_makes_keys_the_app_accepts(tmp_path, monkeypatch, capsys):
    import importlib.util, os
    spec = importlib.util.spec_from_file_location("mk", os.path.join(os.path.dirname(__file__), "..", "tools", "make_license_key.py"))
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    seedfile = tmp_path / "s.txt"
    seedfile.write_text("Public key: %s\nPrivate seed: %s\n" % (PUB.hex(), SEED.hex()))
    monkeypatch.setattr(lic, "PUBLIC_KEY_HEX", PUB.hex())
    monkeypatch.setattr("sys.argv", ["x", "--seed-file", str(seedfile), "--buyer", "a@b.c"])
    mk.main()
    key = capsys.readouterr().out.strip()
    assert lic.check_key(key, PUB) is not None


def test_settings_shows_license_card_only_when_switched_on(tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display available")
    from firstnote import gui
    from test_gui_smoke import texts_on_screen
    app = gui.App(root)
    try:
        app.show_page("settings")
        root.update()
        monkeypatch.setattr(lic, "LICENSE_REQUIRED", False)
        app.show_page("settings")
        root.update()
        assert not any("Activate key" in t for t in texts_on_screen(app.main))
        monkeypatch.setattr(lic, "LICENSE_REQUIRED", True)
        app.show_page("settings")
        root.update()
        assert any("Activate key" in t for t in texts_on_screen(app.main))
    finally:
        root.destroy()


def test_creator_key_is_its_own_edition(monkeypatch, tmp_path):
    key = lic.make_key(SEED, edition=lic.EDITION_CREATOR)
    assert lic.check_key(key, PUB)["creator"] is True
    assert lic.check_key(lic.make_key(SEED), PUB)["creator"] is False
    assert lic.check_key(lic.make_key(SEED, edition=9), PUB) is None      # unknown editions are refused


def test_gate_lets_a_licensed_or_off_app_through(monkeypatch, tmp_path):
    pytest.importorskip("tkinter")
    from firstnote import license_page
    monkeypatch.setattr(lic, "LICENSE_REQUIRED", False)
    assert license_page.gate(None)                                       # off: no window, no key needed
    monkeypatch.setattr(lic, "LICENSE_REQUIRED", True)
    monkeypatch.setattr(lic, "PUBLIC_KEY_HEX", PUB.hex())
    f = str(tmp_path / "license.json")
    monkeypatch.setattr(lic, "license_file", lambda: f)
    assert lic.activate(lic.make_key(SEED, edition=lic.EDITION_CREATOR), f)
    assert license_page.gate(None)                                       # saved key: straight in


def test_a_saved_key_stays_through_new_versions_and_new_app_copies(monkeypatch, tmp_path):
    """Alex's rule: the key is saved once on the computer and every later version and every app copy still knows it."""
    import json
    import os
    import subprocess
    import sys

    import firstnote
    from firstnote import library

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(lic, "LICENSE_REQUIRED", True)
    monkeypatch.setattr(lic, "PUBLIC_KEY_HEX", PUB.hex())
    key = lic.make_key(SEED, edition=lic.EDITION_BUYER)
    assert not lic.is_unlocked()
    assert lic.activate(key)
    folder = library.data_dir()
    assert firstnote.__version__ not in folder and "test" not in os.path.basename(folder).lower()   # the same folder for every version and copy
    assert lic.license_file().startswith(folder)
    assert lic.is_unlocked()
    # a new version: the version number changes, the saved key still opens it
    monkeypatch.setattr(firstnote, "__version__", "9.9.9")
    assert lic.is_unlocked()
    # a brand-new app copy (a fresh Python process, as when a new download is opened) reads the same file
    code = ("from firstnote import license as lic; lic.PUBLIC_KEY_HEX = %r; lic.LICENSE_REQUIRED = True; "
            "import sys; sys.exit(0 if lic.is_unlocked() else 1)") % PUB.hex()
    root = os.path.dirname(os.path.dirname(os.path.abspath(firstnote.__file__)))
    env = {**os.environ, "PYTHONPATH": root}
    assert subprocess.run([sys.executable, "-c", code], env=env, timeout=60).returncode == 0
    # the saved key is plain JSON the update step never touches, and a damaged file just asks again instead of crashing
    assert json.load(open(lic.license_file()))["key"].startswith("FNS1")
    open(lic.license_file(), "w").write("{not json")
    assert not lic.is_unlocked()


def test_the_updater_never_touches_the_data_folder():
    import inspect

    from firstnote import updater
    source = inspect.getsource(updater)
    assert "data_dir" not in source and "license.json" not in source
