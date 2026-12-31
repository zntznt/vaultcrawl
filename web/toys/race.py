"""Whoever gets to it first: a machine is there for anybody with hands.

Whatever you can do with a machine, so can they. A creature that has hands, its own or one it has put on (web/toys/pieces.py), goes to a machine that is ready
if from there it would reach you, and sets it off. You see where it is going, and what it lays is marked two turns ahead like any attack. Work the machine
yourself first and it rests; stand in the way, or shove the other off, and it is late. Nobody sees over a machine from right behind it, so it aims where it
last had you: be gone from there, and it goes off at nothing.

It is a turn it does not spend on its own attack, and like you it is never hurt by what it set off, where it stands.
"""
from __future__ import annotations

from web.marks import ORTH, add
from web.places import COOL, KIND, reach
from web.toys import Toy
from web.toys.pieces import Pieces
from web.toys.senses import wits

STEPS, DUE = 4, 2                      # how far it goes for one, and the turns you have once it has set it off


class Race(Toy):
    name = "race"

    def wants(self, g, a):
        """(the machine, the square it works it from), or None."""
        if a.allegiance != "monster" or a.is_boss or getattr(a, "small", False) or not getattr(a, "awake", False) or a.wind or a.open > 0 or not Pieces.nails(a):
            return None
        me, at, free = (g.player.x, g.player.y) if g.knows(a) else wits(a)["pin"], (a.x, a.y), lambda c: g.level.walkable(*c)
        far = lambda p, q: max(map(abs, g.off(p, q)))
        if me is None or far(at, me) < 2 or g.prey(a) != me:
            return None                            # beside you it has better things to do
        out = []
        for c, (kind, cool) in g.rigs.items():
            if cool or kind not in KIND or far(at, c) > STEPS + 1:      # ponytail: not the bellows or the press, which only work on what is marked
                continue
            for i, j in ORTH:
                s = c[0] - i, c[1] - j
                if far(at, s) <= STEPS and s != me and free(s) and g.actor_at(*s) in (None, a) and s not in g.marks and s not in g._town_tiles and me in reach(kind, c, (i, j), free):
                    out.append((far(at, s), c, s))
        return min(out)[1:] if out else None

    def leads(self, g, a):
        if not (to := self.wants(g, a)):
            return False
        (c, s), at = to, (a.x, a.y)
        return self.works(g, a, c, (c[0] - s[0], c[1] - s[1])) if at == s else self.goes(g, a, s)

    @staticmethod
    def goes(g, a, s) -> bool:
        from web.relight import bfs_step
        d = bfs_step(g.level, (a.x, a.y), s, {(o.x, o.y) for o in g.actors if o is not a} | {(g.player.x, g.player.y)} | g._town_tiles)
        to = d and (a.x + d[0], a.y + d[1])
        if not to or to == (a.x, a.y) or to in g.marks or g.actor_at(*to) or to == (g.player.x, g.player.y):
            return False
        a.x, a.y = to
        return True

    @staticmethod
    def works(g, a, c, way) -> bool:
        from web.relight import tag
        kind, at = g.rigs[c][0], (a.x, a.y)
        tiles, marks = [t for t in reach(kind, c, way, lambda t: g.level.walkable(*t)) if t != at], dict(g.marks)
        for t in tiles:
            add(marks, t, KIND[kind], min(g.force(), a.atk), DUE)
        from web.marks import forecast
        if any(gone.get(at, (0,))[0] for gone in forecast(marks, g.wet(), g.law)) or not (g.fair(marks) or g.outs(marks, 1)):
            return False
        g.marks, g.rigs[c][1] = marks, COOL + 1
        g.signed.update(dict.fromkeys(tiles, a))
        g.fx += [dict(t="rig", what=kind, at=list(c), way=list(way)), dict(t="lay", a=tag(a), what=KIND[kind], tiles=[[*t, 0] for t in tiles])]
        g.log(f"{a.name} gets to the {kind} first.")
        return True

    def show(self, g, known):
        """Who is on the way to which machine: [who, the machine]."""
        from web.relight import tag
        return [[tag(a), *to[0]] for a in g.actors if (a.x, a.y) in known and (to := self.wants(g, a)) and to[0] in known] or None


TOYS = [Race]
