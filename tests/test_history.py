from firstnote import history
from firstnote.checker import check_notes
from firstnote.library import Library
from firstnote.notes import Note
from helpers import ODE_TO_JOY, as_notes


def test_history_keeps_newest_first_and_stays_small(tmp_path):
    file = str(tmp_path / "h.json")
    for i in range(history.MAX_ENTRIES + 20):
        history.add({"when": "now", "file": f"f{i}.wav", "notes": 5, "verdict": "DIFFERENT", "score": 0.0, "closest": ""}, file)
    items = history.load(file)
    assert len(items) == history.MAX_ENTRIES and items[0]["file"] == f"f{history.MAX_ENTRIES + 19}.wav"
    history.clear(file)
    assert history.load(file) == []


def test_entry_from_a_result_and_csv(tmp_path):
    lib = Library(str(tmp_path / "l.sqlite"))
    lib.add("Ode to Joy", as_notes(ODE_TO_JOY))
    e = history.entry_from(check_notes(as_notes(ODE_TO_JOY), None, 120, lib, "mine.mid"), when="2026-01-01 10:00")
    assert e["verdict"] == "VERY CLOSE" and e["closest"] == "Ode to Joy" and e["score"] > 0.8
    short = history.entry_from(check_notes([Note(60, 0, 1)], None, 120, lib, "tiny.mid"))
    assert short["verdict"] == "NOT ENOUGH TO CHECK"
    text = history.to_csv([e, short])
    assert text.splitlines()[0].startswith("When,File") and "Ode to Joy" in text
    lib.close()


def test_a_missing_or_broken_history_file_is_just_empty(tmp_path):
    f = tmp_path / "h.json"
    assert history.load(str(f)) == []
    f.write_text("{not json")
    assert history.load(str(f)) == []
