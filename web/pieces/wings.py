"""The Wisp's wings: stand still, and they shut. What would hit you goes in, and comes out as a cross round you. On a creature the same, and a blow into them is a hit on them."""
from __future__ import annotations

from web.marks import NOTHING, ORTH, pile
from web.pieces import Piece, has, on, quiet, spot


class Wings(Piece):
    name, slot, kind, many = "wings", "torso", "wisp", True
    words = "Stand still and they shut: what would hit you goes in, and comes out as a cross round you"
    theirs = "What hits it while they are shut goes in, and comes out as a cross round it"

    def shut(self, a, wait=0):
        """For certain, that is: while it winds up it does not move."""
        if not has(a, "wings") or not quiet(a):
            return False
        return bool(a.wind) and a.commit > wait if wait else getattr(a, "stood", None) == spot(a)

    def full(self, a):
        return sum(getattr(a, "inside", NOTHING))

    def turn(self, g):
        """Everything has gone off, and nobody has moved yet: what was meant for shut wings is in there now."""
        from web.relight import PIECES             # it is what loads this file
        from web.trades.wisp import Wisp
        at, way, gone = PIECES.at(g), None, {}
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx[:]
        at.update(fx=g.fx, n=len(g.fx))
        for f in new:
            if f["t"] in ("shove", "throw"):
                way = f
            elif f["t"] == "boom":
                gone = {(x, y): (n, mask) for x, y, n, mask, *_ in f["tiles"]}
            elif f["t"] == "hit" and (a := next((a for a in g.actors if getattr(a, "_tag", 0) == f["b"] and self.shut(a)), None)):
                v = Wisp._blast(g, a, gone) if not f["a"] and gone.get((a.x, a.y), (0,))[0] else [0] * 6
                if not any(v):
                    v[next(p["e"] for p in on(a) if p["k"] == "wings")] = Wisp._blow(g, f, way)
                a.inside = tuple(map(sum, zip(getattr(a, "inside", NOTHING), v)))
                g.fx.append(dict(t="fold", b=f["b"], at=[a.x, a.y], what=max(range(6), key=lambda e: v[e]), n=sum(v)))
                PIECES._wear(g, a, "torso")

    def settled(self, g):
        for a in g.actors:
            if any(getattr(a, "inside", NOTHING)) and getattr(a, "kind", "") != "wisp" and not self.shut(a) and self._out(g, spot(a), a.inside, True, a):
                a.inside = NOTHING
        f = g.__dict__.get("flesh") or {}
        if any(f.get("inside", NOTHING)) and self._out(g, spot(g.player), f["inside"], False):
            f["inside"] = NOTHING

    @staticmethod
    def _out(g, c, v, under, a=None) -> bool:
        """What was in there comes out as a cross, and goes off with the next turn. Not before that leaves you a way."""
        from web.relight import tag
        me = spot(g.player)
        tiles = [*[c] * under, *(t for i, j in ORTH for t in [(c[0] + i, c[1] + j)] if g.level.walkable(*t))]
        marks = dict(g.marks)
        for t in tiles:
            pile(marks, t, (tuple(v), 1, 99))
        if not g.fair(marks) or not a and me in marks and me not in g.marks:
            return False
        g.marks = marks
        if a:
            g.signed.update(dict.fromkeys(tiles, a))
        g.fx.append(dict(t="lay", a=tag(a) if a else tag(g.player), what=max(range(6), key=lambda e: v[e]), tiles=[[*t, 0] for t in tiles]))
        return True

    def keeps(self, g, n):
        return 0

    def found(self, g, p, n, what):
        last = g.last.get(spot(g.player), (NOTHING,))[0]
        v = [k if what >> e & 1 else 0 for e, k in enumerate(last)]
        if not any(v):
            v[next((e for e in range(6) if what >> e & 1), p["e"])] = int(n)
        g.flesh["inside"] = tuple(map(sum, zip(g.flesh.get("inside", NOTHING), v)))
        g.fx.append(dict(t="fold", b=getattr(g.player, "_tag", 0), at=[g.player.x, g.player.y], what=max(range(6), key=lambda e: v[e]), n=sum(v)))
