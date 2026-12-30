"""The Revenant's blade: a blow, or an attack, finds the square on either side as well."""
from __future__ import annotations

from web.figures import CLOCK
from web.pieces import Piece


def beside(at, me) -> list:
    """The squares on either side of the one you strike, as you stand."""
    way = (at[0] - me[0], at[1] - me[1])
    if way not in CLOCK:
        return []
    i = CLOCK.index(way)
    return [(me[0] + x, me[1] + y) for x, y in (CLOCK[i - 1], CLOCK[(i + 1) % 8])]


class Blade(Piece):
    name, slot, kind = "blade", "arms", "revenant"
    words = "Your blow finds the square on either side as well"
    theirs = "Its attack finds the square on either side of you as well"

    def wider(self, g, a, p, tiles):
        x, y = me = g.prey(a)
        dx, dy = [(v > 0) - (v < 0) for v in g.off((a.x, a.y), me)]
        return tiles if me not in tiles else {**{c: tiles[me] for c in ((x - dy, y + dx), (x + dy, y - dx)) if g.level.walkable(*c)}, **tiles}

    def sweeps(self, g, foe):
        return [o for c in beside((foe.x, foe.y), (g.player.x, g.player.y)) if (o := g.actor_at(*c)) and o is not foe and hasattr(o, "awake") and o.allegiance == "monster"]
