"""The big instrument list of FirstNote Studio (version 0.12.0). All of it is original: each instrument is a small set of
numbers for the engine in instruments.py (overtones, a plucked-string model, a bowed or blown attack, vowel peaks, a body
resonance). Nothing here is a recording, and nothing is copied from any other program or sound library.

An honest word about realism: these are synthesized models, so a guitar or violin sounds like a good "synth version" of the real
thing, not like a recording of a player. A sampled library (real recordings) will sound more real; FirstNote Studio can read
open-licence SoundFont/SFZ sets for that later (see ROADMAP.md).
"""

# Vowel peaks (Hz, width, strength) for voices.
AH = [(800, 150, 1.0), (1150, 170, 0.6), (2900, 250, 0.35)]
OO = [(300, 90, 1.0), (870, 150, 0.3), (2250, 200, 0.15)]
EE = [(270, 80, 1.0), (2290, 250, 0.6), (3010, 250, 0.4)]
EH = [(530, 110, 1.0), (1840, 220, 0.6), (2480, 250, 0.35)]
OH = [(570, 110, 1.0), (840, 150, 0.6), (2410, 220, 0.2)]


def up(vowel, factor):
    """A vowel for a smaller voice: the peaks move up."""
    return [(f * factor, w * factor, g) for f, w, g in vowel]


def _string(cat, name, gm, ring, soft, body, pick=0.3, release=0.25, presets=None, **more):
    d = dict(cat=cat, name=name, gm=gm, engine="ks", ring=ring, soft=soft, pick=pick, body=body, body_mix=0.6,
             attack=0.002, release=release, presets=presets or {})
    d.update(more)
    d["presets"] = {"Default": {}, **d["presets"]}
    return d


def _voice(cat, name, gm, presets=None, **more):
    d = dict(cat=cat, name=name, gm=gm, presets={"Default": {}, **(presets or {})})
    d.update(more)
    return d


G = "Guitars and plucked"
NEW = {
    # ------------------------------------------------------------------ Keys
    "harpsichord": _voice("Keys", "Harpsichord", 6, spectrum="saw", decay=2.6, bright=0.5, attack=0.002, release=0.05, noise=0.12, noise_decay=90,
                          floor=0.0, body="wood", body_mix=0.4, presets={
                              "Bright": dict(bright=0.25), "Soft": dict(bright=0.9, noise=0.04), "Double": dict(unison=[-3, 1200 * 0 + 4]),
                              "Lute stop": dict(decay=4.0, bright=0.8)}),
    "celesta": _voice("Keys", "Celesta", 8, ratios=[1, 4.0, 9.5], spectrum=[1, .35, .12], decay=1.8, bright=0.5, attack=0.001, release=0.4, floor=0.0,
                      presets={"Bright": dict(spectrum=[1, .6, .3]), "Soft": dict(decay=1.2), "Dream": dict(decay=0.8, release=1.0, unison=[-5, 5])}),
    "wurli": _voice("Keys", "Wurly-style piano", 4, fm=(1.0, 1.1, 5.0), spectrum="sine", decay=1.5, floor=0.0, attack=0.003, release=0.12,
                    tremolo=(5.0, 0.12), presets={"Bark": dict(fm=(1.0, 2.2, 6.0), drive=0.25), "Soft": dict(fm=(1.0, 0.6, 3.0)),
                                                  "Tremolo": dict(tremolo=(6.0, 0.45)), "Bell": dict(fm=(7.0, 0.8, 8.0))}),
    "accordion": _voice("Keys", "Accordion", 21, spectrum=[1, .5, .7, .4, .5, .3, .3, .2], unison=[-12, 0, 11], floor=1.0, decay=0.0, attack=0.03,
                        release=0.07, breath=0.02, tremolo=(5.5, 0.08), body="reed", body_mix=0.3, presets={
                            "Musette": dict(unison=[-22, 0, 20]), "Bandoneon": dict(unison=[-6, 5], spectrum=[1, .7, .6, .5, .4, .3]),
                            "Soft": dict(spectrum=[1, .3, .4, .1, .2]), "Harmonium": dict(spectrum=[1, .8, .6, .5, .4, .3, .2], unison=[-4, 4])}),
    "pipe_organ": _voice("Keys", "Pipe organ", 19, spectrum=[1, .9, .6, .5, .35, .3, .2, .2, .12], floor=1.0, decay=0.0, attack=0.06, release=0.25,
                         breath=0.01, body="horn", body_mix=0.2, presets={
                             "Principal": dict(spectrum=[1, .5, .3, .2, .1]), "Full": dict(spectrum=[1, 1, .9, .8, .7, .6, .5, .4, .3], unison=[-3, 3]),
                             "Flute pipes": dict(spectrum=[1, .08, .04]), "Reed pipes": dict(spectrum="saw", attack=0.04)}),
    "toy_piano": _voice("Keys", "Toy piano", 8, ratios=[1, 2.9, 5.6, 8.4], spectrum=[1, .5, .35, .2], decay=5.0, bright=0.3, attack=0.001, release=0.08,
                        floor=0.0, noise=0.1, noise_decay=100, presets={"Tinny": dict(spectrum=[1, .9, .7, .5], decay=7.0), "Mellow": dict(decay=3.0)}),

    # ------------------------------------------------------------------ Guitars and plucked
    "steel_guitar": _string(G, "Acoustic guitar (steel)", 25, 3.0, 0.30, "guitar", pick=0.2, presets={
        "Strummed": dict(excite=1, ring=2.2), "Fingerpicked": dict(pick=0.35, soft=0.38), "Bright": dict(soft=0.2), "Warm": dict(soft=0.45, excite=2)}),
    "nylon_guitar": _string(G, "Acoustic guitar (nylon)", 24, 2.2, 0.46, "nylon", pick=0.3, excite=1, presets={
        "Flamenco": dict(soft=0.33, pick=0.15, ring=1.6), "Soft": dict(excite=3, soft=0.5), "Classical": dict(), "Bright": dict(soft=0.36, excite=0)}),
    "guitar_12": _string(G, "12-string guitar", 25, 3.2, 0.30, "guitar", pick=0.22,
                         courses=[(-3, 1.0), (4, 0.8), (1200, 0.55), (1197, 0.4)], presets={
                             "Shimmer": dict(courses=[(-5, 1.0), (6, 0.8), (1200, 0.8), (1194, 0.6)]), "Soft": dict(soft=0.42), "Folk": dict(ring=2.0)}),
    "electric_clean": _string(G, "Electric guitar (clean)", 27, 3.0, 0.34, "electric", pick=0.25, body_mix=0.5, presets={
        "Neck": dict(pick=0.4, soft=0.4), "Bridge": dict(pick=0.1, soft=0.28), "Chorus": dict(courses=[(-7, 1.0), (7, 0.9)]), "Funk": dict(ring=0.8, pick=0.12)}),
    "electric_jazz": _string(G, "Electric guitar (jazz)", 26, 2.4, 0.5, "electric", pick=0.4, body_mix=0.4, excite=2, presets={
        "Warm": dict(soft=0.5, excite=3), "Open": dict(ring=3.5), "Short": dict(ring=0.9)}),
    "electric_muted": _string(G, "Electric guitar (muted)", 28, 0.35, 0.5, "electric", pick=0.2, body_mix=0.5, release=0.06, presets={
        "Tight": dict(ring=0.18), "Chunky": dict(ring=0.5, drive=0.45, body="amp"), "Funk scratch": dict(ring=0.1, pick=0.05)}),
    "electric_overdrive": _string(G, "Electric guitar (overdrive)", 29, 3.2, 0.30, "amp", pick=0.2, drive=0.45, body_mix=0.7, presets={
        "Crunch": dict(drive=0.35), "Lead": dict(drive=0.6, ring=5.0, soft=0.27), "Blues": dict(drive=0.3, soft=0.36), "Warm": dict(drive=0.4, soft=0.42)}),
    "electric_distortion": _string(G, "Electric guitar (distortion)", 30, 4.0, 0.28, "amp", pick=0.2, drive=0.9, body_mix=0.8, presets={
        "Metal": dict(drive=1.0, ring=2.0, soft=0.25), "Hard rock": dict(drive=0.75), "Fuzz": dict(drive=1.0, body="small"), "Sustain lead": dict(ring=8.0, drive=0.85)}),
    "ukulele": _string(G, "Ukulele", 24, 1.2, 0.34, "small", pick=0.25, presets={
        "Bright": dict(soft=0.25), "Mellow": dict(soft=0.45, excite=2), "Strum": dict(ring=0.9)}),
    "mandolin": _string(G, "Mandolin", 25, 1.4, 0.26, "small", pick=0.15, courses=[(-4, 1.0), (4, 1.0)], presets={
        "Tremolo": dict(tremolo=(9.0, 0.5)), "Bluegrass": dict(soft=0.22), "Soft": dict(soft=0.4)}),
    "banjo": _string(G, "Banjo", 105, 1.0, 0.2, "small", pick=0.12, body_mix=0.8, presets={
        "Bluegrass": dict(soft=0.18), "Mellow": dict(soft=0.32), "Plectrum": dict(ring=0.7)}),
    "harp": _string(G, "Harp", 46, 3.5, 0.40, "wood", pick=0.35, excite=2, release=0.5, presets={
        "Bright": dict(soft=0.3), "Soft": dict(soft=0.46, excite=3), "Celtic": dict(ring=2.6, pick=0.28), "Glass": dict(soft=0.2, ring=5.0)}),

    # ------------------------------------------------------------------ Bass
    "finger_bass": _string("Bass", "Electric bass (finger)", 33, 2.5, 0.5, "bass", pick=0.35, excite=2, body_mix=0.4, release=0.15, presets={
        "Round": dict(excite=4), "Bright": dict(soft=0.4, excite=1), "Short": dict(ring=0.8), "Deep": dict(excite=5, soft=0.5)}),
    "pick_bass": _string("Bass", "Electric bass (pick)", 34, 2.2, 0.4, "bass", pick=0.15, body_mix=0.4, release=0.12, presets={
        "Punk": dict(soft=0.3, ring=1.2), "Smooth": dict(soft=0.46, excite=1), "Driven": dict(drive=0.5)}),
    "upright_bass": _string("Bass", "Upright bass", 32, 1.6, 0.5, "bass", pick=0.3, excite=3, body_mix=0.7, release=0.2, presets={
        "Jazz": dict(ring=2.0), "Slap": dict(excite=0, soft=0.4, ring=0.8), "Dark": dict(excite=5)}),
    "fretless_bass": _string("Bass", "Fretless bass", 35, 3.0, 0.5, "bass", pick=0.4, excite=3, body_mix=0.4, release=0.2,
                             vibrato=(5.0, 10, 0.3), presets={"Smooth": dict(excite=4), "Sing": dict(ring=5.0, soft=0.45)}),
    "acid_bass": _voice("Bass", "Acid bass", 38, spectrum="saw", floor=0.4, decay=0.6, attack=0.003, release=0.05, open=(14, 2.0, 0.18), res=2.2,
                        presets={"Squelch": dict(res=3.0, open=(18, 1.5, 0.22)), "Soft": dict(res=1.0), "Square": dict(spectrum="square"), "Long": dict(open=(14, 2.0, 0.5))}),
    "reese_bass": _voice("Bass", "Reese bass", 39, spectrum="saw", floor=1.0, decay=0.0, attack=0.01, release=0.12, unison=[-18, -6, 7, 19],
                         open=(3, 3, 1), presets={"Dark": dict(open=(2, 2, 1)), "Wide": dict(unison=[-30, -10, 10, 31]), "Growl": dict(open=(6, 2, 0.4), res=1.5)}),
    "fm_bass": _voice("Bass", "FM bass", 38, fm=(1.0, 2.2, 6.0), spectrum="sine", decay=0.8, floor=0.3, attack=0.002, release=0.07,
                      presets={"Hard": dict(fm=(2.0, 3.0, 8.0)), "Soft": dict(fm=(1.0, 1.0, 4.0)), "Slap": dict(fm=(3.0, 2.5, 14.0), floor=0.0)}),

    # ------------------------------------------------------------------ Strings (bowed)
    "violin": _voice("Strings", "Violin", 40, spectrum="saw", floor=1.0, decay=0.0, attack=0.09, release=0.14, vibrato=(5.8, 18, 0.18), open=(3, 14, 0.12),
                     breath=0.015, body="violin", body_mix=0.6, presets={
                         "Solo": dict(vibrato=(6.0, 24, 0.12)), "Soft": dict(attack=0.18, open=(2, 8, 0.2)), "Fiddle-ish": dict(vibrato=(5.0, 8, 0.5), breath=0.03),
                         "Sul tasto": dict(open=(2, 5, 0.1)), "Spiccato": dict(attack=0.015, release=0.06, decay=4.0, floor=0.0, vibrato=None)}),
    "viola": _voice("Strings", "Viola", 41, spectrum="saw", floor=1.0, decay=0.0, attack=0.11, release=0.16, vibrato=(5.4, 16, 0.2), open=(2.5, 10, 0.14),
                    breath=0.015, body="violin", body_mix=0.6, presets={"Warm": dict(open=(2, 7, 0.2)), "Solo": dict(vibrato=(5.6, 22, 0.15)),
                                                                          "Soft": dict(attack=0.2), "Spiccato": dict(attack=0.02, decay=4.0, floor=0.0, vibrato=None)}),
    "cello": _voice("Strings", "Cello", 42, spectrum="saw", floor=1.0, decay=0.0, attack=0.12, release=0.2, vibrato=(5.0, 16, 0.25), open=(2, 9, 0.16),
                    breath=0.012, body="cello", body_mix=0.65, presets={"Warm": dict(open=(1.5, 6, 0.2)), "Solo": dict(vibrato=(5.2, 22, 0.15)),
                                                                          "Legato": dict(attack=0.2, release=0.3), "Staccato": dict(attack=0.02, decay=5.0, floor=0.0, vibrato=None)}),
    "contrabass": _voice("Strings", "Double bass (bowed)", 43, spectrum="saw", floor=1.0, decay=0.0, attack=0.16, release=0.22, vibrato=(4.6, 10, 0.3),
                         open=(1.5, 6, 0.2), breath=0.012, body="bass", body_mix=0.6, presets={"Soft": dict(attack=0.3), "Marcato": dict(attack=0.03, decay=3.0, floor=0.3)}),
    "pizzicato": _string("Strings", "Pizzicato strings", 45, 0.5, 0.5, "violin", pick=0.4, excite=2, release=0.1, presets={
        "Bright": dict(soft=0.35), "Soft": dict(excite=4), "Long": dict(ring=1.0)}),
    "fiddle": _voice("Strings", "Fiddle", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.05, release=0.1, vibrato=(6.0, 14, 0.3), open=(4, 16, 0.08),
                     breath=0.035, body="violin", body_mix=0.5, unison=[-5, 5], presets={"Drone": dict(unison=[-6, 0, 700 * 0 + 6]), "Sweet": dict(open=(3, 9, 0.12), breath=0.015)}),
    "quartet": _voice("Strings", "String quartet", 48, spectrum="saw", floor=1.0, decay=0.0, attack=0.14, release=0.25, vibrato=(5.4, 12, 0.3),
                      open=(2.5, 10, 0.18), unison=[-14, -4, 5, 15], breath=0.012, body="violin", body_mix=0.45, presets={
                          "Wide": dict(unison=[-25, -8, 9, 26]), "Tight": dict(attack=0.05, release=0.12), "Slow": dict(attack=0.45, release=0.6),
                          "Orchestra": dict(unison=[-30, -15, -4, 6, 17, 31], attack=0.2, release=0.4)}),

    # ------------------------------------------------------------------ Synth leads
    "pwm_lead": _voice("Synth leads", "Pulse lead", 80, spectrum="pulse", pulse=0.2, floor=0.9, decay=0.3, attack=0.01, release=0.08, unison=[-8, 8],
                       vibrato=(5.5, 10, 0.2), presets={"Thin": dict(pulse=0.1), "Hollow": dict(pulse=0.5), "Wide": dict(unison=[-16, 0, 16]), "Chip": dict(pulse=0.125, unison=None, vibrato=None)}),
    "supersaw": _voice("Synth leads", "Super saw", 81, spectrum="saw", floor=1.0, decay=0.0, bright=0.08, attack=0.012, release=0.12,
                       unison=[-24, -14, -6, 0, 7, 15, 25], presets={"Trance": dict(release=0.3), "Tight": dict(unison=[-10, 0, 10]), "Huge": dict(unison=[-35, -22, -10, 0, 11, 23, 36], bright=0.15),
                                                                      "Pluck": dict(decay=2.5, floor=0.0)}),
    "fm_lead": _voice("Synth leads", "FM lead", 84, fm=(2.0, 1.8, 1.5), spectrum="sine", floor=0.9, decay=0.2, attack=0.006, release=0.08,
                      vibrato=(5.5, 12, 0.2), presets={"Glass": dict(fm=(3.0, 1.0, 2.0)), "Hard": dict(fm=(1.0, 3.5, 1.0)), "Soft": dict(fm=(1.0, 0.8, 1.0))}),
    "sync_lead": _voice("Synth leads", "Sync lead", 82, spectrum="saw", floor=1.0, decay=0.0, attack=0.008, release=0.08, open=(14, 4, 0.5), res=1.6,
                        vibrato=(5.5, 10, 0.25), presets={"Screamer": dict(res=2.6), "Mellow": dict(open=(8, 3, 0.4), res=0.8), "Calliope": dict(spectrum="tri", breath=0.04)}),
    "pluck_lead": _voice("Synth leads", "Pluck lead", 83, spectrum="saw", floor=0.0, decay=3.5, attack=0.003, release=0.1, open=(20, 3, 0.2), res=0.8,
                         presets={"Short": dict(decay=7.0), "Long": dict(decay=1.5), "Bright": dict(open=(26, 6, 0.3))}),
    "wah_lead": _voice("Synth leads", "Wah lead", 87, spectrum="saw", floor=1.0, decay=0.0, attack=0.02, release=0.1, formants=OH, vibrato=(5.2, 10, 0.3),
                       presets={"Vowel ee": dict(formants=EE), "Vowel ah": dict(formants=AH), "Vowel oo": dict(formants=OO)}),

    # ------------------------------------------------------------------ Synth pads
    "sweep_pad": _voice("Synth pads", "Sweep pad", 95, spectrum="saw", floor=1.0, decay=0.0, attack=0.8, release=1.0, unison=[-12, 0, 12],
                        open=(2, 14, 1.2), res=0.8, presets={"Fast": dict(attack=0.3, open=(2, 14, 0.4)), "Slow": dict(attack=1.6, open=(1.5, 12, 2.5)), "Closing": dict(open=(14, 2, 1.0))}),
    "choir_pad": _voice("Synth pads", "Choir pad", 94, spectrum="saw", floor=1.0, decay=0.0, attack=0.6, release=0.9, unison=[-14, -5, 6, 15],
                        formants=AH, vibrato=(4.8, 9, 0.4), presets={"Oo": dict(formants=OO), "Ee": dict(formants=EE), "Airy": dict(breath=0.05)}),
    "dark_pad": _voice("Synth pads", "Dark pad", 91, spectrum="saw", floor=1.0, decay=0.0, attack=0.9, release=1.2, unison=[-9, 9], open=(1.5, 4, 2.0),
                       vibrato=(0.3, 6, 0.0), presets={"Abyss": dict(open=(1, 2.5, 3.0)), "Haze": dict(open=(2, 6, 2.0))}),
    "metal_pad": _voice("Synth pads", "Metal pad", 93, ratios=[1, 2.32, 3.8, 5.6, 7.9], spectrum=[1, .6, .4, .3, .2], floor=1.0, decay=0.0, attack=0.5, release=1.0,
                        unison=[-6, 6], vibrato=(0.4, 8, 0.0), presets={"Rust": dict(ratios=[1, 2.7, 4.1, 6.6, 8.5]), "Bowls": dict(ratios=[1, 2.76, 5.4, 8.9, 13.3])}),
    "drone": _voice("Synth pads", "Ambient drone", 89, spectrum=[1, .6, .5, .4, .3, .2, .15], floor=1.0, decay=0.0, attack=1.4, release=2.0, unison=[-5, 4],
                    vibrato=(0.2, 5, 0.0), open=(2, 7, 4.0), presets={"Deep": dict(spectrum=[1, .3, .1]), "Shimmer": dict(spectrum=[1, .5, .7, .3, .6, .2, .4], unison=[-9, 9])}),
    "hollow_pad": _voice("Synth pads", "Hollow pad", 90, spectrum="pulse", pulse=0.5, floor=1.0, decay=0.0, attack=0.5, release=0.8, unison=[-8, 8],
                         vibrato=(0.5, 7, 0.0), presets={"Thin": dict(pulse=0.2), "Warm": dict(spectrum="tri"), "Glassy": dict(spectrum=[1, 0, .4, 0, .3, 0, .2, 0, .15])}),

    # ------------------------------------------------------------------ Synth plucks and arps
    "synth_pluck": _voice("Synth plucks and arps", "Synth pluck", 84, spectrum="saw", floor=0.0, decay=4.0, attack=0.002, release=0.08, open=(18, 2, 0.12), res=1.0,
                          presets={"Short": dict(decay=8.0), "Long": dict(decay=2.0), "Soft": dict(spectrum="tri"), "Pad pluck": dict(unison=[-10, 10])}),
    "arp_saw": _voice("Synth plucks and arps", "Arp saw", 81, spectrum="saw", floor=0.15, decay=5.0, attack=0.002, release=0.06, open=(16, 3, 0.1), res=1.4,
                      presets={"Bright": dict(open=(24, 6, 0.1)), "Dark": dict(open=(8, 2, 0.1)), "Wide": dict(unison=[-12, 12])}),
    "fm_pluck": _voice("Synth plucks and arps", "FM pluck", 84, fm=(2.0, 2.0, 9.0), spectrum="sine", floor=0.0, decay=3.0, attack=0.002, release=0.08,
                       presets={"Glass": dict(fm=(3.0, 1.5, 12.0)), "Deep": dict(fm=(1.0, 2.5, 7.0)), "Kalimba-ish": dict(fm=(4.0, 1.0, 14.0), decay=4.0)}),
    "chip_arp": _voice("Synth plucks and arps", "Chip arp", 80, spectrum="pulse", pulse=0.125, floor=0.4, decay=4.0, attack=0.001, release=0.04,
                       presets={"Square": dict(spectrum="square"), "Tri": dict(spectrum="tri"), "Thin": dict(pulse=0.06)}),
    "stab": _voice("Synth plucks and arps", "Chord stab", 62, spectrum="saw", floor=0.0, decay=6.0, attack=0.004, release=0.08, unison=[-12, 0, 12],
                   open=(16, 3, 0.15), presets={"House": dict(decay=4.0), "Hard": dict(decay=9.0, unison=[-20, 0, 20]), "Organ stab": dict(spectrum=[1, .8, .6, .5, .4], decay=7.0)}),
    "bubble": _voice("Synth plucks and arps", "Bubble", 85, spectrum="sine", floor=0.0, decay=5.0, attack=0.001, release=0.06, fm=(1.0, 1.4, 14.0),
                     presets={"Pop": dict(decay=10.0), "Drip": dict(fm=(2.0, 1.0, 10.0))}),

    # ------------------------------------------------------------------ Brass
    "trumpet": _voice("Brass", "Trumpet", 56, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.1, open=(2.5, 16, 0.09), res=0.8,
                      vibrato=(5.4, 10, 0.35), breath=0.012, body="horn", body_mix=0.5, presets={
                          "Muted": dict(formants=[(1100, 350, 1.0), (2500, 500, 0.6)], open=(2, 8, 0.1)), "Soft": dict(attack=0.1, open=(2, 8, 0.15)),
                          "Fanfare": dict(attack=0.025, open=(4, 20, 0.06)), "Flugel": dict(open=(1.5, 7, 0.1), attack=0.07)}),
    "trombone": _voice("Brass", "Trombone", 57, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.12, open=(2, 12, 0.14), vibrato=(5.0, 9, 0.4),
                       breath=0.012, body="horn", body_mix=0.5, presets={"Mellow": dict(open=(1.5, 7, 0.2)), "Blare": dict(open=(3, 18, 0.08)), "Slide-ish": dict(attack=0.15)}),
    "french_horn": _voice("Brass", "French horn", 60, spectrum="saw", floor=1.0, decay=0.0, attack=0.1, release=0.18, open=(1.5, 8, 0.2), vibrato=(4.8, 8, 0.5),
                          breath=0.01, body="horn", body_mix=0.6, presets={"Heroic": dict(open=(2.5, 12, 0.12), attack=0.07), "Soft": dict(open=(1.2, 5, 0.25), attack=0.16)}),
    "tuba": _voice("Brass", "Tuba", 58, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.12, open=(1.2, 5, 0.15), body="bass", body_mix=0.4,
                   presets={"Oompah": dict(attack=0.02, decay=4.0, floor=0.3), "Sousa": dict(open=(1.5, 7, 0.1))}),
    "brass_section": _voice("Brass", "Brass section", 61, spectrum="saw", floor=1.0, decay=0.0, attack=0.06, release=0.14, open=(2.5, 15, 0.1), res=0.5,
                            unison=[-16, -5, 6, 17], breath=0.01, body="horn", body_mix=0.4, presets={"Stab": dict(attack=0.012, decay=4.0, floor=0.0, release=0.1),
                                                                                                         "Swell": dict(attack=0.4, open=(1.5, 16, 0.5)), "Big band": dict(open=(3, 18, 0.08))}),

    # ------------------------------------------------------------------ Woodwinds
    "piccolo": _voice("Woodwinds", "Piccolo", 72, spectrum=[1, .3, .08], floor=1.0, decay=0.0, attack=0.04, release=0.08, vibrato=(5.6, 10, 0.25), breath=0.07,
                      presets={"Pure": dict(spectrum=[1, .1], breath=0.03), "Bright": dict(spectrum=[1, .5, .2, .1])}),
    "clarinet": _voice("Woodwinds", "Clarinet", 71, spectrum=[1, 0, .75, 0, .5, 0, .3, 0, .2], floor=1.0, decay=0.0, attack=0.05, release=0.09, vibrato=(5.0, 7, 0.35),
                       breath=0.025, body="reed", body_mix=0.35, presets={"Warm": dict(spectrum=[1, 0, .4, 0, .2, 0, .1]), "Jazz": dict(vibrato=(5.6, 14, 0.2)), "Squeak": dict(spectrum=[1, .2, .9, .1, .7, .1, .5])}),
    "oboe": _voice("Woodwinds", "Oboe", 68, spectrum=[.6, 1, .9, .7, .6, .5, .35, .25, .15], floor=1.0, decay=0.0, attack=0.05, release=0.09, vibrato=(5.5, 12, 0.25),
                   formants=[(1100, 400, 1.0), (2600, 600, 0.6)], breath=0.02, body="reed", body_mix=0.35, presets={"Soft": dict(attack=0.1), "English horn": dict(formants=[(800, 300, 1.0), (1900, 500, 0.6)])}),
    "bassoon": _voice("Woodwinds", "Bassoon", 70, spectrum=[1, .9, .7, .6, .45, .3, .2, .12], floor=1.0, decay=0.0, attack=0.06, release=0.1, vibrato=(4.8, 8, 0.4),
                      formants=[(500, 250, 1.0), (1200, 400, 0.5)], breath=0.02, body="reed", body_mix=0.4, presets={"Staccato": dict(attack=0.015, decay=5.0, floor=0.2)}),
    "alto_sax": _voice("Woodwinds", "Alto sax", 65, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.1, open=(2.5, 11, 0.1), vibrato=(5.4, 14, 0.3),
                       breath=0.04, formants=[(800, 400, 1.0), (1800, 700, 0.7)], body="reed", body_mix=0.4, presets={
                           "Smooth": dict(breath=0.02, open=(2, 7, 0.15)), "Growl": dict(drive=0.5, breath=0.06), "Breathy": dict(breath=0.12)}),
    "tenor_sax": _voice("Woodwinds", "Tenor sax", 66, spectrum="saw", floor=1.0, decay=0.0, attack=0.05, release=0.11, open=(2, 9, 0.12), vibrato=(5.0, 14, 0.35),
                        breath=0.05, formants=[(600, 350, 1.0), (1500, 600, 0.7)], body="reed", body_mix=0.45, presets={
                            "Smooth": dict(breath=0.025), "Honk": dict(drive=0.55), "Breathy": dict(breath=0.14)}),
    "recorder": _voice("Woodwinds", "Recorder", 74, spectrum=[1, .12, .05], floor=1.0, decay=0.0, attack=0.05, release=0.08, vibrato=(5.0, 6, 0.5), breath=0.05,
                       presets={"Soft": dict(breath=0.08), "Bright": dict(spectrum=[1, .3, .15])}),

    # ------------------------------------------------------------------ Mallets
    "vibraphone": _voice("Mallets", "Vibraphone", 11, ratios=[1, 4.0, 10.0], spectrum=[1, .3, .08], decay=1.0, bright=0.5, floor=0.0, attack=0.002, release=0.5,
                         tremolo=(5.0, 0.3), presets={"Still": dict(tremolo=None), "Slow": dict(tremolo=(3.0, 0.4)), "Hard": dict(spectrum=[1, .6, .3])}),
    "xylophone": _voice("Mallets", "Xylophone", 13, ratios=[1, 3.0, 6.0], spectrum=[1, .5, .2], decay=6.0, bright=0.5, floor=0.0, attack=0.001, release=0.06,
                        noise=0.12, noise_decay=100, presets={"Wood block": dict(ratios=[1, 2.0, 4.0], decay=12.0), "Soft": dict(spectrum=[1, .2, .05])}),
    "glockenspiel": _voice("Mallets", "Glockenspiel", 9, ratios=[1, 2.76, 5.4, 8.9], spectrum=[1, .5, .3, .15], decay=1.6, bright=0.4, floor=0.0, attack=0.001,
                           release=0.5, presets={"Bright": dict(spectrum=[1, .8, .6, .4]), "Soft": dict(decay=1.0)}),
    "steel_drum": _voice("Mallets", "Steel drum", 114, ratios=[1, 2.0, 3.0, 4.0], spectrum=[1, .6, .3, .2], decay=2.2, bright=0.4, floor=0.0, attack=0.002,
                         release=0.3, presets={"Bright": dict(spectrum=[1, .9, .6, .4]), "Mellow": dict(decay=1.6, spectrum=[1, .3, .1])}),
    "kalimba": _voice("Mallets", "Kalimba", 108, ratios=[1, 5.4, 11.0], spectrum=[1, .35, .1], decay=2.6, bright=0.4, floor=0.0, attack=0.001, release=0.25,
                      noise=0.06, noise_decay=80, presets={"Bright": dict(spectrum=[1, .6, .3]), "Soft": dict(decay=1.8)}),
    "tubular_bell": _voice("Mallets", "Tubular bells", 14, ratios=[1, 2.0, 3.0, 4.2, 5.4, 6.8], spectrum=[1, .7, .5, .35, .25, .15], decay=0.6, bright=0.2, floor=0.0,
                           attack=0.002, release=1.0, presets={"Church": dict(decay=0.35), "Short": dict(decay=1.6)}),

    # ------------------------------------------------------------------ World
    "sitar": _string("World", "Sitar", 104, 3.5, 0.22, "sitar", pick=0.1, body_mix=0.8, drive=0.35, courses=[(0, 1.0), (1200, 0.35)], release=0.4,
                     presets={"Mellow": dict(drive=0.15, soft=0.32), "Buzzy": dict(drive=0.6)}),
    "koto": _string("World", "Koto", 107, 2.0, 0.28, "wood", pick=0.15, body_mix=0.6, presets={"Soft": dict(soft=0.4), "Bright": dict(soft=0.2)}),
    "shamisen": _string("World", "Shamisen", 106, 1.0, 0.22, "small", pick=0.1, body_mix=0.8, drive=0.2, presets={"Mellow": dict(soft=0.35)}),
    "oud": _string("World", "Oud", 105, 1.8, 0.34, "guitar", pick=0.25, body_mix=0.7, courses=[(-4, 1.0), (4, 0.9)], presets={"Soft": dict(soft=0.45), "Bright": dict(soft=0.24)}),
    "bagpipe": _voice("World", "Bagpipes", 109, spectrum=[1, .9, .8, .7, .6, .5, .4, .3, .2], floor=1.0, decay=0.0, attack=0.05, release=0.04, unison=[-3, 3],
                      formants=[(900, 400, 1.0), (2000, 600, 0.8)], breath=0.02, presets={"Highland": dict(attack=0.03), "Soft": dict(spectrum=[1, .5, .3, .2])}),
    "harmonica": _voice("World", "Harmonica", 22, spectrum=[1, .6, .7, .4, .4, .3, .2], floor=1.0, decay=0.0, attack=0.04, release=0.07, unison=[-6, 6],
                        vibrato=(5.2, 10, 0.4), breath=0.04, body="small", body_mix=0.3, presets={"Blues": dict(drive=0.35), "Soft": dict(breath=0.02)}),
    "erhu": _voice("World", "Erhu", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.06, release=0.12, vibrato=(5.8, 30, 0.1), open=(3, 9, 0.15),
                   formants=[(900, 500, 1.0), (2200, 700, 0.7)], breath=0.025, presets={"Weep": dict(vibrato=(6.2, 45, 0.05)), "Calm": dict(vibrato=(5.0, 14, 0.4))}),
    "didgeridoo": _voice("World", "Drone tube", 58, spectrum=[1, .8, .6, .4, .3, .2], floor=1.0, decay=0.0, attack=0.12, release=0.2, formants=[(350, 150, 1.0), (1200, 400, 0.6)],
                         tremolo=(4.0, 0.25), breath=0.03, presets={"Rhythmic": dict(tremolo=(8.0, 0.6)), "Smooth": dict(tremolo=None)}),
    "shakuhachi": _voice("World", "Bamboo flute", 77, spectrum=[1, .4, .12], floor=1.0, decay=0.0, attack=0.09, release=0.14, vibrato=(4.6, 16, 0.3), breath=0.12,
                         presets={"Airy": dict(breath=0.2), "Clear": dict(breath=0.05)}),
    "ocarina": _voice("World", "Ocarina", 79, spectrum=[1, .08], floor=1.0, decay=0.0, attack=0.06, release=0.1, vibrato=(5.0, 8, 0.4), breath=0.03,
                      presets={"Soft": dict(breath=0.05), "Pure": dict(breath=0.0)}),

    # ------------------------------------------------------------------ Voices
    "choir_ah": _voice("Voices", "Choir (ah)", 52, spectrum="saw", floor=1.0, decay=0.0, attack=0.25, release=0.45, unison=[-16, -6, 5, 15], formants=AH,
                       vibrato=(5.0, 14, 0.35), breath=0.012, presets={"Soft": dict(attack=0.5), "Big": dict(unison=[-28, -14, -4, 6, 16, 29]), "Male": dict(formants=up(AH, 0.85)),
                                                                        "Female": dict(formants=up(AH, 1.15))}),
    "choir_oo": _voice("Voices", "Choir (oo)", 53, spectrum="saw", floor=1.0, decay=0.0, attack=0.3, release=0.5, unison=[-15, -5, 6, 16], formants=OO,
                       vibrato=(5.0, 12, 0.4), breath=0.01, presets={"Soft": dict(attack=0.55), "Male": dict(formants=up(OO, 0.85)), "Female": dict(formants=up(OO, 1.15))}),
    "male_voice": _voice("Voices", "Solo voice (low)", 54, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.15, formants=AH, vibrato=(5.2, 20, 0.3),
                         breath=0.02, presets={"Oo": dict(formants=OO), "Ee": dict(formants=EE), "Eh": dict(formants=EH), "Oh": dict(formants=OH)}),
    "female_voice": _voice("Voices", "Solo voice (high)", 54, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.15, formants=up(AH, 1.2), vibrato=(5.4, 22, 0.3),
                           breath=0.02, presets={"Oo": dict(formants=up(OO, 1.2)), "Ee": dict(formants=up(EE, 1.2)), "Eh": dict(formants=up(EH, 1.2)), "Oh": dict(formants=up(OH, 1.2))}),
    "hum": _voice("Voices", "Humming", 54, spectrum="saw", floor=1.0, decay=0.0, attack=0.12, release=0.2, formants=[(250, 80, 1.0), (1200, 300, 0.12)],
                  vibrato=(5.0, 14, 0.3), breath=0.01, presets={"Soft": dict(attack=0.25), "Nasal": dict(formants=[(250, 80, 1.0), (1000, 250, 0.4)])}),
    "whistle": _voice("Voices", "Whistle", 78, spectrum=[1, .04], floor=1.0, decay=0.0, attack=0.07, release=0.1, vibrato=(5.6, 14, 0.3), breath=0.06,
                      presets={"Pure": dict(breath=0.02), "Airy": dict(breath=0.14)}),
    "robot_voice": _voice("Voices", "Robot voice", 55, spectrum="pulse", pulse=0.3, floor=1.0, decay=0.0, attack=0.02, release=0.06, formants=AH, presets={
        "Ee": dict(formants=EE), "Oo": dict(formants=OO), "Buzz": dict(spectrum="saw"), "Vocoder-ish": dict(unison=[-3, 3], formants=EH)}),

    # ------------------------------------------------------------------ added in 0.14.0
    "theremin": _voice("Synth leads", "Theremin-style lead", 80, spectrum=[1, .06], floor=1.0, decay=0.0, attack=0.1, release=0.16, vibrato=(6.0, 34, 0.18),
                       breath=0.004, presets={"Steady": dict(vibrato=(5.0, 10, 0.3)), "Wobbly": dict(vibrato=(6.5, 60, 0.1)), "Warm": dict(spectrum=[1, .2, .06])}),
    "gospel_choir": _voice("Voices", "Gospel choir (oh)", 52, spectrum="saw", floor=1.0, decay=0.0, attack=0.18, release=0.4, unison=[-18, -8, 4, 14, 22], formants=OH,
                           vibrato=(5.6, 20, 0.3), breath=0.012, presets={"Soft": dict(attack=0.4), "Ah": dict(formants=AH), "Bright": dict(formants=up(OH, 1.15))}),
    "kids_choir": _voice("Voices", "Children's choir", 52, spectrum="saw", floor=1.0, decay=0.0, attack=0.15, release=0.35, unison=[-14, -4, 6, 13], formants=up(AH, 1.45),
                         vibrato=(5.8, 12, 0.35), breath=0.015, presets={"Oo": dict(formants=up(OO, 1.45)), "Soft": dict(attack=0.35), "Ee": dict(formants=up(EE, 1.45))}),
    "vowel_pad": _voice("Voices", "Vowel pad", 89, spectrum="saw", floor=1.0, decay=0.0, attack=0.6, release=1.0, unison=[-12, -4, 5, 13], formants=EH,
                        vibrato=(4.5, 8, 0.6), breath=0.01, presets={"Open": dict(formants=AH), "Dark": dict(formants=OO), "Bright": dict(formants=EE)}),
    "overtone_voice": _voice("Voices", "Overtone singing", 78, spectrum="saw", floor=1.0, decay=0.0, attack=0.12, release=0.2, formants=[(1900, 60, 1.0), (300, 60, 0.15)],
                             vibrato=(4.0, 6, 0.5), breath=0.01, presets={"Higher": dict(formants=[(2800, 60, 1.0), (300, 60, 0.15)]), "Lower": dict(formants=[(1200, 60, 1.0), (300, 60, 0.2)])}),
    "dulcimer": _string("World", "Hammered dulcimer", 15, 2.4, 0.3, "wood", pick=0.18, body_mix=0.6, courses=[(-7, 1.0), (7, 0.9)], release=0.4,
                        presets={"Soft": dict(soft=0.45), "Bright": dict(soft=0.2), "Wide": dict(courses=[(-14, 1.0), (14, 0.9)])}),
    "balalaika": _string("World", "Balalaika", 105, 1.3, 0.24, "small", pick=0.15, body_mix=0.8, courses=[(-3, 1.0), (3, 0.8)],
                         presets={"Mellow": dict(soft=0.4), "Tremolo-ish": dict(courses=[(-9, 1.0), (9, 1.0)])}),
    "pedal_steel": _string("Guitars and plucked", "Pedal steel", 26, 3.2, 0.32, "guitar", pick=0.08, body_mix=0.6, release=0.6, courses=[(-5, 1.0), (5, 0.7)],
                           presets={"Sweet": dict(soft=0.45), "Bright": dict(soft=0.2), "Long": dict(ring=5.0)}),
    "analog_brass": _voice("Brass", "Analog brass", 62, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.14, unison=[-9, 0, 9], open=(2, 6, 0.1),
                           presets={"Stab": dict(attack=0.015, floor=0.2, decay=2.0), "Soft": dict(attack=0.14), "Wide": dict(unison=[-20, -9, 0, 9, 20])}),
    "sine_sub": _voice("Bass", "Sine sub", 38, spectrum=[1, .04], decay=0.8, floor=0.7, attack=0.006, release=0.12,
                       presets={"Long": dict(decay=0.3, floor=0.9), "Short": dict(decay=2.0, floor=0.1), "Warm": dict(spectrum=[1, .2, .05])}),
    "square_bass": _voice("Bass", "Square bass", 38, spectrum="pulse", pulse=0.5, decay=0.5, bright=1.8, floor=0.5, attack=0.004, release=0.08,
                          presets={"Thin": dict(pulse=0.25), "Fat": dict(unison=[-6, 6]), "Pluck": dict(floor=0.1, decay=1.5)}),
    "steel_pan": _voice("Mallets", "Steel pan", 114, ratios=[1, 2.0, 3.0, 4.2], spectrum=[1, .5, .25, .15], decay=1.6, bright=0.35, attack=0.002, release=0.3, floor=0.0,
                         presets={"Bright": dict(spectrum=[1, .8, .5, .3]), "Soft": dict(decay=1.0), "Ring": dict(decay=2.6)}),
    "chapel_bells": _voice("Mallets", "Chapel bells", 14, ratios=[1, 2.76, 5.4, 8.93], spectrum=[1, .55, .35, .2], decay=5.0, bright=0.25, attack=0.001, release=1.0, floor=0.0,
                            presets={"Short": dict(decay=2.5), "Bright": dict(spectrum=[1, .8, .6, .4]), "Dark": dict(spectrum=[1, .3, .1, .05])}),
    "glass_harmonica": _voice("Mallets", "Glass harmonica", 98, ratios=[1, 2.7, 5.1], spectrum=[1, .25, .08], decay=0.6, bright=0.4, floor=0.6, attack=0.12, release=1.1,
                              presets={"Pure": dict(spectrum=[1, .05]), "Shimmer": dict(unison=[-4, 4]), "Quick": dict(attack=0.03, release=0.5)}),
    # ------------------------------------------------------------------ added in 0.15.0
    "honky_tonk": _voice("Keys", "Honky-tonk piano", 3, spectrum="saw", decay=2.2, bright=0.6, attack=0.002, release=0.15, noise=0.08, noise_decay=80,
                         floor=0.0, unison=[-14, 9], body="wood", body_mix=0.4, presets={"Saloon": dict(unison=[-24, 16]), "Tamer": dict(unison=[-6, 5]),
                                                                                   "Bright": dict(bright=0.3)}),
    "church_organ_soft": _voice("Keys", "Drawbar organ", 17, spectrum=[1, .8, .0, .6, .0, .4, .0, .3], floor=1.0, decay=0.0, attack=0.012, release=0.06,
                                tremolo=(6.5, 0.1), presets={"Jazz": dict(spectrum=[1, .5, .9, .2, .0, .3]), "Rock": dict(spectrum=[1, .9, .9, .8, .5, .5], drive=0.3),
                                                           "Mellow": dict(spectrum=[1, .3, .0, .15])}),
    "nylon_lute": _string(G, "Lute", 24, 1.8, 0.3, "wood", pick=0.2, courses=[(-6, 1.0), (6, 0.8)], presets={"Soft": dict(soft=0.45), "Bright": dict(soft=0.2),
                                                                                                        "Long": dict(ring=3.0)}),
    "supersaw_lead": _voice("Synth leads", "Supersaw trance lead", 81, spectrum="saw", floor=1.0, decay=0.0, attack=0.012, release=0.22,
                            unison=[-24, -14, -6, 0, 6, 14, 24], open=(2, 8, 0.05), presets={"Soft": dict(attack=0.05, unison=[-10, 0, 10]),
                                                                                              "Wide": dict(unison=[-34, -20, -8, 0, 8, 20, 34]), "Pluck": dict(floor=0.15, decay=3.0)}),
    "pwm_pad": _voice("Synth pads", "Moving pulse pad", 90, spectrum="pulse", pulse=0.35, floor=1.0, decay=0.0, attack=0.7, release=1.2, unison=[-9, 0, 9],
                      vibrato=(0.35, 6, 0.0), presets={"Slow": dict(attack=1.4), "Dark": dict(pulse=0.2), "Wide": dict(unison=[-16, -6, 6, 16])}),
    "cinematic_pad": _voice("Synth pads", "Cinematic pad", 95, spectrum="saw", floor=1.0, decay=0.0, attack=1.1, release=1.8, unison=[-20, -9, 0, 9, 20],
                            open=(1.5, 3, 0.3), presets={"Dark": dict(open=(1.0, 2, 0.3)), "Rise": dict(attack=2.4), "Airy": dict(spectrum=[1, .4, .15], breath=0.02)}),
    "bubble_arp": _voice("Synth plucks and arps", "Bubble arp", 99, spectrum="sine", fm=(1.0, 2.5, 4.0), decay=5.0, floor=0.0, attack=0.002, release=0.1,
                         presets={"Glassy": dict(fm=(1.0, 3.5, 7.0)), "Soft": dict(fm=(1.0, 1.2, 2.0)), "Long": dict(decay=2.5)}),
    "wobble_bass": _voice("Bass", "Wobble bass", 38, spectrum="saw", floor=1.0, decay=0.0, attack=0.006, release=0.1, unison=[-8, 8], open=(1, 5, 0.1),
                          vibrato=(3.0, 25, 0.0), presets={"Fast": dict(vibrato=(6.0, 25, 0.0)), "Slow": dict(vibrato=(1.5, 35, 0.0)), "Growl": dict(drive=0.4)}),
    "pan_flute": _voice("Woodwinds", "Pan flute", 75, spectrum=[1, .06, .03], floor=1.0, decay=0.0, attack=0.06, release=0.12, vibrato=(5.0, 5, 0.5), breath=0.09,
                        presets={"Airy": dict(breath=0.16), "Pure": dict(breath=0.04), "Hollow": dict(spectrum=[1, .0, .08])}),
    "english_horn": _voice("Woodwinds", "English horn", 69, spectrum=[1, .7, .85, .45, .35, .25, .15], floor=1.0, decay=0.0, attack=0.05, release=0.1,
                           vibrato=(5.0, 14, 0.4), breath=0.02, body="reed", body_mix=0.3, presets={"Soft": dict(attack=0.1), "Nasal": dict(spectrum=[1, .9, 1, .6, .5, .3])}),
    "cowbell_tuned": _voice("Mallets", "Tuned cowbell", 113, ratios=[1, 1.51, 2.16], spectrum=[1, .7, .4], decay=3.5, bright=0.5, attack=0.001, release=0.1, floor=0.0,
                            presets={"High": dict(ratios=[1, 1.6, 2.3]), "Dull": dict(spectrum=[1, .3, .1])}),
    "taiko_tone": _voice("World", "Taiko drum tone", 116, ratios=[1, 1.5, 2.1], spectrum=[1, .5, .25], decay=2.8, bright=0.3, attack=0.002, release=0.25, floor=0.0,
                         noise=0.2, noise_decay=60, presets={"Deep": dict(decay=2.0), "Tight": dict(decay=4.0)}),
    # ---- added in 0.22.0
    "windup_box": _voice("Mallets", "Wind-up box", 10, ratios=[1, 2.76, 5.4], spectrum=[1, .4, .2], decay=2.4, bright=0.35, floor=0.0, attack=0.001, release=0.4,
                        presets={"Slow": dict(decay=1.4), "Bright": dict(spectrum=[1, .7, .4]), "Tiny": dict(ratios=[1, 3.2, 7.0], decay=3.2)}),
    "handbells": _voice("Mallets", "Handbells", 112, ratios=[1, 2.76, 5.4, 8.93, 13.3], spectrum=[1, .6, .4, .25, .15], decay=0.7, bright=0.4, floor=0.0,
                            attack=0.001, release=1.2, presets={"Dark": dict(spectrum=[1, .3, .1]), "Ring": dict(decay=0.35), "Church": dict(release=2.0)}),
    "handpan": _voice("World", "Handpan", 114, ratios=[1, 2.0, 3.0], spectrum=[1, .5, .2], decay=2.8, bright=0.35, floor=0.0, attack=0.002, release=0.5,
                      presets={"Soft": dict(spectrum=[1, .3, .1]), "Open": dict(decay=1.8), "Bright": dict(spectrum=[1, .7, .4])}),
    "string_machine": _voice("Synth pads", "String machine", 50, spectrum="saw", floor=1.0, decay=0.0, attack=0.35, release=0.7, unison=[-12, 0, 12],
                             open=(1.2, 3, 0.3), presets={"Slow": dict(attack=0.9), "Dark": dict(open=(0.8, 2, 0.3)), "Wide": dict(unison=[-18, -7, 7, 18])}),
    "squelch_bass": _voice("Bass", "Squelch bass", 38, spectrum="saw", floor=0.3, decay=6.0, attack=0.003, release=0.08, open=(1.5, 6, 0.1), drive=0.3,
                        presets={"Squelch": dict(open=(2.5, 9, 0.1)), "Round": dict(drive=0.1, open=(1.0, 4, 0.1)), "Long": dict(decay=2.5)}),
    "square_arp": _voice("Synth plucks and arps", "Square arp", 80, spectrum="square", floor=0.0, decay=5.0, attack=0.001, release=0.05,
                       presets={"Long": dict(decay=2.5), "Thin": dict(spectrum="pulse", pulse=0.25), "Soft": dict(spectrum="tri")}),
    # ---- added in 0.24.0
    "singing_bowl": _voice("World", "Singing bowl", 112, ratios=[1, 2.71, 5.15], spectrum=[1, .5, .25], decay=0.5, bright=0.2, floor=0.0, attack=0.02, release=2.5,
                           presets={"Small": dict(ratios=[1, 2.9, 5.6], release=1.6), "Deep": dict(spectrum=[1, .3, .1]), "Struck": dict(attack=0.002)}),
    "tin_whistle": _voice("World", "Tin whistle", 78, spectrum=[1, .12, .05], floor=1.0, decay=0.0, attack=0.04, release=0.12, noise=0.05,
                          presets={"Soft": dict(attack=0.08), "Breathy": dict(noise=0.15), "Bright": dict(spectrum=[1, .3, .1])}),
    "ice_bells": _voice("Mallets", "Ice bells", 14, ratios=[1, 3.0, 7.2, 11.0], spectrum=[1, .45, .3, .15], decay=1.0, bright=0.5, floor=0.0, attack=0.001, release=1.5,
                        presets={"Short": dict(release=0.5), "Dark": dict(spectrum=[1, .25, .1, .05]), "Wide": dict(unison=[-6, 6])}),
    "dream_pad": _voice("Synth pads", "Cloud pad", 89, spectrum="tri", floor=1.0, decay=0.0, attack=1.1, release=1.6, unison=[-9, -3, 4, 10],
                        presets={"Slower": dict(attack=1.8), "Open": dict(open=(1.0, 3, 0.4)), "Thin": dict(unison=[-4, 4])}),
    "synth_pluck_bass": _voice("Bass", "Synth pluck bass", 33, spectrum="saw", floor=0.0, decay=5.0, attack=0.002, release=0.12, open=(1.2, 8, 0.1),
                         presets={"Round": dict(spectrum="tri"), "Long": dict(decay=2.5), "Dirty": dict(drive=0.4)}),
    "bright_pluck": _voice("Synth plucks and arps", "Bright pluck", 84, spectrum="saw", floor=0.0, decay=6.0, attack=0.001, release=0.08, open=(1.5, 10, 0.1),
                           presets={"Soft": dict(spectrum="square"), "Long": dict(decay=3.0), "Wide": dict(unison=[-8, 8])}),
    # ---- added in 0.25.0
    "bowed_saw": _voice("World", "Bowed saw", 41, spectrum=[1, .12, .04], floor=1.0, decay=0.0, attack=0.25, release=0.35, vibrato=(5.2, 34, 0.35), breath=0.01,
                        presets={"Eerie": dict(vibrato=(6.0, 60, 0.2)), "Steady": dict(vibrato=(4.0, 10, 0.5)), "Slow": dict(attack=0.6)}),
    "kora_harp": _voice("World", "Kora", 46, ratios=[1, 2.0, 3.01, 4.02], spectrum=[1, .5, .3, .15], decay=2.4, bright=0.45, floor=0.0, attack=0.002, release=0.4,
                        presets={"Soft": dict(spectrum=[1, .3, .1, .05]), "Bright": dict(spectrum=[1, .7, .5, .3]), "Ring": dict(release=1.2)}),
    "lofi_keys": _voice("Keys", "Lo-fi keys", 4, ratios=[1, 2.0, 3.0, 4.01], spectrum=[1, .35, .15, .08], decay=2.0, bright=0.4, floor=0.0, attack=0.004, release=0.3,
                        tremolo=(4.2, 0.12), noise=0.03, presets={"Dusty": dict(noise=0.08), "Warm": dict(spectrum=[1, .2, .05, .02]), "Wobbly": dict(tremolo=(2.5, 0.3))}),
    "horn_lead": _voice("Synth leads", "Horn lead", 62, spectrum="saw", floor=1.0, decay=0.0, attack=0.08, release=0.18, unison=[-6, 0, 6], open=(1.6, 4, 0.2),
                           presets={"Soft": dict(attack=0.15), "Stab": dict(attack=0.01, release=0.08), "Big": dict(unison=[-12, -4, 4, 12])}),
    "glass_lead": _voice("Synth leads", "Glass lead", 83, ratios=[1, 2.0, 3.0, 5.0], spectrum=[1, .4, .3, .2], floor=1.0, decay=0.0, attack=0.02, release=0.3,
                         vibrato=(5.0, 12, 0.3), presets={"Soft": dict(spectrum=[1, .2, .1, .05]), "Icy": dict(spectrum=[1, .6, .5, .4]), "Plain": dict(vibrato=None)}),
    "pulse_sub": _voice("Bass", "Pulse sub", 39, spectrum="pulse", pulse=0.35, floor=0.4, decay=5.0, attack=0.004, release=0.1, open=(1.0, 3, 0.1),
                        presets={"Wide": dict(pulse=0.5), "Thin": dict(pulse=0.2), "Short": dict(decay=9.0)}),
    # ---- added in 0.26.0
    "tongue_drum": _voice("World", "Tongue drum", 114, ratios=[1, 1.5, 2.0], spectrum=[1, .35, .15], decay=3.2, bright=0.3, floor=0.0, attack=0.002, release=0.5,
                          presets={"Deep": dict(decay=2.2), "Bright": dict(spectrum=[1, .6, .3]), "Soft": dict(attack=0.01, spectrum=[1, .2, .05])}),
    "choir_ooh": _voice("Voices", "Choir ooh", 53, spectrum="saw", floor=1.0, decay=0.0, attack=0.3, release=0.5, unison=[-8, 0, 8], formants=[(400, 120, 1.0), (800, 150, 0.6)],
                        presets={"Slow": dict(attack=0.7), "Bright": dict(formants=[(500, 140, 1.0), (1500, 200, 0.7)]), "Wide": dict(unison=[-14, -5, 5, 14])}),
    "fm_epiano": _voice("Keys", "FM electric piano", 5, ratios=[1, 2.0, 14.0], spectrum=[1, .5, .08], decay=2.2, bright=0.45, floor=0.0, attack=0.002, release=0.35,
                        presets={"Soft": dict(spectrum=[1, .3, .03]), "Bell": dict(ratios=[1, 3.0, 14.0]), "Long": dict(decay=1.2)}),
    "sweep_lead": _voice("Synth leads", "Sweep lead", 81, spectrum="saw", floor=1.0, decay=0.0, attack=0.02, release=0.2, open=(2.2, 3, 0.25), unison=[-5, 5],
                         presets={"Slow": dict(open=(1.4, 3, 0.8)), "Bright": dict(open=(3.0, 5, 0.25)), "Mono": dict(unison=[])}),
    "rain_chimes": _voice("Mallets", "Rain chimes", 14, ratios=[1, 2.9, 5.1, 8.3], spectrum=[1, .45, .3, .2], decay=0.6, bright=0.5, floor=0.0, attack=0.001, release=2.0,
                          presets={"Short": dict(release=0.8), "Deep": dict(spectrum=[1, .25, .1, .05]), "Bright": dict(spectrum=[1, .7, .5, .35])}),
    "sub_drone": _voice("Synth pads", "Sub drone", 89, spectrum=[1, .3, .08], floor=1.0, decay=0.0, attack=1.4, release=2.0, unison=[-4, 0, 4],
                        presets={"Warm": dict(spectrum=[1, .5, .2]), "Fast": dict(attack=0.4), "Wide": dict(unison=[-10, -3, 3, 10])}),
    # ---- added in 0.27.0
    "zither": _string("World", "Zither", 15, 2.6, 0.3, "wood", pick=0.12, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.15), "Long": dict(ring=4.0)}),
    "autoharp": _string(G, "Autoharp", 46, 2.2, 0.25, "wood", pick=0.15, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.12), "Long": dict(ring=3.6)}),
    "mellow_horn": _voice("Brass", "Mellow horn", 60, spectrum=[1, .5, .25, .12], floor=1.0, decay=0.0, attack=0.1, release=0.2, vibrato=(5.0, 10, 0.4),
                          presets={"Soft": dict(attack=0.18), "Bright": dict(spectrum=[1, .7, .5, .3]), "Stab": dict(attack=0.02, release=0.1)}),
    "wood_block": _voice("Mallets", "Wood block", 115, ratios=[1, 2.4, 4.1], spectrum=[1, .5, .2], decay=9.0, bright=0.4, floor=0.0, attack=0.001, release=0.05,
                         presets={"Low": dict(ratios=[1, 2.1, 3.6]), "Dry": dict(decay=14.0), "Ring": dict(decay=5.0)}),
    "cello_pizz": _string("Strings", "Cello pizzicato", 45, 0.9, 0.35, "wood", pick=0.2, presets={"Soft": dict(soft=0.55), "Bright": dict(soft=0.15), "Long": dict(ring=1.6)}),
    "glass_pluck": _voice("Synth plucks and arps", "Glass pluck", 98, ratios=[1, 3.0, 5.0], spectrum=[1, .5, .3], decay=4.0, bright=0.5, floor=0.0, attack=0.001, release=0.2,
                          presets={"Soft": dict(spectrum=[1, .2, .1]), "Long": dict(decay=2.0), "Icy": dict(spectrum=[1, .8, .6])}),
    # ---- added in 0.28.0
    "celtic_harp": _string("Strings", "Celtic harp", 46, 2.4, 0.3, "wood", pick=0.1, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.12), "Long": dict(ring=4.0)}),
    "reed_organ": _voice("Keys", "Reed organ", 20, spectrum=[1, .6, .5, .3, .2, .1], floor=1.0, decay=0.0, attack=0.05, release=0.12, tremolo=(5.0, 0.08),
                         presets={"Soft": dict(spectrum=[1, .3, .2, .1]), "Full": dict(spectrum=[1, .8, .7, .5, .3, .2]), "Still": dict(tremolo=None)}),
    "tape_piano": _voice("Keys", "Tape piano", 0, ratios=[1, 2.0, 3.0, 4.0, 5.0], spectrum=[1, .5, .3, .15, .08], decay=3.0, bright=0.5, floor=0.0, attack=0.003, release=0.3,
                         tremolo=(3.4, 0.1), noise=0.02, presets={"Warm": dict(spectrum=[1, .3, .1, .05, .02]), "Worn": dict(tremolo=(2.2, 0.25), noise=0.06), "Bright": dict(bright=0.9)}),
    "whistle_lead": _voice("Synth leads", "Whistle lead", 78, spectrum=[1, .05], floor=1.0, decay=0.0, attack=0.03, release=0.15, vibrato=(5.5, 14, 0.3), breath=0.015,
                           presets={"Plain": dict(vibrato=None), "Wobbly": dict(vibrato=(6.5, 40, 0.1)), "Breathy": dict(breath=0.08)}),
    "fm_marimba": _voice("Mallets", "FM marimba", 12, ratios=[1, 3.9, 9.8], spectrum=[1, .5, .1], decay=5.0, bright=0.4, floor=0.0, attack=0.001, release=0.08,
                         presets={"Soft": dict(spectrum=[1, .25, .05]), "Long": dict(decay=3.0), "Hollow": dict(ratios=[1, 3.0, 7.0])}),
    "bell_pad": _voice("Synth pads", "Bell pad", 88, ratios=[1, 2.0, 3.0, 4.2], spectrum=[1, .4, .3, .2], floor=1.0, decay=0.0, attack=0.5, release=1.2, unison=[-6, 0, 6],
                       presets={"Slow": dict(attack=1.0), "Dark": dict(spectrum=[1, .2, .1, .05]), "Bright": dict(spectrum=[1, .6, .5, .4])}),
    # ---- added in 0.29.0
    "duduk": _voice("Woodwinds", "Duduk", 109, spectrum=[1, .08, .5, .06, .3, .04], floor=1.0, decay=0.0, attack=0.08, release=0.2, vibrato=(5.0, 12, 0.4), breath=0.02,
                    presets={"Soft": dict(spectrum=[1, .05, .25, .03]), "Plain": dict(vibrato=None), "Airy": dict(breath=0.07)}),
    "melodica": _voice("Keys", "Melodica", 22, spectrum=[1, .5, .35, .2, .1], floor=1.0, decay=0.0, attack=0.03, release=0.1, breath=0.012,
                       presets={"Soft": dict(spectrum=[1, .3, .15]), "Reedy": dict(spectrum=[1, .7, .6, .4, .3]), "Airy": dict(breath=0.06)}),
    "flugelhorn": _voice("Brass", "Flugelhorn", 56, spectrum=[1, .35, .12, .05], floor=1.0, decay=0.0, attack=0.07, release=0.18, vibrato=(5.2, 9, 0.5),
                         presets={"Soft": dict(attack=0.14), "Bright": dict(spectrum=[1, .55, .3, .15]), "Plain": dict(vibrato=None)}),
    "tremolo_strings": _voice("Strings", "Tremolo strings", 44, spectrum="saw", floor=1.0, decay=0.0, attack=0.12, release=0.3, tremolo=(9.0, 0.45), unison=[-6, 6],
                              presets={"Slow": dict(tremolo=(6.0, 0.4)), "Fast": dict(tremolo=(12.0, 0.5)), "Soft": dict(attack=0.3)}),
    "lap_steel": _string(G, "Lap steel", 26, 2.8, 0.2, "wood", pick=0.1, vibrato=(5.0, 14, 0.5), presets={"Plain": dict(vibrato=None), "Soft": dict(soft=0.5), "Long": dict(ring=4.2)}),
    "cimbalom": _string("World", "Cimbalom", 15, 2.0, 0.12, "wood", pick=0.06, presets={"Soft": dict(soft=0.45), "Bright": dict(soft=0.05), "Long": dict(ring=3.2)}),
    # ---- added in 0.30.0
    "harmonium": _voice("Keys", "Harmonium", 20, spectrum=[1, .7, .5, .4, .25, .15], floor=1.0, decay=0.0, attack=0.06, release=0.15, unison=[-5, 5],
                        presets={"Soft": dict(spectrum=[1, .4, .25, .1]), "Full": dict(spectrum=[1, .9, .8, .6, .4, .3]), "Single": dict(unison=[])}),
    "cor_anglais": _voice("Woodwinds", "Cor anglais", 69, spectrum=[1, .15, .6, .1, .35, .05], floor=1.0, decay=0.0, attack=0.07, release=0.18, vibrato=(5.0, 10, 0.5), breath=0.015,
                          presets={"Soft": dict(spectrum=[1, .08, .3, .04]), "Plain": dict(vibrato=None), "Airy": dict(breath=0.07)}),
    "hurdy_gurdy": _voice("Strings", "Hurdy-gurdy", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.1, unison=[-8, 0, 8], noise=0.02,
                          presets={"Smooth": dict(noise=0.0), "Wide": dict(unison=[-14, -5, 5, 14]), "Mellow": dict(spectrum=[1, .5, .3, .15])}),
    "guzheng": _string("World", "Guzheng", 107, 2.8, 0.15, "wood", pick=0.08, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.05), "Long": dict(ring=4.4)}),
    "gong": _voice("Mallets", "Gong", 117, ratios=[1, 1.47, 2.09, 2.56, 3.7], spectrum=[1, .6, .5, .35, .25], decay=0.35, bright=0.4, floor=0.0, attack=0.004, release=3.0,
                   presets={"Small": dict(decay=0.8, release=1.6), "Deep": dict(ratios=[1, 1.35, 1.9, 2.4]), "Shimmer": dict(spectrum=[1, .8, .7, .6, .5])}),
    "pipa": _string(G, "Pipa", 106, 1.4, 0.2, "wood", pick=0.1, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.05), "Long": dict(ring=2.4)}),
    # ---- added in 0.31.0
    "dizi": _voice("Woodwinds", "Dizi", 77, spectrum=[1, .25, .12, .06], floor=1.0, decay=0.0, attack=0.04, release=0.12, vibrato=(5.5, 9, 0.5), breath=0.04,
                   presets={"Soft": dict(breath=0.02, attack=0.08), "Bright": dict(spectrum=[1, .5, .3, .15]), "Plain": dict(vibrato=None)}),
    "santoor": _string("World", "Santoor", 15, 2.4, 0.1, "wood", pick=0.05, presets={"Soft": dict(soft=0.45), "Bright": dict(soft=0.03), "Long": dict(ring=3.8)}),
    "soprano_sax": _voice("Woodwinds", "Soprano sax", 64, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.1, open=(2.6, 8, 0.1), vibrato=(5.5, 12, 0.35),
                          presets={"Soft": dict(open=(1.6, 6, 0.1)), "Edgy": dict(open=(3.6, 10, 0.1)), "Plain": dict(vibrato=None)}),
    "bass_clarinet": _voice("Woodwinds", "Bass clarinet", 71, spectrum=[1, 0, .7, 0, .45, 0, .25, 0, .15], floor=1.0, decay=0.0, attack=0.06, release=0.12, vibrato=(4.6, 6, 0.4),
                            presets={"Soft": dict(attack=0.12), "Hollow": dict(spectrum=[1, 0, .4, 0, .2]), "Plain": dict(vibrato=None)}),
    "muted_trumpet": _voice("Brass", "Muted trumpet", 59, spectrum=[.5, 1, .8, .5, .3, .2], floor=1.0, decay=0.0, attack=0.03, release=0.1, vibrato=(5.5, 8, 0.5),
                            presets={"Soft": dict(spectrum=[.5, 1, .5, .2]), "Bright": dict(spectrum=[.4, 1, 1, .8, .6, .4]), "Plain": dict(vibrato=None)}),
    "wurlitzer": _voice("Keys", "Wurlitzer", 4, ratios=[1, 2.0, 4.0], spectrum=[1, .55, .15], decay=2.4, bright=0.5, floor=0.0, attack=0.002, release=0.3, tremolo=(5.2, 0.12),
                        presets={"Clean": dict(tremolo=None), "Warm": dict(spectrum=[1, .3, .05]), "Bark": dict(spectrum=[1, .8, .35])}),
    # ---- added in 0.32.0
    "alto_flute": _voice("Woodwinds", "Alto flute", 73, spectrum=[1, .15, .05], floor=1.0, decay=0.0, attack=0.08, release=0.15, vibrato=(5.0, 9, 0.5), breath=0.05,
                         presets={"Soft": dict(attack=0.14, breath=0.03), "Plain": dict(vibrato=None), "Airy": dict(breath=0.1)}),
    "bandoneon": _voice("World", "Bandoneon", 23, spectrum=[1, .75, .55, .4, .25, .15], floor=1.0, decay=0.0, attack=0.05, release=0.12, tremolo=(4.4, 0.1), unison=[-4, 4],
                        presets={"Soft": dict(spectrum=[1, .4, .25, .1]), "Bright": dict(spectrum=[1, .95, .8, .6, .45, .3]), "Still": dict(tremolo=None)}),
    "cathedral_organ": _voice("Keys", "Cathedral organ", 19, spectrum=[1, .8, .6, .5, .4, .3, .2, .15], floor=1.0, decay=0.0, attack=0.06, release=0.5, unison=[-3, 3],
                              presets={"Soft": dict(spectrum=[1, .5, .3, .15]), "Full": dict(spectrum=[1, 1, .9, .8, .7, .5, .4, .3]), "Quick": dict(release=0.2)}),
    "resonator_guitar": _string(G, "Resonator guitar", 25, 2.0, 0.2, "wood", pick=0.2, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.05), "Long": dict(ring=3.4)}),
    "mellotron_flute": _voice("Keys", "Mellotron flute", 73, spectrum=[1, .2, .08], floor=1.0, decay=0.0, attack=0.05, release=0.25, vibrato=(4.0, 14, 0.2), tremolo=(3.0, 0.08), noise=0.015,
                              presets={"Worn": dict(noise=0.05, tremolo=(2.4, 0.2)), "Clean": dict(noise=0.0, tremolo=None), "Dark": dict(spectrum=[1, .1])}),
    "tape_strings": _voice("Strings", "Tape strings", 48, spectrum="saw", floor=1.0, decay=0.0, attack=0.18, release=0.4, unison=[-7, 0, 7], tremolo=(2.6, 0.1), noise=0.02,
                           presets={"Worn": dict(noise=0.06, tremolo=(2.0, 0.22)), "Clean": dict(noise=0.0), "Slow": dict(attack=0.45)}),
    # ---- added in 0.33.0
    "bass_flute": _voice("Woodwinds", "Bass flute", 73, spectrum=[1, .1, .03], floor=1.0, decay=0.0, attack=0.1, release=0.18, vibrato=(4.6, 8, 0.5), breath=0.07,
                         presets={"Soft": dict(attack=0.18, breath=0.04), "Plain": dict(vibrato=None), "Airy": dict(breath=0.13)}),
    "staccato_strings": _voice("Strings", "Staccato strings", 45, spectrum="saw", floor=0.0, decay=7.0, attack=0.01, release=0.08, unison=[-6, 6], bright=0.3,
                               presets={"Tight": dict(decay=11.0), "Soft": dict(spectrum=[1, .5, .25, .1]), "Wide": dict(unison=[-12, -4, 4, 12])}),
    "choir_aah": _voice("Voices", "Choir aah", 52, spectrum="saw", floor=1.0, decay=0.0, attack=0.25, release=0.5, unison=[-8, 0, 8], formants=[(700, 130, 1.0), (1100, 160, 0.7)],
                        presets={"Slow": dict(attack=0.6), "Bright": dict(formants=[(800, 140, 1.0), (1400, 200, 0.8)]), "Wide": dict(unison=[-14, -5, 5, 14])}),
    "jazz_organ": _voice("Keys", "Jazz organ", 17, spectrum=[1, .9, .6, .1, .05], floor=1.0, decay=0.0, attack=0.008, release=0.07, tremolo=(6.5, 0.1),
                         presets={"Slow": dict(tremolo=(3.0, 0.15)), "Clean": dict(tremolo=None), "Full": dict(spectrum=[1, .9, .8, .5, .3, .2])}),
    "charango": _string(G, "Charango", 105, 1.3, 0.12, "wood", pick=0.08, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.03), "Long": dict(ring=2.2)}),
    "bouzouki": _string(G, "Bouzouki", 105, 1.5, 0.15, "wood", pick=0.1, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.04), "Long": dict(ring=2.6)}),
    # ---- added in 0.34.0
    "kazoo": _voice("Woodwinds", "Kazoo", 72, spectrum="saw", floor=1.0, decay=0.0, attack=0.03, release=0.06, formants=[(1300, 300, 1.0), (2700, 500, 0.8)], breath=0.03, vibrato=(5.2, 14, 0.2),
                    presets={"Soft": dict(attack=0.08, breath=0.015), "Buzzy": dict(breath=0.07), "Low": dict(formants=[(900, 250, 1.0), (2000, 400, 0.6)])}),
    "piccolo_trumpet": _voice("Brass", "Piccolo trumpet", 56, spectrum="saw", floor=1.0, decay=0.0, attack=0.03, release=0.08, open=(3.0, 20, 0.07), res=0.8,
                              vibrato=(5.6, 8, 0.4), breath=0.01, body="horn", body_mix=0.4,
                              presets={"Soft": dict(attack=0.08, open=(2, 8, 0.12)), "Bright": dict(open=(4, 24, 0.05)), "Plain": dict(vibrato=None)}),
    "oboe_damore": _voice("Woodwinds", "Oboe d'amore", 68, spectrum=[.7, 1, .8, .55, .4, .3, .2, .12], floor=1.0, decay=0.0, attack=0.06, release=0.1, vibrato=(5.0, 11, 0.3),
                          formants=[(900, 350, 1.0), (2100, 550, 0.6)], breath=0.02, body="reed", body_mix=0.35,
                          presets={"Soft": dict(attack=0.12), "Plain": dict(vibrato=None), "Warm": dict(formants=[(750, 300, 1.0), (1700, 450, 0.5)])}),
    "baritone_sax": _voice("Woodwinds", "Baritone sax", 67, spectrum=[1, .9, .8, .6, .5, .35, .25, .15], floor=1.0, decay=0.0, attack=0.04, release=0.1, vibrato=(4.6, 9, 0.5),
                           breath=0.03, body="reed", body_mix=0.3,
                           presets={"Soft": dict(attack=0.1, breath=0.015), "Growl": dict(breath=0.08, spectrum=[1, 1, .9, .8, .6, .5, .4, .3]), "Plain": dict(vibrato=None)}),
    "euphonium": _voice("Brass", "Euphonium", 58, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.14, open=(1.6, 8, 0.18), vibrato=(4.8, 8, 0.45), breath=0.01,
                        body="horn", body_mix=0.5,
                        presets={"Soft": dict(attack=0.14), "Bright": dict(open=(2.4, 12, 0.1)), "Plain": dict(vibrato=None)}),
    "contrabassoon": _voice("Woodwinds", "Contrabassoon", 70, spectrum=[1, .9, .7, .55, .4, .3, .2, .1], floor=1.0, decay=0.0, attack=0.09, release=0.14, vibrato=(4.2, 6, 0.4),
                            breath=0.03, body="reed", body_mix=0.35,
                            presets={"Soft": dict(attack=0.16), "Plain": dict(vibrato=None), "Rough": dict(breath=0.09)}),
    # ---- added in 0.35.0
    "cornet": _voice("Brass", "Cornet", 56, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.09, open=(1.8, 12, 0.12), res=0.6,
                     vibrato=(5.2, 9, 0.35), breath=0.01, body="horn", body_mix=0.45,
                     presets={"Soft": dict(attack=0.09, open=(1.4, 6, 0.15)), "Bright": dict(open=(3, 16, 0.07)), "Plain": dict(vibrato=None)}),
    "bass_trombone": _voice("Brass", "Bass trombone", 57, spectrum="saw", floor=1.0, decay=0.0, attack=0.08, release=0.14, open=(1.5, 8, 0.2), vibrato=(4.6, 7, 0.4),
                            body="horn", body_mix=0.5,
                            presets={"Soft": dict(attack=0.15), "Growl": dict(open=(2.6, 14, 0.1)), "Plain": dict(vibrato=None)}),
    "vocal_pad": _voice("Voices", "Vocal pad", 54, spectrum="saw", floor=1.0, decay=0.0, attack=0.5, release=0.8, unison=[-10, 0, 10], formants=[(500, 150, 1.0), (1200, 200, 0.5)],
                        presets={"Slow": dict(attack=0.9), "Bright": dict(formants=[(650, 160, 1.0), (1700, 220, 0.7)]), "Wide": dict(unison=[-16, -6, 6, 16])}),
    "choir_hum": _voice("Voices", "Choir hum", 53, spectrum="saw", floor=1.0, decay=0.0, attack=0.35, release=0.55, unison=[-7, 0, 7], formants=[(280, 90, 1.0), (700, 140, 0.4)],
                        presets={"Slow": dict(attack=0.8), "Open": dict(formants=[(400, 120, 1.0), (900, 160, 0.6)]), "Wide": dict(unison=[-14, -5, 5, 14])}),
    "slap_bass": _string("Bass", "Slap bass", 36, 0.9, 0.12, "bass", pick=0.5, excite=3, release=0.1,
                         presets={"Soft": dict(soft=0.4), "Long": dict(ring=1.6), "Thumb": dict(pick=0.2)}),
    "mbira": _voice("Mallets", "Mbira", 108, ratios=[1, 5.9, 12.5], spectrum=[1, .4, .12], decay=2.0, bright=0.45, floor=0.0, attack=0.001, release=0.3,
                    presets={"Soft": dict(bright=0.25), "Long": dict(decay=3.4), "Buzzy": dict(bright=0.7)}),
    # ---- added in 0.36.0
    "sousaphone": _voice("Brass", "Sousaphone", 58, spectrum="saw", floor=1.0, decay=0.0, attack=0.06, release=0.1, open=(1.3, 6, 0.16), body="bass", body_mix=0.45, breath=0.01,
                         presets={"Soft": dict(attack=0.12), "Punchy": dict(attack=0.02, release=0.06), "Plain": dict(breath=0.0)}),
    "alphorn": _voice("Brass", "Alphorn", 60, spectrum=[1, .7, .5, .35, .22, .12], floor=1.0, decay=0.0, attack=0.14, release=0.25, vibrato=(4.0, 5, 0.6), breath=0.015,
                      presets={"Soft": dict(attack=0.25), "Plain": dict(vibrato=None), "Bright": dict(spectrum=[1, .9, .7, .5, .35, .2])}),
    "low_whistle": _voice("Woodwinds", "Low whistle", 78, spectrum=[1, .15, .06], floor=1.0, decay=0.0, attack=0.08, release=0.15, noise=0.06, vibrato=(4.8, 7, 0.5),
                          presets={"Soft": dict(attack=0.16), "Plain": dict(vibrato=None), "Airy": dict(noise=0.12)}),
    "dobro": _string(G, "Dobro", 26, 1.6, 0.2, "wood", pick=0.18, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.03), "Long": dict(ring=2.8)}),
    "baritone_guitar": _string(G, "Baritone guitar", 26, 2.0, 0.4, "wood", pick=0.14, presets={"Soft": dict(soft=0.6), "Bright": dict(soft=0.12), "Long": dict(ring=3.2)}),
    "cuatro": _string(G, "Cuatro", 105, 1.4, 0.14, "wood", pick=0.1, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.03), "Long": dict(ring=2.4)}),
    # ---- added in 0.37.0
    "concertina": _voice("World", "Concertina", 21, spectrum=[1, .6, .5, .35, .3, .2], unison=[-5, 5], floor=1.0, decay=0.0, attack=0.04, release=0.1, tremolo=(3.5, 0.06),
                         presets={"Soft": dict(attack=0.1), "Plain": dict(tremolo=None), "Wide": dict(unison=[-10, 0, 10])}),
    "kantele": _string("World", "Kantele", 46, 2.4, 0.2, "wood", pick=0.1, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.05), "Long": dict(ring=4.2)}),
    "tanpura": _string("World", "Tanpura", 46, 4.5, 0.1, "wood", pick=0.06, presets={"Soft": dict(soft=0.55), "Bright": dict(soft=0.02), "Short": dict(ring=2.4)}),
    "mandola": _string(G, "Mandola", 25, 1.6, 0.22, "wood", pick=0.12, presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.06), "Long": dict(ring=2.6)}),
    "ney": _voice("Woodwinds", "Ney", 75, spectrum=[1, .2, .08], floor=1.0, decay=0.0, attack=0.07, release=0.14, noise=0.09, vibrato=(5.0, 10, 0.4),
                  presets={"Soft": dict(attack=0.15), "Plain": dict(vibrato=None), "Breathy": dict(noise=0.16)}),
    "hardanger_fiddle": _voice("Strings", "Hardanger fiddle", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.05, release=0.12, vibrato=(5.6, 10, 0.25), unison=[-3, 3, 14],
                               presets={"Soft": dict(attack=0.12), "Plain": dict(unison=[-3, 3]), "Bright": dict(open=(4, 20, 0.06))}),
    # ---- added in 0.38.0
    "clavichord": _voice("Keys", "Clavichord", 7, spectrum=[1, .5, .3, .15, .08], decay=1.2, bright=0.35, attack=0.003, release=0.08, noise=0.05, noise_decay=60,
                         presets={"Soft": dict(bright=0.2), "Bright": dict(bright=0.6), "Long": dict(decay=2.2)}),
    "positive_organ": _voice("Keys", "Positive organ", 19, spectrum=[1, .7, .3, .25, .1], floor=1.0, decay=0.0, attack=0.04, release=0.2,
                             presets={"Soft": dict(spectrum=[1, .4, .15]), "Full": dict(spectrum=[1, .8, .6, .4, .3]), "Slow": dict(attack=0.12)}),
    "prepared_piano": _voice("Keys", "Prepared piano", 0, ratios=[1, 2.1, 3.4, 5.2], spectrum=[1, .5, .3, .2], decay=1.0, bright=0.3, attack=0.002, release=0.1, noise=0.1, noise_decay=70,
                             presets={"Soft": dict(bright=0.15), "Bright": dict(bright=0.5), "Long": dict(decay=2.0)}),
    "electric_grand": _voice("Keys", "Electric grand", 2, spectrum=[1, .6, .35, .2, .1], decay=2.4, bright=0.4, attack=0.002, release=0.25, unison=[-4, 4],
                             presets={"Soft": dict(bright=0.25), "Bright": dict(bright=0.6), "Wide": dict(unison=[-9, 0, 9])}),
    "viola_da_gamba": _voice("Strings", "Viola da gamba", 42, spectrum="saw", floor=1.0, decay=0.0, attack=0.1, release=0.2, vibrato=(5.0, 10, 0.3), open=(1.6, 7, 0.18), breath=0.01,
                             presets={"Soft": dict(attack=0.2), "Plain": dict(vibrato=None), "Bright": dict(open=(3, 12, 0.1))}),
    "pedal_harp": _string("Strings", "Pedal harp", 46, 3.0, 0.3, "wood", pick=0.08, presets={"Soft": dict(soft=0.55), "Bright": dict(soft=0.08), "Long": dict(ring=4.8)}),
    # ---- added in 0.39.0
    "soft_arp": _voice("Synth plucks and arps", "Soft arp", 80, spectrum="tri", floor=0.0, decay=4.0, attack=0.002, release=0.12,
                       presets={"Short": dict(decay=8.0), "Long": dict(decay=2.0), "Bright": dict(spectrum="saw")}),
    "marimba_pluck": _voice("Synth plucks and arps", "Marimba pluck", 12, ratios=[1, 4.0, 10.0], spectrum=[1, .3, .1], decay=6.0, bright=0.3, floor=0.0, attack=0.001, release=0.08,
                            presets={"Short": dict(decay=10.0), "Long": dict(decay=3.0), "Bright": dict(bright=0.6)}),
    "bell_arp": _voice("Synth plucks and arps", "Bell arp", 14, ratios=[1, 2.76, 5.4], spectrum=[1, .5, .25], decay=3.5, bright=0.4, floor=0.0, attack=0.001, release=0.2,
                       presets={"Short": dict(decay=6.0), "Long": dict(decay=2.0), "Soft": dict(bright=0.2)}),
    "pulse_arp": _voice("Synth plucks and arps", "Pulse arp", 81, spectrum="square", floor=0.0, decay=6.0, attack=0.001, release=0.05, open=(10, 4, 0.1), res=0.6,
                        presets={"Short": dict(decay=11.0), "Long": dict(decay=3.0), "Bright": dict(open=(18, 6, 0.2))}),
    "dream_lead": _voice("Synth leads", "Dream lead", 83, spectrum="saw", floor=1.0, decay=0.0, attack=0.1, release=0.4, unison=[-9, 0, 9], vibrato=(5.0, 8, 0.4),
                         presets={"Slow": dict(attack=0.3), "Plain": dict(vibrato=None), "Wide": dict(unison=[-16, -6, 6, 16])}),
    "growl_bass": _voice("Bass", "Growl bass", 38, spectrum="saw", floor=1.0, decay=0.0, attack=0.01, release=0.08, unison=[-12, 0, 12], open=(3, 4, 0.2), res=1.0,
                         presets={"Soft": dict(open=(2, 3, 0.25)), "Tight": dict(release=0.04), "Wide": dict(unison=[-20, -8, 8, 20])}),
    # ---- added in 0.40.0
    "gamelan": _voice("Mallets", "Gamelan", 14, ratios=[1, 2.3, 4.1, 6.2], spectrum=[1, .6, .35, .2], decay=2.4, bright=0.35, floor=0.0, attack=0.001, release=0.3,
                      presets={"Short": dict(decay=4.5), "Long": dict(decay=1.2), "Soft": dict(bright=0.15)}),
    "balafon": _voice("Mallets", "Balafon", 12, ratios=[1, 3.9, 9.0], spectrum=[1, .4, .12], decay=5.0, bright=0.3, floor=0.0, attack=0.001, release=0.1, noise=0.08, noise_decay=90,
                      presets={"Short": dict(decay=8.0), "Long": dict(decay=2.8), "Bright": dict(bright=0.6)}),
    "bansuri": _voice("Woodwinds", "Bansuri", 75, spectrum=[1, .12, .2, .05], floor=1.0, decay=0.0, attack=0.07, release=0.15, vibrato=(5.0, 10, 0.4), breath=0.05,
                      presets={"Soft": dict(attack=0.12), "Plain": dict(vibrato=None), "Airy": dict(breath=0.1)}),
    "nyckelharpa": _voice("Strings", "Nyckelharpa", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.06, release=0.15, unison=[-4, 4], vibrato=(5.0, 8, 0.4), open=(2.4, 10, 0.12), breath=0.01,
                          presets={"Soft": dict(attack=0.14), "Plain": dict(vibrato=None), "Bright": dict(open=(4, 14, 0.08))}),
    "farfisa": _voice("Keys", "Farfisa organ", 16, spectrum=[1, .7, .55, .4, .3, .2], floor=1.0, decay=0.0, attack=0.008, release=0.04, vibrato=(6.0, 8, 0.0), gain=0.85,
                      presets={"Soft": dict(spectrum=[1, .3, .2]), "Reedy": dict(spectrum=[1, .9, .7, .5, .4, .3]), "Slow vibrato": dict(vibrato=(4.5, 14, 0.0))}),
    "pizzicato_bass": _string("Bass", "Pizzicato bass", 45, 0.9, 0.5, "bass", pick=0.3, excite=3, body_mix=0.7, release=0.1,
                              presets={"Soft": dict(soft=0.7), "Bright": dict(soft=0.3), "Long": dict(ring=1.5)}),
    # ---- added in 0.41.0
    "rhodes_bass": _voice("Bass", "Rhodes bass", 33, fm=(1.0, 1.4, 3.0), spectrum="sine", decay=1.4, floor=0.0, attack=0.004, release=0.12,
                          presets={"Soft": dict(fm=(1.0, 0.6, 2.0)), "Bark": dict(fm=(1.0, 2.2, 4.0)), "Long": dict(decay=0.7)}),
    "hoover_lead": _voice("Synth leads", "Hoover lead", 81, spectrum="saw", floor=1.0, decay=0.0, attack=0.02, release=0.2, unison=[-22, -9, 0, 9, 22], open=(4, 6, 0.15),
                          presets={"Soft": dict(attack=0.1), "Tight": dict(unison=[-8, 0, 8]), "Wide": dict(unison=[-30, -14, 0, 14, 30])}),
    "brass_pad": _voice("Synth pads", "Brass pad", 62, spectrum="saw", floor=1.0, decay=0.0, attack=0.25, release=0.5, unison=[-7, 0, 7], open=(1.6, 3, 0.3),
                        presets={"Slow": dict(attack=0.5), "Bright": dict(open=(3.2, 5, 0.2)), "Soft": dict(open=(1.1, 2, 0.4))}),
    "tenor_banjo": _string("Guitars and plucked", "Tenor banjo", 105, 0.9, 0.2, "small", pick=0.12, body_mix=0.8,
                           presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.08), "Long": dict(ring=1.5)}),
    "stage_piano": _voice("Keys", "Stage piano", 0, spectrum=[1, .5, .28, .15, .08, .04], stretch=0.0003, decay=1.5, bright=0.4, floor=0.0, attack=0.004, release=0.14,
                          presets={"Mellow": dict(spectrum=[1, .3, .1]), "Bright": dict(bright=0.7), "Dream": dict(attack=0.05, release=0.5, unison=[-6, 6])}),
    "breathy_flute": _voice("Woodwinds", "Breathy flute", 73, spectrum=[1, .1, .12, .04], floor=1.0, decay=0.0, attack=0.09, release=0.18, vibrato=(5.0, 8, 0.5), breath=0.09,
                            presets={"Soft": dict(attack=0.16), "Plain": dict(vibrato=None), "Airy": dict(breath=0.16)}),
    # ---- added in 0.42.0
    "theorbo": _string("Guitars and plucked", "Theorbo", 24, 2.4, 0.28, "wood", pick=0.14, body_mix=0.8,
                       presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.1), "Long": dict(ring=3.6)}),
    "cittern": _string("Guitars and plucked", "Cittern", 105, 1.3, 0.14, "small", pick=0.1, courses=[(-3, 1.0), (3, 0.9)],
                       presets={"Soft": dict(soft=0.5), "Bright": dict(soft=0.05), "Long": dict(ring=2.2)}),
    "rebec": _voice("Strings", "Rebec", 110, spectrum="saw", floor=1.0, decay=0.0, attack=0.07, release=0.12, vibrato=(5.0, 12, 0.3), open=(3.0, 8, 0.1), breath=0.015,
                    presets={"Soft": dict(attack=0.15), "Plain": dict(vibrato=None), "Bright": dict(open=(5, 12, 0.06))}),
    "crumhorn": _voice("Woodwinds", "Crumhorn", 69, spectrum=[1, .05, .7, .04, .5, .03, .35], floor=1.0, decay=0.0, attack=0.05, release=0.08, breath=0.02,
                       presets={"Soft": dict(attack=0.1), "Reedy": dict(spectrum=[1, .3, .8, .2, .6, .15, .4]), "Dark": dict(spectrum=[1, .05, .4])}),
    "serpent": _voice("Brass", "Serpent", 58, spectrum=[1, .7, .45, .3, .2, .1], floor=1.0, decay=0.0, attack=0.09, release=0.12, vibrato=(4.5, 6, 0.3), breath=0.03,
                      presets={"Soft": dict(attack=0.16), "Bright": dict(spectrum=[1, .9, .7, .5, .35, .2]), "Plain": dict(vibrato=None)}),
    "soft_sax": _voice("Woodwinds", "Soft sax", 65, spectrum=[1, .35, .25, .12, .06], floor=1.0, decay=0.0, attack=0.07, release=0.14, vibrato=(5.2, 10, 0.4), breath=0.04,
                       presets={"Soft": dict(attack=0.14), "Plain": dict(vibrato=None), "Warm": dict(spectrum=[1, .2, .1])}),
    # ---- added in 0.43.0
    "analog_pad": _voice("Synth pads", "Analog pad", 89, spectrum="saw", floor=1.0, decay=0.0, attack=0.3, release=0.6, unison=[-11, 0, 11], open=(1.4, 2, 0.3),
                         presets={"Slow": dict(attack=0.6), "Bright": dict(open=(2.8, 4, 0.2)), "Wide": dict(unison=[-20, -8, 8, 20])}),
    "ice_pad": _voice("Synth pads", "Ice pad", 91, ratios=[1, 2.0, 3.01, 4.0], spectrum=[1, .5, .35, .2], floor=1.0, decay=0.0, attack=0.35, release=0.7, unison=[-6, 6],
                      presets={"Slow": dict(attack=0.7), "Soft": dict(spectrum=[1, .2, .1]), "Wide": dict(unison=[-14, -5, 5, 14])}),
    "fm_bell": _voice("Mallets", "FM bell", 14, fm=(3.5, 1.6, 6.0), spectrum="sine", decay=2.6, floor=0.0, attack=0.002, release=0.3,
                      presets={"Short": dict(decay=1.2), "Long": dict(decay=4.5), "Soft": dict(fm=(3.5, 0.8, 3.0))}),
    "funk_bass": _voice("Bass", "Funk bass", 36, spectrum="saw", floor=0.2, decay=5.0, attack=0.003, release=0.06, open=(7, 9, 0.12), res=0.5,
                        presets={"Tight": dict(decay=8.0), "Round": dict(open=(3, 6, 0.2)), "Snap": dict(open=(10, 12, 0.08))}),
    "dub_bass": _voice("Bass", "Dub bass", 38, spectrum=[1, .35, .1], floor=1.0, decay=0.0, attack=0.02, release=0.25, gain=1.0,
                       presets={"Deep": dict(spectrum=[1, .1]), "Warm": dict(spectrum=[1, .5, .25]), "Short": dict(release=0.1)}),
    "glide_lead": _voice("Synth leads", "Glide lead", 82, spectrum="saw", floor=1.0, decay=0.0, attack=0.04, release=0.25, unison=[-5, 5], vibrato=(5.5, 14, 0.2),
                         presets={"Soft": dict(attack=0.12), "Plain": dict(vibrato=None), "Wide": dict(unison=[-14, -5, 5, 14])}),
}

# Sound groups, in the order the sound browser shows them.
GROUPS = ["Keys", "Guitars and plucked", "Bass", "Strings", "Synth leads", "Synth pads", "Synth plucks and arps",
          "Brass", "Woodwinds", "Mallets", "World", "Voices"]

# Where the first 19 instruments (versions 0.9.0 and 0.10.0) now live.
MOVED = {"clav": "Keys", "pluck": G, "strings": "Strings", "warm_pad": "Synth pads", "glass_pad": "Synth pads", "square_lead": "Synth leads",
         "saw_lead": "Synth leads", "soft_lead": "Synth leads", "brass": "Brass", "flute": "Woodwinds"}
