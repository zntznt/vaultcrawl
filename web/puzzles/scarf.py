"""A page that wants stamps, and the little one with the scarf, who is the only one that can move it: step on a page and it is yours, shove it and nothing happens.

There are fences with gaps in them, and in one gap of each lies a stamp. Whatever is dragged across it is printed. She hooks the page and runs home
with it, the short way, and that is not the way the stamps lie. What bends her is what always bends her (`Scarf.play`): with somebody after her she
will not take a step that ends beside them, so whoever comes at her from the side she means to go to sends her off to the other. Stand still in her way and
she leapfrogs; fall behind and she waits; every fourth turn she is out of breath.
It is worked out by letting her play it on paper, by her own rule, against somebody who tries every step there is.
"""
from __future__ import annotations

from collections import Counter
from heapq import heappop, heappush
from types import SimpleNamespace

from web.marks import ORTH
from web.puzzles import Puzzle

ROUND = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
HEAD, MOST = 3, (11, 14, 20)           # steps you have between the cord and her hooking it, and turns it may take from there
TRIES = 2500                           # places looked at before a ground is given up: one that hides its way that well is no pleasure either
KEEPS = 1 << 20                        # a page that is part of this does not blow away
gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def across(a, b) -> set:
    """What was dragged over, when it was there and is here now."""
    return {b, ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)} if gap(a, b) == 2 and (a[0] == b[0] or a[1] == b[1]) else {b}


def her(g):
    return next((f for f in (g.level.__dict__.get("toys", {}).get("life") or {}).get("folk", ()) if f["k"] == "scarf"), None)


class Paper:
    """This ground on paper, with nobody on it but the two of you. It is what `Scarf.play` asks of a `Turn`, and no more."""
    rot = shards = {}
    gap, person, did = staticmethod(gap), lambda self, k: None, lambda self, *a, **k: None
    about = lambda self, c: [(c[0] + i, c[1] + j) for i, j in ROUND if i or j]
    free = lambda self, c: c in self.s["floor"] and c not in self.full

    def __init__(self, floor, home, stamps):
        from web.folk.scarf import Scarf
        self.s, self.home, self.stamps, self.known, self.sure = dict(floor=floor, dark=(), drops=[]), home, stamps, {}, {}
        self.g = SimpleNamespace(level=SimpleNamespace(walkable=lambda *c: c in floor), folk_mind=dict(scarf=Counter()))
        far = Scarf().path(self, {}, home)
        self.who, self.far = type("Who", (Scarf,), dict(path=lambda *a: far))(), far

    def put(self, f, c):
        self.full = {c, self.me}
        f["at"] = c

    def turn(self, was, me, ran) -> tuple:
        """One turn of hers: (where she is, where the page is, turns run, late, stuck), after you have got to `me`, by a step or not."""
        if (k := (was, me, ran)) not in self.known:
            f = dict(zip(("at", "tow", "n", "late", "stuck"), was), id=0, k="scarf", what="page", goal=self.home, pose="", by="")
            if gap(me, was[0]) > 2 and not ((ran or was[3]) and gap(me, was[1]) <= 5):
                me, ran = (-99, -99), False    # it is all one to her where you are
            if (same := (was, me, ran)) not in self.known:
                self.me, self.run, self.full, self.folk, self.s["drops"] = me, int(ran), {was[0], me}, [f], [dict(at=was[1], k="page", left=KEEPS)]
                self.who.play(self, f)
                self.known[same] = f["at"], f["tow"], f["n"], f["late"], f["stuck"]
            self.known[k] = self.known[same]
        return self.known[k]

    def played(self, hook, page, me, way, most=MOST[-1]) -> frozenset:
        """What is printed on it in the end if you go where `way(me, her, page)` says."""
        was, got = (hook, page, 0, 0, 0), frozenset()
        for _ in range(most):
            to = way(me, *was[:2])
            now = self.turn(was, to, to != me)
            if not now[1] or to == was[1]:
                break
            got |= self.stamps & across(was[1], now[1])
            me, was = to, now
        return got

    def steps(self, me, *no) -> list:
        x, y = me
        return [c for i, j in ROUND for c in [(x + i, y + j)] if c in self.s["floor"] and c not in no and ((x + i, y) in self.s["floor"] and (x, y + j) in self.s["floor"])]

    def near(self, cord, page) -> set:
        """Where you can be when she takes it, if you have just pulled the cord."""
        out = {cord}
        for _ in range(HEAD):
            out |= {n for c in out for n in self.steps(c, page)}
        return out - {page}

    def best(self, hook, page, starts, most=MOST[-1]):
        """A way to get it all in so many turns, by trying everything, the most promising first: [where you stand when she hooks it, and after each turn], or None."""
        todo, came, tie = [], {}, 0
        for me in sorted(starts - {hook, page}):
            one = ((hook, page, 0, 0, 0), me, frozenset())
            came[one] = None
            todo.append((len(self.stamps), 0, len(todo), one))
        tie = len(todo)
        while todo and tie - len(todo) < TRIES + len(starts):
            _, _, _, old = heappop(todo)
            was, me, got = old
            for to in self.steps(me, *was[:2]) if was[2] < most else ():
                now = self.turn(was, to, to != me)
                if not now[1]:
                    continue
                new = now, to, got | (self.stamps & across(was[1], now[1]))
                if new in came:
                    continue
                came[new] = old
                rest = self.sure.get(new) or new[2] == self.stamps and ([], now[2])
                if rest and rest[1] <= most:
                    out, end = [], new
                    while new:
                        out.append(new[1])
                        new = came[new]
                    self.keep(end, came, rest)
                    return out[::-1] + rest[0]
                tie += 1
                heappush(todo, (len(self.stamps) - len(new[2]), now[2], tie, new))
        return None

    def keep(self, s, came, rest):
        """From each of these it can be done: whoever gets here from somewhere else need look no further."""
        on, n = rest
        while s:
            self.sure[s] = on, n
            on, s = [s[1], *on], came[s]


class Tail(Puzzle):
    name = "scarf"
    word = "A page without its stamps"
    who = "scarf"

    def lay(self, g, rng, at, size, hard):
        f, life = her(g), g.level.toys.get("life")
        if not f:
            return None
        flat = size[0] >= size[1]
        long, wide = (size[0] + 2, size[1] + 2) if flat else (size[1] + 2, size[0] + 2)
        turned, x, y = rng.random() < .5, at[0] - 1, at[1] - 1

        def tile(u, v):
            u = long - 1 - u if turned else u
            return (x + u, y + v) if flat else (x + v, y + u)
        ground = {(i, j) for j in range(g.level.h) for i in range(g.level.w) if gap((i, j), at) < 24 and g.level.walkable(i, j)}
        for _ in range(14):
            fences = (2, 4, 6) if hard > 2 and long > 8 else rng.choice([(2, 5), (2, 6), (3, 6), (2, 4)][:2 + hard] if long > 8 else [(2, 4)])
            gates = [sorted(rng.choice([q for q in GATES if q[-1] < wide and len(q) <= 1 + max(2, hard)])) for _ in fences]
            rows = [rng.choice(q) for q in gates]
            stamps = [tile(u, v) for u, v in zip(fences, rows)]
            shut = {tile(u, v) for u, q in zip(fences, gates) for v in range(wide) if v not in q}
            page, home = tile(0, rng.randrange(wide)), tile(long - 1, rng.randrange(wide))
            cord = tile(0, rng.randrange(wide))
            if gap(cord, page) < 2 or hard > 1 and max(rows) - min(rows) < 2:
                continue                       # in a row they would all be one thought
            paper = Paper(ground - shut, home, frozenset(stamps))
            if not self.good(paper, rng, page, cord, hard):
                continue
            box = max(shut, key=lambda c: ((c[0], c[1] - 1) not in stamps, gap(c, page), c))      # not right under a stamp: its badge would hang over it
            o = dict(box=box, cord=cord, start=page, home=home, stamps=stamps, shut=sorted(shut - {box}), got=[], page=0, at=page)
            if not f.get("want"):              # she is the one who plays here
                f["at"] = home
            self.fresh(life, f, o)
            return o
        return None

    def good(self, paper, rng, page, cord, hard) -> bool:
        """It can be done wherever she comes from, and not by letting her run, by running after her, or by luck."""
        hooks, starts = paper.steps(page, page), paper.near(cord, page)
        after = lambda me, at, tow: min(paper.steps(me, at, tow), key=lambda c: (gap(c, tow), c != me, c))
        some = lambda me, at, tow: rng.choice(paper.steps(me, at, tow))
        for h in hooks:
            missed = len(paper.stamps) - len(paper.played(h, page, cord, lambda me, *_: me))
            if not (missed == 1 if hard < 2 else missed > 1) or paper.played(h, page, cord, after) == paper.stamps:
                return False
        if sum(paper.played(rng.choice(hooks), page, rng.choice(sorted(starts)), some) == paper.stamps for _ in range(40)) > 1:
            return False
        return all(paper.best(h, page, starts, MOST[hard - 1]) for h in hooks)

    def fresh(self, life, f, o):
        """A page with nothing on it, where it was; and she has got her breath back, and knows that it is there."""
        life["drops"][:] = [d for d in life["drops"] if d["id"] != o["page"]]
        life["next"] += 1
        life["drops"].append(dict(id=life["next"], at=o["start"], k="page", left=KEEPS))
        o.update(page=life["next"], at=o["start"], got=[])
        if f:
            f.update(tow=None, rest=0, puff=0, dull=[], aim=None, home=o["home"])

    def solid(self, g, o):
        return set(o["shut"])

    def lies(self, g, o):
        return next((d["at"] for d in g.level.toys["life"]["drops"] if d["id"] == o["page"] and d["k"] == "page"), None)

    def turn(self, g, o):
        was, o["at"] = o["at"], self.lies(g, o)
        if was and o["at"] and was != o["at"]:
            for c in o["stamps"]:
                if c in across(was, o["at"]) and c not in o["got"]:
                    o["got"].append(c)
                    g.fx.append(dict(t="puzzle", what="stamp", at=list(c), k=self.name, n=len(o["got"])))
        return len(o["got"]) == len(o["stamps"])

    def solved(self, g, o):
        for d in g.level.toys["life"]["drops"]:
            if d["id"] == o["page"]:
                d["left"] = 60                 # from now on a page like any other

    def moved(self, g, o):
        return self.lies(g, o) != o["start"] or bool(o["got"])

    def undo(self, g, o):
        self.fresh(g.level.toys["life"], her(g), o)

    def says(self, g, o):
        from web.folk import mind
        f, at, n = her(g), self.lies(g, o), len(o["stamps"])
        how = "It is gone." if not at else f"It has {len(o['got'])}."
        if at and gap(at, o["home"]) <= 2 and not (f and f.get("tow")):
            how += " It has come home without the rest."
        if not f:
            how += " The little one with the scarf is not in this world any more, and nobody else plays with it."
        elif f.get("hurt"):
            how += " The little one has torn her scarf and is not playing."
        elif f["pose"] == "walk":
            how += " The little one with the scarf is walking with you, and not playing."
        elif gap(f["at"], o["start"]) > 16:
            how += " The little one with the scarf is too far off just now to see it."
        elif mind(g, "scarf")["you"] < -1:
            how += " The little one with the scarf does not play with you any more."
        return f"The page has to pass over {'both' if n == 2 else f'all {n}'} stamps. {how}"

    def shows(self, g, o):
        at = self.lies(g, o)
        return dict(shut=[[*c] for c in o["shut"]], stamps=[[*c, int(c in o["got"])] for c in o["stamps"]], home=[*o["home"]], page=[*at] if at else None, drag=bool(at and (her(g) or {}).get("tow") == at))


GATES = [(a, b) for a in range(7) for b in range(a + 2, 7)] + [(a, b, c) for a in range(7) for b in range(a + 2, 7) for c in range(b + 2, 7)]
