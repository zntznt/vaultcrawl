"""The Myriad's feet: step onto a marked square, and the mark goes on to the next one, the way you went. It goes off there, on whoever that is. Each one passed on is a hit on the feet.
Nothing passes on into a wall, nor where it would leave you no way out: there you are hit like anybody. A creature that has them on walks through marks, and pushes them ahead of it."""
from __future__ import annotations

from web.marks import forecast, moved
from web.pieces import Piece, carried, free, spot, worn


class Feet(Piece):
    name, slot, kind, many = "feet", "legs", "myriad", True
    words = "Step onto a marked square, and the mark goes on to the next one, the way you went"
    theirs = "It walks through marks, and pushes them ahead of it"

    def _on(self, g, c, way):
        """Where the mark on this square would go, if you came onto it like that, or None."""
        to = g.lap((c[0] + way[0], c[1] + way[1]))
        return to if c in g.marks and free(g, to) and to != c else None

    def steps(self, g, p):
        from web.relight import octant
        me = spot(g.player)
        if g.at in (None, me) or g.phased or not (g.slid or max(map(abs, g.off(g.at, me))) == 1) or me not in g.marks:
            return
        if (to := self._on(g, me, g.slid or octant(*g.off(g.at, me)))) and carried(g, {me: to}, True):
            g.signed.pop(to, None)                 # it is yours now
            g.yours.add(to)
            if p["how"] != "sew":
                p["left"] = max(0, p["left"] - 1)
            g.fx.append(dict(t="piece", what="pass", at=[*me], to=[*to], k="feet"))

    def treads(self, g, a, p, c, way):
        from web.relight import PIECES, tag
        to = self._on(g, c, way)
        if not to or not carried(g, {c: to}):
            return False
        g.signed[to] = a
        g.fx.append(dict(t="piece", what="pass", at=[*c], to=[*to], k="feet", b=tag(a)))
        PIECES._wear(g, a, "legs")
        return True

    # ---------------------------------------------------------------- the step the page can offer
    def _would(self, g, k):
        """What stepping this way would do: (harm to them, whom it hits, what is there), or None if nothing is passed on or it does you harm."""
        me, way = spot(g.player), _ways()[k]
        c = g.lap((me[0] + way[0], me[1] + way[1]))
        if not free(g, c) or g.actor_at(*c) or c in g.rigs or c in g.system("structures").traps or g.glide(c, way) != c or any(t.stops(g, c) for t in _toys()):
            return None
        due, to = (g.ahead() or [{}])[0], self._on(g, c, way)
        if not to or not due.get(c, (0,))[0]:
            return None
        with g.as_if([], c):
            now = (forecast(moved(g.marks, lambda t: to if t == c else t), g.wet(), g.law) or [{}])[0]
            foes = [a for a in g.actors if g.hostile(g.player, a)]
            gain = sum(g.feels(a, now.get(spot(a), (0,))[0]) - g.feels(a, due.get(spot(a), (0,))[0]) for a in foes)
        hit = g.actor_at(*to)
        return None if now.get(c, (0,))[0] else (gain, hit if hit in foes else None, due[c][0], now.get(to, (0,))[0])

    def strike(self, g, p):
        if not worn(g, "feet") or not g.marks:
            return []
        due = (g.ahead() or [{}])[0].get(spot(g.player), (0,))[0]
        gain, k = max(((w[0], k) for k in _ways() if (w := self._would(g, k))), default=(0, ""))
        if not k or gain < 1 and not due:
            return []
        _, hit, n, there = self._would(g, k)
        return [["e", "use", ["pieces", ["feet", k]], f"Step into the {n} beside you: your feet pass it on" + (f", {there} under {hit.name.split(' of ')[0]}" if hit else ""), gain > 0]]

    def do(self, g, p, arg):
        if len(arg) == 2 and isinstance(arg[1], str) and arg[1] in _ways() and self._would(g, arg[1]):
            return g.try_move(*_ways()[arg[1]])
        g.log("There is nothing there that your feet could pass on.")


def _ways():
    from web.toys.body import WAYS
    return WAYS


def _toys():
    from web.toys import TOYS
    return TOYS
