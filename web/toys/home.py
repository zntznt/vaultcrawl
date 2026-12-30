"""At home in one colour. From danger 3 on a keeper lives in the first of its colours, and the ground treats it differently from you:

    its own colour       is no kind to it. It adds its power, and multiplies nothing: alone it does nothing at all
    what undoes that     counts for two kinds

So what a tile does to it is still all the power there times the kinds in it, only counted its way. The arithmetic for you does not change, and a blow
is a blow. What undoes what: fire and water, acid and light, as on the ground; fire melts ice; and ice shuts water, and so the charge in it, away.

One with a burden has a rule of its own already and is at home nowhere; nor is a Scribe, which is beaten with its own words. The rule is `homely`, and `Relit.takes` asks it first, so every number the page
promises has it in it.
"""
from __future__ import annotations

from web.marks import CHARGE, ELEMENTS, FIRE, ICE, pair
from web.toys import Toy

SETTLED = 3                           # the danger from which they are at home somewhere


def foil(e) -> int:
    """What undoes this one."""
    return {ICE: FIRE, CHARGE: ICE}.get(e, pair(e))


def at_home(a):
    """In which colour, or None."""
    from web.toys.heavy import burden
    e = getattr(a, "home", None)
    return None if e is None or getattr(a, "kind", "") == "scribe" or burden(a) else e


def homely(a, n):
    """What this much from the marked ground comes to for this one."""
    if not (per := getattr(n, "per", 0)) or (e := at_home(a)) is None:
        return n
    return max(0, int(n) + per * ((n.mask >> foil(e) & 1) - (n.mask >> e & 1)))


class Home(Toy):
    name = "home"

    def show(self, g, known):
        """[who, its colour, what undoes it, what is about to go off under it, what of that it will feel]"""
        from web.relight import BODY, tag
        now = (g.ahead() or [{}])[0]
        out = [[tag(a), ELEMENTS[e], ELEMENTS[foil(e)], int(n := now.get((a.x, a.y), (0,))[0] if all(BODY.whole(g, (a.x, a.y))) else 0), int(g.takes(a, n))]
               for a in g.actors if a.allegiance == "monster" and (a.x, a.y) in known and (e := at_home(a)) is not None]
        return dict(list=out) if out else None


TOYS = (Home,)
