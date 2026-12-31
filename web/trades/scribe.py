"""The Scribe: you are its pen. Every step you take leaves the next sign of its title on the square you left: its first few different
signs, round and round. It wears one of them. Step out of a blast and leave that one there, and the blast comes up under it a turn later.

Shut, only its own words hurt it: those, or its own marks if you have shoved or pulled it into them. They leave it open for a moment, and then
everything counts. Its attack does not. When its words have come back it wears the next sign, so whoever has fallen into step with it stays in step, until he takes one that is out of no blast.
From danger 3 it comes for its sign: leave the one it wears where nothing goes off, and it stands there next, and writes on from there.
At danger 5 whoever stands beside it comes along, and what comes up under it comes up under them as well.
"""
from __future__ import annotations

import unicodedata

from web.marks import NOTHING, pile
from web.trades import Trade

SIGNS = 4                             # how many different ones of its title it uses
SHAPES = ("ring", "cross", "leaf", "step")      # for a title of one sign, or of none
REST = 2                              # turns between two attacks, if nothing has broken it off


def signs(title) -> tuple:
    """The first few different signs of a title, in any script. An accent belongs to its sign, and a capital is the same sign."""
    out = []
    for ch in unicodedata.normalize("NFC", str(title)):
        kind = unicodedata.category(ch)[0]
        if kind == "M" and out and out[-1]:
            out[-1] += ch
        else:                                      # a space parts them: a stray accent after one belongs to nobody
            out.append((ch.upper() if len(ch.upper()) == 1 else ch) if kind in "LN" else "")
    out = tuple(dict.fromkeys(filter(None, out)))[:SIGNS]
    return out if len(out) > 1 else SHAPES


class Scribe(Trade):
    name = "scribe"

    def arm(self, g, a):
        a.title, a.hp = signs(g._title(a.source)), a.max_hp * 4 // 5      # it is shut for most of the fight, so it has less to lose
        a.max_hp = a.hp
        a.rest, a.blow = 0, ""
        self._blank(a)

    @staticmethod
    def _blank(a):
        """`next` is the sign you leave with your next step, `worn` the one it wears, `left` where you have just left that one for
        nothing, `door` where you did so a turn before, `inside` what is on its way to it, and `under` where that has come up."""
        a.next, a.worn, a.left, a.door, a.under, a.inside = 1, 0, None, None, None, NOTHING

    def world(self, g):
        at, me, gone, struck = self.at(g), (g.player.x, g.player.y), {}, set()
        was = at["me"] if at.get("turn") == g.turn - 1 else me
        for f in g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx:
            if f["t"] == "boom":
                gone = {(x, y): (n, mask) for x, y, n, mask, *_ in f["tiles"] if n}
            elif f["t"] == "hit" and not f["a"] and f["n"]:
                struck.add(f["b"])
        at.update(me=me, turn=g.turn, fx=g.fx, n=len(g.fx))
        step = me != was and not g.phased and bool(g.slid or max(map(abs, g.off(was, me))) == 1)
        for a in [a for a in g.actors if g.trade(a) is self]:
            if not a.awake or not g.hostile(a, g.player):
                self._blank(a)
                continue
            a.under = None
            if self._tag(a) in struck:             # that opens it, for as long as it takes you to get there and strike
                g._spent(a)
                a.open += 1
            a.door, a.left = a.left, None
            if step:
                if a.next == a.worn:
                    if was in gone:
                        a.inside = tuple(map(sum, zip(a.inside, self._went_off(g, was, *gone[was]))))
                        g.fx.append(dict(t="read", b=self._tag(a), at=list(was), to=[a.x, a.y]))
                    else:
                        a.left = was
                a.next = (a.next + 1) % len(a.title)
            if any(a.inside):
                self._comes_up(g, a)

    @staticmethod
    def _went_off(g, c, n, mask) -> list:
        """What went off there, without what was undone."""
        v = [p if mask >> e & 1 else 0 for e, p in enumerate(g.last.get(c, (NOTHING,))[0])]
        if not any(v):                             # it splashed, or ran, here from beside it
            v[next(e for e in range(6) if mask >> e & 1)] = n
        return v

    def _with(self, g, a) -> list:
        """Whoever stands beside it, at danger 5."""
        return sorted((o for o in g.actors if o is not a and o.allegiance == "monster" and getattr(o, "awake", False) and not o.is_boss
                       and max(map(abs, g.off((a.x, a.y), (o.x, o.y)))) == 1), key=lambda o: (o.x, o.y)) if self.rank(a) > 1 else []

    def _comes_up(self, g, a):
        """Under it, and it cannot get away: whatever it was writing breaks off, and it wears the next sign."""
        marks, tiles = dict(g.marks), [(o.x, o.y) for o in (a, *self._with(g, a))]
        for c in tiles:
            pile(marks, c, (a.inside, 1, 99))
        if g.fair(marks):                          # or it waits until you have a way out
            g.fx.append(dict(t="lay", a=self._tag(a), what=max(range(6), key=lambda e: a.inside[e]), tiles=[[*c, 0] for c in tiles]))
            g.signed.update(dict.fromkeys(tiles, a))
            g.marks, a.inside, a.under, a.worn = marks, NOTHING, (a.x, a.y), (a.worn + 1) % len(a.title)
            a.wind, a.commit, a.tying, a.rest = None, 0, False, 0

    @staticmethod
    def _tag(a):
        from web.relight import tag
        return tag(a)

    def turn(self, g, a):
        if a.wind and getattr(a, "_staggered", 0) < 1 and (a.commit < 2 or not any(c in g.marks for c in a.wind)):
            # it has written what it had to say, and that does not open it, unless what you hold does
            a.wind, a.commit, a.tying, a.open, a.rest = None, 0, False, g.boons["hourglass"], REST

    def takes(self, g, a, n, how, wait) -> int:
        own = self._held(g, a)                     # they go off when this turn ends, and it is open after that
        return n if not a.awake or a.open > wait or own and (how == "blast" or wait) else 0

    def missed(self, g, a):
        g.fx.append(dict(t="shut", b=self._tag(a), at=[a.x, a.y]))

    def _held(self, g, a) -> bool:
        """Its own words are under it: it has nowhere to go."""
        return (a.x, a.y) == a.under or g.signed.get((a.x, a.y)) is a

    # ---------------------------------------------------------------- from danger 3: it comes for its sign
    def _comes(self, g, a, c):
        """Would it stand there, once it is free?"""
        return c if c and self.rank(a) and (a.x, a.y) not in g.marks and c != (a.x, a.y) and self._free(g, c, a) else None

    @staticmethod
    def _free(g, c, a) -> bool:
        return g.level.walkable(*c) and c != (g.player.x, g.player.y) and g.actor_at(*c) in (None, a) \
            and c not in g.steps and c not in g._gates and c not in g._town_tiles

    def plan(self, g, a) -> bool:
        if self._held(g, a):
            return True
        if a.rest:
            a.rest -= 1
            return True
        if c := self._comes(g, a, a.door):
            was, walk, d, near = [], g.fair(), g.off((a.x, a.y), c), self._with(g, a)
            for o in (a, *near):
                if self._free(g, to := g.lap((o.x + d[0], o.y + d[1])), a):
                    was.append((o, o.x, o.y))
                    o.x, o.y = to
            if walk and not g.fair():
                for o, x, y in was:
                    o.x, o.y = x, y
            else:
                a.worn = (a.worn + 1) % len(a.title)
                g.fx.append(dict(t="through", who=[[x, y, o.x, o.y] for o, x, y in was]))
        return False                               # and there it writes on

    # ---------------------------------------------------------------- what the page is told
    def _soon(self, g, a):
        """The square it will stand on at the end of this turn, if nothing changes."""
        return self._comes(g, a, a.left) if not a.wind and a.open < 1 and a.rest < 1 and getattr(a, "_staggered", 0) < 1 else None

    def says(self, g, a) -> str:
        now, it, steps = (g.ahead() or [{}])[0], a.title[a.worn], (a.worn - a.next) % len(a.title)
        it = f"the {it}" if a.title == SHAPES else it
        if any(a.inside):
            return "Its own words wait until you have a way out"
        if self._held(g, a):
            return f"Its own words are under it: {now.get((a.x, a.y), (0,))[0]} now"
        if a.open > 0:
            return "Open: now everything hurts it"
        if self._soon(g, a):
            return f"You left {it} where nothing goes off: it comes there now"
        if steps:
            return f"Shut: only its own words hurt it. It wears {it}, and {f'{steps} more steps bring' if steps > 1 else 'one more step brings'} you to {it}"
        if now.get((g.player.x, g.player.y), (0,))[0]:
            return f"You stand on {it}, which it wears: step off, and what goes off here comes up under it"
        return f"You stand on {it}, which it wears: " + ("step off only when something goes off here, or it comes for it" if self.rank(a) else "keep it for a square that goes off")

    def show(self, g, a):
        return dict(title=a.title, worn=a.worn, next=a.next, door=self._soon(g, a), near=[[o.x, o.y] for o in self._with(g, a)], held=self._held(g, a), shut=a.open < 1)
