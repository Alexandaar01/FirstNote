"""The project's own housekeeping: documents exist, and a release can't go out half-prepared."""

import ast
import glob
import os

import firstnote

ROOT = os.path.dirname(os.path.dirname(__file__))


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def test_open_source_basics_exist():
    for name in ("LICENSE", "README.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md",
                 "CHANGELOG.md", "THIRD_PARTY_NOTICES.md", ".github/PULL_REQUEST_TEMPLATE.md",
                 ".github/ISSUE_TEMPLATE/bug_report.md", ".github/ISSUE_TEMPLATE/feature_request.md"):
        assert os.path.isfile(os.path.join(ROOT, name)), name
    assert "Jamir Alexander Mack" in _read("LICENSE")


def test_current_version_has_notes_and_changelog_entry():
    v = firstnote.__version__
    assert os.path.isfile(os.path.join(ROOT, "release-notes", f"v{v}.md")), "write release-notes/v%s.md" % v
    assert f"## {v}:" in _read("CHANGELOG.md")


def test_every_module_explains_itself():
    for path in glob.glob(os.path.join(ROOT, "firstnote", "*.py")):
        tree = ast.parse(open(path, encoding="utf-8").read())
        assert ast.get_docstring(tree), f"{os.path.basename(path)} needs a short description at the top"


def test_first_open_steps_cover_every_system():
    text = _read("release-notes", "first-open.md")
    for word in ("Mac", "Windows", "Linux", "SHA256SUMS.txt", "More info", "chmod +x", "xattr -cr", "Open Anyway"):
        assert word in text


def test_icon_files_exist_in_every_size_each_system_needs():
    import struct
    for name in ("icon.png", "icon-256.png", "icon.ico", "icon.icns"):
        assert os.path.getsize(os.path.join(ROOT, "assets", name)) > 1000, name
    ico = open(os.path.join(ROOT, "assets", "icon.ico"), "rb").read()
    assert struct.unpack("<HHH", ico[:6])[2] >= 6                        # several sizes inside one .ico
    icns = open(os.path.join(ROOT, "assets", "icon.icns"), "rb").read()
    assert icns[:4] == b"icns" and struct.unpack(">I", icns[4:8])[0] == len(icns)
    for kind in (b"ic07", b"ic08", b"ic09", b"ic10"):                    # 128, 256, 512 and 1024 pixels
        assert kind in icns
    assert os.path.isfile(os.path.join(ROOT, "docs", "icon.png"))
