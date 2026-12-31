"""The ground takes part in the fight. A tile holds one of three things, and what goes off there changes it.

    dry grass   fire does double in it, walks through it a tile a turn, and burns it for good
    weeds       the same, but they come back: a patch is never large, and where there are too few of them another comes up
    water       charge runs through all of it, fire turns it to steam, cold freezes it
    ice         whoever comes onto it slides on until it ends. It lasts a few turns; fire melts it

The arithmetic is in `web/marks.py` (`Floor`, `step`), the sliding in `Relit.glide`: the forecast, the proof that there is a way out
and the page all read the same two, so what the floor shows is what happens. Here is where it grows, how you light it, and
who minds. You light it from beside it, or throw a light into it for one matter. Either takes your turn, and each patch
burns once. Weeds are too green for that: they catch from fire that is there already, from whoever is alight (web/toys/body.py) and from hands that smoulder.
"""
from __future__ import annotations

import random

from runtime.game import _spend_matter
from web.marks import FIRE, ORTH, add
from web.toys import Toy
from web.toys.shy import toy

WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
GRASS = {"garden": 3, "wastes": 3, "archive": 3}      # patches to a room; two anywhere else
PUDDLES = ("spire", "catacomb")                       # where the cold finds something to freeze
SMALL = 8                                             # a room with fewer tiles has none
MINDS = 3                                             # from this danger on they step out of the fire
THROW = 6                                             # as far as anything can be thrown
PATCH, APART = 6, 100                                 # the most weeds that hang together, and for how many squares of floor there is one patch
HALL = "hall"                                         # as in web/worlds.py: nothing grows there
far = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Ground(Toy):
    name = "ground"

    def place(self, g, rooms):
        dry = set()
        for name, room in sorted(rooms.items(), key=lambda r: str(r[0])):
            rng = random.Random(f"{g.seed}:grass:{g.land}:{g.current_z}:{name}")
            free = {c for c in room if g.level.walkable(*c) and c not in g.steps and c not in g._gates and c not in g.level.pools}
            if len(free) < SMALL:
                continue
            lord = g.holders.get(name)
            for n in range(GRASS.get(g.country(), 2)):
                near = [c for c in sorted(free) if lord and not n and far(c, (lord.x, lord.y)) <= 2]     # the first about where its keeper waits
                dry |= self._blot(rng, free, near or sorted(free), min(12, 5 + len(free) // 10))
            if g.country() in PUDDLES:
                g.level.pools |= self._blot(rng, free - dry, sorted(free - dry), 4 + len(free) // 16)
        g.level.grass = frozenset(dry)
        level, plants = g.level, g.system("flora").plants
        if g.land != HALL:
            level.patches = sum(row.count(".") for row in level.tiles) // APART
            for n in range(4 * level.patches):
                if len(plants) < level.patches:
                    self.sprout(g, random.Random(f"{g.seed}:weeds:{g.land}:{g.current_z}:{n}"))

    # ---------------------------------------------------------------- weeds
    @staticmethod
    def bare(g, c) -> bool:
        """Can a weed come up here?"""
        (x, y), level = c, g.level
        return 0 <= x < level.w and 0 <= y < level.h and level.tiles[y][x] == "." and c not in g.steps and c not in g._gates and c not in g._town_tiles \
            and c not in g.system("flora").plants and c not in level.grass and not any(c in held for held in level.toys.values())

    def sprout(self, g, rng):
        if self.bare(g, c := (rng.randrange(g.level.w), rng.randrange(min(g.level.h, getattr(g.level, "below", g.level.h))))):
            g.system("flora").plants.add(c)

    def grow(self, g):
        """One of them puts out a shoot, on wet ground one to every side. Now and then a new patch comes up, so no land is burnt bare for good."""
        plants, rng = g.system("flora").plants, self.rng(g, g.turn)
        if plants:
            x, y = c = rng.choice(sorted(plants))
            for i, j in ORTH if c in g.wet() else (rng.choice(ORTH),):
                if self.bare(g, n := (x + i, y + j)) and self._hang(plants, n) <= PATCH:
                    plants.add(n)
        if g.turn % 5 == 0 and len(plants) < getattr(g.level, "patches", 0) * PATCH // 2:
            self.sprout(g, rng)

    @staticmethod
    def _hang(plants, c) -> int:
        """How many would hang together with one here: counted no further than it matters."""
        seen, todo = {c}, [c]
        while todo and len(seen) <= PATCH:
            x, y = todo.pop()
            todo += (more := [n for i, j in ORTH if (n := (x + i, y + j)) in plants and n not in seen])
            seen.update(more)
        return len(seen)

    def settled(self, g):
        """Nothing grows while anything is marked, and what somebody plants in a fight is too young to burn in it: so fire goes where the page said."""
        if g.marks or g.land == HALL:
            return
        self.grow(g)
        shut = [g.level.toys.get(name, ()) for name in ("puzzles", "locks")]      # their ground is reckoned to the last square
        g.level.weeds = frozenset(c for c in g.system("flora").plants if c not in g._town_tiles and not any(c in tiles for tiles in shut))

    @staticmethod
    def _blot(rng, free, start, n) -> set:
        out = [rng.choice(start)] if start else []
        for _ in range(n * 2 if out else 0):
            (x, y), (i, j) = rng.choice(out[-3:]), rng.choice(ORTH)       # from where it last grew: long rather than round
            if len(out) < n and (x + i, y + j) in free and (x + i, y + j) not in out:
                out.append((x + i, y + j))
        return set(out)

    def slick(self, g):
        return set(getattr(g.level, "ice", ()))

    skirt = slick

    def turn(self, g):
        dry, weeds = getattr(g.level, "grass", frozenset()), getattr(g.level, "weeds", frozenset())
        if not g._town_tiles.isdisjoint(dry | weeds):      # lit ground is safe: nothing there is left to burn
            g.level.grass, g.level.weeds = dry - g._town_tiles, weeds - g._town_tiles
            if not g.fair():
                g.level.grass, g.level.weeds = dry, weeds

    def leads(self, g, a) -> bool:
        """From danger 3 whoever is free to act minds the fire, and it costs them their turn. One that winds up or stands open is caught by it."""
        at = a.x, a.y
        if a.allegiance != "monster" or a.is_boss or a.danger < MINDS or at not in (dry := g.wet().grass):
            return False
        dmg, has, *_ = (g.ahead() or [{}])[0].get(at, (0, 0))
        if not dmg or not has >> FIRE & 1:
            return False
        me = (g.player.x, g.player.y)
        out = [(c in dry, far(c, me), c, w) for w in ORTH for c in [g.lap((at[0] + w[0], at[1] + w[1]))] if g.level.walkable(*c) and c != me
               and c not in g.marks and c not in g.steps and c not in g._gates and c not in g._town_tiles and g.actor_at(*c) is None]
        if not out:
            return False
        a.x, a.y = g.glide(*min(out)[2:], a)
        return True

    # ---------------------------------------------------------------- lighting it
    def lit(self, g, c) -> dict | None:
        """What comes of setting light to this tile now: whom the fire reaches, in how many turns, for how much. It goes off with your
        next turn, so it is seen first. None if it cannot be done, or would leave you no way out."""
        me, was = (g.player.x, g.player.y), g.marks
        if not 0 < far(c, me) <= THROW or far(c, me) > 1 and not (g.system("salvage").inventory(g).total() and c in g._eyes and g._sees(me, c)) or c not in getattr(g.level, "grass", ()) and not self._weed(g, c) or c in (wet := g.wet()) or c not in wet.grass or c in g.level.ice or not g.level.walkable(*c):
            return None
        old, marks = g.ahead(), dict(was)
        add(marks, c, FIRE, g.force() + g._more(), 2)
        g.marks = marks
        try:
            ahead, ok = g.ahead(), g.haven(me)
        finally:
            g.marks = was
        if not ok:
            return None
        hits = []
        for a in g.actors:
            if a.allegiance == "monster" and g.hostile(g.player, a) and a.awake and (a.x, a.y) in g._eyes:
                for k, gone in enumerate(ahead):
                    n, had = (gone.get((a.x, a.y), (0,))[0], old[k].get((a.x, a.y), (0,))[0] if k < len(old) else 0)
                    if n > had and (n := g.feels(a, n, wait=k)):
                        hits.append((self._sits(g, a, k), n, -k, a.x, a.y, a))
                        break
        return dict(at=c, marks=marks, cost=int(far(c, me) > 1), me=any(gone.get(me, (0,))[0] for gone in ahead[len(old):]), hits=sorted(hits, key=lambda h: h[:5], reverse=True))

    @staticmethod
    def _weed(g, c) -> bool:
        """Hands that smoulder set light to a weed as well."""
        from web.relight import BODY              # it is what loads this file
        return BODY.ails(g, "smoulder") and c in g.system("flora").plants

    @staticmethod
    def _sits(g, a, k) -> bool:
        """Is it sure to stand there still when `k` more turns have gone by?"""
        if getattr(g.trade(a), "name", "") == "echo":            # it goes where you went, so it stays only if you did
            return k < 2 and bool(a.wind or a.rest) and not any(n and n[0] == "step" and n[5] for n in g.trade(a)._next(g, a)[:k])
        if k and toy("shy").wary(a):      # it may step out of the way
            return False
        return max(a.open, a.commit if a.wind else 0, getattr(a, "_staggered", 0)) >= k

    def _fires(self, g) -> list:
        me = (g.player.x, g.player.y)
        foes = [(a.x, a.y) for a in g.actors if g.hostile(g.player, a) and getattr(a, "awake", False) and far((a.x, a.y), me) <= THROW]
        near = {(x + i, y + j) for x, y in [me] for i, j in WAYS.values()} | {(x + i, y + j) for x, y in foes for i, j in ((0, 0), *ORTH)}
        best = max((w for c in sorted(near) if (w := self.lit(g, c)) and w["hits"]), key=lambda w: (w["hits"][0][:3], -w["cost"], w["at"]), default=None)
        if not best:
            return []
        sure, n, k, *_, a = best["hits"][0]
        name, turns = a.name.split(" of ")[0], ("now", "next turn")[-k] if k > -2 else f"in {-k} turns"
        return [["e", "use", ["ground", list(best["at"])], ("Throw a light into the " if best["cost"] else "Light the ") + ("weed" if self._weed(g, best["at"]) else "grass") + f": fire is at {name} {turns}, for {n}" + ("" if sure else " if it stays"), sure]]

    def hand(self, arg):
        return "lay"

    def do(self, g, arg):
        if not (isinstance(arg, list) and len(arg) == 2 and all(type(v) is int for v in arg)) or not (w := self.lit(g, tuple(arg))):
            return g.log("There is no dry grass there that you could light now.")
        g.marks = w["marks"]
        if w["cost"]:
            _spend_matter(g.system("salvage").inventory(g), 1)
            g.fx.append(dict(t="throw", at=[g.player.x, g.player.y], to=list(w["at"])))
        g.fx.append(dict(t="lay", a=0, what=FIRE, tiles=[[*w["at"], 0]]))
        g.pass_turn()

    # ---------------------------------------------------------------- sliding
    def _slides(self, g) -> list:
        """Every way over the ice from here: [key, where you end up]."""
        me, ice = (g.player.x, g.player.y), getattr(g.level, "ice", ())
        return [(k, end) for k, w in WAYS.items() if (c := g.lap((me[0] + w[0], me[1] + w[1]))) in ice and g.actor_at(*c) is None and g.level.walkable(*c)
                and (end := g.glide(c, w)) != c] if ice else []

    def strike(self, g):
        me, out = (g.player.x, g.player.y), self._fires(g)
        slides, stay = [(k, c) for k, c in self._slides(g) if g.haven(c)], g.haven(me)
        open_ = [a for a in g.actors if g.hostile(g.player, a) and getattr(a, "open", 0) > 1 and far(me, (a.x, a.y)) > 2]
        for k, c in slides:
            if a := next((a for a in open_ if far(c, (a.x, a.y)) == 1), None):
                return [*out, [k, "move", k, f"Slide over the ice to {a.name.split(' of ')[0]}: it is open", True]]
        if slides and not stay:
            n, k = max((max(map(abs, g.off(me, c))), k) for k, c in slides)
            out.append([k, "move", k, f"Slide {n} over the ice, clear of this", True])
        return out

    def show(self, g, known):
        dry, ice = getattr(g.level, "grass", ()), getattr(g.level, "ice", {})
        if not hasattr(g.level, "grass"):              # nothing left of it is worth telling, too: the page draws the ashes
            return None
        return dict(dry=[[*c] for c in sorted(dry) if c in known], ice=[[*c, ice[c][0]] for c in sorted(ice) if c in known],
                    to=[[k, *c] for k, c in self._slides(g)])


TOYS = (Ground,)
