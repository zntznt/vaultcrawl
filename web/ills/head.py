"""What can become of your head, besides the one in web/toys/body.py. Each of these keeps something from you, and says so.

What is up to `NEAR` squares from you is always shown whole. What is hidden goes to the page as hidden, in the marks and in every preview of them, and
whatever else would give it away (a card, a pennant, a paw on the floor) asks `BODY.whole`. The numbers of your own deeds are always said.

    Lost Count     marks further off do not say when they go off. Resting takes nothing out of a light. Three blasts beside you, waited out unhurt, end it
    Stray Eye      you see half as far, and are seen from as far as ever. Set the eye down: you see from there as well, and can throw at what it sees, over
                   walls and round corners. Nothing sees you through it. Taking it with you into another world ends it
    Colourless     marks further off do not show their elements. What the ground leaves on you does not stick. A crystal held for five turns ends it
"""
from __future__ import annotations

from web.ills import UNSEEN, Ill
from web.marks import ACID, FIRE, ICE, LIGHT, WATER

NEAR = 3                              # as far as a mark is shown whole
COUNT = 3                             # blasts beside you until you can count again
SOAK = 5                              # turns with a crystal in your hand until you have your colours back


def far(g, c) -> bool:
    return max(map(abs, g.off((g.player.x, g.player.y), tuple(c)))) > NEAR


class LostCount(Ill):
    key, part, name, by = "lost", "head", "Lost Count", (FIRE, ICE)
    takes = f"Marks more than {NEAR} squares off do not say when they go off."
    gives = "Lit rooms lose count as well: a light that has any rest left in it does not run out."
    ends = "three blasts that go off beside you while you stand still, and do you no harm"

    def told(self, g, m):
        return [*m[:2], 0, *m[3:]] if far(g, m[:2]) else m

    def rest(self, g, n):
        return 0

    def felt(self, g, n, what):
        self.its(g)["hurt"] = n > 0

    def settled(self, g):
        """It takes your standing there: whoever would rather keep it steps past."""
        from web.relight import BODY
        from web.toys.body import FRESH
        its, me = self.its(g), (g.player.x, g.player.y)
        if not its.pop("hurt", False) and BODY.does(g) == "still" and any(n == FRESH and max(map(abs, g.off(me, c))) <= 1 for c, (_, n) in BODY.fresh(g).items()):
            its["n"] = its.get("n", 0) + 1
            g.fx.append(dict(t="body", what="count", n=its["n"]))
        return "One, two, three: you can count again." if its.get("n", 0) >= COUNT else ""

    def show(self, g, known):
        return dict(n=self.its(g).get("n", 0), of=COUNT)


class StrayEye(Ill):
    key, part, name, by = "stray", "head", "Stray Eye", (LIGHT,)
    takes = "You see half as far, and are seen from as far as ever."
    gives = "Set the eye down: you see from there as well, and can throw at what it sees, over walls and round corners. Step on it to have it back."
    ends = "taking the eye with you into another world"

    @staticmethod
    def here(g) -> list:
        return [g.land, g.current_z]

    @staticmethod
    def half(g) -> int:
        return max(2, (g.system("knowledge")._sight(g) + 1) // 2)

    def lies(self, g):
        """Where it lies on this ground, or None."""
        its = self.its(g)
        return tuple(its["at"]) if its.get("at") and its["land"] == self.here(g) else None

    def begins(self, g):
        self.its(g).update(at=None, land=None, was=self.here(g))
        g._look()

    def sees(self, g, seen, at):
        r, eye = self.half(g), self.lies(g)
        g.lent_sight = g.system("knowledge")._whole(g, *eye, r) if eye else set()
        return {c for c in seen if max(map(abs, g.off(at, c))) <= r} | g.lent_sight

    def aims(self, g, c, can):
        return can and c in g._eyes or c in g.__dict__.get("lent_sight", ())

    def free(self, g) -> bool:
        """Is it in your head, and could it lie here?"""
        me = g.player.x, g.player.y
        return not self.its(g).get("at") and me not in g.steps and me not in g._gates

    def offers(self, g, fight):
        watch = fight or any(a.allegiance == "monster" and (a.x, a.y) in g._eyes for a in g.actors)
        return [[["set"], f"Set your eye down here: you see {self.half(g)} squares from it as well, and can throw at what it sees", False]] if watch and self.free(g) else []

    def hand(self, arg):
        return "lay" if arg == ["set"] else ""

    def do(self, g, arg):
        if arg != ["set"] or not self.free(g):
            return g.log("There is nothing like that to do now.")
        me = g.player.x, g.player.y
        self.its(g).update(at=[*me], land=self.here(g))
        g.fx.append(dict(t="body", what="eye", at=[*me]))
        g.pass_turn()

    def entered(self, g, c):
        if self.lies(g) == tuple(c):
            self.its(g).update(at=None, land=None)
            g.fx.append(dict(t="body", what="eye", at=[*c], say="You have your eye back."))
            g._look()

    def settled(self, g):
        its, now = self.its(g), self.here(g)
        was, its["was"] = its.get("was", now), now
        return "It has looked at another world, and sits where it should." if not its.get("at") and was != now else ""

    def show(self, g, known):
        at = self.lies(g)
        return dict(at=[*at] if at else None, far=self.half(g), away=bool(self.its(g).get("at")) and not at)


class Colourless(Ill):
    key, part, name, by = "pale", "head", "Colourless", (WATER, ACID)
    takes = f"Marks more than {NEAR} squares off do not show their elements."
    gives = "No colour holds on you: what the ground leaves on you does not stick."
    ends = f"a crystal of any element, held for {SOAK} turns"

    def begins(self, g):
        g.flesh["on"].clear()

    def told(self, g, m):
        return [*m[:4], UNSEEN, m[5], False] if far(g, m[:2]) else m      # steam is fire and water

    def clings(self, g, e):
        return False

    def settled(self, g):
        its = self.its(g)
        its["n"] = its.get("n", 0) + 1 if g.held is not None else 0
        return "The colour of the crystal has soaked into you." if its["n"] >= SOAK else ""

    def show(self, g, known):
        return dict(n=self.its(g).get("n", 0), of=SOAK)


ILLS = (LostCount, StrayEye, Colourless)
