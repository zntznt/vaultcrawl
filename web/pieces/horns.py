"""The Colossus' horns: your blow drives what it hits back a square, and takes you to where it stood, if nothing goes off there.
A creature runs at where you were when its attack goes off. It butts whatever is in its way, a creature, a body or a crystal, and a wall dazes it."""
from __future__ import annotations

from web.pieces import Piece, free, spot

RUN, BUTT = 4, 2                      # how far it runs, and how far it sends what it meets


class Horns(Piece):
    name, slot, kind, many, sends = "horns", "head", "colossus", True, 1
    words = "Your blow drives what it hits back a square, and takes you to where it stood if nothing goes off there"
    theirs = "When its attack goes off it runs at where you were and butts what is in its way. A wall dazes it"

    def after(self, g, foe):
        c, w = spot(foe), g.flies(foe)
        if not w or not w["far"] or max(map(abs, g.off(spot(g.player), c))) != 1 or not free(g, c) or c in g.loads or g.firm():
            return None
        return c if g._lands(c, {spot(a) for a in g.actors if a is not foe} | {w["to"]}) else None

    def told(self, g, foe):
        return ", and you go after it" if self.after(g, foe) else ""

    def over(self, g, a, p):
        from web.relight import octant, tag
        c, own = spot(a), {t for t, by in g.signed.items() if by is a}
        far = max(map(abs, g.off(c, a.goal)))
        way = octant(*g.off(c, a.goal))
        n = next((k for k in range(min(RUN, far)) if (c[0] + way[0] * (k + 1), c[1] + way[1] * (k + 1)) in own), min(RUN, far))      # not into what is still to come of its own
        if way == (0, 0) or not n:
            return
        w = g.flight(c, way, n)
        a.x, a.y = w["to"]
        g.fx.append(dict(t="fly", b=tag(a), at=[*c], to=[*w["to"]], into=[*w["at"]], stop=w["stop"]))
        if w["stop"] == "wall" and not getattr(a, "slammed", False):
            a._staggered, a.slammed = 1, True
        elif w["stop"] == "load" or w["stop"] == "who" and getattr(w["other"], "allegiance", "") == "monster" and not w["other"].is_boss:
            g._send(w["at"], way, BUTT)
