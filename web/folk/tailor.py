"""The tailor. Shears for legs, a reel in his hand, and his mouth full of pins, so he never says anything you can make out.

He cannot see two loose things lie apart, nor a doorstep with a draught on it: he runs a seam through the floor from one to the other, and what goes off at one end of a seam
goes off at the other (`Law.sewn` in web/marks.py, which every forecast knows). And he cannot see anybody torn. In a fight he goes TOWARD
whoever is hurt and sews them up, and he does not ask whose side they are on, unless he has come to think something of you, or of them.
All of it takes thread. He gets it out of weeds, scrap and whatever animal holds still, or from you.
"""
from __future__ import annotations

from web.folk import Person, mind, sway
from web.marks import ORTH

MOST, SEAMS = 3, 3                    # threads on his reel, and seams he keeps in one floor
CLOSES, TACK = 4, 2                   # life in one mending, and turns somebody tacked down stands open
LONG = range(3, 11)                   # how far apart two things may lie to be worth sewing together
WAITS = 40                            # turns with nothing left to sew before he unpicks the oldest and begins again


REACH = 16                            # how far off he sees that something wants sewing
COATS = {k: f"the {k}" for k in ("birds", "moth", "mitten", "dog", "elk", "camel", "heron", "rat", "owl", "tent")} | {"hare": "the hedge hare"}
COMB = 20                             # turns before he combs another animal


def short(a) -> str:
    return a.name.split(" of ")[0]


def stapled(a) -> list:
    """What it has put on that would tear off again."""
    return [p for p in getattr(a, "pieces", ()) if p["how"] == "staple"]


def sews(pieces):
    for p in pieces:
        p["how"] = "sew"


class Tailor(Person):
    name = "tailor"
    likes = {"scarf": 2, "post": 1, "chart": -1}

    # ---------------------------------------------------------------- thread, and what he does with it
    def reel(self, f, n=0) -> int:
        f["reel"] = max(0, min(MOST, f.get("reel", 2) + n))
        return f["reel"]

    def seams(self, g, seams=None) -> tuple:
        """The seams in this floor. Changed, the law of the ground changes with them, so that every forecast does."""
        if seams is not None:
            g.level.sewn = tuple(seams)
            g.law = g.law._replace(sewn=g.level.sewn)
        return getattr(g.level, "sewn", ())

    def torn(self, w, f, r) -> list:
        """Whoever is hurt near here, whom he sees to first in front: (how pressing, how far, name, where, close it)."""
        g, m, out = w.g, mind(w.g, "tailor"), []
        for o in w.folk:
            if o is not f and o.get("hurt") and m[o["k"]] > -3 and w.gap(o["at"], f["at"]) <= (16 if m[o["k"]] > 1 else r):
                out.append((1 - m[o["k"]], o["k"], o["at"], lambda o=o: (o.pop("hurt", None), w.news("helped", "tailor", o["k"], o["at"]))))
        if m["you"] > 0 and g.player.hp < g.player.max_hp:
            out.append((1 - m["you"], "you", w.me, lambda: g._mend(CLOSES)))
        for a in g.actors:
            ours = a.allegiance == "companion"
            if 0 < a.hp and (a.hp < a.max_hp or stapled(a)) and not getattr(a, "down", 0) and (ours or getattr(a, "awake", False) and a.allegiance == "monster" and m["you"] < 2 and m[a.faction] > -1):
                out.append((1 if ours else 2 if m["you"] >= 0 else -1, short(a), (a.x, a.y), lambda a=a: (setattr(a, "hp", min(a.max_hp, a.hp + CLOSES)), sews(stapled(a)))))
        return sorted(((n, w.gap(f["at"], at), who, at, do) for n, who, at, do in out if w.gap(f["at"], at) <= r or n < 0 and who != "you"), key=lambda o: o[:4])

    def mends(self, w, f, r=8) -> bool:
        """Go there, thread the needle, and the turn after that it is closed: so you see it coming, and whom it is for."""
        near = self.torn(w, f, r) if self.reel(f) else []
        now = next((o for o in near if o[2] == f.get("on") and o[1] <= 2), None)
        if now:
            now[4]()
            self.reel(f, -1)
            f["on"], f["at_it"] = None, None
            w.did(f, "sewn", to=[*now[3]], cry="there")
            return True
        for _, far, who, at, _ in near:
            if far > 1 and not w.to(f, at):
                continue
            f["at_it"], f["aim"] = ["mend", who], [*at]
            f["on"] = who if w.gap(f["at"], at) <= 1 else None
            if f["on"]:
                w.did(f, "needle", to=[*at], cry="mm")
            return True
        f["on"] = None
        return False

    # ---------------------------------------------------------------- a turn of peace
    def live(self, w, f):
        g, m = w.g, mind(w.g, "tailor")
        f["home"], f["at_it"] = f["at"], None
        if self.mends(w, f):
            f["end"] = None
            return True
        cuts = w.person("chart")
        if cuts and m["chart"] < 0 and w.gap(cuts["at"], f["at"]) <= 2 and w.step(f, w.field(cuts["at"]), down=False):
            f["at_it"] = ["shy"]
            if g.turn > f.get("shy", 0):
                w.did(f, "shy", cry="mm!")
            f["shy"] = g.turn + 12
            return True
        return self.work(w, f) or self.thread(w, f) or self.again(w, f, self.seams(g))

    def work(self, w, f) -> bool:
        """What he has sewn, and what he has yet to."""
        g, cuts = w.g, w.person("chart")
        loads, seams = g.loads, self.seams(g)
        f["held"] = [c for c in f.get("held", ()) if any(c in s for s in seams)]
        loose = next(((c, s) for s in seams for c in s if c in f["held"] and c not in loads and c != w.me and w.gap(c, f["at"]) <= 16), None)
        if loose and not f.get("end"):             # somebody has carried off what it held
            c, s = loose
            if w.gap(f["at"], c) > 1 and w.to(f, c):
                f["at_it"] = ["loose"]
                return True
            if w.gap(f["at"], c) <= 1:
                self.seams(g, [o for o in seams if o != s])
                self.reel(f, 1)
                blame = cuts and w.gap(cuts["at"], c) <= 8
                if blame:                          # it was the rat. It is always the one with the map
                    sway(g, "tailor", "chart", -1)
                w.did(f, "unpick", to=[*c], cry="mm!!" if blame else "mm?")
                return True
        return self.seam(w, f, loads, seams)

    @staticmethod
    def pick(gap, at, things, seams, doors=(), no=None):
        """Which two he would sew together next, standing here: two things sooner than a thing and a doorstep, of two kinds sooner than of one, and then
        whatever is the least walk. Nothing beside a seam that is there already. Whoever wants to know beforehand asks this."""
        ends = sorted((gap(c, at), c) for c in {*things, *doors} if not any(gap(c, e) < 3 for s in seams for e in s))
        pairs = [((b not in things) + (c not in things), things.get(b) == things.get(c), n + gap(b, c), b, c) for n, b in ends for _, c in ends if gap(b, c) in LONG and no not in (b, c)]
        return min(pairs)[3:] if pairs else None

    def seam(self, w, f, loads, seams) -> bool:
        """From one loose thing to another. He walks it, and the thread runs out behind him."""
        g, end = w.g, f.get("end")
        if end and not all(c in loads for c in f["ties"]):
            f["end"] = None
            w.did(f, "slack", to=[*end[0]], cry="mm?")
            return True
        if not end:
            if not self.reel(f) or len(seams) >= SEAMS:
                return False
            if g.turn % 3:
                return False
            walk, far = [c for c in w.field(f["at"]) if c != w.me and w.gap(c, w.me) <= REACH - 2], lambda c: w.gap(c, f["at"])
            near = {*walk, *((c[0] + i, c[1] + j) for c in walk for i, j in ORTH)}      # what he can stand beside, if not on it
            things = {c: e for c, e in loads.items() if c in near and c != w.me and w.gap(c, w.me) <= REACH - 2 and far(c) <= REACH}
            inside = w.s["dark"] | {*g.steps, *g._gates}
            doors = [c for c in walk if far(c) <= REACH and any((c[0] + i, c[1] + j) in inside for i, j in ORTH)]
            two = self.pick(w.gap, f["at"], things, seams, doors, f.get("no"))
            if not two:
                f["no"] = None
                return False
            f["end"], f["pulls"] = [*two], 0
            f["ties"], f["stuck"] = [c for c in f["end"] if c in loads], 0
        a, b = map(tuple, f["end"])
        f["at_it"], goal = ["seam"], b if f["pulls"] else a
        if w.gap(f["at"], goal) > 1 or not f["pulls"] and f["at"] != goal:
            if w.to(f, goal):
                f["stuck"] = 0
                return True
            f["stuck"] += 1
            if w.gap(f["at"], goal) > 1:
                if f["stuck"] > 6:             # somebody stands in the way, and goes on standing there
                    f["no"], f["end"] = f["end"][f["pulls"]], None
                return True
        if not f["pulls"]:                         # to the one, and make it fast
            f["pulls"] = 1
            w.did(f, "knot", to=[*a])
            return True
        if w.me not in (a, b):                     # he waits until you are off it
            self.seams(g, [*seams, (a, b)])
            self.reel(f, -1)
            f["end"], f["done"], f["held"] = None, g.turn, [*f["held"], *f["ties"]]
            w.did(f, "seam", to=[*a], cry="mm-hm")
        return True

    def thread(self, w, f) -> bool:
        """Weeds are flax and scrap is rag: pulled up and picked apart, each is one thread more."""
        if self.reel(f) >= MOST:
            return False
        at = f["at"]
        scrap = {d["at"]: d for d in w.s["drops"] if d["k"] in ("scrap", "page")}
        if at in w.plants or at in scrap:
            f["pulls"] = f.get("pulls", 0) + 1
            f["at_it"] = ["spin"]
            if f["pulls"] >= 3:
                w.plants.discard(at)
                if at in scrap:
                    w.s["drops"].remove(scrap[at])
                f["pulls"] = 0
                self.reel(f, 1)
                w.did(f, "spun")
            return True
        f["pulls"] = 0
        near = sorted((w.gap(c, at), c) for c in {*w.plants, *scrap} if w.gap(c, at) <= 12 and w.free(c))
        if any(w.to(f, c) for _, c in near[:4]):
            f["at_it"] = ["weed"]
            return True
        coat = min((o for o in w.folk if o["k"] in COATS and o["pose"] != "perch" and w.gap(o["at"], at) <= 12 and (w.gap(o["at"], at) < 2 or o["at"] in w.field(at))), key=lambda o: (w.gap(o["at"], at), o["id"]), default=None)
        if not coat or w.g.turn < f.get("comb", 0):
            return False
        if w.gap(coat["at"], at) > 1 and not w.to(f, coat["at"]):
            return False
        f["at_it"] = ["comb", COATS[coat["k"]]]
        if f["at"] != at:
            return True
        f["comb"] = w.g.turn + COMB
        self.reel(f, 1)
        w.did(f, "comb", to=[*coat["at"]], cry="mm-hm")
        w.startle(at, 4)                           # none of them likes it, and the birds are off
        return True

    def again(self, w, f, seams) -> bool:
        """Nothing left to do. It could have been neater."""
        if seams and w.g.turn - f.setdefault("done", w.g.turn) > WAITS:
            self.seams(w.g, seams[1:])
            self.reel(f, 1)
            f["done"] = w.g.turn
            w.did(f, "unpick", to=[*seams[0][0]], cry="mm.")
            return True
        dear = w.person("scarf")
        if dear and 2 < w.gap(dear["at"], f["at"]) <= 12 and w.to(f, dear["at"]):
            f["at_it"] = ["dear"]
            return True
        if f["at"] == f.get("go") or not f.get("go") or not w.to(f, f["go"]):      # somebody else's floor, then
            far = [c for c in w.field(f["at"]) if 4 <= w.gap(c, f["at"]) and w.gap(c, w.me) <= 12 and w.free(c)]
            f["go"] = w.rng.choice(far) if far else None
            return False
        f["at_it"] = ["round"]
        return True

    def settled(self, w, f):
        f["at_it"] = None
        if self.mends(w, f, 5):
            return
        if w.g.turn % 20 == 0:
            self.reel(f, 1)
        if not self.work(w, f) and f["at"] != f["home"]:      # he has his lamp now, and goes on with his work
            w.to(f, f["home"])

    # ---------------------------------------------------------------- when something is wrong
    def danger(self, w, f, foes):
        f["end"], f["at_it"] = None, None
        if f["at"] in w.g.marks:
            f["on"] = None
            return False
        return self.mends(w, f)

    def heard(self, w, f, n):
        """His seams are there to be used, and he minds it all the same: not for ever if it was you, but he does not sew for a house that tears them."""
        super().heard(w, f, n)
        by = n.get("by")
        if n["what"] == "torn" and by and mind(w.g, "tailor")[by] > -1:
            sway(w.g, "tailor", by, -1)

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight):
        from web.relight import BODY              # it is what loads this file
        from web.toys.pieces import called, yours
        g, out, n, p = w.g, [], self.reel(f), w.g.player
        short_of, m = min(CLOSES, p.max_hp - p.hp), mind(g, "tailor")["you"]

        def spend(what, at, do):
            do()
            self.reel(f, -1)
            f["on"] = None
            w.did(f, what, to=[*at], cry="there" if what == "sewn" else "mm!")
        if n and f.get("hurt"):
            out.append((8, f"Sew up the tailor with 1 of his {n} threads: he cannot reach his own back", lambda: spend("sewn", f["at"], lambda: (f.pop("hurt"), sway(g, "tailor", "you", 1)))))
        if n and short_of > 0:
            out.append((7 if fight else 5, f"Let the tailor sew you up: {short_of} life, for 1 of his {n} threads", lambda: spend("sewn", w.me, lambda: g._mend(CLOSES))))
        if n and m >= 2 and (a := min((a for a in g.actors if a.allegiance == "monster" and getattr(a, "awake", False) and not a.is_boss and a.open < 1 and not getattr(a, "down", 0) and w.gap((a.x, a.y), f["at"]) <= 3),
                                      key=lambda a: (w.gap((a.x, a.y), f["at"]), a.x, a.y), default=None)):
            def tack():
                a.wind, a.commit, a.tying, a.open = None, 0, False, TACK + 1      # this turn does not count
            out.append((9, f"Have the tailor tack {short(a)} to the floor: it stands open for {TACK} turns, for 1 of his {n} threads", lambda: spend("tack", (a.x, a.y), tack)))
        if n and (part := BODY.curable(g, "loose")) and (page := g.flesh["page"]) and page["at"] is None:
            out.append((8, f"Have the tailor sew your loose page back in: {BODY._called(page)}, for 1 of his {n} threads",
                        lambda: spend("sewn", w.me, lambda: BODY.heal(g, part, "He pulled the thread tight, and bit it off."))))
        if n and (loose := [p for p in yours(g).values() if p["how"] != "sew"]):
            out.append((6, f"Have the tailor sew on your {called(loose[0])}, for 1 of his {n} threads", lambda: spend("sewn", w.me, lambda: sews(loose[:1]))))
        for i in BODY.has(g) if n else ():
            if (part := BODY.curable(g, i.key)) and (does := i.thread(g)):
                out.append((8, f"Have the tailor {does}, for 1 of his {n} threads", lambda part=part: spend("sewn", w.me, lambda: BODY.heal(g, part, "He pulled the thread tight, and bit it off."))))
        if n < MOST and w.bag.total() >= 2 and g.turn >= f.get("paid", 0):      # it takes him a while to use it up
            def pay():
                from web.toys.life import _spend
                _spend(g, 2)
                self.reel(f, 1)
                f["paid"] = g.turn + 12
                sway(g, "tailor", "you", 1)
                w.did(f, "spun", cry="mm-hm")
            out.append((6 if fight and not n else 4, f"Give the tailor 2 matter: he makes 1 thread of it, and has {n + 1}", pay))
        return out

    # ---------------------------------------------------------------- what the page is told
    def says(self, w, f):
        n, (at, *who) = self.reel(f), f.get("at_it") or [""]
        now = {"mend": f"Is on his way to sew up {who[0] if who else ''}.", "seam": "Is sewing two loose things together.", "loose": "Something has gone from the end of a seam.",
               "spin": "Is picking something apart for thread.", "weed": "Is after something to make thread of.", "comb": f"Is going to comb a thread out of {who[0] if who else ''}.", "shy": "Keeps his work away from the one with the map.",
               "round": "Is looking for something that has come apart.", "dear": "Is looking after a certain scarf."}.get(at, "Has pins in his mouth.")
        return f"{now} {n} thread{'s' * (n != 1)} on the reel."

    def show(self, w, f):
        return dict(reel=self.reel(f), end=[*f["end"][0]] if f.get("end") and f.get("pulls") else None, aim=f["aim"] if (f.get("at_it") or [""])[0] == "mend" else None)
