"""Tolling. Every 9th turn its bell strikes, and the stroke walks out through its room in light, a ring one step wider each turn. Where that goes off under the keeper, nothing
hurts it until the next has gone by.

So it has to miss one, and then you have until a stroke finds it again. The stroke is a mark like any other: it hurts, it adds up with whatever lies on its square, acid undoes it, a
stone turns it aside, and it sets off crystals, bodies and machines as it goes by. It is one ring thick: one step towards the bell as it comes takes you over it, and one step
towards the bell, by whatever hand, takes the keeper over it as well. Or it is not in the room, or cannot get back, or has something else in mind.
The keeper knows its hour: it fights until it has just the time left to meet the stroke, and then it goes back for it.
"""
from __future__ import annotations

import zlib
from collections import deque

from runtime.play import bfs_step
from web.heavy import Burden
from web.marks import ACID, LIGHT, ORTH, add, sent

EVERY = 9                             # turns from one stroke to the next, and as many rings: there is always just one on its way
SEEN = 3                              # turns beforehand that a ring lies on the ground
SPARE = 3                             # turns it leaves itself when it sets out to meet the stroke


class Bell(Burden):
    name, word = "bell", "Tolling"
    rule = f"Every {EVERY}th turn its bell strikes, and the stroke walks out through its room, one step a turn: where that goes off under it, nothing hurts it and nobody wins it over until the next has gone by."
    sign = "The dust by the door jumps, and lies still, and jumps again: always as many turns apart."

    # ---------------------------------------------------------------- where, and when
    def rings(self, g, a) -> dict:
        """{square of its room: steps from its bell}, as far as the stroke goes."""
        s = self.at(g, a)
        if "rings" not in s:
            room, bell = set(g._room(a.source)), tuple(getattr(a, "_home", None) or (a.x, a.y))
            far, q = {bell: 0} if bell in room else {}, deque([bell])
            while q:
                c = q.popleft()
                for i, j in ORTH if c in far and far[c] < EVERY - 1 else ():
                    n = (c[0] + i, c[1] + j)
                    if n in room and n not in far and g.level.walkable(*n) and n not in g.steps and n not in g._gates:
                        far[n] = far[c] + 1
                        q.append(n)
            s.update(bell=bell, rings=far, laid=0, tolls=set())
        return s["rings"]

    @staticmethod
    def ring(g, a, n=0) -> int:
        """Which ring goes off `n` turns from now. 0 is the bell itself."""
        return (g.turn + n + zlib.crc32(str(a.source).encode())) % EVERY

    def fits(self, g, a, room) -> bool:
        return max(self.rings(g, a).values(), default=0) > 3 and ACID not in a.kinds[:2]      # one that strikes in acid would drown its own bell

    def arm(self, g, a):
        a.rang, a.met = False, None
        self._hold(a, True)

    @staticmethod
    def _hold(a, on):
        """While it hears its bell it hears nothing else: what would win it over is not to be had from it until a stroke has gone by."""
        a.held = on
        if on and getattr(a, "temper", ""):
            a.mind, a.temper, a.won, a.saw = a.temper, "", 0, []
        elif not on and not getattr(a, "temper", ""):
            a.temper = getattr(a, "mind", "")

    def place(self, g, a, room):
        """It has been striking for a long while: whatever stood loaded where it comes by has gone off, and the machines have shaken to pieces."""
        self.at(g, a).clear()
        far = self.rings(g, a)
        for c in sorted(far.keys() & g.loads.keys()):
            g.system("structures").crystals.pop(c, None)
            g.system("decay").corpses.pop(c, None)
            g.level.bodies.pop(c, None)
        for c in [c for c in g.rigs if any((c[0] + i, c[1] + j) in far for i, j in ORTH)]:
            del g.rigs[c]
        self.at(g, a).clear()                              # where one stood there is ground now

    def last(self, g, a) -> int:
        """When the last stroke struck that went off under it. Asleep beside its bell, and just woken, it has heard every one of them."""
        if getattr(a, "met", None) is None:
            ring = self.ring(g, a)
            return g.turn - ring - EVERY * (self.rings(g, a).get((a.x, a.y), 0) > ring)
        return a.met

    # ---------------------------------------------------------------- the stroke
    def world(self, g, a):
        s, far, ring, here = self.at(g, a), self.rings(g, a), self.ring(g, a), (a.x, a.y)
        rang, a.rang = getattr(a, "rang", False), False
        if a.awake and getattr(a, "met", None) is None:
            a.met = self.last(g, a)
        if not a.awake:                                    # asleep beside its bell it has heard every one of them
            a.met = None
            self._hold(a, True)
        elif rang:
            d = far.get(here, ring)
            self._hold(a, True)
            a.met = g.turn + (d - ring) % EVERY - d          # something may have set it off a turn or two before its time
            g.fx.append(dict(t="toll", what="under", at=[*here]))
        elif a.held and self._by(g, a, 0):
            self._hold(a, False)
            g.fx.append(dict(t="toll", what="by", at=[*here]))
        if a.awake and here in g._eyes and (rang or self._felt_nothing(g, a, s)):
            from web.toys.heavy import know                # it is what loads this file
            know(g, a)
        if not ring and s["bell"] in g._eyes:
            g.fx.append(dict(t="toll", what="strike", at=[*s["bell"]]))
        s["tolls"] = {c for c in s["tolls"] if c in g.marks}
        if a.awake or not g._eyes.isdisjoint(far):         # with nobody there it strikes all the same, and nothing is left for it to do
            for n in range(max(2, s["laid"] + 1 - g.turn), SEEN + 1):
                self._strike(g, a, [c for c, d in sorted(far.items()) if d == self.ring(g, a, n)], n)
            s["laid"] = g.turn + SEEN

    def _by(self, g, a, n) -> bool:
        """`n` turns from now, has the stroke on its way gone by where it stands, or come to its end?"""
        far, ring = self.rings(g, a), self.ring(g, a, n)
        return self.last(g, a) < g.turn + n - ring and (ring == EVERY - 1 or far.get((a.x, a.y), EVERY) <= ring) or not far

    @staticmethod
    def _felt_nothing(g, a, s) -> bool:
        """Has something just struck it, and done nothing?"""
        new = g.fx[s["n"]:] if s.get("fx") is g.fx else g.fx
        s.update(fx=g.fx, n=len(g.fx))
        return a.held and any(f["t"] == "hit" and f["b"] == getattr(a, "_tag", 0) and not f["n"] for f in new)

    def _strike(self, g, a, tiles, n):
        """One ring of it, `n` turns before it goes off. If that would leave you no way through, it leaves out what is nearest you."""
        me = (g.player.x, g.player.y)
        tiles = [c for c in tiles if a.awake or c != (a.x, a.y)]             # its own bell does not wake it
        for near in range(-1, EVERY) if tiles else ():
            for own in ((a.x, a.y), None):                 # what lies under the keeper last of all
                marks, on = dict(g.marks), [c for c in tiles if max(map(abs, g.off(c, me))) > near or c == own]
                for c in on:
                    add(marks, c, LIGHT, max(2, a.atk // 2), n)
                if g.fair(marks):
                    g.marks = marks
                    self.at(g, a)["tolls"].update(on)
                    return

    def blown(self, g, a, gone):
        s, here = self.at(g, a), (a.x, a.y)
        tolls = s.get("tolls", set())
        on = {sent(c, (g.last[c][0], 1, 99), g.law)[0] if c in g.last else c for c in tolls} if getattr(g.law, "stones", ()) else tolls
        a.rang = here in on and gone.get(here, (0,))[0] > 0
        s["tolls"] = {c for c in tolls if c not in gone}

    def takes(self, g, a, n, how, wait):
        if a.allegiance != "monster" or getattr(a, "down", 0) or not getattr(a, "held", False) and not wait:
            return n
        if wait:                                           # by then the ring that is due now has gone off under it, or gone by
            here = (a.x, a.y)
            rings = here in self.at(g, a).get("tolls", ()) and (g.ahead() or [{}])[0].get(here, (0,))[0]
            return 0 if rings or a.held and not self._by(g, a, 1) else n
        return 0

    def gains(self, g, a):
        return not getattr(a, "held", False)

    # ---------------------------------------------------------------- the keeper knows its hour
    def meet(self, g, a):
        """(turns it can still spare, turns until it is met, the walk there, when it struck) for the next stroke it can still meet, or None if it cannot get there."""
        start, last = g.turn - self.ring(g, a), self.last(g, a)             # when the stroke that is on its way struck
        return next((m for s in (start, start + EVERY, start + 2 * EVERY) if s > last and (m := self._meet(g, a, s))), None)

    def _meet(self, g, a, start):
        far, tolls, ahead = self.rings(g, a), self.at(g, a)["tolls"], g.ahead()
        rings = lambda c, n: n > SEEN or c in tolls and any(gone.get(c, (0,))[0] for gone in ahead[:n])       # it can see where it will not go off
        full, here = {(o.x, o.y) for o in g.actors if o is not a} | {(g.player.x, g.player.y)}, (a.x, a.y)
        was, q, best = {here: None}, deque([(here, 0)]), None
        while q:
            c, w = q.popleft()
            if c in far and (n := start + far[c] - g.turn) >= max(1, w) and (best is None or n - w > best[0]) and rings(c, n):
                best = (n - w, n, c)
            for i, j in ORTH if w < 2 * EVERY else ():
                n = g.steps.get((c[0] + i, c[1] + j), (c[0] + i, c[1] + j))
                if n not in was and g.level.walkable(*n) and n not in full and n not in g._town_tiles and n not in g._gates:
                    was[n] = c
                    q.append((n, w + 1))
        if best is None:
            return None
        walk = [best[2]]
        while was[walk[-1]]:
            walk.append(was[walk[-1]])
        return best[0], best[1], walk[-2::-1], start

    def leads(self, g, a) -> bool:
        if getattr(a, "quarrel", None) or not (m := self.meet(g, a)):       # whom it hates comes first
            return False
        if m[0] > SPARE:
            return self._after(g, a, m)
        if m[2]:
            self._go(g, a, m[2][0])
        return True                                        # and there it stands still and listens

    def _go(self, g, a, to):
        """One step, over the rings that lie there if need be: they are its own."""
        was, walk = (a.x, a.y), g.fair()
        if to not in g.marks or to in self.at(g, a)["tolls"]:
            a.x, a.y = to
            if walk and not g.fair():
                a.x, a.y = was

    def _after(self, g, a, m) -> bool:
        """It is after you, and one of its rings lies in the way: any other would turn back there. It steps on it, if it can still meet the stroke from there."""
        me, here = g.prey(a), (a.x, a.y)
        if getattr(a, "rest", 0) or getattr(a, "lull", 0) or max(abs(me[0] - a.x), abs(me[1] - a.y)) < 2 or g._drawn(a, a.score[0][0]):
            return False
        way = bfs_step(g.level, here, me, {(o.x, o.y) for o in g.actors if o is not a} | g._town_tiles)
        if not way or (to := (a.x + way[0], a.y + way[1])) not in self.at(g, a)["tolls"] or g.actor_at(*to) or to in g.steps or to in g._gates:
            return False
        with g.as_if([(a, to)]):
            then = self.meet(g, a)
        if then and then[0] >= SPARE and then[3] == m[3]:
            self._go(g, a, to)
        return True

    # ---------------------------------------------------------------- what is said of it
    def says(self, g, a) -> str:
        if not self.rings(g, a):
            return "It is out of hearing of its bell: everything hurts it."
        turns = lambda n: f"in {n} turns" if n > 1 else "next turn"
        now, m = "Nothing hurts it now." if a.held else "One has gone by: now everything hurts it.", self.meet(g, a) if a.awake else None
        if not m:
            return f"{now} The bell strikes {turns(self._next(g, a))}."
        if not m[2]:
            return f"{now} The stroke comes by its square {turns(m[1])}."
        steps = f"{len(m[2])} step{'s' * (len(m[2]) > 1)}"
        return f"{now} It goes back for the stroke: {steps}, and {m[1]} turn{'s' * (m[1] > 1)}." if m[0] <= SPARE else f"{now} Unless something keeps it, it turns back for the stroke {turns(m[0] - SPARE)}."

    def _next(self, g, a) -> int:
        return EVERY - self.ring(g, a)

    def shows(self, g, a) -> dict:
        far, m = self.rings(g, a), self.meet(g, a) if a.awake else None
        return dict(bell=[*self.at(g, a)["bell"]] if far else None, n=self._next(g, a), held=bool(a.held), back=[[*c] for c in m[2]] if m and m[0] <= SPARE else [])

    def outside(self, g, a) -> dict:
        return dict(n=self._next(g, a))
