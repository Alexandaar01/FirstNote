"""The known-issues list: the markdown file matches the data, and the data is well formed."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("known_issues", ROOT / "tools" / "known_issues.py")
ki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ki)


def test_markdown_is_up_to_date():
    assert (ROOT / "KNOWN_ISSUES.md").read_text(encoding="utf-8") == ki.markdown(), \
        "run: python tools/known_issues.py"


def test_entries_are_complete():
    seen = set()
    for i in ki.load():
        assert i["id"] not in seen
        seen.add(i["id"])
        for field in ("versions", "from", "to", "systems", "problem", "status", "fixed_in"):
            assert i[field], (i["id"], field)
        assert ki.key(i["from"]) <= ki.key(i["to"])
        assert set(i["systems"]) <= {"Mac", "Windows", "Linux", "Not tied to one system"}


def test_note_for_a_version():
    assert "0.6.2" in ki.note("0.6.1")
    assert ki.note("0.12.1").count("\n>") >= 1
