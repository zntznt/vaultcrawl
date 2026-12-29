"""The Wisp: what hits its shut wings comes out again when they open, as a cross round it.

The wings beat every turn it is awake, shut then open, whatever else it does. Shut, nothing hurts it: a blow goes in as its own colour
and a blast goes in as it was, and they add up in there by the arithmetic of the ground. As they open, all of it lies under the Wisp and
on the four tiles beside it, and goes off when that turn ends. From danger 3 the cross turns each time: straight, then slanted, then
straight. At danger 5 whoever stands beside it puts in a little of a colour that is not in there yet.
"""
from __future__ import annotations

from web.figures import CLOCK, ORTH
from web.marks import ELEMENTS, NOTHING, pair, pile
from web.trades import Trade

SLANT = tuple(c for c in CLOCK if 0 not in c)


class Wisp(Trade):
    name = "wisp"

    def arm(self, g, a):
        a.hp = a.max_hp = a.max_hp * 4 // 5        # half the blows are a turn late, so it has less to lose
        a.let = False                              # it has just let go of what was inside
        self._wake(a)

    @staticmethod
    def _wake(a):
        """`flap` is 1 open, 0 shut, and None since it woke: open now, and next turn too."""
        a.flap, a.inside, a.lull, a.slant = None, NOTHING, 0, False

    @staticmethod
    def wide(a, wait=0) -> bool:
        """Are its wings open this turn, or `wait` turns from now?"""
        return a.flap is None or bool(a.flap ^ wait & 1)

    def takes(self, g, a, n, how, wait):
        return n if self.wide(a, wait) else 0

    # ---------------------------------------------------------------- shut: what hits it goes in
    def world(self, g):
        at, way, gone = self.at(g), None, {}
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx[:]
        at.update(fx=g.fx, n=len(g.fx))
        for f in new:
            if f["t"] in ("shove", "throw"):
                way = f
            elif f["t"] == "boom":
                gone = {(x, y): (n, mask) for x, y, n, mask, *_ in f["tiles"]}
            elif f["t"] == "hit":
                a = next((a for a in g.actors if getattr(a, "_tag", 0) == f["b"] and g.trade(a) is self), None)
                if a and a.flap == 0:
                    v = self._blast(g, a, gone) if not f["a"] and gone.get((a.x, a.y), (0,))[0] else [0] * 6
                    if not any(v):
                        v[a.score[0][1]] = self._blow(g, f, way)
                    a.inside = tuple(map(sum, zip(a.inside, v)))
                    g.fx.append(dict(t="fold", b=f["b"], at=[a.x, a.y], what=max(range(6), key=lambda e: v[e]), n=sum(v)))
        for a in g.actors:
            if g.trade(a) is self and not a.awake:
                self._wake(a)

    @staticmethod
    def _blast(g, a, gone) -> list:
        """What went off under it, element by element, without what was undone there."""
        n, mask = gone[a.x, a.y]
        v = [p if mask >> e & 1 else 0 for e, p in enumerate(g.last.get((a.x, a.y), (NOTHING,))[0])]
        if not any(v):                             # it splashed, or ran, here from beside it
            v[next(e for e in range(6) if mask >> e & 1)] = n
        return v

    @staticmethod
    def _blow(g, f, way) -> int:
        """How hard this was meant to be: yours, a shove, a piece of scrap, or somebody else's."""
        from web.relight import SCRAP              # it is what loads this file
        if f["a"] != getattr(g.player, "_tag", 0):
            return next((o.atk for o in g.actors if f["a"] and getattr(o, "_tag", 0) == f["a"]), f["n"])
        if way:
            return SCRAP if way["t"] == "throw" else max(1, g.might() // 2) if way["what"] == "wall" else g.might()
        return g.might()

    # ---------------------------------------------------------------- open: all of it comes out
    def out(self, g, a) -> list:
        """Its own tile and the four beside it that it will open on to next."""
        ways = SLANT if a.slant else ORTH
        return [(a.x, a.y), *(c for i, j in ways if g.level.walkable(*(c := (a.x + i, a.y + j))))]

    def turn(self, g, a):
        a.flap, a.let = 1 if a.flap is None else 1 - a.flap, False
        if a.open > 1:                             # something else has laid it low: that is a rest, and its wings go on
            a.lull = a.open
        a.open = 0
        if a.flap and any(a.inside):
            self._let_out(g, a)
        if getattr(a, "_staggered", 0) > 0:
            self._call_it(g, a)
        elif a.wind and (a.commit <= 1 or not any(c in g.marks for c in a.wind)):
            g._spent(a)
            a.lull, a.open = a.open + 1, 0

    def _let_out(self, g, a):
        v, marks, tiles = list(a.inside), dict(g.marks), self.out(g, a)
        if self.rank(a) > 1:
            for o in g.actors:
                if o is not a and o.allegiance == "monster" and hasattr(o, "kinds") and max(abs(o.x - a.x), abs(o.y - a.y)) == 1:
                    e = next((e for e in o.kinds if not v[e] and (pair(e) < 0 or not v[pair(e)])), None)      # never one that would undo it
                    if e is not None:
                        v[e] = 1
        for c in tiles:
            pile(marks, c, (tuple(v), 1, 99))
        if g.fair(marks):                          # or it stays in there until you have a way out
            g.marks, a.inside, a.let = marks, NOTHING, True
            a.slant = not a.slant and self.rank(a) > 0
            g.signed.update(dict.fromkeys(tiles, a))
            g.fx.append(dict(t="lay", a=getattr(a, "_tag", 0), what=max(range(6), key=lambda e: v[e]), tiles=[[*c, 0] for c in tiles]))

    @staticmethod
    def _call_it(g, a):
        """The page says "Open, strike it": only when its wings are, and you are there to do it. One step later they are shut."""
        a.open = int(a.flap and max(abs(g.player.x - a.x), abs(g.player.y - a.y)) == 1)

    def plan(self, g, a):
        self._call_it(g, a)
        if a.lull > 0:
            a.lull -= 1
            return True
        return a.let                               # letting go is all it does that turn

    # ---------------------------------------------------------------- what the page is told
    def strike(self, g, a):
        return "" if self.wide(a) else f"{g.might()} go in"

    def says(self, g, a):
        if not self.wide(a):
            return f"Wings shut: a hit goes in, and comes out next turn {'slanted' if a.slant else 'straight'} round it"
        if a.let and not (g.ahead() or [{}])[0].get((a.x, a.y), (0,))[0]:
            return "Wings open: what went in undid itself in there"
        return "Wings open: " + ("what went in goes off round it now" if a.let else "what is inside stays there until you have a way out" if any(a.inside)
                                 else ("a hit counts" if g.takes(a, g.player.atk, "blow") else "nothing stays in there") + ". Next turn they are shut" * bool(a.flap))

    def show(self, g, a):
        return dict(shut=not self.wide(a), out=[[x - a.x, y - a.y] for x, y in self.out(g, a)[1:]], n=sum(a.inside), what=ELEMENTS[a.score[0][1]])
