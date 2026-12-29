"""The man with the map. The map is right, and where the ground is otherwise he corrects the ground.

    peace     he draws five things to a sheet: crystals before all, or else a weed, a puddle, a body, whatever stands there. Then he goes round them
              again. If a crystal is not where he drew it he fetches it, or any other, and puts it there; a weed that is gone he cuts out anew.
              When all is right he lays the sheet down, for whoever wants it, and starts on the next stretch of country. In a hurry he draws one
              tile out, and then that is where the crystal goes. For every sheet he looks into a dark room from outside
    marks     a creature comes, and he lays a crease in the map between it and himself, for everybody to see. Whatever is marked on his side of it
              then goes over to the other, on top of what is marked there. So it is good to stand behind him and bad to stand before him, unless
              he likes you. Whoever steps onto him has spoiled it, and a creature beside him has him run like anybody
"""
from __future__ import annotations

from web.folk import Person, mind, sway
from web.marks import ELEMENTS, ORTH, forecast, moved, survivable

SHEET, WIDE, HIGH = 5, 4, 3            # things to a sheet; tiles on either side of the crease, and to either end of it
REST, SHAKEN, HEEDS = 12, 10, 7        # turns before the paper takes another crease, turns his hand shakes after a fright, and how near a creature has him fold
WAYS = {(0, -1): "north", (0, 1): "south", (1, 0): "east", (-1, 0): "west", (1, -1): "northeast", (-1, -1): "northwest", (1, 1): "southeast", (-1, 1): "southwest"}
stone = lambda e: f"crystal of {ELEMENTS[e]}"


def all_far(w, c, had) -> bool:
    return all(w.gap(c, p[:2]) > 3 for p in had)


def empty(w, c) -> bool:
    """Nothing lies there. Somebody may well stand on it."""
    return c in w.s["floor"] and c not in w.s["dark"] and not any(c in there for there in (w.shards, w.rot, w.plants, w.s["busy"], w.g.steps, w.g._gates, w.g.marks)) and all(d["at"] != c for d in w.s["drops"])


def where(w, c) -> str:
    """How far off, and which way, as you would say it."""
    from web.relight import octant             # which loads this file
    n = w.gap(w.me, c)
    return f"{n} step{'s' * (n != 1)} {WAYS[octant(*w.off(w.me, c))]}" if n else "under you"


class Chart(Person):
    name = "chart"
    likes = {"diver": 1, "moon": 2, "tailor": -1}

    # ---------------------------------------------------------------- the sheet
    def go(self, w, f, goal) -> bool:
        """On his way. Whoever stands in a passage and looks at the wall he squeezes past: they change places."""
        if w.to(f, goal):
            return True
        far, (x, y) = w.field(goal), f["at"]
        o = min((o for o in w.folk if o is not f and o["pose"] not in ("perch", "walk") and abs(o["at"][0] - x) + abs(o["at"][1] - y) == 1 and far.get(o["at"], 9999) < far.get((x, y), 0)), key=lambda o: o["id"], default=None)
        if o:
            f["at"], o["at"] = o["at"], f["at"]
        return bool(o)

    def there(self, w, p) -> bool:
        """Is it where he drew it? `p` is [x, y, an element or a word, is it something you told him]."""
        c, g = (p[0], p[1]), w.g
        return c in w.shards if isinstance(p[2], int) else c in self.stands(w)[p[2]]

    def stands(self, w) -> dict:
        """What else is worth drawing."""
        g, of = w.g, lambda name, field: getattr(w.g.system(name), field, ())
        return dict(weed=w.plants, body=w.rot, puddle=getattr(g.level, "pools", ()), machine=g.rigs, door=g.ways, heap=of("salvage", "heaps"), chest=of("caches", "caches"), stone={*of("loci", "loci"), *of("sacrifice", "shrines")})

    def sight(self, w, f):
        """What he draws next: a crystal if there is one, or else whatever stands out, well away from what he has already."""
        if c := self.pick(w, f, 14, f.get("old", ())):
            return [*c, w.g.level.bodies.get(c, 2), 0]
        had, g = [*f.get("map", ()), *f.get("old", ())], w.g
        near = sorted((w.gap(c, f["at"]), c, k) for k, all in self.stands(w).items() for c in all
                      if w.gap(c, f["at"]) <= 14 and c not in w.s["dark"] and all_far(w, c, had))
        return next(([*c, k, 0] for _, c, k in near[:6] if f["at"] in w.field(c)), None)

    def pick(self, w, f, r=14, old=()):
        """The nearest crystal that he has not drawn and can walk to."""
        drawn = {tuple(p[:2]) for p in (*f.get("map", ()), *old)}
        near = sorted((w.gap(c, f["at"]), c) for c in w.shards if c not in drawn and c != w.me and c in w.s["floor"] and c not in w.s["dark"] and w.gap(c, f["at"]) <= r)
        return next((c for _, c in near[:5] if f["at"] in w.field(c)), None)

    def fetch(self, w, f) -> bool:
        """Something he drew is not there: go and get one, and put it where it belongs."""
        if f.get("e") is not None:
            put = tuple(f["put"])
            if w.gap(f["at"], put) > 1 and self.go(w, f, put):
                return True
            by = w.gap(f["at"], put) <= 1
            c = put if by and empty(w, put) else w.spot(put if by else f["at"])
            if c and w.lay(c, f["e"]):
                f["map"] = [p for p in f["map"] if tuple(p[:2]) != put] + [[*c, f["e"], 0]]
                w.did(f, "right", cry="there", e=f["e"], to=[*c])
                f["e"] = f["put"] = None
            return True
        if not f.get("put"):
            return False
        c = f.get("get") and tuple(f["get"])
        if c not in w.shards or c == w.me:
            c = f["get"] = self.pick(w, f)
        if c == f["at"]:
            f["e"], f["get"], f["wait"] = w.lift(c), None, 0
            w.did(f, "take", e=f["e"])
        elif c and self.go(w, f, c):
            f["wait"] = 0
        elif c and f.get("wait", 0) < 6:       # somebody is in the way. They will move
            f["wait"] = f.get("wait", 0) + 1
        else:
            f["wait"] = 0
            lie = [p for p in f["map"] if p[:2] == [*f["put"]] and p[3]]
            f["map"] = [p for p in f["map"] if p[:2] != [*f["put"]]]
            f["put"] = f["get"] = None
            if lie:
                sway(w.g, "chart", "you", -1)
            w.did(f, "strike", cry="nobody but you saw that" if lie else "never was one")
        return True

    def live(self, w, f):
        g, m = w.g, f.setdefault("map", [])
        for k in ("shy", "daze", "ask", "gaze", "crease"):
            f[k] = max(0, f.get(k, 0) - 1)
        f["fold"] = None
        moon, diver = w.person("moon"), w.person("diver")
        if moon and not f["gaze"] and w.gap(moon["at"], f["at"]) <= 6:
            f["gaze"], f["daze"] = 40, 14      # paper, and it shines. He draws with one eye for a while
            w.did(f, "stare", cry="oh", to=[*moon["at"]])
            return True
        if f["gaze"] > 36:
            return True
        if self.fetch(w, f):
            return True
        lack = next((p for p in m if isinstance(p[2], int) and w.gap(f["at"], p[:2]) <= 5 and not self.there(w, p)), None)
        if lack:                               # he looks up, and looks down again
            f["put"], f["ok"] = tuple(lack[:2]), 0
            w.did(f, "missing", cry="?", to=lack[:2])
            return True
        if diver and not f["ask"] and len(m) < SHEET and w.gap(diver["at"], f["at"]) <= 9:
            if w.gap(diver["at"], f["at"]) > 1 and self.go(w, f, diver["at"]):
                return True
            f["ask"] = 40
            if w.gap(diver["at"], f["at"]) <= 1 and (c := self.pick(w, f, 20, f.get("old", ()))):
                m.append([*c, g.level.bodies.get(c, 2), 0])      # somebody who has been down there need not be checked
                w.news("helped", "diver", "chart", f["at"])
                w.did(f, "told", cry="how deep?", to=[*c])
                return True
        if f.get("go"):                        # on to the next stretch of country
            if w.gap(f["at"], f["go"]) > 1 and self.go(w, f, tuple(f["go"])):
                return True
            f["go"] = None
        p = self.sight(w, f) if len(m) < SHEET and not f.get("ok") else None
        if (len(m) >= 2 or not p) and not f.get("room") and not f.get("looked") and self.peek(w, f):
            return True
        if p:
            c = p[0], p[1]
            if w.gap(f["at"], c) > 1 and self.go(w, f, c):
                f["t"] = 0
                return True
            f["t"] = f.get("t", 0) + 1
            if f["t"] > 2:
                f["t"], wrong = 0, self.hurried(w, f)
                off = [n for n in w.about(c) if w.bare(n)] if wrong else []
                m.append([*(w.rng.choice(off) if off else c), *p[2:]])
                w.did(f, "draw", to=m[-1][:2], **(dict(cry="about there") if off else {}))
            return True
        if len(m) < 3:                         # nothing here worth the ink
            if not m:
                f["old"], f["looked"] = [], 0
            if self.leave(w, f) or not m:
                return bool(f["go"])
        p = m[f.get("n", 0) % len(m)]
        if w.gap(f["at"], p[:2]) > 1 and self.go(w, f, tuple(p[:2])):
            return True
        if not self.there(w, p) and w.gap(f["at"], p[:2]) <= 1:
            f["ok"] = 0
            if p[2] == "weed" and empty(w, tuple(p[:2])):
                w.plants.add(tuple(p[:2]))     # out of the margin of the sheet, with the small scissors
                w.did(f, "cut", cry="snip", to=p[:2])
            else:
                m.remove(p)
                w.did(f, "missing", cry="?", to=p[:2])
            return True
        f["n"], f["ok"] = f.get("n", 0) + 1, f.get("ok", 0) + 1
        if f["ok"] >= len(m) > 2:
            if c := w.spot(f["at"]):
                w.drop(c, "page", 60)
                w.did(f, "sheet", cry="done", to=[*c])
            f.update(old=[*f.get("old", ()), *(p[:2] for p in m)][-9:], map=[], ok=0, n=0, looked=0)
            self.leave(w, f)
        return True

    def hurried(self, w, f) -> bool:
        return bool(f.get("shy") or f.get("daze") or w.run > 1 and w.gap(f["at"], w.me) <= 2)

    def leave(self, w, f) -> bool:
        far = [c for c in w.field(f["at"]) if 6 <= w.gap(c, f["at"]) <= 12 and w.free(c)]
        f["go"] = w.rng.choice(far) if far else None
        return bool(far)

    def peek(self, w, f) -> bool:
        """Up to the nearest dark room, as near as one gets outside, and a look."""
        a = min((a for n, a in sorted(w.g.holders.items()) if n not in f.get("knew", ()) and w.gap(f["at"], (a.x, a.y)) <= 16), key=lambda a: (w.gap(f["at"], (a.x, a.y)), a.source), default=None)
        room = set(w.g._room(a.source)) if a else ()
        c = min((c for c in w.field(f["at"]) if c in w.s["floor"]), key=lambda c: (min(w.gap(c, n) for n in room), w.gap(c, f["at"]), c), default=None) if room else None
        if not c or min(w.gap(c, n) for n in room) > 4:
            f["looked"] = 1
            return False
        if w.gap(f["at"], c) > 1 and self.go(w, f, c):
            return True
        f["room"], f["looked"], f["knew"] = [a.source, int(self.hurried(w, f))], 1, [*f.get("knew", ()), a.source][-3:]
        w.did(f, "peek", cry="hm", to=[a.x, a.y])
        return True

    def settled(self, w, f):
        if not self.fetch(w, f) and f["at"] != f["home"]:
            self.go(w, f, f["home"])

    # ---------------------------------------------------------------- the crease
    def over(self, w, crease):
        """Where a tile comes to lie when he folds along this crease, (x, y, way x, way y): only what is on his side goes, and stone stays."""
        x, y, i, j = crease

        def to(c):
            a, b = w.off((x, y), c)
            along, across = a * i + b * j, abs(a * j) + abs(b * i)
            if not -WIDE < along <= 0 or across > HIGH:
                return c
            n = w.g.lap((c[0] + i * (1 - 2 * along), c[1] + j * (1 - 2 * along)))
            return n if w.g.level.walkable(*n) else c
        return to

    def after(self, w, crease, acting=False):
        """The marks as the fold would leave them, or None: nothing to fold, or it would do for you. `acting`: this turn is spent, and then they go off."""
        g, to = w.g, self.over(w, crease)
        marks = moved(g.marks, to)
        if marks == g.marks:
            return None
        if acting:
            ahead = forecast(marks, g.wet(), g.law)
            full = {(a.x, a.y) for a in g.actors}
            ok = not ahead[0].get(w.me, (0,))[0] and survivable(w.me, ahead[1:], lambda c: g.level.walkable(*c) and c not in full)
        else:
            ok = g.fair(marks) and (marks.get(w.me) == g.marks.get(w.me) or w.me not in marks or marks[w.me][1] > 1)
        return marks if ok else None

    def fold(self, w, f, crease, marks):
        g, to = w.g, self.over(w, crease)
        gone = [[*c, *to(c)] for c in sorted(g.marks) if to(c) != c]
        g.signed = {to(c): a for c, a in g.signed.items()}
        for a in g.actors:
            if getattr(a, "wind", None):
                a.wind = [to(c) for c in a.wind]
        g.marks = marks
        f["map"] = [[*to(tuple(p[:2])), *p[2:]] for p in f.get("map", ())]      # what is drawn there goes along, and he will see to it that it is so
        f["put"] = f.get("put") and to(tuple(f["put"]))
        f.update(fold=None, crease=REST)
        w.did(f, "fold", cry="fold", way=[*crease], over=gone)

    def care(self, w, crease) -> int:
        """What this fold is worth to him: his own skin, and who he would sooner have on the clear side."""
        g, to = w.g, self.over(w, crease)
        clear, laden = {c for c in g.marks if to(c) != c}, {to(c) for c in g.marks if to(c) != c}
        feels, n = mind(g, "chart"), 0
        for k, c in [("you", w.me), *((o["k"], o["at"]) for o in w.folk)]:
            n += (4 if k == "chart" else feels[k]) * ((c in clear) - (c in laden))
        return n

    def danger(self, w, f, foes):
        g, at, plan = w.g, f["at"], f.get("fold")
        f["shy"], f["fold"], f["crease"] = SHAKEN, None, max(0, f.get("crease", 0) - 1)
        near = min(((w.gap(at, (a.x, a.y)), a.x, a.y) for a in foes if a.allegiance == "monster"), default=None)
        if plan and w.me == at:
            f["crease"] = 4
            w.did(f, "spoiled", cry="my map!")
            return True
        if plan and tuple(plan[:2]) == at and self.care(w, plan) >= 0 and (marks := self.after(w, plan)):
            self.fold(w, f, plan, marks)
            return True
        if f["crease"] or w.me == at or g.marks.get(at, (0, 9))[1] < 2 or near and near[0] < 2:
            return False                       # no time for it: he runs like anybody
        i, j = w.off(at, near[1:]) if near and near[0] <= HEEDS else (0, 0)
        if plan and tuple(plan[:2]) == at and i * plan[2] + j * plan[3] > 0:
            f["fold"] = plan                   # it stays as it is, as long as that one is beyond it
            return True
        care, toward, way = max((self.care(w, (*at, *way)), i * way[0] + j * way[1], way) for way in ORTH)
        if care <= 0 and toward <= 0:
            return False
        f["fold"] = [*at, *way]                # everybody sees the crease before anything goes over it
        if not plan or plan[:4] != f["fold"]:
            w.did(f, "crease", cry="wait")
        return True

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight):
        g, feels, out, at = w.g, mind(w.g, "chart")["you"], [], f["at"]
        if fight:
            best = None
            if feels >= 2 and not f.get("crease") and g.marks:
                for way in ORTH:
                    crease = (*at, *way)
                    if w.off(at, w.me)[0] * way[0] + w.off(at, w.me)[1] * way[1] <= 0 and (marks := self.after(w, crease, True)):
                        to = self.over(w, crease)
                        n, under = sum(to(c) != c for c in g.marks), sum(g.hostile(g.player, a) and (a.x, a.y) in {to(c) for c in g.marks if to(c) != c} for a in g.actors)
                        if not best or (under, n) > best[:2]:
                            best = under, n, way, crease, marks
            if best:
                under, n, way, crease, marks = best

                def favour():
                    self.fold(w, f, crease, marks)
                    sway(g, "chart", "you", -1)
                out.append((8, f"Have him fold the map to the {WAYS[way]}: {n} marked tile{'s' * (n != 1)} on your side of him go{'es' * (n == 1)} over to the other, {under or 'no'} creature{'s' * (under != 1)} under them. That uses up the favour", favour))
            return out
        a = f.get("room") and g.holders.get(f["room"][0])
        if a:
            at, rushed = (a.x, a.y), f["room"][1]

            def look():
                w.show(at, 4 if rushed else 7)
                f["room"] = None
                strikes = " then ".join(ELEMENTS[e] for _, e in a.score)
                w.did(f, "tell", to=[*at], say=f"{g._title(a.source)}, {where(w, at)}. " + ("He was in a hurry, and has only the way in." if rushed else f"Whoever holds it strikes with {strikes}, and has {a.hp} life."))
            out.append((5, f"Look at his map: the dark room {where(w, at)}" + (", drawn in a hurry" if rushed else ", and what its keeper strikes with"), look))
        gap = next((p for p in f.get("map", ()) if isinstance(p[2], int) and not self.there(w, p) and tuple(p[:2]) != w.me), None)
        if gap and g.held is not None and f.get("e") is None:
            def back():
                f.update(e=g.held, put=tuple(gap[:2]), get=None)
                g.held = None
                sway(g, "chart", "you", 1)
                w.news("helped", "you", "chart", f["at"])
                w.did(f, "thanks", cry="as drawn", e=f["e"])
            out.append((6, f"Give him your {stone(g.held)}: he puts it where one is missing from his map, {where(w, gap[:2])}", back))
        me = w.me
        if feels >= 0 and f["pose"] != "walk" and f.get("e") is None and not f.get("put") and empty(w, me) and (c := self.pick(w, f)):
            def lie():
                f["map"] = [p for p in f.get("map", ()) if tuple(p[:2]) != me] + [[*me, g.level.bodies.get(c, 2), 1]]
                f.update(put=me, get=c)
                w.did(f, "believe", cry="was there?", to=[*c])
            out.append((3, f"Tell him a crystal lay where you stand: he gets the {stone(g.level.bodies.get(c, 2))} {where(w, c)} and puts it here", lie))
        return out

    def says(self, w, f):
        m = f.get("map", ())
        if f.get("fold"):
            return "Has a crease in his map: whatever is marked on his side of it goes over to the other. Step onto him and it does not."
        if f.get("e") is not None:
            return f"Takes a {stone(f['e'])} to where he has one drawn."
        if f.get("put"):
            return "He has a crystal drawn that is not there. He is getting one."
        if f.get("daze"):
            return "Has seen the moon, and draws with one eye on it."
        if f["pose"] == "glad" or not m:
            return "Has a dark room on his map that he has looked into." if f.get("room") else ""
        return f"Has {len(m)} of {SHEET} things on his sheet" + (", and his hand shakes." if self.hurried(w, f) else ". A crystal that is not where he drew it he puts there.")

    def show(self, w, f):
        fold, out = f.get("fold"), dict(map=[[*p[:3], int(self.there(w, p))] for p in f.get("map", ())])
        if fold:
            to, sure = self.over(w, fold), self.care(w, fold) >= 0 and self.after(w, fold)
            out.update(fold=fold, over=[[*c, *to(c)] for c, m in sorted(w.g.marks.items()) if sure and m[1] > 1 and to(c) != c])
        return out
