"""Check one of your files against the library and build a report."""

import os

from . import compare
from .compare import verdict
from .midi import MIDI_EXTENSIONS, read_midi
from .notes import parsons
from .online import musipedia_url


def load_any(path):
    """Return (notes, rhythm) from a MIDI or audio file."""
    if os.path.splitext(path)[1].lower() in MIDI_EXTENSIONS:
        parts, rhythm = read_midi(path)
        notes = max((n for _, n in parts), key=len, default=[])  # the longest part
        return notes, rhythm
    from .analyze import analyze_file
    return analyze_file(path)


def check(path, library):
    notes, rhythm = load_any(path)
    return check_notes(notes, rhythm.pattern if rhythm is not None else None,
                       rhythm.tempo if rhythm is not None else None, library, path)


def check_samples(y, library, label="Recording", sr=22050):
    """Check sound that is already in memory (for example a recording)."""
    from .analyze import extract_melody, extract_rhythm
    rhythm = extract_rhythm(y, sr)
    return check_notes(extract_melody(y, sr), rhythm.pattern, rhythm.tempo, library, label)


def check_notes(notes, pattern, tempo, library, label="Typed-in melody"):
    """Check notes you typed or clicked in (or that came from a file)."""
    hits = library.search(notes, pattern)
    return {
        "file": label,
        "notes": notes,
        "tempo": tempo,
        "hits": hits,
        "musipedia": musipedia_url(notes),
        "library_size": library.count(),
        "rhythm_index_missing": library.needs_rhythm_index(),      # songs added before 0.16.0 are not in the rhythm-only search yet
        # Fewer notes than a phrase means there was nothing to compare, which is not the same as "different".
        "too_short": len(notes) < compare.MIN_PHRASE,
    }


def check_project(p, library):
    """Check a whole Studio song: every melody track on its own, plus the song's main line with its drum pattern.

    Returns {"overall": a check_notes result, "tracks": [(track name, result)], "skipped": [names of short tracks]}. Only fingerprints of the library are compared."""
    from . import studio
    tracks, skipped = [], []
    for t in p.tracks:
        if t.kind == "melody":
            notes = studio.to_notes(t, p)
            if len(notes) >= compare.MIN_PHRASE:
                tracks.append((t.name, check_notes(notes, None, p.bpm, library, t.name)))
            elif notes:
                skipped.append(t.name)          # too few notes to compare; the screen says so
    overall = check_notes(studio.lead_notes(p), studio.drum_pattern(p), p.bpm, library, "Your FirstNote Studio song")
    return {"overall": overall, "tracks": tracks, "skipped": skipped}


def explain(r):
    """Say in plain words what the result means and what to do next."""
    mel = [h for h in r["hits"] if h.kind == "melody"]
    if r.get("too_short"):
        return ("There was too little melody to compare. Try a longer or clearer recording, a louder melody line, "
                "or type the notes in yourself on the Write notes page.")
    if not r["library_size"]:
        return "Your library is empty, so there was nothing to compare with. Add songs on the Song library page first."
    rhythm = [h for h in r["hits"] if h.kind == "rhythm"]
    note = (f" Your rhythm (the long and short notes) is the same as in \"{rhythm[0].title}\", but on different notes. "
            "That is usually fine, because rhythms are not owned the way melodies are, but it is worth knowing.") if rhythm else ""
    if not mel:
        return ("Nothing in your library sounds like this. That is a good sign, but your library only holds the free "
                "collections you added, so it can't prove your music is original. Use Search to look wider." + note)
    best = max(mel, key=lambda h: h.score)
    closest = f"The closest match is \"{best.title}\": {best.detail}."
    if best.score >= 0.8:
        return closest + " That is very close, and listeners would likely recognise it. Change those notes or their rhythm before you release it." + note
    if best.score >= 0.6:
        return closest + " That is close. It is worth changing a few notes or the rhythm in that stretch." + note
    if best.score >= 0.4:
        return closest + " Short phrases like this turn up in lots of songs, so it is probably fine." + note
    return closest + " The likeness is small and probably a coincidence." + note


def format_report(r):
    lines = [f"File: {os.path.basename(r['file'])}"]
    lines.append(f"Heard {len(r['notes'])} melody notes"
                 + (f", tempo about {r['tempo']:.0f} BPM" if r["tempo"] else ""))
    lines.append(f"Searched {r['library_size']} songs in your library.")
    lines.append("")
    mel = [h for h in r["hits"] if h.kind == "melody"]
    beat = [h for h in r["hits"] if h.kind == "beat"]
    worst = max((h.score for h in mel), default=0)
    if r.get("too_short"):
        lines.append("MELODY: NOT ENOUGH TO CHECK")
        lines.append(f"  Only {len(r['notes'])} notes were heard, and at least {compare.MIN_PHRASE} are needed. "
                     "Try a longer or clearer recording, a louder melody, or type the notes in yourself.")
    else:
        lines.append(f"MELODY: {verdict(worst)}")
    for h in mel[:10]:
        lines.append(f"  {h.score:.0%}  {h.title}  ({h.part}) - {h.detail}")
        if getattr(h, "relation", ""):
            lines.append(f"      {h.relation}")
        if getattr(h, "hint", ""):
            lines.append(f"      To change it: {h.hint}")
    if not mel and not r.get("too_short"):
        lines.append("  No similar melodies found." if r["library_size"]
                     else "  Your library is empty, so there was nothing to compare with. Add songs first.")
    rhythm = [h for h in r["hits"] if h.kind == "rhythm"]
    if rhythm:
        lines.append("")
        lines.append("SAME RHYTHM, DIFFERENT NOTES (the long and short notes match, the melody does not):")
        for h in rhythm[:3]:
            lines.append(f"  {h.score:.0%}  {h.title}  ({h.part}) - {h.detail}")
    lines.append("")
    lines.append("BEAT:")
    if beat:
        lines.append("  Drum patterns are shared by many songs, so a beat match alone is rarely a problem.")
        for h in beat[:5]:
            lines.append(f"  {h.score:.0%}  {h.title} - {h.detail}")
    else:
        lines.append("  No matching rhythm patterns found.")
    lines.append("")
    lines.append("WHAT THIS MEANS: " + explain(r))
    lines.append("")
    lines.append("To look further, use 'Search' below: it searches the web on the engines you picked,")
    lines.append(f"and sends your melody's shape ({parsons(r['notes'])[:24] or 'none'}) to melody search engines.")
    lines.append("")
    lines.append("This is an early warning, not legal advice.")
    return "\n".join(lines)
