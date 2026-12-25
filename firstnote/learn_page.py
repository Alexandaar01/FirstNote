"""The Learn page: ear-training questions (intervals, chords, higher or lower). Everything is made and played on this computer."""

import random
import tkinter as tk

from . import learn, settings


class LearnView:
    def __init__(self, app, parent):
        self.app, self.parent = app, parent
        self.rng = random.Random()
        self.kind = tk.StringVar(value=app.prefs.get("learn_kind", "interval"))
        self.level = tk.StringVar(value=str(app.prefs.get("learn_level", 1)))
        self.q = None
        self.answered = False
        self.build()
        self.next_question(play=False)

    def build(self):
        a, c = self.app, self.app.c
        from .gui import FlatButton
        top = a.card(self.parent)
        head = tk.Frame(top, bg=c["card"])
        head.pack(fill="x")
        a.label(head, "Learn", "h2").pack(side="left")
        a.label(head, "Short ear-training questions. Nothing is recorded and nothing leaves your computer.", "small").pack(side="left", padx=14)
        row = tk.Frame(top, bg=c["card"])
        row.pack(fill="x", pady=(12, 0))
        a.caption(row, "Exercise").pack(side="left", padx=(0, 8))
        a.segment(row, list(learn.EXERCISES.items()), self.kind, self.changed).pack(side="left")
        a.caption(row, "Level").pack(side="left", padx=(24, 8))
        a.segment(row, [(str(k), v) for k, v in learn.LEVEL_NAMES.items()], self.level, self.changed).pack(side="left")

        desk = a.card(self.parent)
        self.prompt = a.label(desk, "", "body", wraplength=640)
        self.prompt.pack(anchor="w")
        bar = tk.Frame(desk, bg=c["card"])
        bar.pack(fill="x", pady=(12, 8))
        self.play_btn = FlatButton(bar, "Play", self.play, a, glyph="play")
        self.play_btn.pack(side="left")
        self.next_btn = FlatButton(bar, "Next question", lambda: self.next_question(), a, kind="secondary")
        self.next_btn.pack(side="left", padx=8)
        FlatButton(bar, "Cheat sheet", self.show_cheat_sheet, a, kind="ghost").pack(side="left")
        self.choices = tk.Frame(desk, bg=c["card"])
        self.choices.pack(fill="x", pady=(4, 0))
        self.feedback = tk.Label(desk, text="", font=a.f_button, bg=c["card"], fg=c["text"], anchor="w", justify="left", wraplength=640)
        self.feedback.pack(fill="x", pady=(12, 0))

        self.score_card = a.card(self.parent)
        self.score_label = a.label(self.score_card, "", "body", wraplength=640)
        self.score_label.pack(anchor="w")
        self.advice = a.label(self.score_card, "", "small", wraplength=640)
        self.advice.pack(anchor="w", pady=(4, 0))
        a.label(self.score_card, "Tips: for intervals, think of a song you know that starts with that jump. For chords, major sounds bright and "
                                 "minor sounds sad; diminished is tense and augmented is dreamy.", "small", wraplength=640).pack(anchor="w", pady=(8, 0))

    def level_number(self):
        return int(self.level.get())

    def changed(self, *_):
        self.app.prefs["learn_kind"], self.app.prefs["learn_level"] = self.kind.get(), self.level_number()
        settings.save(self.app.prefs)
        self.next_question(play=False)

    def next_question(self, play=True):
        self.q = learn.question(self.kind.get(), self.level_number(), self.rng)
        self.answered = False
        self.prompt.config(text=self.q["prompt"])
        self.feedback.config(text="")
        for w in self.choices.winfo_children():
            w.destroy()
        from .gui import FlatButton
        per_row = 4
        row = None
        for i, name in enumerate(self.q["choices"]):
            if i % per_row == 0:
                row = tk.Frame(self.choices, bg=self.app.c["card"])
                row.pack(anchor="w", pady=(0, 6))
            FlatButton(row, name, lambda n=name: self.answer(n), self.app, kind="secondary").pack(side="left", padx=(0, 6))
        self.show_score()
        if play:
            self.play()

    def show_cheat_sheet(self):
        """What each answer sounds like (it never says which one is right), in the feedback line."""
        self.feedback.config(text="\n".join(learn.cheat_sheet(self.kind.get(), self.level_number())), fg=self.app.c["muted"])

    def play(self):
        from .notation import play_samples
        if self.q:
            play_samples(learn.render(self.q), "firstnote_ear.wav")

    def answer(self, name):
        if self.answered or not self.q:
            return
        self.answered = True
        right = name == self.q["answer"]
        learn.record_answer(self.app.prefs, self.kind.get(), self.level_number(), right)
        settings.save(self.app.prefs)
        c = self.app.c
        if right:
            self.feedback.config(text=f"Yes, it was {self.q['answer']}.", fg=c["good"])
        else:
            self.feedback.config(text=f"Not this time. You chose {name}; it was {self.q['answer']}. Press Play to hear it again.", fg=c["bad"])
        self.show_score()

    def show_score(self):
        s = learn.get_score(self.app.prefs, self.kind.get(), self.level_number())
        if s["asked"]:
            self.score_label.config(text=f"{learn.EXERCISES[self.kind.get()]}, {learn.LEVEL_NAMES[self.level_number()]}: "
                                         f"{s['right']} of {s['asked']} right ({s['right'] / s['asked']:.0%}). Streak {s['streak']}, best streak {s['best']}.")
        else:
            self.score_label.config(text="No answers yet at this level. Press Play, then pick an answer.")
        step = learn.suggest_level(s)
        lvl = self.level_number()
        msg = ""
        if step > 0 and lvl < 3:
            msg = "You are doing very well here. Try the next level."
        elif step < 0 and lvl > 1:
            msg = "This one is hard right now. The easier level is a good way to build up."
        self.advice.config(text=msg)
