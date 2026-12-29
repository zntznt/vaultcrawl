"""Attended. Small ones of its own kind go where it goes. While one of them stands beside it nothing that hits it counts, and it mends. The last to come in keeps its door,
and for each that falls the next one comes in there and that one goes to it, while any is left. So: a moment when nobody is beside it, or all of them for good.

They do no harm, and look at nothing but it. They know its own marks and step back from them; anybody else's they only avoid while there is another place beside it.
Whatever has a creature's eye instead of you has theirs too, and then they leave it. They are creatures like any other: they can be struck, shoved, frozen, thrown together, shut out.
What is left of one is loaded, but it does not last out the turn. Whoever stands beside it when something goes off has stood beside it, even if that was the end of them:
so one blast never does both, and the next turn it is alone.
"""
from __future__ import annotations

from collections import deque

from runtime.entities import Actor
from web.figures import CLOCK
from web.heavy import Burden

MANY = 3                              # how many are with it, and one more at danger 5
RUN = 2                               # squares a small one goes in a turn
LIFE = 1                              # and what it can take
TENDS = 1                             # life it gets back in a turn while one of them is with it


def spot(a) -> tuple:
    return a.x, a.y


class Court(Burden):
    name, word = "court", "Attended"
    rule = f"While one of its own stands beside it, nothing that hits it counts, and it mends {TENDS} life a turn. One of them keeps its door: while any is left, another comes in there for each that falls."
    sign = "Many small tracks go in here, and none come out. The floor in there is swept: nothing lies about."

    @staticmethod
    def many(a) -> int:
        return MANY + (a.danger > 4)

    # ---------------------------------------------------------------- who is with it
    def fits(self, g, a, room):
        """Its door has to be some way off: right beside it, whatever takes the others takes the one that keeps it as well."""
        return bool(mat := self._mat(g, room)) and max(map(abs, g.off(mat, spot(a)))) > 4

    @staticmethod
    def _mat(g, room):
        """Where whoever comes in stands first: inside the threshold of a house, or on the square by which one walks in."""
        from web.toys.heavy import Heavy           # it is what loads this file
        return next((to for _, to in sorted(g.steps.items()) if to in room), None) or Heavy.door(g, room)

    def arm(self, g, a):
        a.guarded, a.court = True, getattr(a, "court", [])      # these are the only ones it has

    def place(self, g, a, room):
        a.temper = "proud"                         # whoever has a court is not lonely, and is not won by standing about
        self.at(g, a).update(mat=self._mat(g, room), last=spot(a), came=None)
        for c in sorted(room & g.system("structures").crystals.keys()):      # they keep its room swept: whatever is to go off in there, somebody has to bring
            del g.system("structures").crystals[c]
            g.level.bodies.pop(c, None)
        for c in sorted(room & g.rigs.keys()):
            del g.rigs[c]
        busy = g._busy() | {*g.steps, *g._gates}
        for c in sorted((c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if c in room and c not in busy and g.level.walkable(*c)), key=lambda c: (-self._far(g, spot(g.player), c), c))[:self.many(a) - 1]:
            self._one(g, a, c)
        if c := self._inside(g, a):
            self._one(g, a, c)

    def _one(self, g, a, c):
        o = Actor(x=c[0], y=c[1], glyph=a.glyph, name=f"a small {getattr(a, 'kind', '') or 'one'}", hp=1, max_hp=1, atk=1, source=a.source, faction=a.faction)
        g._arm(o, 1)
        o.hp = o.max_hp = LIFE
        o.atk, o.shape, o.awake, o.lord, o.small, o.guarded = max(2, a.atk // 2), "jab", a.awake, a, True, True
        e = next((e for e in a.kinds if all(q.score[0][1] != e for q in a.court)), a.kinds[0])      # each its own colour: two alike would go off with each other as they fall
        o.danger, o.score, o._home, o.speed = 5, [("jab", e)], getattr(a, "_home", spot(a)), 0        # as dark as it gets, so nothing arms it anew
        g.actors.append(o)
        a.court.append(o)

    @staticmethod
    def _far(g, a, b) -> int:
        return sum(d * d for d in g.off(a, b))

    @staticmethod
    def _by(g, a, c) -> bool:
        return max(map(abs, g.off(spot(a), c))) == 1

    def beside(self, g, a) -> list:
        """Who stands by it, and who stood there till this turn's blows and blasts."""
        return [o for o in a.court if self._by(g, a, spot(o)) and (o.hp <= 0 or any(o is q for q in g.actors))]

    # ---------------------------------------------------------------- nothing that hits it counts
    def takes(self, g, a, n, how, wait):
        return 0 if a.allegiance == "monster" and (self._will(g, a, wait) if wait else self.beside(g, a)) else n

    def _will(self, g, a, wait) -> bool:
        """Will one of them be there after their next move, if it stays where it is?"""
        now = (g.ahead() or [{}])[0]
        them = [o for o in a.court if o.hp > g.takes(o, now.get(spot(o), (0,))[0]) and any(o is q for q in g.actors)]
        own = self._own(g, a, wait) if them else ()
        return any(self._by(g, a, spot(o)) if getattr(o, "_staggered", 0) or self._keeps(g, a, o) and self._far(g, spot(a), spot(o)) > 8 else self._by(g, a, self._next(g, a, o, own)) for o in them)

    def _own(self, g, a, wait, every=False) -> set:
        """The squares on which its own marks go off at the end of the turn after they have moved, with all that runs on or splashes from there, and
        what it is about to lay. `every`: anybody's."""
        was, left, out = (g.marks, getattr(g, "inked", None)), a.commit - 1, set()
        try:
            g.marks = {c: m for c, m in g.marks.items() if every or g.signed.get(c) is a}
            if a.wind and left == 1 < len(a.score) and not getattr(a, "tying", False) and getattr(a, "_staggered", 0) < 1:
                g.marks = g._inked(a, a.score[-1], wait + 1) or g.marks
            ahead = g.ahead()
            out = {c for c, gone in (ahead[wait] if wait < len(ahead) else {}).items() if gone[0]}
        finally:
            g.marks, g.inked = was
        if getattr(a, "flap", 1) == 0:             # a Wisp about to open its wings
            out.update(g.trade(a).out(g, a))
        return out

    # ---------------------------------------------------------------- where they go
    def _keeps(self, g, a, o) -> bool:
        """The last to come in stays by the door until the next one does. Asked before the fallen are counted off, so it sets out a turn after."""
        return bool(self.at(g, a).get("mat")) and len(a.court) >= self.many(a) and o is a.court[-1]

    def _home(self, g, a, o, bad) -> tuple:
        """And back to it, if it was sent off, or had to step aside."""
        far = g._reach(self.at(g, a)["mat"])
        near = [c for c, (n, _) in self._walk(g, a, o).items() if n <= RUN and c in far and c not in bad]
        return min(near, key=lambda c: (max(far[c], 1), c != spot(o), far[c], c), default=spot(o))

    def _walk(self, g, a, o) -> dict:
        """{square: (steps, from where)} for this one, until it has seen every side of the one it belongs to."""
        full = {spot(q) for q in g.actors if q is not o} | {spot(g.player), *g.steps, *g._gates} | (g._town_tiles if spot(o) not in g._town_tiles else set())
        far, q, end = {spot(o): (0, None)}, deque([spot(o)]), None
        while q:
            c = q.popleft()
            if end is not None and far[c][0] >= end:
                break
            if end is None and self._by(g, a, c):
                end = max(far[c][0], RUN) + 1
            for i, j in CLOCK:
                n = g.lap((c[0] + i, c[1] + j))
                if n not in far and n not in full and g.level.walkable(*n):
                    far[n] = far[c][0] + 1, c
                    q.append(n)
        return far

    def _next(self, g, a, o, own, due=()) -> tuple:
        """Where this one stands after its next move: beside it, on the far side from you, where nothing goes off if there is such a square. It never stays on one
        that its own marks set off. For anybody else's it does not leave its side, but it does not run into them either."""
        me, far = spot(g.player), self._walk(g, a, o)
        near = [c for c, (n, _) in far.items() if n <= RUN and c not in own]
        if good := [c for c in near if self._by(g, a, c)]:
            return min(good, key=lambda c: (c in due, -self._far(g, me, c), far[c][0], c)) if a.awake or not self._by(g, a, spot(o)) else spot(o)
        if goal := min((c for c in far if self._by(g, a, c) and far[c][0] > RUN), key=lambda c: (far[c][0], -self._far(g, me, c), c), default=None):
            while far[goal][0] > RUN:
                goal = far[goal][1]
            if goal not in own and goal not in due:
                return goal
        return min(near, key=lambda c: (c in due, self._far(g, spot(a), c), c), default=spot(o))

    def world(self, g, a):
        at, me = self.at(g, a), spot(g.player)
        if (w := g.struck_way) and g.lap((me[0] + w[0], me[1] + w[1])) == spot(a) and self.beside(g, a):
            self._seen(g, a)
        for c in {spot(o) for o in a.court if o.hp <= 0} - g.system("structures").crystals.keys():      # nothing is left of one once the turn is over
            g.system("decay").corpses.pop(c, None)
            getattr(g.level, "bodies", {}).pop(c, None)
        was, stays, a.court = len(a.court), [o for o in a.court if self._keeps(g, a, o)], [o for o in a.court if o.hp > 0]
        if not at.get("mat"):                      # it has followed you into another world, and they have not
            return
        if at["last"] and max(map(abs, g.off(at["last"], spot(a)))) > 3:
            at["came"] = spot(a)                   # through a door: they come out of it after it
        at["last"] = spot(a)
        a.court = [o for o in a.court if any(o is q for q in g.actors)]
        if len(a.court) < was and not a.awake:
            g._rouse(a)
        own, due = self._own(g, a, 0), self._own(g, a, 0, True) | self._known(g)
        for o in a.court:
            o.awake = a.awake
            astray = o.wind or a.awake and g.prey(o) not in (me, (-99, -99))       # something else has its eye, and it goes about that like anybody
            o.speed = int(bool(astray or getattr(o, "_staggered", 0)))
            if not o.speed:
                o.open = 0
                to = self._home(g, a, o, own | due) if o in stays else self._next(g, a, o, own, due)
                if to == spot(o) and o not in stays and not self._by(g, a, to) and at["came"] and not any(self._by(g, a, c) for c in self._walk(g, a, o)) and self._free(g, at["came"]):
                    to = at["came"]
                o.x, o.y = to
        if a.awake and self.beside(g, a) and not getattr(a, "down", 0):
            a.hp = min(a.max_hp, a.hp + TENDS)
        if len(a.court) == was < self.many(a) and (a.court or not a.awake) and me != at["mat"]:
            if c := self._inside(g, a):
                self._one(g, a, c)

    def _inside(self, g, a):
        x, y = self.at(g, a)["mat"]
        return next((c for i, j in ((0, 0), *CLOCK) for c in [(x + i, y + j)] if self._free(g, c)), None)

    @staticmethod
    def _known(g) -> set:
        """The corners of its floor that keep what goes off by them (web/toys/corners.py): they live here, and step round those."""
        return {c for c in g.level.__dict__.get("toys", {}).get("corners", ()) if isinstance(c, tuple)}

    @staticmethod
    def _free(g, c) -> bool:
        return c not in g.steps and c not in g._gates and g.actor_at(*c) is None and c != spot(g.player) and g.level.walkable(*c)

    # ---------------------------------------------------------------- what there is to know
    def _seen(self, g, a):
        from web.relight import tag
        from web.toys.heavy import know
        if spot(a) in g._eyes:
            know(g, a)
            g.fx.append(dict(t="court", at=[a.x, a.y], by=[[*spot(o)] for o in self.beside(g, a)], b=tag(a)))

    def blown(self, g, a, gone):
        if gone.get(spot(a), (0,))[0] and self.beside(g, a):
            self._seen(g, a)

    def says(self, g, a):
        at, n = self.at(g, a), len(self.beside(g, a))
        if n:
            return f"{n} beside it now: a hit does 0."
        off = [w[c][0] for o in a.court if any(o is q for q in g.actors) for w in [self._walk(g, a, o)] for c in [min((c for c in w if self._by(g, a, c)), key=lambda c: (w[c][0], c), default=None)] if c]
        return "Nobody beside it now: a hit counts." + (f" The next is {min(off)} step{'s' * (min(off) > 1)} off." if off else " They are not with it here." if not at.get("mat")
                                                        else "" if a.court and spot(g.player) != at["mat"] else " You stand in its door, and nobody gets in." if a.court else " None is left, and none will come.")

    def outside(self, g, a):
        c, room = g.level.toys["heavy"]["doors"][a.source], set(g._room(a.source))
        to = min([p for p, t in g.steps.items() if t in room] or room, key=lambda r: (self._far(g, c, r), r))
        return dict(to=[(d > 0) - (d < 0) for d in g.off(c, to)])

    def shows(self, g, a):
        from web.relight import tag
        mat = self.at(g, a).get("mat")
        return dict(by=[tag(o) for o in self.beside(g, a) if o.hp > 0], own=[tag(o) for o in a.court], keeps=[tag(o) for o in a.court if self._keeps(g, a, o)], mat=[*mat] if mat else None)
