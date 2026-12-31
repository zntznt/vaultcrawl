"""Burnt twice, it shies. A creature hurt twice by one colour has had enough of it, and wears a scrap of it from the end of that turn on.

The next time that colour is about to go off under it, with the next turn, it steps aside: one straight step, onto a square where nothing goes off then, the
one furthest from you. That is its turn. What it was winding up goes out. Then the scrap is off, and it steps aside no more until it has slept.

So you choose. Right under it there is no quiet square one step away: it stays, and is hurt. At its edge there is, and it goes where you want it, if you stand
on the right side of it. Whatever it steps on or into is what it steps on or into.
It cannot while it stands open, has lost its turn, or its attack is over with this turn's marks. What goes off this very turn is too quick for it: a machine, or
a mark you have hurried. It never fears the colour it is at home in, for that does not hurt it, nor steps out of what is only its own.

Who never does, and why:
    Echo                it goes where you went, that is promised already
    Scribe              only its own words hurt it, and it would run from the one thing that beats it
    warden, small ones  the attack of the one fills the room and has nowhere to step to; the others do not look where they go
    most burdens        Tolling goes to meet its stroke. Listening is blind. Starving and Unlit are beaten by what goes off under them, and Plated by a second colour. Attended has
                        its people round it, who go by where it stays. Rooted does shy, and off its ground if it stands at the edge of it; and nothing ever burns one that is Even
A Wisp with its wings shut feels nothing, so there is nothing to run from. A Revenant that is down is a body.
"""
from __future__ import annotations

from web.marks import ELEMENTS, ICE, ORTH
from web.toys import Toy

TWICE = 2                             # wounds of one colour
NEVER = {"echo", "scribe", "warden"}
BURDENED = {"root", "scale"}          # the burdens it goes together with


def toy(name):
    from web.toys import TOYS         # it is what loads this file
    return next(t for t in TOYS if t.name == name)


class Shy(Toy):
    name = "shy"

    # ---------------------------------------------------------------- learning it
    @staticmethod
    def minds(a) -> bool:
        """Is it one that learns at all?"""
        return a.allegiance == "monster" and hasattr(a, "awake") and not a.is_boss and not getattr(a, "small", False) and getattr(a, "kind", "") not in NEVER \
            and getattr(a, "burden", "") in {"", *BURDENED} and not getattr(a, "down", 0)

    def blown(self, g, gone):
        from web.toys.home import at_home
        for a in g.actors:
            n, has = gone.get((a.x, a.y), (0, 0))[:2]
            if n and self.minds(a) and g.takes(a, n) > 0:
                a.burnt = [v + (has >> e & 1 and e != at_home(a)) for e, v in enumerate(getattr(a, "burnt", [0] * 6))]

    def settled(self, g):
        """What it wears from now on. Never before the turn is over: you see the scrap first."""
        for a in g.actors:
            if hasattr(a, "burnt"):
                a.shied = getattr(a, "shied", False) and a.awake
                a.fears = [e for e, n in enumerate(a.burnt) if n >= TWICE and a.awake and not a.shied]

    # ---------------------------------------------------------------- doing it
    def wary(self, a) -> list:
        """The colours it would step out of the way of, as it stands now."""
        return a.fears if getattr(a, "fears", None) and self.minds(a) and a.awake and a.open < 1 and getattr(a, "_staggered", 0) < 1 and not getattr(a, "braced", False) else []

    def _off(self, g, a) -> dict | None:
        """Where it steps, and the ground as that leaves it. The marks of this turn have gone off, and nobody has moved."""
        if not (fears := self.wary(a)):
            return None
        at, was, own = (a.x, a.y), g.marks, {c for c, by in g.signed.items() if by is a and c in g.marks} if a.wind else set()
        due = lambda c: (g.ahead() or [{}])[0].get(c, (0, 0))[:2]
        n, has = due(at)
        if not n or not any(has >> e & 1 for e in fears) or a.wind and (a.commit < 2 or not own) or g.takes(a, n, wait=1) < 1:
            return None
        free = lambda c: g.level.walkable(*c) and g.actor_at(*c) is None and c != (g.player.x, g.player.y) and c not in g.steps and c not in g._gates and c not in g._town_tiles
        away = lambda way: -sum((s + d) ** 2 for s, d in zip(g.off((g.player.x, g.player.y), at), way))
        try:
            if own:
                g._sweep(own)
            for way in sorted(ORTH, key=away) if due(at)[0] else ():
                if not free(t := g.lap((at[0] + way[0], at[1] + way[1]))) or not free(to := g.glide(t, way, a)) or due(to)[0]:
                    continue
                with g.as_if([(a, to)]):
                    if g.fair():
                        return dict(who=a, at=at, to=to, e=next(e for e in fears if has >> e & 1), marks=g.marks, out=sorted(own - g.marks.keys()))
        finally:
            g.marks = was
        return None

    def all(self, g, held=()) -> list:
        """Everybody who steps aside, one after the other. It moves them, and takes off the marks that go out."""
        out = []
        for a in g.actors if any(map(self.wary, g.actors)) else ():
            if id(a) not in held and (w := self._off(g, a)):
                (a.x, a.y), g.marks = w["to"], w["marks"]
                out.append(w)
        return out

    def turn(self, g):
        from web.relight import tag
        for w in self.all(g):
            a = w["who"]
            g.passes(w["at"], w["to"])
            g.signed = {c: by for c, by in g.signed.items() if c in g.marks}
            g.fx.append(dict(t="shies", b=tag(a), at=[*w["at"]], to=[*w["to"]], what=w["e"], out=[[*c] for c in w["out"]]))
            a.wind, a.commit, a.tying, a.foot, a.shied, a.fears, a._staggered = None, 0, False, None, True, [], 1      # and that was its turn

    # ---------------------------------------------------------------- what is coming
    def after(self, g, marks, wet, held=(), over=()) -> tuple:
        """If this were the ground when they come to move: (who steps aside, what goes off with the next turn). Nothing is changed by asking. `over`: the
        [(from, to)] of whatever has gone over the floor by then, which may have pressed something (web/toys/plates.py)."""
        was, g.marks, g.damp = (g.marks, g.damp), marks, wet
        try:
            with g.as_if([(a, (a.x, a.y)) for a in g.actors]):
                shy, plates = self.all(g, held), toy("plates")
                g.marks = plates.pressed(g, [c for way in (*over, *((w["at"], w["to"]) for w in shy)) for c in plates.path(g, *way)]) if plates.lie(g) else g.marks
                return shy, (g.ahead() or [{}])[0]
        finally:
            g.marks, g.damp = was

    @staticmethod
    def frozen(gone, stand) -> set:
        """Who loses its turn to the cold in this. `stand` is {id: tile}."""
        return {i for i, c in stand.items() for n, has in [gone.get(c, (0, 0))[:2]] if n and has >> ICE & 1}

    def coming(self, g, me=None) -> list:
        """Who steps aside as this turn ends, if you end it on `me`."""
        if not any(map(self.wary, g.actors)):
            return []
        feet, me = toy("feet"), me or (g.player.x, g.player.y)
        ran = {id(w["who"]): w["to"] for w in feet.coming(g, me) if w["turns"] < 2 and w["sure"]}
        with feet._after(g, me) as then:
            g.player.x, g.player.y = me
            for a in g.actors:
                a.x, a.y = ran.get(id(a), (a.x, a.y))
            return self.all(g, then.held | then.stray | {id(a) for a in g.actors if then.lost[id(a)] >= a.hp})

    def show(self, g, known):
        """`worn`: [who, the colours it has had enough of, {colour: wounds}], `goes`: [who, from, to, colour, what goes out]."""
        from web.relight import BODY, tag
        worn = [[tag(a), [ELEMENTS[e] for e in getattr(a, "fears", ())], {ELEMENTS[e]: n for e, n in enumerate(a.burnt) if n}] for a in g.actors if hasattr(a, "burnt") and self.minds(a) and (a.x, a.y) in known]
        goes = [[tag(w["who"]), [*w["at"]], [*w["to"]], ELEMENTS[w["e"]], [[*c] for c in w["out"] if c in known and BODY.whole(g, c)[0]]] for w in self.coming(g)
                if w["at"] in known and w["to"] in known and BODY.whole(g, w["at"])[0]]
        return dict(worn=worn, goes=goes) if worn else None


TOYS = (Shy,)
