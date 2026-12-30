"""Even. As a turn ends it loses what the others near it have lost in it, and nothing else hurts it.

Who they are, who did it and whose fault it was does not matter: one of its own, the friend it called, one of yours, somebody it cannot stand, a hen, you. So a blow on it does
nothing, and a blow on whoever stands beside it lands on both. Whoever is careful and alone with it loses nothing, and so nor does it.
"""
from __future__ import annotations

from web.heavy import Burden

NEAR = 5                                           # how far off somebody may be and still count
CAREFUL = {"lonely", "shy", "curious"}             # these are won over by stepping aside in the right place, or by whatever goes off (web/toys/allies.py)


class Scale(Burden):
    name, word = "scale", "Even"
    rule = f"As a turn ends it loses as much life as the others within {NEAR} squares of it have lost in that turn. Nothing else hurts it."
    sign = "A notched stick lies here, split down its length. Both halves have the same notches."

    def fits(self, g, a, room) -> bool:
        """Not one that careful play would win over without meaning to."""
        return getattr(a, "temper", "") not in CAREFUL

    # ---------------------------------------------------------------- the others
    @staticmethod
    def near(g, a, o) -> bool:
        return max(map(abs, g.off((a.x, a.y), (o.x, o.y)))) <= NEAR

    def lost(self, g, a) -> list:
        """What they have lost since the last turn ended: [(who, how much)]. One that has fallen counts where it fell."""
        at = self.at(g, a)
        return [(o, n) for o, had in (at.get("had", ()) if at.get("turn", g.turn) >= g.turn - 1 else ()) if (n := had - max(0, o.hp)) > 0 and self.near(g, a, o)]

    def coming(self, g, a) -> list:
        """And what they will have lost when this one ends, if everybody stays where he is."""
        now, lost, out = (g.ahead() or [{}])[0], {id(o): n for o, n in self.lost(g, a)}, []
        for o in (g.player, *g.actors):
            n = 0 if o is a or o.hp < 1 or not self.near(g, a, o) else now.get((o.x, o.y), (0,))[0]
            if n and o is g.player:
                n = min(o.hp, g.felt(n))
            elif n:
                n = g.feels(o, n)
            if n := n + lost.get(id(o), 0):
                out.append((o, n))
        return out

    def takes(self, g, a, n, how, wait) -> int:
        return n if a.allegiance != "monster" else 0

    # ---------------------------------------------------------------- turn by turn
    def world(self, g, a):
        from web.relight import tag              # it is what loads this file
        from web.toys.heavy import know
        at, lost, it = self.at(g, a), self.lost(g, a), tag(a)
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx
        vain = any(f["t"] == "hit" and f["b"] == it and not f["n"] for f in new) and (not (t := g.trade(a)) or t.takes(g, a, 1, "blow", 0))
        n = self.owes(g, a, lost)
        if n > 0:
            g.fx += [dict(t="even", b=it, at=[o.x, o.y], to=[a.x, a.y], n=m) for o, m in lost]
            self._pay(g, a, n)
        if (n > 0 or vain) and (a.x, a.y) in g._eyes:
            know(g, a)
        at.update(turn=g.turn, fx=g.fx, n=len(g.fx), own=a.hp, had=[(o, o.hp) for o in (g.player, *g.actors) if o is not a and o.hp > 0])

    def owes(self, g, a, lost) -> int:
        """What it will lose for this. One that is as hurt as it is may have cost it some of that already (web/toys/fates.py)."""
        n = sum(n for _, n in lost)
        return min(a.hp, max(0, n - max(0, self.at(g, a).get("own", a.hp) - a.hp))) if n else 0

    @staticmethod
    def _pay(g, a, n):
        """It does not matter what it is doing, or whether anything could touch it just now."""
        from web.relight import tag
        from web.toys import TOYS
        a.hp -= n
        g.fx.append(dict(t="hit", a=0, b=tag(a), at=[a.x, a.y], n=n))
        g._rouse(a)
        for toy in TOYS:
            toy.hurt(g, a, n, "blast")
        if a.hp <= 0 and a in g.actors:
            g._fell(a)

    # ---------------------------------------------------------------- what the page is told
    @staticmethod
    def _told(g, who) -> bool:
        """Do you know when all of this goes off? A part of the sum would be a wrong one."""
        from web.relight import BODY
        return all(BODY.whole(g, (o.x, o.y))[0] for o, _ in who)

    def says(self, g, a) -> str:
        if not (who := self.coming(g, a)):
            return "Nobody near it is losing any now."
        if not self._told(g, who):
            return "You cannot tell from here what this turn does near it."
        name = lambda o: "you" if o is g.player else o.name.split(" of ")[0]
        return f"As this turn stands, {' and '.join(f'{name(o)} {n}' for o, n in who)}: it loses {self.owes(g, a, who)}."

    def tells(self, g, a, wounds) -> str:
        return f", and {a.name.split(' of ')[0]} loses as much if that ends within {NEAR} squares of it" if (a.x, a.y) in g._eyes and any(o is not a and n and self.near(g, a, o) for o, n in wounds) else ""

    def shows(self, g, a) -> dict:
        who = self.coming(g, a)
        told = self._told(g, who)
        due = {id(o): n * told for o, n in who}
        return dict(near=[[o.x, o.y, due.get(id(o), 0), o is g.player] for o in (g.player, *g.actors) if o is not a and o.hp > 0 and self.near(g, a, o) and (o is g.player or (o.x, o.y) in g._eyes)],
                    due=self.owes(g, a, who) * told)

