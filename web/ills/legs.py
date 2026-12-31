"""What can become of your legs, besides the one in web/toys/body.py.

    Dog-Eared            a step straight on adds nothing to your run and takes nothing from it; a step any other way counts for two
    Crumbling            every tenth step costs a life; and you leave ash, where no nose follows and a creature marks with half its power
    Frozen to the Spot   the first step of a run costs a life while anybody is after you; and standing still, nothing moves you

What moves you against your will asks `Relit.firm`: a push onto a corner, a keeper that throws you out, water, light, the wind, and whoever runs into you. A slide over
ice, a door, a pull or a machine you worked is your own step.
"""
from __future__ import annotations

from web.ills import Ill
from web.marks import ACID, FIRE, ICE, WATER

TWO, FAR = 2, 5                       # what a corner counts for, and how much of a run a blow needs to press the fold flat. Nothing flies further than four: so it is yours to choose
TENTH, TOLD = 10, 3                   # which step costs a life, and how many are counted out before it
ASH = 11                              # turns ash lies: as long as a scent does


class DogEared(Ill):
    key, part, name, by = "dogeared", "legs", "Dog-Eared", (ACID,)
    takes = "A step the same way as your last one adds nothing to your run."
    gives = "A step any other way counts for two."
    ends = f"a blow with a run of {FAR} or more behind it"
    tracks = False

    def stride(self, g, way, n):
        return TWO if way is None or way != g.heading else 0

    def did(self, g, does):
        me, its = (g.player.x, g.player.y), self.its(g)
        if not g.run:
            its["folds"] = []
        if g.at and g.at != me and not g.phased and g.sense.way(g, g.at) != g.heading:
            its["folds"] = [*its.get("folds", ()), [*g.at, *me]][-2:]

    def struck(self, g, run):
        self.its(g)["flat"] = run >= FAR

    def settled(self, g):
        return "You ran so hard into that blow that the fold lies flat." if self.its(g).get("flat") else ""

    def show(self, g, known):
        p = g.player
        to = g.lap((p.x + g.heading[0], p.y + g.heading[1])) if g.heading else None
        return dict(run=g.run, folds=self.its(g).get("folds", []) if g.run else [], flat=[*to] if to in known and g.level.walkable(*to) and g.actor_at(*to) is None else None)


class Crumbling(Ill):
    key, part, name, by = "crumbling", "legs", "Crumbling", (FIRE,)
    takes = f"Every {TENTH}th step costs 1 life. Lit ground is easy on you."
    gives = "You leave ash: no nose follows you over it, and what a creature marks on it has half its power."
    ends = "standing in water, or a thread of the tailor's"

    @staticmethod
    def _lies(g) -> dict:
        from web.relight import BODY
        return BODY.at(g).setdefault("ash", {})

    def ash(self, g):
        lies = self._lies(g)
        return {c for c, until in lies.items() if until > g.turn} - g.wet() if lies else set()

    def over(self, g):
        self._lies(g).clear()

    def price(self, g, does):
        return int(does == "step" and self.its(g).get("n", 0) == TENTH - 1 and g.at not in g._town_tiles)

    def did(self, g, does):
        if g.at and g.at != (g.player.x, g.player.y) and not g.phased:
            self._lies(g)[g.at] = g.turn + ASH
            if does == "step" and g.at not in g._town_tiles:
                self.its(g)["n"] = (self.its(g).get("n", 0) + 1) % TENTH

    def thread(self, g):
        return "stitch round your crumbling edges"

    def settled(self, g):
        return "The water holds you together." if (g.player.x, g.player.y) in g.wet() else ""

    def show(self, g, known):
        lies, n = self._lies(g), TENTH - self.its(g).get("n", 0)
        return dict(left=n if n <= TOLD and (g.player.x, g.player.y) not in g._town_tiles else 0, ash=[[*c, lies[c] - g.turn] for c in sorted(self.ash(g)) if c in known])


class Frozen(Ill):
    key, part, name, by = "frozen", "legs", "Frozen to the Spot", (WATER, ICE)
    takes = "The first step of a run costs 1 life, while anybody is after you."
    gives = "Stand still, and nothing pushes, washes, draws or throws you. Whoever tries is open for 2 turns."
    ends = "fire on you: stand where some has just gone off"

    def price(self, g, does):
        return int(does == "step" and not g.run and not g.flesh.get("calm"))

    def firm(self, g):
        return True

    def settled(self, g):
        from web.relight import BODY
        has = BODY.fresh(g).get((g.player.x, g.player.y), (0,))[0]
        return "The fire thawed you out." if has >> FIRE & 1 or FIRE in g.flesh["on"] else ""

    def show(self, g, known):
        """Who would run into you if you stayed: [who, its square, what it does to itself]."""
        from web.relight import tag
        from web.toys import TOYS
        me = (g.player.x, g.player.y)
        into = [[tag(w["who"]), *w["to"], g.feels(w["who"], w["hurt"], wait=1)] for w in next(t for t in TOYS if t.name == "feet").coming(g) if w["stop"] == "wall" and w["at"] == me and w["turns"] < 2]
        return dict(into=into)


ILLS = (DogEared, Crumbling, Frozen)
