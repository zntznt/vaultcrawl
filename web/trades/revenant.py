"""The Revenant. Felled, it is not done: it lies there as loaded as any other body, and after three turns it gets up, once.
Whatever sets off a body sets off this one and ends it: a blast on it or beside it, a shove into something, a throw.
From danger 3 it gets up beside you, on the side it fell. At 5 whoever stands beside it comes along."""
from __future__ import annotations

from web.figures import CLOCK
from web.marks import ORTH, forecast
from web.trades import Trade

LIES = 3                                           # the turns you have, and the buds that open over it


class Revenant(Trade):
    name = "revenant"

    def arm(self, g, a):
        a.max_hp = a.hp = a.max_hp * 4 // 5        # it is fought one and a half times
        a.down, a.broken, a.lies, a.rose = 0, False, None, getattr(a, "rose", False)

    # ---- down
    def falls(self, g, a) -> bool:
        if a.broken:
            self.at(g).setdefault("spent", []).append((a.x, a.y))
        if a.broken or a.rose and not a.down:
            return False
        if a.down:                                 # something struck it where it lies: it goes off, and goes with that
            self._break(a)
            if (c := a.lies or (a.x, a.y)) in g.loads:
                g._burst(c, (a.x, a.y), ride=False)
            return True
        from web.relight import tag
        tag(a)
        a.down, a.rose = LIES + 1, True            # this turn does not count
        a.wind, a.open, a.commit, a.tying, a.calling, a.called = None, 0, 0, False, 0, a       # whoever it called for stays at home
        g._sweep(self._own(g, a))                  # what it had marked goes out, as when any of them falls: it takes more than its own swing
        self._body(g, a)
        g.fx.append(dict(t="lies", b=a._tag, at=[a.x, a.y]))
        g.log(f"{a.name} lies there. It is not done.")
        return True

    def _own(self, g, a) -> set:
        return {c for c, by in g.signed.items() if by is a}

    def _break(self, a):
        a.broken, a.hp = True, 1

    def _body(self, g, a):
        """What is left of it is a body like any other, wherever it has been shoved, and it does not rot. On top of something loaded there is no room for it."""
        rot, c = g.system("decay").corpses, (a.x, a.y)
        if a.lies != c:
            self._clear(g, a)
            if c not in g.loads:
                g.level.__dict__.setdefault("bodies", {})[c] = a.score[0][1]
                a.lies = c
        if a.lies:
            rot[c] = 12

    def _clear(self, g, a):
        if a.lies and a.lies not in g.system("structures").crystals:
            g.level.bodies.pop(a.lies, None)
            g.system("decay").corpses.pop(a.lies, None)
        a.lies = None

    def world(self, g):
        for a in [a for a in g.actors if g.trade(a) is self and a.down]:
            if a.lies and a.lies not in g.loads and not a.broken:       # something set it off, or a friend of its threw it at you
                self._break(a)
            if a.broken:                           # it ends in its own blast, next turn. If there is none, now
                if (a.x, a.y) not in g.marks:
                    g._fell(a)
                else:
                    a._staggered = 1
            elif not a.awake:                      # a door shut on all this, and it sleeps like the rest
                self._stand(g, a)
            else:
                a.down -= getattr(a, "_staggered", 0) < 1         # frozen, it takes a turn longer
                a.open = 0
                if a.down:
                    self._body(g, a)
                    a._staggered = 1
                    a.hp = self._half(a) + bool(a.lies)            # rot takes one back before you see it
                else:
                    self._rise(g, a)
        for c in self.at(g).pop("spent", ()):      # it has gone off: there is nothing left in it
            if c not in g.system("structures").crystals:
                g.level.bodies.pop(c, None)

    # ---- and up
    @staticmethod
    def _half(a) -> int:
        return (a.max_hp + 1) // 2

    def _stand(self, g, a):
        self._clear(g, a)
        a.down, a.hp = 0, self._half(a)            # felled in its sleep as well: it is never left without life and without an end

    def _where(self, g, a) -> list:
        """Who will stand where when it gets up, if you stay where you are: itself first. If it has lost sight of you, where it lies."""
        me, own = (g.player.x, g.player.y), (a.x, a.y)
        near = lambda s, t: max(map(abs, g.off(s, t)))
        if not self.rank(a) or not g.knows(a) or own not in g._eyes:
            return [(a, own)]
        friends = sorted((o for o in g.actors if o is not a and o.allegiance == "monster" and getattr(o, "awake", False) and not o.is_boss
                          and not o.wind and near((o.x, o.y), own) == 1), key=lambda o: (o.x, o.y)) if self.rank(a) > 1 else []
        who, out = [a, *friends], []
        walk = lambda c: g.level.walkable(*c)
        free = [c for i, j in CLOCK for c in [(me[0] + i, me[1] + j)] if walk(c) and c not in g.steps and c not in g._gates and c not in g._town_tiles
                and (not i or not j or walk((me[0] + i, me[1])) or walk((me[0], me[1] + j))) and g.actor_at(*c) in (None, *who)]
        for o in who:
            at = min(free, key=lambda c: (sum(d * d for d in g.off((o.x, o.y), c)), c), default=None)
            left = [c for c in free if c != at]
            if at is None or o is not a and not any((me[0] + i, me[1] + j) in left for i, j in ORTH):     # they never wall you in
                break
            free = left
            out.append((o, at))
        return out or [(a, own)]

    def _rise(self, g, a):
        was = [(o, o.x, o.y) for o in g.actors]
        for o, (x, y) in (to := self._where(g, a)):
            o.x, o.y = x, y
        if not g.fair():
            for o, x, y in was:
                o.x, o.y = x, y
            to = [(a, (a.x, a.y))]
        from web.relight import PIECES             # it is what loads this file
        lay = a.lies or next((x, y) for o, x, y in was if o is a)
        self._stand(g, a)
        PIECES.rises(g, a, lay)
        stood = {id(o): [x, y] for o, x, y in was}
        g.fx.append(dict(t="rises", b=a._tag, who=[[*stood[id(o)], *c] for o, c in to]))
        g.log(f"{a.name} gets up.")

    # ---- what it means for you
    def takes(self, g, a, n, how, wait) -> int:
        if not a.broken and a.down <= wait:
            return n
        return 0 if how == "blow" else max(n, a.hp)

    def _due(self, g, a) -> bool:
        """Felled now, would it be set off before it could get up?"""
        own, spots = self._own(g, a), [(a.x, a.y), *((a.x + i, a.y + j) for i, j in ORTH)]
        return any(gone.get(c, (0,))[0] for gone in forecast({c: m for c, m in g.marks.items() if c not in own}, g.wet(), g.law)[:LIES + 1] for c in spots)

    def says(self, g, a) -> str:
        if a.broken:
            return "It goes off this turn, and that is the end of it"
        if a.down:
            how = ["", " beside you", " beside you, with whoever stands by it,"][self.rank(a)]
            return f"Gets up{how} {'at the end of this turn' if a.down == 1 else f'in {a.down} turns'}. Blows do nothing. Blast it, throw at it or shove it into something"
        if a.rose:
            return "It has got up once. Fell it again and it stays down"
        return "Fell it now and the blast beside it ends it for good" if self._due(g, a) else f"Fell it now and it gets up again in {LIES} turns"

    def show(self, g, a):
        return dict(mood="Going off" if a.broken else "Down, but not done" if a.down else "", down=a.down, broken=a.broken, rose=a.rose, to=[[o.x, o.y, *c] for o, c in self._where(g, a)] if a.down and not a.broken else [])
