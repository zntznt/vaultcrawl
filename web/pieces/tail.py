"""The Drifter's tail, a wheel: stand still, and every mark beside you moves on one square round you, the way a clock goes. A square where none can lie is passed over, and marks that meet add up.
A creature that stands still turns whatever lies beside it, its own attack as well, but not while it stands open."""
from __future__ import annotations

from web.figures import CLOCK
from web.pieces import Piece, carried, free, quiet, spot, wearers, worn


class Tail(Piece):
    name, slot, kind = "tail", "torso", "drifter"
    words = "Stand still, and every mark beside you moves on one square round you, the way a clock goes"
    theirs = "While it stands still, every mark beside it moves on one square round it, its own as well"

    def turn(self, g):
        from web.relight import BODY
        me = spot(g.player)
        if worn(g, "tail") and g.at == me and BODY.part(g) == "torso":
            self._round(g, me)
        for a, _ in wearers(g, "tail"):
            if quiet(a) and getattr(a, "stood", None) == spot(a):
                self._round(g, spot(a))

    @staticmethod
    def _round(g, c):
        ring = [t for i, j in CLOCK if free(g, t := (c[0] + i, c[1] + j))]
        if len(ring) > 1 and any(t in g.marks for t in ring) and carried(g, dict(zip(ring, ring[1:] + ring[:1]))):
            g.fx.append(dict(t="piece", what="round", at=[*c], k="tail"))
