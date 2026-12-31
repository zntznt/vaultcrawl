"""Hurt alike, one fate.

Creatures that are awake and have lost the same amount of life are joined: what one feels, the others lose too, whatever they are doing.
So they stay alike until something gives one of them life back. Nothing is kept: the numbers are the thread. It was "the same life left"
first, and in whole runs that never happened by itself, for each kind starts from a number of its own. What is lost starts from
nothing for everybody, you as well. Nobody is joined by being whole.
It holds for yours as for theirs. With you it goes one way: what you feel, whoever is as hurt as you loses too, but nothing done to
them comes back to you, because every wound of yours must be one you saw on your own square.
"""
from __future__ import annotations

from web.toys import Toy


def tag(a) -> int:
    from web.relight import tag            # it is what loads this file
    return tag(a)


def up(g) -> list:
    return [a for a in g.actors if a.hp > 0 and getattr(a, "awake", False)]


def lost(a) -> int:
    return a.max_hp - a.hp


def alike(who, n) -> list:
    """Those of [(creature, what it has lost)] that have lost this much, and it has to be something."""
    return [a for a, m in who if m == n > 0]


def after(g, wounds) -> list:
    """[(creature, what it has lost)] when these wounds, [(creature, how much it feels)], have been dealt one after the other."""
    who = up(g)
    for a, _ in wounds:                            # a blow wakes it
        who += [a] * (not any(a is o for o in who))
    who = [(a, lost(a)) for a in who]
    for a, n in wounds:
        had = next(m for o, m in who if o is a)
        if (n := min(n, a.max_hp - had)) > 0:
            hit = [a, *alike(who, had)]
            who = [(o, min(o.max_hp, m + n) if any(o is h for h in hit) else m) for o, m in who]
    return who


def names(g, who, one=None) -> str:
    """What to call them, beside `one` that has just been named."""
    short = lambda a: "you" if a is g.player else a.name.split(" of ")[0]
    return " and ".join(dict.fromkeys(short(a).replace("the ", "the other ", 1) if one and short(a) == short(one) else short(a) for a in who))


class Fates(Toy):
    name = "fates"

    def yours(self, g) -> list:
        """Whoever is as hurt as you."""
        return alike([(a, lost(a)) for a in up(g)], lost(g.player))

    # ---------------------------------------------------------------- what one feels
    def hurt(self, g, a, n, how):
        self.lose(g, a, alike([(b, lost(b)) for b in up(g) if b is not a], lost(a) - n), min(n, a.hp + n))

    def lose(self, g, a, who, n):
        from web.toys import TOYS
        for b in who:
            b.hp = max(0, b.hp - n)
            g.fx.append(dict(t="fate", a=tag(a), b=tag(b), at=[a.x, a.y], to=[b.x, b.y], n=n))
        for b in who:
            for t in TOYS:
                if t is not self:
                    t.hurt(g, b, n, "blast")
            if b.hp <= 0 and b in g.actors:
                g._fell(b)

    def blown(self, g, gone):
        self.at(g).update(you=self.yours(g), n=len(g.fx))      # as the page showed it when the ground went off

    def turn(self, g):
        at, me = self.at(g), tag(g.player)
        who, n = at.pop("you", ()), sum(f["n"] for f in g.fx[at.pop("n", len(g.fx)):] if f["t"] == "hit" and f["b"] == me)
        if n and g.alive:
            self.lose(g, g.player, [a for a in who if a in g.actors and a.hp > 0], n)

    # ---------------------------------------------------------------- what the page is told
    def tells(self, g, wounds) -> str:
        """Who else these wounds would cost life, and whom they would leave as hurt as somebody else."""
        who, direct, one, out = after(g, wounds), [a for a, _ in wounds], wounds[0][0], ""
        for a, m in who:
            if m > lost(a) and not any(a is d for d in direct):
                out += f", and {names(g, [a], one)} " + (f"loses {m - lost(a)}" if m < a.max_hp else "goes with it")
        if any(m - lost(a) > sum(n for o, n in wounds if o is a) for a, m in who if any(a is d for d in direct)):
            out += ", and each loses the other's as well"
        for a in direct:
            m = next(m for o, m in who if o is a)
            new = [o for o in alike([*who, (g.player, lost(g.player))], m) if o is not a and lost(o) != lost(a)] if lost(a) < m < a.max_hp else ()
            if new:
                return out + f", then as hurt as {names(g, new, a)}"
        return out

    def strike(self, g) -> list:
        """The page is silent about scrap while somebody is beside you. Not when it would leave two hurt alike."""
        from web.serve import DIRS
        p = g.player
        if not any((a := g.actor_at(p.x + i, p.y + j)) is not None and g.hostile(p, a) for i, j in DIRS.values()):
            return []
        for k, d in DIRS.items():
            if (w := g.flung(*d)) and w["kind"] == "foe" and w["gain"] and "as hurt as" in (more := self.tells(g, [(w["foe"], w["gain"])])):
                return [["z " + k, "toss", k, f"Throw scrap at {names(g, [w['foe']])} for {w['gain']}{more}", False]]
        return []

    def show(self, g, known):
        """Who is joined to whom, by what they have lost, and what all of them lose this turn if nobody moves: [lost, who, does it
        go for your wounds, how much each of them loses, and does it go for each other's]. What a creature runs into is not in it."""
        from web.relight import BODY
        p, who, now = g.player, [(a, lost(a)) for a in up(g)], (g.ahead() or [{}])[0]
        if not g.alive or not who:
            return None
        due = lambda a: now.get((a.x, a.y), (0,))[0]
        end, yours, out = after(g, [(a, g.takes(a, due(a))) for a in sorted(up(g), key=lambda a: (a.x, a.y)) if due(a)]), self.yours(g), []
        me, tell = g.felt(due(p)), all(BODY.whole(g, (a.x, a.y))[0] for a in up(g) if due(a))      # all of them, or not a word: a part of the sum would be a wrong one
        for n in sorted({m for _, m in who}):
            on, each = n == lost(p) and bool(yours), alike(who, n)
            seen = [a for a in each if (a.x, a.y) in known]
            if seen and len(seen) + on > 1:
                out.append([n, [tag(a) for a in seen], on, [min(next(m for o, m in end if o is a) - n + me * on, a.hp) * tell for a in seen], len(each) > 1])
        return dict(on=out) if out else None


TOYS = (Fates,)
