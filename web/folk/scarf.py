"""The little one with the scarf. It is longer than she is, and whatever is on the end of it is the prize.

She hooks something loose and runs, and it slides along behind her. That is the whole game: a crystal has the rat, the hermit and the
moth after it, scrap the hens, a page the silverfish, and nobody has told them that they are playing. Whoever stands on the end of the
scarf has won, you as well. What she lets go of stays where she got to with it.
A creature is only somebody else to play with. One tap, and it is after her and not after you, round and round where you are, until you
strike it: then you are it. She cannot be killed. One wound and she wants the tailor, at the second she has had enough of this world.
"""
from __future__ import annotations

from collections import deque

from web.folk import Person, mind, sway
from web.marks import CHARGE, FIRE, LIGHT, ORTH

FAR, BREATH = 12, 4                    # how far off she sees something to hook, and turns of running before she has to stop for one
LONG, LOST = 40, 4                     # turns before anybody is tired of one game, and turns she waits for whoever is after her
WHIM, DARE, AGAIN = 4, 8, 30           # turns a creature is after her because she likes, because you dared her, and until the next time
KEEN = {"rat": lambda e: isinstance(e, int), "hermit": lambda e: isinstance(e, int), "moth": lambda e: e in (FIRE, LIGHT), "jelly": lambda e: e in (LIGHT, CHARGE),
        "hen": lambda e: e == "scrap", "silverfish": lambda e: e == "page"}
TAPS = ("birds", "heron", "rat", "snail", "hermit", "tent", "dog", "hen", "moth", "silverfish")
QUICK = ("rat", "silverfish")
NAMES = {"you": "you", "jelly": "the jellyfish"}


class Scarf(Person):
    name = "scarf"
    likes = {"tailor": 2, "cook": -1}
    steps = 2

    # ---------------------------------------------------------------- what is on the end of it
    def thing(self, w, c):
        """What lies there that would slide: the element of a crystal, or the name of a scrap or a page."""
        if c in w.shards:
            return w.g.level.bodies.get(c, CHARGE)
        return next((d["k"] for d in w.s["drops"] if d["at"] == c and d["k"] in ("scrap", "page")), None)

    def game(self, w):
        """A page laid out for a run (web/puzzles/scarf.py), if there is one: (where it lies, where home is, are you there to play)."""
        o = next((o for o in w.g.level.toys.get("puzzles", {}).get("list", ()) if o["k"] == "scarf" and not o["done"]), None)
        c = o and next((d["at"] for d in w.s["drops"] if d["id"] == o["page"]), None)
        return (c, o["home"], w.me in o["tiles"]) if c else (None, None, False)

    def loose(self, w, at, r) -> list:
        lie = {*w.shards, *(d["at"] for d in w.s["drops"] if d["k"] in ("scrap", "page"))}
        return sorted(c for c in lie if w.gap(c, at) <= r and c != w.me and c in w.s["floor"] and c not in w.s["dark"] and c not in w.g.marks)

    def keen(self, w, c, r=8) -> list:
        """Whoever would like to have what lies there."""
        e = self.thing(w, c)
        return [f for f in w.folk if f["k"] in KEEN and KEEN[f["k"]](e) and w.gap(f["at"], c) <= r and not f.get("rest") and not f.get("cold") and not (f["k"] == "rat" and f.get("e") is not None)]

    def haul(self, w, f, was):
        """She has gone on a step. What she drags comes to where she was."""
        c = f.get("tow")
        if c and w.gap(c, f["at"]) > 1:
            if c in w.shards:
                w.g._slide(c, was)
            for d in w.s["drops"]:
                if d["at"] == c and d["k"] == f["what"]:
                    d["at"], d["left"] = was, max(d["left"], 12)
                    break
            f["tow"] = was

    def path(self, w, f, goal, tow=None) -> dict:
        """How far it is home from each tile, round whatever lies about: what she drags would catch on it."""
        lie, far, q = {*w.shards, *w.rot, *(d["at"] for d in w.s["drops"])} - {goal, tow or f.get("tow")}, {goal: 0}, deque([goal])
        while q and len(far) < 500:
            c = q.popleft()
            for n in ((c[0] + i, c[1] + j) for i, j in ORTH):
                if n not in far and n in w.s["floor"] and n not in w.s["dark"] and n not in lie and w.g.level.walkable(*n):
                    far[n] = far[c] + 1
                    q.append(n)
        return far

    def run(self, w, f, steps, score):
        """So many steps, each to whichever tile is best by this count. With something in tow she goes round whatever else lies there."""
        for _ in range(steps):
            x, y = was = f["at"]
            floor, lie = w.s["floor"], {d["at"] for d in w.s["drops"]} if f.get("tow") else ()
            ok = [c for c in w.about(was) if w.free(c) and ((c[0], y) in floor and (x, c[1]) in floor) and not (f.get("tow") and (c in w.shards or c in w.rot or c in lie))]
            best = min([was, *ok], key=lambda c: (score(c), c != was, c))
            if best == was:
                return
            w.put(f, best)
            self.haul(w, f, was)

    def drop(self, f, rest):
        f.update(dull=[*f.get("dull", []), f.get("tow")][-5:], tow=None, rest=rest, puff=0)

    def won(self, w, f):
        """Is somebody standing on the end of her scarf? Then that is that, and it is theirs."""
        c = f.get("tow")
        if not c:
            return False
        who = "you" if c == w.me else next((o["k"] for o in w.folk if o is not f and o["at"] == c), None)
        if who:
            w.did(f, "got", cry="got me!", to=[*c])
            if who == "you" and mind(w.g, "scarf")["you"] < 2:
                sway(w.g, "scarf", "you", 1)
            f["by"] = who
            self.drop(f, 14 if who == "you" else 6)
        elif self.thing(w, c) != f["what"] or w.gap(c, f["at"]) > 2:
            self.drop(f, 4)                    # it went off, or somebody was quicker than that
        return who

    # ---------------------------------------------------------------- nothing is wrong
    def live(self, w, f) -> bool:
        if a := self.after(w, f):
            return self.dance(w, f, a)
        f["puff"] = 0
        if self.won(w, f):
            return True
        if f.get("hurt"):
            if f.get("tow"):
                self.drop(f, 0)
            o = w.person("tailor")
            goal = o["at"] if o and w.gap(o["at"], f["at"]) <= 16 else w.me if mind(w.g, "scarf")["you"] >= 0 and w.gap(w.me, f["at"]) <= 8 else None
            if not goal or w.gap(goal, f["at"]) > 1 and not w.to(f, goal):
                w.wander(f, .4)
            return True
        if f.get("tow"):
            return self.play(w, f)
        f["rest"] = max(0, f.get("rest", 0) - 1)
        tailor = w.person("tailor")
        if f["rest"]:                          # she tells him all about it, unless there is a page to run with
            if not (tailor and not self.game(w)[2] and 1 < w.gap(tailor["at"], f["at"]) <= FAR and w.to(f, tailor["at"], 2)):
                w.wander(f, .7)
            return True
        if self.seek(w, f) or self.tease(w, f):
            return True
        if w.gap(f["at"], f["home"]) <= 1 or not w.to(f, f["home"], 2):
            f["dull"] = f.get("dull", [])[1:]
            if f["pose"] != "glad":
                f["home"] = self.goal(w, f)
        return True

    def reach(self, w, f, c) -> bool:
        """Two steps nearer. True if there is a way."""
        far = w.field(c, 900)
        return any([w.step(f, far) for _ in range(2) if w.gap(c, f["at"]) > 1]) or w.gap(c, f["at"]) <= 1 or self.hop(w, f, far)

    def hop(self, w, f, far) -> bool:
        """Somebody stands in the doorway. Leapfrog."""
        x, y = was = f["at"]
        on = {o["at"] for o in w.folk} | {w.me}
        over = [(far.get(n, 999), n) for i, j in ORTH for n in [(x + 2 * i, y + 2 * j)] if (x + i, y + j) in on and w.free(n) and far.get(n, 999) < far.get(was, 0)]
        if over:
            w.put(f, min(over)[1])
            self.haul(w, f, was)
            w.did(f, "hop", cry="hop!", to=[*f["at"]])
        return bool(over)

    def bored(self, f, what):
        f.update(dull=[*f.get("dull", []), what][-6:], aim=None)

    def seek(self, w, f) -> bool:
        """The thing that somebody else would most like to have; and what the cook is after, because he is so slow."""
        cook = w.person("cook")
        page, home, on = self.game(w)          # that one is no fun without you, and with you there is nothing better
        near = [c for c in self.loose(w, f["at"], 2 * FAR if on else FAR) if (on and w.gap(c, home) > 2 if c == page else c not in f.get("dull", ()))]
        near = [page] if page in near else [c for c in near if w.gap(c, f["at"]) <= FAR]
        fun = lambda c: (sum(1 + (o["k"] == "hen") for o in self.keen(w, c)) + 2 * bool(cook and w.gap(cook["at"], c) <= 5), -w.gap(c, f["at"]), c)
        c = f.get("aim") if f.get("aim") in near else max(near, key=fun, default=None)
        if not c:
            return False
        f["aim"] = c
        if not self.reach(w, f, c):
            self.bored(f, c)
        elif w.gap(c, f["at"]) <= 1:
            goal = self.goal(w, f, c)
            if goal == f["at"]:                # there is nowhere to run to from there
                self.bored(f, c)
                return True
            boring = bool(cook and w.gap(cook["at"], c) <= 5)
            if boring:
                sway(w.g, "cook", "scarf", -1)
            f.update(tow=c, what=self.thing(w, c), goal=goal, n=0, late=0, stuck=0, by="", aim=None)
            w.did(f, "hook", cry="boring!" if boring else "mine!", to=[*c])
        return True

    def tease(self, w, f) -> bool:
        """Nothing lies about: then somebody has to be it. Whoever she taps does what they do when you walk into them."""
        near = [o for o in w.folk if o["k"] in TAPS and w.gap(o["at"], f["at"]) <= FAR and o["id"] not in f.get("dull", ()) and o["pose"] in ("", "sleep", "peck", "lit", "fish") and not o.get("cold") and not o.get("with")]
        o = min(near, key=lambda o: (o["id"] != f.get("aim"), o["k"] != "rat" or o.get("e") is None, w.gap(o["at"], f["at"]), o["id"]), default=None)
        if not o:
            return False
        f["aim"] = o["id"]
        if not self.reach(w, f, o["at"]):
            self.bored(f, o["id"])
        elif w.gap(o["at"], f["at"]) <= 1:
            from web.toys.life import rise
            at, k = o["at"], o["k"]
            if k in ("birds", "heron"):
                rise(w, o)
            elif k == "rat" and o.get("e") is not None and (c := w.spot(at)) and w.lay(c, o["e"]):
                o.update(e=None, rest=10)      # and what it had in its mouth is anybody's
                w.did(o, "drop", to=[*c])
            elif k in ("snail", "hermit", "tent"):
                o.update(pose="shut" if k == "tent" else "tuck", t=5)
            elif k == "dog":
                o.update(pose="wake", t=1)
            else:
                w.flee(o, 2)
            self.bored(f, o["id"])
            f.update(rest=5, by="")
            w.did(f, "tap", to=[*at], **(dict(cry="boo!") if k in ("birds", "heron", "dog", "rat") else {}))
        return True

    def settled(self, w, f):
        self.live(w, f)                        # the lamp is as good a home as any: what she wins ends up round it

    def goal(self, w, f, tow=None) -> tuple:
        """Where home is, this time: by the tailor; or, if she likes you, near what you have yet to see to; or anywhere."""
        page, home, _ = self.game(w)
        if tow and tow == page:
            return home
        if f["pose"] == "glad":
            return f["home"]
        way = self.path(w, f, f["at"], tow)
        near = [c for c in way if 6 <= way[c] <= 24 and w.gap(c, f["at"]) <= 14 and w.free(c)] or [f["at"]]
        near = [c for c in near if w.gap(c, f["at"]) > 5] or near
        o, on = w.person("tailor"), w.onward(f["at"]) if mind(w.g, "scarf")["you"] > 0 else None
        o = o["at"] if o and 4 < w.gap(o["at"], f["at"]) <= 14 else on
        return min(near, key=lambda c: (max(2, w.gap(c, o)), w.gap(c, f["at"]), c)) if o else w.rng.choice(near)

    def play(self, w, f) -> bool:
        """She runs home with it, no faster than is fair, and waits if you fall behind."""
        c, far = f["tow"], self.path(w, f, f["goal"])
        f["n"] += 1
        after = [(w.gap(o["at"], c), o["k"], o["at"]) for o in self.keen(w, c) if o["k"] != "moth"]      # moths only want to be there
        if w.gap(w.me, c) <= 5 and mind(w.g, "scarf")["you"] > -2 and (w.run or f["late"]):
            after.append((w.gap(w.me, c), "you", w.me))
        near = min(after, default=None)
        f["by"] = near[1] if near else ""
        if far.get(f["at"], 0) <= 1 or f["n"] > LONG or f.get("stuck", 0) > 3:
            tailor = w.person("tailor")
            w.did(f, "home", cry="home!", to=[*c])
            if tailor and w.gap(tailor["at"], f["at"]) <= 4:
                w.news("helped", "scarf", "tailor", f["at"])
            self.drop(f, 8)
            return True
        if near and near[0] > 3 and f["late"] < LOST:
            f["late"] += 1
            if f["late"] == 1:
                w.did(f, "wait", cry="come on!")
            return True
        if near and f["n"] % BREATH == 0:
            f["puff"] = 1                      # now
            return True
        f["late"] = 0 if near and near[0] <= 3 else f["late"]
        was = f["at"]
        self.run(w, f, 2 if near and near[1] in QUICK else 1, lambda c: far.get(c, 99) + (5 * max(0, 2 - w.gap(c, near[2])) if near else 0))
        f["stuck"] = 0 if f["at"] != was or self.hop(w, f, far) else f.get("stuck", 0) + 1
        return True

    # ---------------------------------------------------------------- something is wrong: somebody else to play with
    def after(self, w, f):
        """The creature that is after her, if there is one; and what becomes of it when that is over."""
        if not f.get("it"):
            return None
        g, (blows, hp) = w.g, f["it"]
        a = next((a for a in g.actors if getattr(a, "baited", ("",))[0] == "scarf"), None)
        struck = a and g.blows > blows and a.hp < hp
        if a and not struck and a.awake and a.allegiance == "monster" and g.turn <= a.baited[1]:
            f["it"] = (g.blows, a.hp)
            return a
        if a is None and mind(g, "scarf")["you"] < 2:
            sway(g, "scarf", "you", 1)         # that was the best game yet
        w.did(f, "over", cry="you're it!" if struck else "hooray!" if a is None else "bye!" if not a.awake else "enough!")
        self.let_go(g, f)
        return None

    @staticmethod
    def let_go(g, f):
        f["it"] = None
        for a in g.actors:
            if getattr(a, "baited", ("",))[0] == "scarf":
                a.baited = "", -1

    def match(self, w, f, r, asleep=False):
        """Who would do for a game of tag: the nearest creature she can see. Nobody that rules a place, that is no fun."""
        g, able = w.g, []
        for a in g.actors:
            c = a.x, a.y
            if a.allegiance == "monster" and hasattr(a, "awake") and not a.is_boss and getattr(a, "kind", "") != "warden" and g.hostile(a, g.player) and (a.awake or asleep) \
                    and w.gap(c, f["at"]) <= r and c in g._eyes and g._sees(f["at"], c) and g.prey(a) == w.me:
                able.append((w.gap(c, f["at"]), c, a))
        return min(able, key=lambda o: o[:2])[2] if able else None

    def tag(self, w, f, a, turns):
        g = w.g
        self.let_go(g, f)
        g._rouse(a)
        a.baited = "scarf", g.turn + turns
        f.update(it=(g.blows, a.hp), again=g.turn + turns + AGAIN, eye=0)
        w.did(f, "tag", cry="you're it!", to=[a.x, a.y])

    def steps_to(self, w, f) -> dict:
        """Where she can get to in one go, and over which tile."""
        ring, seen, floor = [f["at"]], {f["at"]: None}, w.s["floor"]
        for _ in range(1 if f.get("hurt") else 2):
            ring = [n for c in ring for n in w.about(c) if n not in seen and w.free(n) and (n[0], c[1]) in floor and (c[0], n[1]) in floor and not seen.update({n: c})]
        return seen

    def dance(self, w, f, a) -> bool:
        """Out of what is about to go off; and if there is one after her, three steps from it, never where it means to strike, and about where you are, so that you choose the ground by walking there."""
        g, at, foe, due = w.g, f["at"], (a.x, a.y) if a else None, self.due(w.g)
        if f.get("leapt") == g.turn and at not in due:
            return True                        # that was her turn
        seen = self.steps_to(w, f)
        loads = g.loads
        room = lambda c: sum(n in w.s["floor"] and g.level.walkable(*n) and n not in due for n in w.about(c))
        ok = [c for c in seen if c not in due and c not in loads]
        if not ok:
            return False
        c = min(ok, key=lambda c: ((3 * abs(w.gap(c, foe) - 3) if a else 0) + 2 * max(0, 3 - w.gap(c, w.me)) + max(0, w.gap(c, w.me) - 5) + 2 * (c == at) - room(c) / 3 - any(w.gap(c, n) <= 2 for n in loads), c))
        for to in [c] if seen[c] in (None, at) else [seen[c], c]:
            was = f["at"]
            if to != was:
                w.put(f, to)
                self.haul(w, f, was)
        return True

    @staticmethod
    def due(g) -> set:
        """Where something goes off in the next turns, also where the water carries it. She has played this before."""
        return {*g.marks, *(c for gone in g.ahead()[:3] for c, v in gone.items() if v[0])}

    def danger(self, w, f, foes) -> bool:
        a = self.after(w, f)
        if a or f["at"] in self.due(w.g):
            return self.dance(w, f, a)
        self.won(w, f)
        you = mind(w.g, "scarf")["you"]
        if f.get("hurt") or f["pose"] == "walk":
            return False
        if you < 0:
            return self.spite(w, f)
        a = self.match(w, f, 7) if w.g.turn >= f.get("again", 0) else None
        if not a:
            return False
        if not f.get("eye"):                   # everybody can see what she is up to
            f["eye"] = 1
            w.did(f, "eye", cry="hey! you!")
        else:
            self.tag(w, f, a, WHIM)
        return True

    def spite(self, w, f) -> bool:
        """You have hurt somebody she likes. Then you can do without what lies round you."""
        away = lambda c: -w.gap(c, w.me)
        if c := f.get("tow"):
            if w.gap(c, w.me) > 6:
                self.drop(f, 4)
            self.run(w, f, 1, away)
            return True
        near = [c for c in self.loose(w, w.me, 4) if w.gap(c, f["at"]) <= FAR]
        c = min(near, key=lambda c: (w.gap(c, f["at"]), c), default=None)
        if not c or w.gap(c, f["at"]) > 1 and not w.to(f, c, 2):
            return False
        if w.gap(c, f["at"]) <= 1:
            f.update(tow=c, what=self.thing(w, c), goal=f["at"], n=0, late=0, stuck=0, by="")
            w.did(f, "hook", cry="not yours!", to=[*c])
        return True

    def caught(self, w, f, by, yours) -> bool:
        g = w.g
        if yours and by is None and (near := [(w.gap(c, f["at"]), c) for c, a in g.went.items() if a.allegiance == "monster" and w.gap(c, f["at"]) < 3]):
            by, yours = g.went[min(near)[1]], False      # it splashed over from what a creature had marked: she saw whose that was
        # You get a step before it goes off, and so does she, if she has anywhere to put it. It is her turn as well, and not twice running
        hot, was, a = {*g.last, *g.went, *g.marks, *(c for c, v in (g.shown or [{}])[0].items() if v[0])}, f["at"], f.get("it")
        out = [c for c in self.steps_to(w, f) if c != was and c not in hot and c not in g.loads] if f.get("leapt", -9) < g.turn - 1 else []
        if out:
            w.put(f, min(out, key=lambda c: (w.gap(c, was), -w.gap(c, w.me), c)))
            self.haul(w, f, was)
            f["leapt"] = g.turn
            w.did(f, "skip", cry="missed!" if a else "eek!", to=[*f["at"]])
            return True
        self.let_go(g, f)
        self.drop(f, 4)
        if not f.get("hurt"):
            f["hurt"] = 1
            w.did(f, "hurt", say="The little one has torn her scarf.")
            w.news("hurt", "you" if yours else getattr(by, "faction", None), "scarf", f["at"])
            return True
        w.did(f, "off", cry="I'm off!", say="The little one with the scarf has had enough. She is off, and does not come back to this world.")
        w.news("hurt", "you" if yours else getattr(by, "faction", None), "scarf", f["at"])
        if yours:
            sway(w.g, "scarf", "you", -2)
        w.folk.remove(f)
        return True

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight) -> list:
        g, out = w.g, []
        if f.get("hurt") and w.bag.total():
            def tie():
                from runtime.game import _spend_matter
                _spend_matter(w.bag, 1)
                f.pop("hurt")
                sway(g, "scarf", "you", 1)
                w.did(f, "well", cry="better!")
            out.append((6, "Mend the little one's scarf with 1 matter: she can run again", tie))
        elif not f.get("hurt") and not f.get("it") and mind(g, "scarf")["you"] >= 2 and g.turn >= f.get("again", 0) and (a := self.match(w, f, 8, asleep=True)):
            wake = "" if a.awake else "wake and "
            out.append((7, f"Dare the little one to {wake}tag {a.name}: it is after her and not you for {DARE} turns, or until you strike it", lambda: self.tag(w, f, a, DARE)))
        return out

    def says(self, w, f) -> str:
        if f.get("it"):
            return "Has a creature after her. Strike it, and it is after you again."
        if f.get("hurt"):
            return "Has torn her scarf. Once more, and she is off."
        if f.get("tow"):
            by = f.get("by")
            return "Out of breath, this turn." if f.get("puff") else ("Is running from " + NAMES.get(by, f"the {by}") + "." if by else "Is dragging something off on her scarf.") + " Stand on what she drags, and it is yours."
        if f.get("rest"):
            by = f.get("by")
            return f"Lost it to {NAMES.get(by, f'the {by}')}." if by else "Is getting her breath back."
        return "Is looking for something to hook with her scarf."

    def show(self, w, f) -> dict:
        out = {k: 1 for k in ("puff", "eye") if f.get(k)}
        if f.get("tow"):
            out["tow"] = [*f["tow"]]
        a = f.get("it") and next((a for a in w.g.actors if getattr(a, "baited", ("",))[0] == "scarf"), None)
        if a and (a.x, a.y) in w.g._eyes:
            out["it"] = [a.x, a.y, max(0, a.baited[1] - w.g.turn)]
        return out
