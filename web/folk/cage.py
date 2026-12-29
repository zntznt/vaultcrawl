"""The one with the cage. It has room for one thing, and what is shut in is safe, and out of time, until she opens it.

She takes in whatever creeps and is small, one of each kind, and carries it to a bit of straw (`fold`). Whoever wanders off is fetched back.
When nobody is out alone she takes a crystal for an egg, lays it on the straw and sits by it. After a while it goes on the heap like the others.
A crystal near them is carried away and laid on a heap (`heap`), or beside the cook if it is fire. A mark that would go off under somebody
she cares for she shuts in as well, and later opens the cage on that same heap: she does not think of what else lies there.
When all are in and nothing is wrong she finds the place damp after a while, and moves house with everybody, one by one.

`f["in"]` is what is in the cage: None, ["animal", the animal], ["crystal", element], ["egg", element] or ["mark", powers by element].
"""
from __future__ import annotations

from runtime.entities import Actor
from web.folk import FAR, Person, mind, sway
from web.marks import CORNERS, ELEMENTS, FIRE

SMALL = {"hen": "the hen", "silverfish": "the silverfish", "snail": "the snail", "hare": "the hare", "hermit": "the hermit", "rat": "the rat", "moth": "the moth", "owl": "the owl", "jelly": "the jellyfish"}
SEEK, FAR_HOME, ROOM, DAMP = 16, 30, 5, 20      # how far she looks for them, how many steps she will carry one, how far they may stray, turns of quiet before she moves house
STAYS, FUSE = 60, 4                       # turns she keeps by you when asked, and what a mark you ask for has left to go


class Cage(Person):
    name = "cage"
    likes = {"cook": 1, "scarf": 1, "post": -1}

    # ---------------------------------------------------------------- the cage
    def let_out(self, w, f, at=None, asked=False) -> bool:
        """Whatever is in it, on a tile here. A mark goes off there in three turns, and is hers, not yours, unless you asked for it."""
        kind, what = f["in"]
        c = at or w.spot(f["at"], 2, bare=kind != "animal")
        if c is None or kind == "mark" and not self.open(w, [c], what, 3) or kind in ("crystal", "egg") and not w.lay(c, what):
            return False
        if kind == "animal":
            what.update(at=c, home=c, was=c, kept=1, **({"den": c} if what["k"] == "hare" else {}))
            w.folk.append(what)
            w.full.add(c)
        elif kind == "mark" and not asked:
            w.g.signed[c] = Actor(*f["at"], "@", "The one with the cage", 1, 1, 0, allegiance="npc", faction="cage")
        elif kind == "egg":
            f.update(egg=c, quiet=0)
        f.update({"in": None, "from": c if kind == "mark" else None})
        w.did(f, "opens", to=[*c])
        return True

    def open(self, w, tiles, powers, turns) -> bool:
        """The powers that were shut in, on the ground again: all of them or none."""
        was, told = w.g.marks, len(w.g.fx)
        if all(w.mark(tiles, e, n, turns) for e, n in enumerate(powers) if n):
            return True
        w.g.marks = was
        del w.g.fx[told:]
        return False

    def take_mark(self, w, f, c) -> bool:
        left = dict(w.g.marks)
        powers = left.pop(c)[0]
        if not w.g.fair(left):
            return False
        if f.get("in") and not self.let_out(w, f):
            return False
        w.g.marks = {t: m for t, m in w.g.marks.items() if t != c}
        w.g.signed.pop(c, None)
        f["in"] = ["mark", list(powers)]
        w.did(f, "shut", cry="clack", e=max(range(6), key=lambda e: powers[e]), to=[*c], **(dict(say="She shuts the mark in her cage.") if c == w.me else {}))
        return True

    # ---------------------------------------------------------------- when all is well
    def moved(self, w, f):
        """New straw."""
        for k in ("fold", "heap", "old"):
            f.pop(k, None)

    def live(self, w, f) -> bool:
        self.grieve(w, f)
        f["rest"] = max(0, f.get("rest", 0) - 1)
        if "fold" not in f:
            self.settle(w, f, f["at"])
        if f.get("stays"):
            f["stays"] -= 1
            if f["in"] and f["in"][0] == "mark" and w.gap(f["at"], w.me) <= SEEK:
                if w.gap(f["at"], w.me) > 2:
                    self.go(w, f, w.me)
                return True
            f["stays"] = 0
        post = w.person("post")
        if post and mind(w.g, "cage")["post"] < 0 and w.gap(post["at"], f["at"]) <= 3 and w.g._sees(post["at"], f["at"]):
            f["shy"] = f.get("shy", 0) + 1
            if f["shy"] <= 6:                  # he would only write it down
                if f["shy"] == 1:
                    w.did(f, "hides", cry="hm")
                return True
        else:
            f["shy"] = 0
        return self.carry(w, f) if f.get("in") else self.seek(w, f)

    def settled(self, w, f):
        if "fold" not in f or f.get("lamp") is None:
            f["lamp"] = 1                      # by the light, and that is where they all stay
            self.settle(w, f, f["home"])
        self.live(w, f)

    def settle(self, w, f, c):
        """The straw goes here, and the heap ten steps off, or as far as there is ground nobody holds."""
        way = w.field(c, 900)
        far = max((n for n in way if way[n] <= 10 and w.bare(n)), key=lambda n: (w.gap(n, c), n), default=c)
        f.update(no=0, fold=c, home=c, old=f.get("heap", far), heap=far, quiet=0)

    def go(self, w, f, goal) -> bool:
        """A step that way. If somebody stands in it they change places: she has something in the cage."""
        if w.to(f, goal):
            return True
        way, (x, y) = w.field(goal), f["at"]
        o = next((o for o in w.folk if o["at"] != w.me and not {o["at"], f["at"]} & w.g.marks.keys() and abs(o["at"][0] - x) + abs(o["at"][1] - y) == 1 and way.get(o["at"], 999) < way.get(f["at"], 0)), None)
        if o:
            f["at"], o["at"] = o["at"], f["at"]
            return True
        side = next((c for i, j in CORNERS for c in [(x + i, y + j)] if way.get(c) == way.get(f["at"]) and w.free(c) and {(x + i, y), (x, y + j)} <= w.s["floor"]), None)
        side and w.put(f, side)                # past whoever it is, and no nearer yet
        return False

    def carry(self, w, f) -> bool:
        kind, what = f["in"]
        cook = w.person("cook") if kind == "crystal" and what == FIRE and mind(w.g, "cage")["cook"] >= 0 else None
        cook = cook if cook and w.gap(cook["at"], f["at"]) <= SEEK else None
        goal = cook["at"] if cook else f["fold"] if kind in ("animal", "egg") else f["heap"]
        if w.gap(f["at"], goal) > 1:
            f["stuck"] = 0 if self.go(w, f, goal) else f.get("stuck", 0) + 1
            if f["stuck"] < 6:
                return True
            goal = f["at"]                     # there is no way there: here, then
        clear = lambda c: w.gap(c, w.me) >= 4 and all(w.gap(o["at"], c) >= 3 for o in w.folk if o is not f)
        if kind == "mark" and not clear(goal):   # not with anybody standing there: she waits, and then goes elsewhere with it
            f["quiet"] = f.get("quiet", 0) + 1
            off = [c for c in w.field(f["at"]) if clear(c) and w.bare(c)] if f["quiet"] % 6 == 0 else []
            f["heap"] = w.rng.choice(off) if off else f["heap"]
            return True
        if self.let_out(w, f, goal if kind == "mark" and goal != f["at"] else w.spot(goal, 2, bare=kind != "animal")):
            f["stuck"] = 0
            if cook:
                w.news("helped", "cage", "cook", cook["at"])
        return True

    def seek(self, w, f) -> bool:
        kept = [a for a in w.folk if a.get("kept") and w.gap(a["at"], f["fold"]) <= ROOM]
        fond, way = mind(w.g, "cage")["you"], w.field(f["fold"], 900)      # only what she could carry home on foot
        near = [c for c in w.shards if way.get(c, 99) <= FAR_HOME and c != w.me and w.gap(c, f["heap"]) > 2 and (kept or c != f.get("egg"))
                and (fond >= 2 and w.gap(c, w.me) <= 2 or any(w.gap(c, o) <= 2 for o in [f["fold"], *(a["at"] for a in kept)]))]
        c = min(near, key=lambda c: (w.gap(c, f["at"]), c), default=None)
        have = {a["k"] for a in kept}
        want = [a for a in w.folk if a["k"] in SMALL and not a.get("with") and a["pose"] != "perch" and w.gap(a["at"], f["at"]) <= SEEK and a not in kept and way.get(a["at"], 99) <= FAR_HOME and a["id"] != f.get("no") and (a.get("cold") or a["k"] not in have)]
        a = min(want, key=lambda a: (not a.get("cold"), w.gap(a["at"], w.me) if fond < 0 else 0, w.gap(a["at"], f["at"]), a["id"]), default=None)
        if c and not (a and f.get("last") == "crystal"):
            f["at"] == c or self.go(w, f, c)
            if w.gap(f["at"], c) <= 1:
                f.update({"in": ["crystal", w.lift(c)], "last": "crystal"})
                w.did(f, "takes", e=f["in"][1], to=[*c])
        elif a:
            f["stuck"] = f.get("stuck", 0) + 1 if w.gap(f["at"], a["at"]) > 1 and not self.go(w, f, a["at"]) else 0
            if f["stuck"] > 5:
                f.update(no=a["id"], stuck=0)
            if w.gap(f["at"], a["at"]) <= 1:
                late = w.folk.index(a) > w.folk.index(f)
                w.folk.remove(a)
                if late:                       # it has yet to move this turn: she has it next time
                    w.folk.insert(0, a)
                    return True
                w.full.discard(a["at"])
                if a.pop("cold", None):
                    a["warm"] = w.s["due"]
                f.update({"in": ["animal", a], "last": "animal", "no": 0})
                w.did(f, "takes", cry="there now", to=[*a["at"]])
        else:
            f["quiet"] = f.get("quiet", 0) + 1
            egg, damp = f.get("egg") in w.shards, f["quiet"] > DAMP
            c = None if egg or damp or kept else min((c for c in w.shards if way.get(c, 99) <= FAR_HOME and c != w.me and min(w.gap(c, f["heap"]), w.gap(c, f["old"])) > 2), key=lambda c: (w.gap(c, f["at"]), c), default=None)
            if egg and damp:
                if w.gap(f["at"], f["egg"]) <= 1:
                    f.update({"in": ["crystal", w.lift(f["egg"])], "egg": None})      # and with the next quiet turn she moves
                    w.did(f, "takes", cry="no egg", e=f["in"][1])
                else:
                    self.go(w, f, f["egg"])
            elif c:
                f["quiet"] = 0
                w.gap(f["at"], c) > 1 and self.go(w, f, c)
                if w.gap(f["at"], c) <= 1:
                    f["in"] = ["egg", w.lift(c)]
                    w.did(f, "takes", cry="an egg", e=f["in"][1], to=[*c])
            elif damp and not egg and not f.get("lamp"):
                far = [n for n in way if 8 <= way[n] <= 20 and w.gap(n, f["fold"]) > 4 and w.bare(n)]
                if far:                        # nearer to whoever is still out there alone
                    out = [a["at"] for a in w.folk if a["k"] in SMALL and a["k"] not in have and a["at"] in way]
                    n = w.rng.choice(far)
                    self.settle(w, f, min(far, key=lambda c: (min(w.gap(c, o) for o in out), c)) if out else n)
                    w.did(f, "moves", cry="damp here", to=[*f["fold"]])
            elif w.gap(f["at"], f["fold"]) > 2:
                self.go(w, f, f["fold"])
            else:
                w.wander(f, .3, 2)
        return True

    # ---------------------------------------------------------------- when it is not
    def danger(self, w, f, foes) -> bool:
        from web.folk import PEOPLE            # which has to load this file first
        self.grieve(w, f)
        g, held, fond = w.g, f.get("in"), mind(w.g, "cage")
        if f.get("stays") and held and held[0] == "mark":
            foe = min((a for a in foes if a.allegiance == "monster" and w.gap((a.x, a.y), f["at"]) <= 3), key=lambda a: (w.gap((a.x, a.y), f["at"]), a.x, a.y), default=None)
            if foe and self.let_out(w, f, (foe.x, foe.y), asked=True):
                f["stays"] = 0
                return True
            if w.gap(f["at"], w.me) > 2 and f["at"] not in g.marks and self.go(w, f, w.me):
                return True
        want = [(3 if fond["you"] > 1 else 1, w.me)] if fond["you"] > 0 else []
        want += [(2, c) for o in w.folk if o["k"] in SMALL for c in [o["at"], *w.about(o["at"])]]      # under a small one, or right beside it
        want += [(1, o["at"]) for o in w.folk if o is not f and o["k"] in PEOPLE and fond[o["k"]] >= 0] + [(0, f["at"])]
        want = [(-much, w.gap(c, f["at"]), c) for much, c in want if c in g.marks and c != f.get("from") and w.gap(c, f["at"]) <= min(3, g.marks[c][1])]
        for much, far, c in sorted(want):
            if held and not (much == -3 and held[0] != "mark"):      # full, and only for you does she put out what is in it
                break
            if far > 1:
                if f["at"] not in g.marks and self.go(w, f, c):
                    return True
            elif self.take_mark(w, f, c):
                for o in w.folk:
                    if o["at"] == c and o is not f and o["k"] in PEOPLE:
                        w.news("helped", "cage", o["k"], c)
                return True
        if f.get("from") in g.marks and f["at"] not in g.marks and w.gap(f["at"], f["from"]) < 4:
            return w.step(f, w.field(f["from"]), down=False)      # she knows what she has let out
        if f.get("hurt") or held and held[0] == "mark" or f["at"] in g.marks or any(w.gap((a.x, a.y), f["at"]) <= 2 for a in foes):
            return False
        dear = [w.me] if fond["you"] > 1 else [o["at"] for o in w.folk if o["k"] in SMALL]
        dear = min((c for c in dear if w.gap(c, f["at"]) <= SEEK), key=lambda c: (w.gap(c, f["at"]), c), default=None)
        return bool(dear) and w.gap(dear, f["at"]) > 1 and self.go(w, f, dear)      # anybody else gets away. She goes and stands by them

    def caught(self, w, f, by, yours) -> bool:
        """The cage falls open."""
        if f.get("in"):
            if self.let_out(w, f, asked=yours):
                if by is not None and f["from"]:
                    w.g.signed[f["from"]] = by      # whoever struck her has it on their conscience
            else:
                f["in"] = None
        return False

    def grieve(self, w, f):
        """She has seen what became of a small one, and whose doing it was."""
        for x in w.g.fx:
            if x["t"] == "life" and x["what"] == "caught" and x["k"] in SMALL and x["id"] not in f.setdefault("lost", []) and w.gap(tuple(x["at"]), f["at"]) <= FAR and w.g._sees(f["at"], tuple(x["at"])):
                f["lost"] = [*f["lost"], x["id"]][-9:]
                by = w.g.went.get(tuple(x["at"]))
                if by is None or by.allegiance == "companion":
                    sway(w.g, "cage", "you", -1)
                    w.did(f, "grieves", cry="you!", say=f"She saw what you did to {SMALL[x['k']]}.")

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight) -> list:
        held, out, have = f.get("in"), [], w.bag.total()
        from web.toys.life import _spend
        if fight:
            return out
        w.full = {(a.x, a.y) for a in w.g.actors} | {o["at"] for o in w.folk} | {w.me}
        if held and held[0] == "mark":
            what = " and ".join(f"{n} {ELEMENTS[e]}" for e, n in enumerate(held[1]) if n)
            go = "go" if " and " in what else "goes"
            if mind(w.g, "cage")["you"] > 1 and not f.get("stays"):
                out.append((7, f"Ask her to come with you: for {STAYS} turns she opens the cage under the first creature within 3 steps of her, and {what} {go} off there in 3 turns", lambda: (f.update(stays=STAYS), w.did(f, "comes"))))
            elif self.fits(w, held[1]):
                def here():
                    if self.open(w, [w.me], held[1], FUSE):
                        f.update({"in": None, "stays": 0, "from": w.me})
                        w.did(f, "opens", to=[*w.me])
                out.append((6, f"Ask her to open the cage: {what} {go} off where you stand, {FUSE - 1} turns after this one", here))
        elif have and not f.get("rest") and (held and held[0] == "animal" or any(a.get("kept") and w.gap(a["at"], f["at"]) <= ROOM for a in w.folk)) and mind(w.g, "cage")["you"] < 3:
            out.append((4, "Give her 1 matter for feed: she thinks better of you", lambda: (_spend(w.g, 1), f.update(rest=40), sway(w.g, "cage", "you", 1), w.did(f, "thanks", cry="for them"))))
        elif have and held and held[0] == "animal" and w.spot(w.me, 1, bare=False):
            def out_here():
                if self.let_out(w, f, w.spot(w.me, 1, bare=False)):
                    _spend(w.g, 1)
            out.append((3, f"Give her 1 matter: she lets {SMALL[held[1]['k']]} out beside you", out_here))
        return out

    def fits(self, w, powers) -> bool:
        """Would you have a way out of it?"""
        marks, told = w.g.marks, len(w.g.fx)
        ok = self.open(w, [w.me], powers, FUSE)
        w.g.marks = marks
        del w.g.fx[told:]
        return ok

    def says(self, w, f) -> str:
        held = f.get("in")
        if f.get("shy"):
            return "Waits until the letter carrier has gone by."
        if f.get("stays"):
            return "Comes with you, and has one hand on the little door."
        if not held and f.get("egg") in w.shards:
            return "Sits by a crystal and waits for it to hatch."
        if not held:
            return "The cage is empty. " + ("She keeps crystals away from you." if mind(w.g, "cage")["you"] > 1 else "She is looking for whoever is small and out alone.")
        return {"egg": lambda e: f"Has a crystal of {ELEMENTS[e]} in the cage. She takes it for an egg.", "animal": lambda a: f"Has {SMALL[a['k']]} in the cage, and carries it to the straw.", "crystal": lambda e: f"Has a crystal of {ELEMENTS[e]} in the cage, and carries it away from them.",
                "mark": lambda p: f"Has a mark in the cage: {' and '.join(f'{n} {ELEMENTS[e]}' for e, n in enumerate(p) if n)}. She means to be rid of it on her heap."}[held[0]](held[1])

    def show(self, w, f) -> dict:
        out = dict(fold=[*f["fold"]]) if "fold" in f else {}
        if held := f.get("in"):
            kind, what = held
            out["cage"] = [kind, what["k"] if kind == "animal" else ELEMENTS[what] if kind in ("crystal", "egg") else [ELEMENTS[e] for e, n in enumerate(what) if n]]
        return out
