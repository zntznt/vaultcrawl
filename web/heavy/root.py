"""Rooted. Within ten steps of the square it slept on its wounds close every turn, and nothing fells it. It does not walk off that ground by itself.

So it has to be got out, and kept out: shoved, pulled, struck with a run behind it, washed, blown or drawn away, changed places with, led through a door, baited into a step of its own
attack that ends outside. Whatever moves a creature will do; nobody wrote down which. Out there it is like any other, and it knows it: it catches no breath and goes straight
back, and whoever stands in its way has to be got past first. One step back on its ground, and all you did is undone.
"""
from __future__ import annotations

from itertools import takewhile

from runtime.play import bfs_step
from web.heavy import Burden
from web.marks import ORTH

TORN = 3                              # turns it stands still when it has been torn off its ground
REACH = 10                            # with 8 a careful player got it out by accident in 7 rooms of 23, with 10 in 2 of 19
OUTSIDE = 15                          # so many squares there must be beyond that
SHOWN = 7                             # how many roots are drawn


class Root(Burden):
    name, word = "root", "Rooted"
    rule = f"Within {REACH} steps of where it slept its wounds close every turn and no kindness holds, and it does not walk off that ground by itself. Torn off it, it stands still for {TORN} turns."
    sign = "A piece of root lies here, torn off. It points back into the room."

    def fits(self, g, a, room):
        return sum(n > REACH for n in self.foot(g, (a.x, a.y)).values()) >= OUTSIDE

    def place(self, g, a, room):
        a.bed = a.x, a.y
        far = self.foot(g, a.bed)
        ground = {c: n for c, n in far.items() if n <= REACH}
        over = {c: [[i, j] for i, j in ORTH if (c[0] + i, c[1] + j) in far and (c[0] + i, c[1] + j) not in ground] for c in ground}
        rim = [c for c in ground if over[c]]
        roots = []
        for c in rim[::max(1, -(-len(rim) // SHOWN))]:          # from its end back to the bed
            way = [c]
            while way[-1] != a.bed:
                x, y = way[-1]
                way.append(min((n for i, j in ORTH if (n := (x + i, y + j)) in ground), key=lambda n: (ground[n], n)))
            roots.append(way)
        self.at(g, a).update(ground=ground, rim=[[*c, ways] for c, ways in over.items() if ways], roots=[way[::-1] for way in roots])

    @staticmethod
    def foot(g, start) -> dict:
        """{square: steps}, as a creature walks: not through the doors of houses."""
        far, todo = {start: 0}, [start]
        for c in todo:
            for i, j in ORTH:
                n = c[0] + i, c[1] + j
                if n not in far and n not in g.steps and g.level.walkable(*n):
                    far[n] = far[c] + 1
                    todo.append(n)
        return far

    # ---------------------------------------------------------------- where it stands
    def ground(self, g, a) -> dict:
        """{square: steps from where it slept}, as far as its roots go. In another world than its own it has none."""
        return {} if getattr(a, "abroad", False) else self.at(g, a).get("ground", {})

    def held(self, g, a) -> bool:
        return (a.x, a.y) in self.ground(g, a)

    def out(self, g, a) -> bool:
        """Off its ground, and wanting back. One that was called to help somebody stays with that."""
        return bool(self.ground(g, a)) and not self.held(g, a) and not getattr(a, "post", None)

    @staticmethod
    def lies(a) -> bool:
        """A Revenant that is down is a body like any other."""
        return bool(getattr(a, "down", 0) or getattr(a, "broken", False))

    def takes(self, g, a, n, how, wait):
        return min(n, a.hp - 1) if self.held(g, a) and not self.lies(a) else n

    def gains(self, g, a):
        """Off its ground, or further from its bed than it has been in this fight: whoever drags it there is getting somewhere."""
        far = self.ground(g, a).get((a.x, a.y), 0)
        was, a.dragged = getattr(a, "dragged", 0), max(far, getattr(a, "dragged", 0))
        return self.out(g, a) or far > was

    def world(self, g, a):
        a.dragged = getattr(a, "dragged", 0) if a.awake else 0
        if self.out(g, a) and getattr(a, "rooted", True) and a.awake:
            a._staggered = max(getattr(a, "_staggered", 0), TORN)       # its roots have torn: here is your moment
        if held := self.held(g, a):
            self.close(g, a)
        a.rooted = held
        if held == bool(getattr(a, "temper", "")):     # what would win it over (web/toys/allies.py) is only there, and only offered, off its ground
            a.temper, a.heart = ("", a.temper) if held else (getattr(a, "heart", ""), "")
            a.won, a.trace, a.spot = 0, None, (a.x, a.y)

    def close(self, g, a):
        from web.toys.heavy import know
        if a.hp < a.max_hp and not self.lies(a):
            n, a.hp = a.max_hp - a.hp, a.max_hp
            if (a.x, a.y) in g._eyes:
                g.fx.append(dict(t="heavy", what="mend", by=self.name, at=[a.x, a.y], n=n))
                know(g, a)

    # ---------------------------------------------------------------- and what it does about it
    def over(self, g, a):
        if self.out(g, a):
            a.open = 0

    def leads(self, g, a):
        ground, at, me = self.ground(g, a), (a.x, a.y), g.prey(a)
        if self.out(g, a):                         # back, by the shortest way. If somebody stands in it, it goes for you
            if getattr(a, "copying", False):       # the Echo has gone your way already
                return False
            if back := next((c for c in self.foot(g, at) if c in ground), None):
                g._walk(a, back)
            if self.held(g, a):
                self.close(g, a)
            return (a.x, a.y) != at
        if at not in ground:
            return False
        d = bfs_step(g.level, at, tuple(me), {(o.x, o.y) for o in g.actors if o is not a and o.allegiance == "monster"} | g._town_tiles)
        if not d or (at[0] + d[0], at[1] + d[1]) in ground:
            return False
        n = len(a.score) + (g.boons["signal"] if not getattr(a, "signalled", False) else 0)      # it strikes over the edge, but it does not step over it
        return not any((m := g._inked(a, a.score[0], k)) and g.fair(m) for k in range(n, max(7, n + 1)))

    # ---------------------------------------------------------------- what the page gets
    def says(self, g, a):
        ground, at = self.ground(g, a), (a.x, a.y)
        if at in ground:
            return f"Now it stands {ground[at]} step{'s' * (ground[at] != 1)} from there."
        if not ground:
            return "Its ground is in another world: here every wound stays."
        n = next((n for c, n in self.foot(g, at).items() if c in ground), 0)
        return f"Now it is off its ground{f', by {n} step' + 's' * (n > 1) if n else ''}: every wound stays until it is back."

    def shows(self, g, a):
        if not self.ground(g, a):
            return {}
        seen, has = g.system("knowledge").seen.get(g.floor, set()) | g._eyes, self.at(g, a)
        return dict(bed=[*a.bed] if a.bed in seen else None, held=self.held(g, a), rim=[r for r in has["rim"] if (r[0], r[1]) in seen],
                    roots=[[[*c] for c in takewhile(seen.__contains__, way)] for way in has["roots"]])

    def outside(self, g, a):
        from web.relight import octant
        return dict(way=[*octant(*g.off(g.level.toys["heavy"]["doors"][a.source], a.bed))])
