"""Starving. Its hide is all hunger: nothing hurts it from outside. What can hurt it is what it has eaten, and it cannot leave anything alone.

One thing a turn it eats what lies loaded near it, crystal or body, whoever put it there. Each makes it half as much stronger as it would do on a square,
and lies in there as loaded as it lay on the ground. So its belly is a square like any other, power times different kinds, and light leaves the rest
behind for a second time. Whatever hits it that is not your hand sets all of that off. One thing alone does next to nothing. Three kinds fell it.

What would undo something in its belly it will not touch: fire keeps it off water, and acid off light. It strikes with what it ate last.
And it does not spoil its food: where its attack would set off something it wants, it goes and gets that first.
By the time you come it has eaten its own room bare but for two things. Two alone never fell it: the rest has to come from you.
"""
from __future__ import annotations

from itertools import takewhile

from web.heavy import Burden
from web.marks import ELEMENTS, LIGHT, Law, beside, on, pair, step

NEAR = 3                              # how far away something may lie for it to eat it, if it sees it
SMELL = 7                             # how many steps it goes for something, if that lies nearer than you
LEFT = 2                              # so much of what lay in its room is still there when you come
SHELLS = 3                            # by its door, before it has eaten anything you know of; one more for each meal, and never more than twice as many


def gap(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def listed(names) -> str:
    names = list(names)
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


class Hunger(Burden):
    name, word = "hunger", "Starving"
    rule = f"It eats whatever lies loaded within {NEAR} squares of it and grows by it, and nothing hurts it but what is in its belly, set off by anything that hits it except your own hand."
    sign = "Shells of crystals lie by this door, sucked dry."

    def fits(self, g, a, room):
        return any(c in g.loads for c in room)      # a larder, or nobody would see it eat

    def arm(self, g, a):
        a.belly, a.meals, a.fresh = [], 0, None     # belly: [(element, power)], in the order it went in

    def place(self, g, a, room):
        a.temper = ""                         # it has no mind for anybody: there is no winning it over (web/toys/allies.py) by standing about
        far = g._reach((a.x, a.y))
        for c in sorted((c for c in self.food(g, a) if c in room), key=lambda c: (far.get(c, 99), c))[:-LEFT]:
            self._gone(g, c)

    # ---------------------------------------------------------------- the belly
    @staticmethod
    def worth(g, a) -> int:
        """What goes off in there if something hits it now, by the arithmetic of the ground."""
        if not a.belly:
            return 0
        v = tuple(sum(p for e, p in a.belly if e == k) for k in range(6))
        return step({(0, 0): (v, 1, 99)}, set(), Law(*on(g.law, (a.x, a.y))[:4]))[2][0, 0][0]

    @staticmethod
    def up(a) -> bool:
        """A Revenant that lies there is a body like any other, and one of yours is no keeper any more."""
        return a.allegiance == "monster" and not getattr(a, "down", 0) and not getattr(a, "broken", False)

    def takes(self, g, a, n, how, wait) -> int:
        return n if not self.up(a) else 0 if how == "blow" else self.worth(g, a)

    def hurt(self, g, a, n, how):
        from web.relight import tag           # it is what loads this file
        if not a.belly or not self.up(a) or any(f["b"] == tag(a) != f["a"] for f in takewhile(lambda f: f["t"] == "fate", reversed(g.fx))):
            return                            # that last: it lost this for somebody as hurt as it is (web/toys/fates.py), and nothing has hit it
        was = a.belly
        a.belly = [(e, p) for e, p in was if e != LIGHT] if any(e == LIGHT for e, _ in was) else []
        g.fx.append(dict(t="belly", b=tag(a), at=[a.x, a.y], n=n, what=[e for e, _ in was], left=len(a.belly)))

    # ---------------------------------------------------------------- what it goes for
    @staticmethod
    def food(g, a) -> dict:
        """Everything loaded, but what would undo what is in it, and what belongs to a sealed court: that is its lock."""
        from web.toys import TOYS
        shut = {c.xy(t) for toy in TOYS if hasattr(toy, "courts") for c in toy.courts(g) for t in c.floor}
        no = {pair(e) for e, _ in a.belly}
        return {c: e for c, e in g.loads.items() if e not in no and c not in shut and c != getattr(a, "lies", None)}

    def next(self, g, a):
        """The square of what it eats at the end of this turn, as things lie now. It does not eat while its own square is marked."""
        here = a.x, a.y
        if not a.awake or not self.up(a) or here in g.marks:
            return None
        return min((c for c in self.food(g, a) if gap(c, here) <= NEAR and g._sees(here, c)), key=lambda c: (gap(c, here), abs(c[0] - a.x) + abs(c[1] - a.y), c), default=None)

    def after(self, g, a) -> tuple:
        """(what it goes for in place of you, does that keep it from striking). First what it would set off if it struck at you from here, then what lies nearer than you."""
        here, food, you = (a.x, a.y), self.food(g, a), g.prey(a)
        full = {c for w, _ in a.score for c in g._drawn(a, w)}
        spoils = [c for c in food if any(t in full for t in (c, *beside(c)))]
        near = [c for c in food if gap(here, c) <= SMELL and gap(here, c) < gap(here, you)]
        far = g._reach(here) if spoils or near else {}
        for some, most in ((spoils, 99), (near, SMELL)):
            if c := min((c for c in some if far.get(c, 100) <= most and c not in g._town_tiles), key=lambda c: (far[c], c), default=None):
                return c, some is spoils
        return None, False

    def leads(self, g, a) -> bool:
        """It keeps to its trade on the way: an Echo that is copying you goes where you went, and nowhere else."""
        c, keeps = self.after(g, a)
        if not c:
            return False
        if (t := g.trade(a)) and t.plan(g, a):
            return True
        return keeps if getattr(a, "copying", False) else gap(c, (a.x, a.y)) < 2 or g._walk(a, c)

    def world(self, g, a):
        me, way = (g.player.x, g.player.y), g.struck_way
        if way and self.up(a) and g.lap((me[0] + way[0], me[1] + way[1])) == (a.x, a.y):
            self._known(g, a)                 # you struck it, and nothing came of that
        if a.fresh is not None and not a.wind:
            a.kinds = [a.fresh, *(e for e in a.kinds if e != a.fresh)][:3]
            a.score, a.dealt, a.fresh = [*zip([w for w, _ in a.score], a.kinds)], None, None
        if (c := self.next(g, a)) and not g.knotted():      # it may be your one way out
            self._eat(g, a, c)

    def _eat(self, g, a, c):
        from web.relight import tag
        e, n = g.loads[c], g.force()
        self._gone(g, c)
        a.belly, a.fresh, a.meals, more = [*a.belly, (e, n)], e, a.meals + 1, self.grows(g)
        a.max_hp, a.hp, a.atk = a.max_hp + more, a.hp + more, a.atk + 1
        g.fx.append(dict(t="eats", b=tag(a), at=[*c], to=[a.x, a.y], what=e, n=more))
        if (a.x, a.y) in g._eyes:
            self._known(g, a)

    @staticmethod
    def _gone(g, c):
        for lies in (g.system("structures").crystals, g.system("decay").corpses, getattr(g.level, "bodies", {})):
            lies.pop(c, None)

    @staticmethod
    def grows(g) -> int:
        return (g.force() + 1) // 2

    @staticmethod
    def _known(g, a):
        from web.toys.heavy import know
        know(g, a)

    # ---------------------------------------------------------------- what the page is told
    def says(self, g, a) -> str:
        if not self.up(a):
            return ""
        out = [f"In its belly: {listed(ELEMENTS[e] for e, _ in a.belly)}. Whatever hits it now does {self.worth(g, a)}." if a.belly else "Its belly is empty: nothing hurts it now."]
        if c := self.next(g, a):
            out.append(f"Next it eats the {ELEMENTS[g.loads[c]]}, and has {self.grows(g)} more life.")
        elif a.awake and not a.wind and a.open < 1 and (go := self.after(g, a))[0]:
            out.append(f"It is after the {ELEMENTS[g.loads[go[0]]]}" + (", and does not strike where that lies." if go[1] else ", which lies nearer than you."))
        if no := sorted({e for c, e in g.loads.items() if c in g._eyes and any(e == pair(k) for k, _ in a.belly)}):
            out.append(f"It will not touch {listed(ELEMENTS[e] for e in no)} now.")
        return " ".join(out)

    def shows(self, g, a) -> dict:
        eats = self.next(g, a)
        goes = eats or a.awake and self.up(a) and not a.wind and a.open < 1 and self.after(g, a)[0]
        return dict(belly=[e for e, _ in a.belly], worth=self.worth(g, a), meals=a.meals, goes=[*goes] if goes and goes in g._eyes else None, eats=bool(eats))

    def outside(self, g, a) -> dict:
        return dict(shells=min(2 * SHELLS, SHELLS + a.meals))
