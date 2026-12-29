"""The diver. To him the floor is the top of the sea: whatever lies about on it has sunk, and wants bringing in.

He sits on a shore, which is any wet square, his own if there is none: he empties his boots. He goes under, and the bubbles show where
he comes up; that square is wet from then on. There he stands in his hole and counts, and when he goes back down everything that lies or
stands beside the hole goes with him and comes up on his shore. So one shore fills with crystals and bodies that lay all over the place.
"""
from __future__ import annotations

from web import folk
from web.folk import Person, mind, sway
from web.marks import CHARGE, ICE, ORTH, WATER

SIDE = {-1: ("north", "west"), 0: ("", ""), 1: ("south", "east")}
REACH, NEAR, FULL = 13, 4, 6           # how far his line goes, how close he does not bother, and what a shore holds
COUNT, AIR = 4, 9                      # turns he stands in his hole, turns he can wait under it
SUNK = ("scrap", "bundle", "float", "bottle", "ember")
LOOSE = ("perch", "pair", "walk", "glad", "under")


def way(w, a, b) -> str:
    i, j = w.off(a, b)
    big = max(abs(i), abs(j)) or 1
    return f"{w.gap(a, b)} steps {SIDE[round(j / big)][0]}{SIDE[round(i / big)][1]}"


class Diver(Person):
    name = "diver"
    likes = {"cook": 2, "moon": 1}

    # ---------------------------------------------------------------- water
    def wet(self, w, f, c):
        """Wet ground where he comes up. Not under a mark, or beside other water, when that would change what is about to happen. Of his own he leaves three."""
        g = w.g
        pools = g.level.__dict__.setdefault("pools", set())
        if c in g.wet() or c in getattr(g.level, "ice", {}) or g.marks:
            return
        pools.add(c)
        own = f["own"] = [*f.get("own", ()), c]
        for old in [o for o in own if o not in (c, f.get("shore"))][:max(0, len(own) - 3)]:
            own.remove(old)
            pools.discard(old)

    def ground(self, w, f, lo=0, hi=REACH):
        """Where his line reaches, and not out of your sight altogether: open ground, past walls and under held rooms, but nowhere you could not walk to. Not beside the horn, which carries under water."""
        g, horn, far, edge = w.g, w.person("horn"), {f["at"]}, [f["at"]]
        roof = getattr(g.level, "below", 1 << 30)
        while edge and len(far) < 2000:
            edge = [n for x, y in edge for n in (g.lap((x + i, y + j)) for i, j in ORTH) if n not in far and g.level.walkable(*n) and w.gap(n, f["at"]) <= hi + 5 and not far.add(n)]
        return [c for c in sorted(far) if lo <= w.gap(c, f["at"]) <= hi and w.gap(c, w.me) <= 15 and w.free(c) and (c[1] >= roof) == (f["at"][1] >= roof) and not (horn and w.gap(c, horn["at"]) <= 4)]

    def lying(self, w, c, r=1) -> list:
        """What has sunk there: crystals, bodies and scrap."""
        return [n for n in (c, *w.about(c, r)) if n in w.shards or n in w.rot] + [d["at"] for d in w.s["drops"] if d["k"] in SUNK and w.gap(d["at"], c) <= r]

    def sunken(self, w, f):
        """The square with the most lying round it. What somebody stands beside, you too, is theirs, and what he has brought in stays."""
        kept, best = [f["shore"], *f.get("full", ())], None
        others = [w.me] + [o["at"] for o in w.folk if o is not f and o["k"] in folk.PEOPLE]
        there = {c for c in (*w.shards, *w.rot, *(d["at"] for d in w.s["drops"] if d["k"] in SUNK)) if c in w.s["floor"] and w.gap(c, f["at"]) <= REACH
                 and all(w.gap(c, o) > 1 for o in others) and all(w.gap(c, o) >= NEAR for o in kept)}
        for c in self.ground(w, f, NEAR) if there else ():
            n = sum(w.gap(c, t) <= 1 for t in there)
            if n and c not in there and all(w.gap(c, o) > 2 for o in others) and (best is None or (-n, w.gap(c, f["at"]), c) < best):
                best = -n, w.gap(c, f["at"]), c
        return best and best[2]

    # ---------------------------------------------------------------- under, and up again
    def under(self, w, f, to, turns, **more):
        w.did(f, "dive", to=[*to], cry="glub")
        f.update(pose="under", t=turns, air=0, start=f["at"], **more)
        w.put(f, to)

    def beside(self, w, f, to) -> list:
        """Who would come along: everybody on their feet beside him, small or large, and a creature that is after you. The cook is left at the pot, unless the ground is marked. Not one that would come up beside you."""
        out = [o for o in w.folk if o is not f and w.gap(o["at"], f["at"]) <= 1 and o["pose"] not in LOOSE and o["k"] not in ("birds", "fin", "bearers", "horn", *(() if w.g.marks else ("cook",))) and not o.get("cold")]
        return out + [a for a in w.g.actors if a.allegiance == "monster" and getattr(a, "awake", False) and w.gap((a.x, a.y), f["at"]) <= 1 and w.gap(w.me, to) > 3]

    def haul(self, w, f, to):
        """Down, with all that is beside him, and up over there."""
        g, a, got = w.g, f["at"], 0
        along = self.beside(w, f, to)
        w.did(f, "sink", to=[*to], cry="down!" if along else "glub")
        if not g.marks:                        # there is no time for things while something is about to go off
            for c in [c for c in (a, *w.about(a)) if c in w.shards or c in w.rot]:
                if n := w.spot(to) or w.spot(to, 2):
                    for lies in (w.shards, w.rot, g.level.bodies):
                        if c in lies:
                            lies[n] = lies.pop(c)
                    got += 1
            for d in [d for d in w.s["drops"] if d["k"] in SUNK and w.gap(d["at"], a) <= 1]:
                if n := w.spot(to) or w.spot(to, 2):
                    d.update(at=n, left=max(d["left"], 60))
                    got += 1
        w.put(f, to)
        f.update(pose="", t=8)
        for o in along:
            n = w.spot(to, 2, bare=False)
            if not n:
                continue
            if isinstance(o, dict):
                if o["at"] in g.marks:
                    w.news("helped", "diver", o["k"], a)
                w.put(o, n)
                if o["k"] not in folk.PEOPLE:
                    o["home"] = n              # an animal lives where it finds itself
            elif n not in g._town_tiles:
                was = o.x, o.y
                o.x, o.y = n
                if not g.fair():
                    o.x, o.y = was
        self.wet(w, f, to)
        f["heap"] = self.lying(w, to, 2)
        w.did(f, "up", n=got + len(along), cry=f"{got + len(along)} up" if got + len(along) else "")
        return along

    # ---------------------------------------------------------------- a turn of peace
    def moved(self, w, f):
        """Another sea."""
        for k in ("shore", "heap"):
            f.pop(k, None)

    def live(self, w, f) -> bool:
        horn, cook = w.person("horn"), w.person("cook")
        f["t"] = max(0, f.get("t", 0) - 1)
        if f["pose"] == "under":
            if not f["t"]:
                self.rise(w, f)
            return True
        if f["pose"] == "hole":
            if not f["t"] or horn and w.gap(horn["at"], f["at"]) <= 3:
                self.haul(w, f, self.home(w, f))
            return True
        f["pose"] = ""
        if not f.get("shore") or w.gap(f["at"], f["shore"]) > 2:
            return self.settle(w, f)
        self.count(w, f)
        if horn and w.gap(horn["at"], f["at"]) <= 4 and (far := self.ground(w, f, 8)):
            f["shore"] = max(far, key=lambda c: (w.gap(c, horn["at"]), c))
            self.under(w, f, f["shore"], 3)    # he hears it through the helmet
            return True
        if f["t"]:
            return True                        # he sits on his shore and gets his breath back
        if f.get("want") and w.gap(f["at"], w.me) <= 2 and f.get("wait", 0) < 8:
            f["wait"] = f.get("wait", 0) + 1   # he wants something of you, and gives you time
            return True
        f["wait"] = 0
        full, to = len(f["heap"]) >= FULL, None
        f["trip"] = f.get("trip", 0) + 1
        if cook and mind(w.g, "diver")["cook"] >= 0 and f["trip"] % 3 == 0 and w.gap(cook["at"], f["at"]) <= REACH:
            to = next((c for c in sorted(self.ground(w, f, 2), key=lambda c: (w.gap(c, cook["at"]), c)) if w.gap(c, cook["at"]) <= 2), None)
            if to:
                self.under(w, f, to, 3, fish=1)
                return True
        if not full:
            to = self.sunken(w, f)
        if to:
            self.under(w, f, to, 1 + w.gap(f["at"], to) // 5)
        elif far := self.ground(w, f, 8):      # another shore, water before dry ground
            if full:                           # no room left: it stays as it is, and he begins again
                f["full"] = [*f.get("full", ()), f["shore"]][-4:]
            f["been"] = [*f.get("been", ()), f["shore"]][-5:]
            fresh = [c for c in far if all(w.gap(c, o) >= 7 for o in (*f["been"], *f.get("full", ())))] or far
            f["shore"] = to = w.rng.choice([c for c in fresh if c in w.g.wet()] or fresh)
            if full:
                self.under(w, f, to, 3)
            else:                              # nothing left to bring in here: he moves house, and what he has comes along
                self.wet(w, f, f["at"])
                f.update(pose="hole", t=COUNT)
                w.did(f, "pack", cry="all aboard")
        return True

    def rise(self, w, f):
        self.wet(w, f, f["at"])
        if f.pop("fish", 0):
            cook, c = w.person("cook"), w.spot(f["at"])
            f.update(pose="hole", t=2)
            if c:
                w.drop(c, "fish", 40)
                w.did(f, "fish", to=[*c], cry="a fish")
                if cook and w.gap(cook["at"], c) <= 4:
                    w.news("helped", "diver", "cook", f["at"])
        elif f["at"] == f.get("shore"):
            f.update(pose="", t=4, heap=self.lying(w, f["at"], 2))
            w.did(f, "up", n=0)
        else:
            f.update(pose="hole", t=COUNT)
            w.did(f, "up", n=0, cry="sunk!")

    def home(self, w, f):
        """His shore, if he can still come up there, or the nearest clear square to it."""
        if not hasattr(w, "full"):             # you are only looking
            w.begin()
        c, hot = f.get("shore") or f["at"], {c for gone in w.g.ahead()[:3] for c, what in gone.items() if what[0]}
        ok = lambda n: w.free(n) and n not in hot
        return next((n for n in (c, *sorted(w.about(c, 4), key=lambda n: (w.gap(n, c), n))) if ok(n)), f["at"])

    def settle(self, w, f) -> bool:
        """A shore: the nearest water, on foot and slowly. Where there is none he makes it."""
        wet = min((c for c in w.g.wet() if w.gap(c, f["at"]) <= 6 and (c == f["at"] or w.free(c)) and c in w.field(f["at"])), key=lambda c: (w.gap(c, f["at"]), c), default=None)
        if wet and wet != f["at"] and w.to(f, wet):
            return True
        if not wet:
            self.wet(w, f, f["at"])
            w.did(f, "pour", to=[*f["at"]], cry="slosh")
        f.update(shore=f["at"], t=3, heap=self.lying(w, f["at"], 2))
        return True

    def count(self, w, f):
        """He counts what lies on his shore. One thing gone with you beside it was you; one thing more with you beside it was you as well. A blast takes several."""
        now, had = self.lying(w, f["shore"], 2), f.get("heap", [])
        gone, more = [c for c in had if tuple(c) not in now], [c for c in now if c not in map(tuple, had)]
        by = lambda c: w.gap(tuple(c), w.me) <= 1
        if len(gone) == 1 and not more and by(gone[0]):
            sway(w.g, "diver", "you", -1)
            w.did(f, "miss", cry="mine!")
        elif len(more) == 1 and not gone and by(more[0]):
            sway(w.g, "diver", "you", 1)
            w.did(f, "thank", cry="ah!")
        f["heap"] = now

    # ---------------------------------------------------------------- when something is wrong
    def danger(self, w, f, foes) -> bool:
        if f["pose"] in ("walk", "glad"):
            return False
        g, at = w.g, f["at"]                   # he feels in his water what will go off, further than the marks show
        hot = {c for gone in g.ahead()[:3] for c, what in gone.items() if what[0]} | set(g.marks)
        close = lambda c, r: any(w.gap((a.x, a.y), c) <= r for a in foes)
        if f["pose"] == "under":               # nothing but a charge reaches him there. He waits for a quiet moment, as long as he has air
            f["t"], f["air"] = max(0, f["t"] - 1), f.get("air", 0) + 1
            if not f["t"] and at not in hot and (f.get("for_you") or not close(at, 2) or f["air"] > AIR):
                saved = f.pop("for_you", 0)
                self.rise(w, f)
                f["t"] = 3 if saved else f["t"]
            return True
        if f["pose"] == "hole":
            f["t"] = max(0, f["t"] - 1)
            if not f["t"] or at in hot:
                self.haul(w, f, self.home(w, f))
            return True
        if mind(g, "diver")["you"] >= 2 and not f.get("hurt") and 2 < w.gap(at, w.me) <= REACH and (w.me in g.marks or close(w.me, 2)):
            if c := next((c for c in w.about(w.me) if w.free(c) and c not in hot), None):
                f["shore"] = f.get("shore") or at
                self.under(w, f, c, 2, for_you=1)
                return True
        if (at in hot or close(at, 2)) and any(c in g.wet() for c in (at, *w.about(at))):
            far = [c for c in self.ground(w, f, 7) if c not in hot and not close(c, 5)]
            if far:                            # he lets go of everything but whoever stands beside him
                f["shore"] = min(far, key=lambda c: (c not in g.wet(), w.gap(c, at), c))
                self.haul(w, f, f["shore"])
                return True
        if at in hot or close(at, 4):          # on dry ground he is only somebody in heavy boots: off it, and to the nearest water
            safe = lambda c: w.free(c) and c not in hot
            wet = min((c for c in g.wet() if w.gap(c, at) <= 8 and safe(c) and not close(c, 2)), key=lambda c: (w.gap(c, at), c), default=at)
            if n := min((c for c in w.about(at) if safe(c) and not close(c, 1)), key=lambda c: (w.gap(c, wet), c), default=None):
                if at in hot or w.gap(n, wet) < w.gap(at, wet):
                    w.put(f, n)
                    return True
        return False

    def caught(self, w, f, by, yours) -> bool:
        """Water and cold do nothing to somebody in a suit. Under the floor nothing does, but a charge in his water."""
        c, was = f["at"], w.g.last.get(f["at"])
        power = was[0] if was else [int(i == CHARGE) for i in range(6)] if c in w.g.wet() else [1] * 6
        if f["pose"] == "under" and not power[CHARGE] or not any(n for i, n in enumerate(power) if i not in (WATER, ICE)):
            w.did(f, "drip", cry="" if f["pose"] == "under" else "tonk")
            return True
        if f["pose"] in ("under", "hole"):
            f.update(pose="", t=6, fish=0, for_you=0)
        return False

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight) -> list:
        """While he stands in his hole you can hold on to him."""
        g = w.g
        if f["pose"] != "hole" or mind(g, "diver")["you"] < 0 or w.gap(f["at"], w.me) > 1:
            return []
        shore = self.home(w, f)
        roof = getattr(g.level, "below", 1 << 30)
        to = next((c for c in sorted(w.about(shore, 2), key=lambda c: (w.gap(c, shore), c)) if self.clear(w, c) and (c[1] >= roof) == (w.me[1] >= roof)), None)
        if not to or shore == f["at"]:
            return []

        def go():
            p = g.player
            was = p.x, p.y
            g.fx.append(dict(t="life", k="diver", id=f["id"], what="took", at=[*was], to=[*to], cry="down!"))
            p.x, p.y = to
            w.me, g.phased = to, True
            w.full.add(to)
            self.haul(w, f, shore)
        return [(8, f"Hold on to the diver: he goes down now, and you come up {way(w, w.me, to)}", go)]

    @staticmethod
    def clear(w, c) -> bool:
        return c in w.s["floor"] and c not in w.s["dark"] and all(f["at"] != c for f in w.folk) and c not in w.g.loads and w.g.haven(c)

    # ---------------------------------------------------------------- what the page is told
    def says(self, w, f) -> str:
        n = f.get("t", 0)
        turns = f"{n} turn{'s' * (n != 1)}"
        if f["pose"] == "under":
            return "Under the floor. He comes up here" + (f" in {turns}." if n else " as soon as it is quiet.")
        if f["pose"] == "hole":
            return f"In {max(1, n)} turn{'s' * (n > 1)} he goes down to his shore, {way(w, f['at'], self.home(w, f))}, with everything that is beside him." + (" The cook stays." if (c := w.person("cook")) and not w.g.marks and w.gap(c["at"], f["at"]) <= 1 else "")
        if f["pose"]:
            return ""
        mood = mind(w.g, "diver")["you"]
        return ("Looks for water." if not f.get("shore") else f"Counts what he has brought up: {len(f.get('heap', ()))}.") + (" He saw you take from it." if mood < 0 else "")

    def show(self, w, f) -> dict:
        out = dict(t=f.get("t", 0))
        if f["pose"] == "under":
            out["line"] = [*w.off(f["at"], tuple(f["start"]))]
        elif f["pose"] == "hole":
            out["line"] = [*w.off(f["at"], self.home(w, f))]
        return out
