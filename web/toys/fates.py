"""The same life, the same fate.

Creatures that are awake and have the same life left are joined, as soon as one of them has been hurt: what one feels, the others lose too,
whatever they are doing. So they stay alike until something gives one of them life back. Nothing is kept: the numbers are the thread.
It holds for yours as for theirs. With you it goes one way: what you feel, whoever has your life loses as well, but nothing done to
them comes back to you, because every wound of yours must be one you saw on your own square.
"""
from __future__ import annotations

from web.toys import Toy


def tag(a) -> int:
    from web.relight import tag            # it is what loads this file
    return tag(a)


def up(g) -> list:
    return [a for a in g.actors if a.hp > 0 and getattr(a, "awake", False)]


def alike(who, life) -> list:
    """Those of [(creature, its life)] that have this much and are joined by it. All of them whole is no thread yet: that would be free."""
    out = [a for a, n in who if n == life]
    return out if any(life < a.max_hp for a in out) else []


def after(g, wounds) -> list:
    """[(creature, its life)] when these wounds, [(creature, how much it feels)], have been dealt one after the other."""
    who = up(g)
    who = [(a, a.hp) for a in (*who, *(a for i, (a, _) in enumerate(wounds) if not any(a is o for o in (*who, *(w[0] for w in wounds[:i])))))]
    for a, n in wounds:
        life = next(m for o, m in who if o is a)
        if life > 0 and n > 0:
            hit = [a, *alike(who, life)]
            who = [(o, m - n if any(o is h for h in hit) else m) for o, m in who]
    return who


def names(g, who, one=None) -> str:
    """What to call them, beside `one` that has just been named."""
    short = lambda a: "you" if a is g.player else a.name.split(" of ")[0]
    return " and ".join(dict.fromkeys(short(a).replace("the ", "the other ", 1) if one and short(a) == short(one) else short(a) for a in who))


class Fates(Toy):
    name = "fates"

    def yours(self, g) -> list:
        """Whoever has as much life left as you."""
        p = g.player
        return [a for a in alike([(p, p.hp), *((a, a.hp) for a in up(g))], p.hp) if a is not p]

    # ---------------------------------------------------------------- what one feels
    def hurt(self, g, a, n, how):
        if a is not g.player:
            self.lose(g, a, [b for b in alike([(a, a.hp + n), *((b, b.hp) for b in up(g) if b is not a)], a.hp + n) if b is not a], n)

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
        """Who else these wounds would cost life, and whose number they would bring somebody to."""
        who, direct, one, out = after(g, wounds), [a for a, _ in wounds], wounds[0][0], ""
        for a, m in who:
            if m < a.hp and not any(a is d for d in direct):
                out += f", and {names(g, [a], one)} " + (f"loses {a.hp - m}" if m > 0 else "goes with it")
        if any(a.hp - m > sum(n for o, n in wounds if o is a) for a, m in who if any(a is d for d in direct)):
            out += ", and each loses the other's as well"
        for a in direct:
            m = next(m for o, m in who if o is a)
            new = [o for o in alike([*who, (g.player, g.player.hp)], m) if o is not a and o.hp != a.hp] if 0 < m < a.hp else ()
            if new:
                return out + f", down to {m} like {names(g, new, a)}"
        return out

    def strike(self, g) -> list:
        """The page is silent about scrap while somebody is beside you. Not when it would bring two to the same life."""
        from web.serve import DIRS
        p = g.player
        if len(up(g)) < 2 or not any((a := g.actor_at(p.x + i, p.y + j)) is not None and g.hostile(p, a) for i, j in DIRS.values()):
            return []
        for k, d in DIRS.items():
            if (w := g.flung(*d)) and w["kind"] == "foe" and w["gain"]:
                a, n = w["foe"], w["gain"]
                if any(o is not a and o.hp != a.hp for o in alike(after(g, [(a, n)]), a.hp - n)):
                    return [["z " + k, "toss", k, f"Throw scrap at {names(g, [a])} for {n}" + self.tells(g, [(a, n)]), False]]
        return []

    def show(self, g, known):
        """Who is joined to whom, by the life they have, and what all of them lose this turn if nobody moves: [life, who, does it
        go for your wounds, how much, and for each other's]."""
        p, who, now = g.player, [(a, a.hp) for a in up(g)], (g.ahead() or [{}])[0]
        if not who:
            return None
        due = lambda a: now.get((a.x, a.y), (0,))[0]
        end, yours, out = after(g, [(a, g.takes(a, due(a))) for a in sorted(up(g), key=lambda a: (a.x, a.y)) if due(a)]), self.yours(g), []
        me = max(1, n - g.boons["mech"]) if (n := g.born(due(p))) and not g.standins else 0
        for life in sorted({a.hp for a, _ in who}):
            on, each = life == p.hp and bool(yours), alike(who, life)
            all_ = [a for a in (yours if on else each) if (a.x, a.y) in known]
            if len(all_) + on > 1:
                out.append([life, [tag(a) for a in all_], on, min(life, life - next(m for a, m in end if a is all_[0]) + me * on), len(each) > 1])
        return dict(on=out, many=len(who) > 1) if out or len(who) > 1 else None


TOYS = (Fates,)
