"""FirstNote Studio's own factory presets: effect chains, whole-track setups and master chains.

Every one of these is original: a list of our own effects with our own settings, named for what it is for.
(Nothing is copied from any other program's presets.)  Instrument presets live in instruments.py and
single-effect presets in rack.py; the Preset menu (presets.py) gathers all of them in one place.
"""

from . import rack


def fx(etype, preset=None, **over):
    e = rack.new_effect(etype, preset or "Default")
    e["p"].update(over)
    return rack.clean_effect(e)


# name: (tags, [effects])   -- a chain runs from left to right
CHAINS = {
    # ---- vocals
    "Vocal - Voice cleaner": (["vocal", "clean", "noise", "podcast", "denoise"], [fx("denoise", "Voice"), fx("eq", "Cut the mud"), fx("deesser", "Gentle"), fx("compressor", "Vocal"), fx("gate", "Tidy")]),
    "Vocal - Noisy room rescue": (["vocal", "noise", "denoise", "rescue"], [fx("denoise", "Heavy"), fx("eq", "Vocal presence"), fx("compressor", "Vocal"), fx("deesser")]),
    "Guitar - Hum remover": (["guitar", "noise", "denoise", "clean"], [fx("denoise", "Light"), fx("eq", "Cut the mud")]),
    "Vocal - Clean pop": (["vocal", "pop", "clean"], [fx("gate", "Tidy"), fx("eq", "Vocal presence"), fx("compressor", "Vocal"), fx("deesser"), fx("reverb", "Vocal plate")]),
    "Vocal - Warm and close": (["vocal", "warm", "intimate"], [fx("eq", "Warm"), fx("compressor", "Gentle", makeup=3), fx("deesser", "Gentle"), fx("reverb", "Small room", mix=0.12)]),
    "Vocal - Rap tight": (["vocal", "hip hop", "rap", "tight"], [fx("gate", "Tidy"), fx("eq", "Cut the mud"), fx("compressor", "Punch", ratio=6, makeup=6), fx("deesser"), fx("echo", "Slap", mix=0.15)]),
    "Vocal - Trap space": (["vocal", "trap", "hip hop", "wide"], [fx("eq", "Air"), fx("compressor", "Vocal"), fx("echo", "Dotted eighth", mix=0.3), fx("reverb", "Concert hall", mix=0.3)]),
    "Vocal - R&B smooth": (["vocal", "r&b", "smooth"], [fx("eq", "Warm"), fx("compressor", "Gentle", makeup=4), fx("chorus", "Subtle"), fx("reverb", "Vocal plate", mix=0.28)]),
    "Vocal - Lo-fi radio": (["vocal", "lo-fi", "radio"], [fx("filter", "Radio"), fx("distortion", "Warm"), fx("tape", "Old cassette"), fx("reverb", "Small room", mix=0.15)]),
    "Vocal - Dream": (["vocal", "dream", "ambient"], [fx("compressor", "Gentle"), fx("chorus", "Lush"), fx("echo", "Long tail", mix=0.3), fx("reverb", "Cathedral", mix=0.4)]),
    "Vocal - Telephone": (["vocal", "effect", "telephone"], [fx("eq", "Telephone"), fx("distortion", "Crunch", drive=0.3), fx("compressor", "Squash")]),
    "Vocal - Megaphone": (["vocal", "effect", "megaphone"], [fx("filter", "Radio", cutoff=2400), fx("distortion", "Fuzz", drive=0.5, mix=0.6), fx("compressor", "Squash")]),
    "Vocal - Robot": (["vocal", "effect", "robot"], [fx("ringmod", "Robot"), fx("chorus", "Wobbly"), fx("reverb", "Small room")]),
    "Vocal - Podcast clear": (["vocal", "speech", "clean"], [fx("gate", "Tidy"), fx("eq", "Vocal presence", low=-9), fx("compressor", "Vocal", ratio=4), fx("deesser", "Strong"), fx("limiter", "Safe")]),
    # ---- vocals with pitch correction, harmony and voice effects
    "Vocal - Auto-tune pop": (["vocal", "pop", "auto-tune", "tuned"], [fx("gate", "Tidy"), fx("autotune", "Pop"), fx("eq", "Vocal presence"), fx("compressor", "Vocal"), fx("deesser"), fx("reverb", "Vocal plate")]),
    "Vocal - Trap auto-tune": (["vocal", "trap", "hip hop", "auto-tune", "tuned"], [fx("autotune", "Hip hop / trap"), fx("eq", "Air"), fx("compressor", "Vocal"), fx("echo", "Dotted eighth", mix=0.28), fx("reverb", "Concert hall", mix=0.28)]),
    "Vocal - R&B tuned": (["vocal", "r&b", "auto-tune", "smooth"], [fx("autotune", "R&B"), fx("eq", "Warm"), fx("compressor", "Gentle", makeup=4), fx("chorus", "Subtle"), fx("reverb", "Vocal plate", mix=0.28)]),
    "Vocal - Natural fix": (["vocal", "auto-tune", "natural", "clean"], [fx("autotune", "Natural"), fx("compressor", "Gentle"), fx("deesser", "Gentle")]),
    "Vocal - Hard snap": (["vocal", "auto-tune", "electronic", "effect"], [fx("autotune", "Hard snap"), fx("eq", "Air"), fx("compressor", "Vocal"), fx("echo", "Eighth notes", mix=0.2), fx("reverb", "Bright plate", mix=0.25)]),
    "Vocal - Country tuned": (["vocal", "country", "auto-tune", "warm"], [fx("autotune", "Country"), fx("eq", "Warm"), fx("compressor", "Gentle", makeup=3), fx("reverb", "Small room", mix=0.2)]),
    "Vocal - Rock tuned": (["vocal", "rock", "auto-tune", "gritty"], [fx("autotune", "Rock"), fx("distortion", "Warm", mix=0.4), fx("compressor", "Punch"), fx("reverb", "Warm room", mix=0.18)]),
    "Vocal - Gospel choir": (["vocal", "gospel", "choir", "harmony", "auto-tune"], [fx("autotune", "Gospel"), fx("harmonizer", "Choir"), fx("compressor", "Gentle"), fx("reverb", "Cathedral", mix=0.4)]),
    "Vocal - Third harmony": (["vocal", "harmony", "pop"], [fx("autotune", "Subtle fix"), fx("harmonizer", "Third above"), fx("compressor", "Vocal"), fx("reverb", "Vocal plate")]),
    "Vocal - Fifth stack": (["vocal", "harmony", "wide"], [fx("harmonizer", "Fifth above"), fx("eq", "Air"), fx("compressor", "Gentle"), fx("reverb", "Concert hall", mix=0.3)]),
    "Vocal - Doubled": (["vocal", "double", "thick"], [fx("harmonizer", "Doubler"), fx("compressor", "Vocal"), fx("eq", "Vocal presence")]),
    "Vocal - Octave shadow": (["vocal", "harmony", "deep"], [fx("harmonizer", "Octave down"), fx("compressor", "Gentle"), fx("reverb", "Warm room", mix=0.2)]),
    "Vocal - Robot pop": (["vocal", "robot", "electronic", "auto-tune"], [fx("autotune", "Hard snap"), fx("robot", "Half robot"), fx("chorus", "Subtle"), fx("reverb", "Small room")]),
    "Vocal - Monotone robot": (["vocal", "robot", "effect"], [fx("robot", "Monotone"), fx("chorus", "Wobbly"), fx("reverb", "Small room", mix=0.15)]),
    "Vocal - Vocoder band": (["vocal", "vocoder", "electronic", "robot"], [fx("vocoder", "Classic robot"), fx("eq", "Air"), fx("reverb", "Small room", mix=0.15)]),
    "Vocal - Synth choir": (["vocal", "vocoder", "choir", "pad"], [fx("vocoder", "Synth choir"), fx("chorus", "Lush"), fx("reverb", "Concert hall", mix=0.35)]),
    "Vocal - Talking pad": (["vocal", "vocoder", "ambient"], [fx("vocoder", "Talking pad"), fx("compressor", "Gentle"), fx("echo", "Long tail", mix=0.25)]),
    "Vocal - Dark vocoder": (["vocal", "vocoder", "dark"], [fx("vocoder", "Dark chord"), fx("filter", "Dark", cutoff=3500), fx("reverb", "Cathedral", mix=0.3)]),
    # ---- guitars
    "Guitar - Clean sparkle": (["guitar", "clean", "bright"], [fx("compressor", "Gentle"), fx("eq", "Air"), fx("chorus", "Subtle"), fx("reverb", "Spring tank", mix=0.2)]),
    "Guitar - Funk": (["guitar", "funk", "tight"], [fx("compressor", "Punch", attack=3), fx("phaser", "Funky"), fx("eq", "Bright", high=3)]),
    "Guitar - Surf": (["guitar", "surf", "spring"], [fx("tremolo", "Amp tremolo"), fx("reverb", "Surf spring"), fx("eq", "Bright")]),
    "Guitar - Crunch amp": (["guitar", "rock", "crunch"], [fx("distortion", "Crunch"), fx("eq", "Cut the mud", mid1=-3), fx("reverb", "Small room", mix=0.12)]),
    "Guitar - Heavy": (["guitar", "metal", "heavy"], [fx("gate", "Hard gate"), fx("distortion", "Fuzz", kind=0, drive=0.85), fx("eq", "Cut the mud", mid1=-6), fx("limiter", "Safe")]),
    "Guitar - Ambient swell": (["guitar", "ambient", "dream"], [fx("chorus", "Lush"), fx("echo", "Dotted eighth", feedback=0.6, mix=0.4), fx("reverb", "Cathedral", mix=0.45)]),
    "Guitar - Lo-fi": (["guitar", "lo-fi", "tape"], [fx("tape", "Old cassette"), fx("filter", "Dark", cutoff=3500), fx("reverb", "Warm room", mix=0.15)]),
    "Guitar - Jangle": (["guitar", "jangle", "pop"], [fx("compressor", "Punch"), fx("eq", "Bright", high=4), fx("reverb", "Small room", mix=0.2)]),
    # ---- bass
    "Bass - Tight and clear": (["bass", "tight", "clean"], [fx("compressor", "Punch", ratio=4), fx("eq", "Bass boost", low=3), fx("limiter", "Safe")]),
    "Bass - Sub boost": (["bass", "sub", "808"], [fx("eq", "Bass boost", low=9, low_freq=70), fx("compressor", "Gentle"), fx("limiter", "Loud", gain=3)]),
    "Bass - Growl": (["bass", "growl", "dirty"], [fx("distortion", "Crunch", drive=0.6), fx("filter", "Dark", cutoff=1800, resonance=0.5), fx("compressor", "Squash")]),
    "Bass - Acid": (["bass", "acid", "electronic"], [fx("filter", "Acid sweep"), fx("distortion", "Warm", drive=0.5)]),
    "Bass - Warm tape": (["bass", "warm", "tape"], [fx("tape", "Clean tape", warmth=0.7), fx("compressor", "Gentle")]),
    "Bass - Slap clarity": (["bass", "slap", "funk"], [fx("eq", "Bright", high=5, mid2=3, mid2_freq=2200), fx("compressor", "Punch")]),
    # ---- keys and synths
    "Keys - Warm piano": (["keys", "piano", "warm"], [fx("eq", "Warm"), fx("compressor", "Gentle"), fx("reverb", "Warm room", mix=0.22)]),
    "Keys - Lo-fi": (["keys", "lo-fi", "chill"], [fx("tape", "Old cassette"), fx("tremolo", "Slow pulse", depth=0.3), fx("bitcrusher", "Lo-fi"), fx("reverb", "Warm room", mix=0.2)]),
    "Keys - Electric tremolo": (["keys", "electric piano", "tremolo"], [fx("tremolo", "Amp tremolo"), fx("chorus", "Subtle"), fx("reverb", "Spring tank", mix=0.15)]),
    "Keys - Dream pad": (["keys", "pad", "dream"], [fx("chorus", "Lush"), fx("reverb", "Concert hall", mix=0.4)]),
    "Keys - Organ wash": (["keys", "organ", "church"], [fx("tremolo", "Slow pulse", depth=0.35), fx("chorus", "Lush"), fx("reverb", "Cathedral", mix=0.3)]),
    "Keys - Bell shimmer": (["keys", "bell", "bright"], [fx("eq", "Air"), fx("echo", "Eighth notes", mix=0.3), fx("reverb", "Bright plate", mix=0.3)]),
    "Synth - Wide lead": (["synth", "lead", "wide"], [fx("chorus", "Lush"), fx("echo", "Dotted eighth", mix=0.25), fx("reverb", "Concert hall", mix=0.25)]),
    "Synth - Retro": (["synth", "retro", "8-bit"], [fx("bitcrusher", "Retro game"), fx("chorus", "Subtle"), fx("reverb", "Small room", mix=0.1)]),
    "Synth - Pop pluck": (["synth", "pluck", "pop"], [fx("eq", "Bright"), fx("echo", "Eighth notes", mix=0.25), fx("reverb", "Vocal plate", mix=0.2)]),
    "Synth - Wobble": (["synth", "wobble", "dubstep"], [fx("filter", "Wah sweep", cutoff=500, rate=2.0, depth=0.8), fx("distortion", "Crunch", drive=0.5), fx("limiter", "Safe")]),
    "Synth - Phase pad": (["synth", "pad", "movement"], [fx("phaser", "Slow swirl"), fx("chorus", "Lush"), fx("reverb", "Concert hall", mix=0.3)]),
    "Synth - Flange arp": (["synth", "arp", "movement"], [fx("flanger", "Soft"), fx("echo", "Eighth notes", mix=0.25)]),
    "Synth - Ambient wash": (["synth", "ambient", "wash"], [fx("filter", "Slow opening"), fx("echo", "Long tail", mix=0.4), fx("reverb", "Cathedral", mix=0.5)]),
    "Strings - Cinematic": (["strings", "cinematic", "wide"], [fx("eq", "Warm"), fx("chorus", "Subtle"), fx("reverb", "Concert hall", size=0.9, mix=0.4)]),
    "Strings - Intimate": (["strings", "intimate", "dry"], [fx("eq", "Cut the mud"), fx("compressor", "Gentle"), fx("reverb", "Small room", mix=0.15)]),
    "Strings - Dark drone": (["strings", "dark", "drone"], [fx("filter", "Dark", cutoff=1200), fx("reverb", "Cathedral", mix=0.5)]),
    "Brass - Big band": (["brass", "jazz", "bright"], [fx("compressor", "Punch"), fx("eq", "Bright"), fx("reverb", "Concert hall", mix=0.2)]),
    "Winds - Open air": (["winds", "flute", "airy"], [fx("eq", "Air"), fx("reverb", "Concert hall", mix=0.3)]),
    # ---- drums
    "Drums - Punchy": (["drums", "punch", "rock"], [fx("transient", "Punchier"), fx("compressor", "Punch"), fx("eq", "Bass boost", low=3)]),
    "Drums - Room kit": (["drums", "room", "natural"], [fx("compressor", "Gentle"), fx("reverb", "Warm room", mix=0.3)]),
    "Drums - Lo-fi beat": (["drums", "lo-fi", "chill"], [fx("bitcrusher", "Lo-fi"), fx("filter", "Dark", cutoff=5000), fx("tape", "Old cassette")]),
    "Drums - Trap crunch": (["drums", "trap", "hip hop"], [fx("eq", "Bass boost", low=5), fx("distortion", "Crunch", drive=0.3, mix=0.5), fx("limiter", "Loud")]),
    "Drums - Smashed": (["drums", "parallel", "big"], [fx("compressor", "Parallel"), fx("distortion", "Parallel grit")]),
    "Drums - Gated verb": (["drums", "80s", "big"], [fx("reverb", "Cathedral", mix=0.6), fx("gate", "Hard gate", threshold=-32)]),
    "Drums - Tight and clean": (["drums", "clean", "tight"], [fx("gate", "Tight drums"), fx("transient", "Punchier"), fx("limiter", "Safe")]),
    "Drums - Dusty vinyl": (["drums", "vinyl", "boom bap"], [fx("filter", "Dark", cutoff=6000), fx("tape", "Clean tape", warmth=0.8, wobble=0.3), fx("compressor", "Gentle")]),
    # ---- effects
    "FX - Underwater": (["effect", "underwater", "dark"], [fx("filter", "Dark", cutoff=700), fx("chorus", "Wobbly"), fx("reverb", "Warm room", mix=0.3)]),
    "FX - Old radio": (["effect", "radio", "retro"], [fx("filter", "Radio"), fx("tape", "Old cassette"), fx("distortion", "Warm")]),
    "FX - Space echo": (["effect", "space", "dub"], [fx("echo", "Dub"), fx("reverb", "Cathedral", mix=0.4), fx("filter", "Dark", cutoff=3500)]),
    "FX - Jet": (["effect", "flanger", "sweep"], [fx("flanger", "Jet"), fx("phaser", "Slow swirl")]),
    "FX - Alien": (["effect", "alien", "weird"], [fx("ringmod", "Alien"), fx("echo", "Eighth notes")]),
    "FX - Helicopter": (["effect", "tremolo", "chop"], [fx("tremolo", "Helicopter")]),
    # ---- added in 0.15.0 (with the gater, octaver, auto-wah and resonator)
    "Synth - Trance gate": (["synth", "trance", "rhythm", "electronic"], [fx("gater", "Trance gate"), fx("filter", "Wah sweep", mix=0.4), fx("echo", "Eighth notes", mix=0.25), fx("reverb", "Bright plate", mix=0.2)]),
    "Synth - Pumping pad": (["synth", "pad", "pumping", "edm"], [fx("gater", "Pumping"), fx("chorus", "Lush"), fx("reverb", "Concert hall", mix=0.3)]),
    "Guitar - Funk wah": (["guitar", "funk", "wah"], [fx("autowah", "Funk guitar"), fx("compressor", "Punch"), fx("eq", "Bright")]),
    "Guitar - Quack": (["guitar", "wah", "retro"], [fx("autowah", "Quack"), fx("tape", "Old cassette", mix=0.5), fx("reverb", "Spring", mix=0.18)]),
    "Bass - Octave fat": (["bass", "fat", "octave"], [fx("octaver", "Fat bass"), fx("compressor", "Punch"), fx("eq", "Bass boost")]),
    "Lead - Octave shimmer": (["lead", "octave", "bright"], [fx("octaver", "Shimmer"), fx("chorus", "Subtle"), fx("reverb", "Bright plate", mix=0.22)]),
    "Space - Metal tube": (["effect", "metal", "resonant"], [fx("resonator", "Metal tube"), fx("eq", "Air"), fx("reverb", "Hall", mix=0.25)]),
    "Space - Glass shimmer": (["effect", "glass", "ambient"], [fx("resonator", "Glass"), fx("chorus", "Lush"), fx("reverb", "Cathedral", mix=0.35)]),
    "Drums - Stutter fill": (["drums", "effect", "stutter"], [fx("gater", "Stutter"), fx("compressor", "Squash")]),
    "Vocal - Chopped": (["vocal", "effect", "rhythm", "electronic"], [fx("gater", "Syncopated"), fx("eq", "Air"), fx("compressor", "Vocal"), fx("reverb", "Vocal plate", mix=0.2)]),
}

# name: (tags, sound, tune, chain name)   -- a whole track in one click: the instrument, its tuning and its rack
SETUPS = {
    "Warm fingerpicked guitar": (["guitar", "warm", "acoustic"], "steel_guitar/Fingerpicked", {}, "Guitar - Jangle"),
    "Nylon dream": (["guitar", "dream", "acoustic"], "nylon_guitar/Soft", {}, "Guitar - Ambient swell"),
    "Surf guitar": (["guitar", "surf"], "electric_clean/Bridge", {}, "Guitar - Surf"),
    "Rock crunch guitar": (["guitar", "rock"], "electric_overdrive/Crunch", {}, "Guitar - Crunch amp"),
    "Heavy riff guitar": (["guitar", "metal"], "electric_distortion/Metal", {}, "Guitar - Heavy"),
    "Funk rhythm guitar": (["guitar", "funk"], "electric_clean/Funk", {}, "Guitar - Funk"),
    "Lo-fi nylon guitar": (["guitar", "lo-fi"], "nylon_guitar/Soft", {}, "Guitar - Lo-fi"),
    "Studio finger bass": (["bass", "clean"], "finger_bass", {}, "Bass - Tight and clear"),
    "808 sub bass": (["bass", "808", "trap"], "sub_bass/Deep", {"octave": -1}, "Bass - Sub boost"),
    "Acid bass line": (["bass", "acid"], "acid_bass/Squelch", {}, "Bass - Acid"),
    "Growl bass": (["bass", "dubstep"], "reese_bass/Growl", {}, "Bass - Growl"),
    "Upright jazz bass": (["bass", "jazz"], "upright_bass/Jazz", {}, "Bass - Warm tape"),
    "Slap funk bass": (["bass", "funk"], "pluck_bass/Slap", {}, "Bass - Slap clarity"),
    "Warm studio piano": (["piano", "warm"], "piano/Mellow", {}, "Keys - Warm piano"),
    "Lo-fi keys": (["keys", "lo-fi"], "epiano/Soft", {}, "Keys - Lo-fi"),
    "Tremolo electric piano": (["keys", "electric piano"], "wurli/Tremolo", {}, "Keys - Electric tremolo"),
    "Cathedral organ": (["keys", "organ"], "pipe_organ/Full", {}, "Keys - Organ wash"),
    "Bell shimmer": (["mallets", "bright"], "glockenspiel/Bright", {"octave": 1}, "Keys - Bell shimmer"),
    "Wide supersaw": (["synth", "lead", "trance"], "supersaw/Trance", {}, "Synth - Wide lead"),
    "Chiptune lead": (["synth", "retro", "8-bit"], "chip_arp/Square", {}, "Synth - Retro"),
    "Pop pluck": (["synth", "pop"], "synth_pluck/Short", {}, "Synth - Pop pluck"),
    "Wobble lead": (["synth", "dubstep"], "sync_lead/Screamer", {}, "Synth - Wobble"),
    "Dream pad": (["pad", "dream"], "sweep_pad/Slow", {}, "Synth - Phase pad"),
    "Ambient wash pad": (["pad", "ambient"], "drone/Shimmer", {}, "Synth - Ambient wash"),
    "Cinematic strings": (["strings", "cinematic"], "quartet/Orchestra", {}, "Strings - Cinematic"),
    "Intimate cello": (["strings", "solo"], "cello/Warm", {}, "Strings - Intimate"),
    "Dark drone strings": (["strings", "drone"], "contrabass/Soft", {"octave": 1}, "Strings - Dark drone"),
    "Big band brass": (["brass", "jazz"], "brass_section/Big band", {}, "Brass - Big band"),
    "Airy flute": (["winds", "flute"], "flute/Airy", {}, "Winds - Open air"),
    "Smooth sax": (["winds", "jazz"], "alto_sax/Smooth", {}, "Keys - Warm piano"),
    "Soft choir": (["voices", "choir"], "choir_ah/Soft", {}, "Strings - Cinematic"),
    "Humming voice": (["voices", "hum"], "hum/Soft", {}, "Vocal - Dream"),
    "Robot voice": (["voices", "robot"], "robot_voice/Vocoder-ish", {}, "FX - Alien"),
    "Kalimba dream": (["mallets", "dream"], "kalimba/Soft", {}, "Keys - Dream pad"),
    "Sitar drone": (["world", "sitar"], "sitar/Mellow", {}, "FX - Space echo"),
    "Koto garden": (["world", "koto"], "koto/Soft", {}, "Winds - Open air"),
    # ---- added in 0.15.0
    "Trance supersaw": (["synth", "trance", "lead", "electronic"], "supersaw_lead", {}, "Synth - Trance gate"),
    "Pumping pulse pad": (["synth", "pad", "pumping", "edm"], "pwm_pad", {}, "Synth - Pumping pad"),
    "Film swell pad": (["pad", "cinematic", "film"], "cinematic_pad/Rise", {}, "Space - Glass shimmer"),
    "Bubble sequence": (["synth", "arp", "electronic"], "bubble_arp", {}, "Synth - Trance gate"),
    "Wobble bass drop": (["bass", "dubstep", "wobble"], "wobble_bass", {}, "Bass - Octave fat"),
    "Pan flute breeze": (["winds", "airy", "world"], "pan_flute/Airy", {}, "Space - Glass shimmer"),
    "Saloon piano": (["keys", "piano", "retro"], "honky_tonk/Saloon", {}, "Keys - Warm piano"),
    "Drawbar jazz organ": (["keys", "organ", "jazz"], "church_organ_soft/Jazz", {}, "Keys - Organ wash"),
    "Lute in a hall": (["plucked", "lute", "early music"], "nylon_lute", {}, "Guitar - Ambient swell"),
    "Taiko thunder": (["world", "drum", "big"], "taiko_tone/Deep", {"octave": -1}, "Drums - Punchy"),
}

MASTER = {
    "Master - Gentle glue": (["master", "gentle"], [fx("eq", "Warm", low=1.5, high=-1), fx("compressor", "Gentle", threshold=-12, ratio=2, attack=30, release=200, makeup=1), fx("limiter", "Safe")]),
    "Master - Loud and clear": (["master", "loud"], [fx("eq", "Air", high=3), fx("compressor", "Punch", threshold=-16, ratio=3, makeup=2), fx("limiter", "Loud")]),
    "Master - Warm tape": (["master", "warm", "tape"], [fx("tape", "Clean tape", warmth=0.6), fx("compressor", "Gentle"), fx("limiter", "Safe")]),
    "Master - Bright pop": (["master", "pop", "bright"], [fx("eq", "Air", high=4), fx("exciter", "Subtle air"), fx("compressor", "Gentle"), fx("limiter", "Streaming")]),
    "Master - Hip hop punch": (["master", "hip hop", "punch"], [fx("eq", "Bass boost", low=4), fx("compressor", "Punch", ratio=3), fx("limiter", "Loud")]),
    "Master - Lo-fi glaze": (["master", "lo-fi"], [fx("tape", "Old cassette", drive=0.3), fx("filter", "Dark", cutoff=7000), fx("limiter", "Safe")]),
    "Master - Safe limiter": (["master", "safe"], [fx("limiter", "Safe")]),
    "Master - Streaming ready": (["master", "streaming"], [fx("compressor", "Gentle"), fx("limiter", "Streaming")]),
    "Master - Vinyl warmth": (["master", "vinyl", "warm"], [fx("tape", "Clean tape", warmth=0.8, wobble=0.2), fx("eq", "Warm"), fx("limiter", "Safe")]),
    "Master - Tight low end": (["master", "clean"], [fx("eq", "Cut the mud", mid1=-3), fx("transient", "Punchier", attack=3), fx("limiter", "Safe")]),
}
