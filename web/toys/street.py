"""The promenade: what most ways lead through becomes the street. What it does in play; its ground is laid in web/patterns/street.py.

It has no rule of its own for you: five wide there is a step aside from whatever comes down it, and a bay is a wall between you and
everybody who is not before its mouth. The senses, the marks and the hunters do the rest. What is here is what the ten make of it.
They live in its squares and bays, and when something is awake that could see them they slip into the nearest bay where it cannot.
So a bay with somebody in it is the one you were looking for.
"""
from __future__ import annotations

from web.marks import ORTH
from web.toys import Toy

RUN = 9                                # how far they run for a bay
AFRAID = 7                             # and from how far something awake sends them in


def parts(g, *names) -> list:
    """The squares and the bays of this street, each a list of tiles."""
    kept = getattr(g.level, "kept", {})
    return [p for n in names for p in kept.get(n, ())]


def stands(g) -> set:
    """Where one stands about: in a square, and out of the way in a bay."""
    return {c for p in parts(g, "squares", "bays") for c in p}


def duck(w, f, foes) -> bool:
    """Into the nearest bay in which none of them sees you. True if they are on the way there, or in it and staying."""
    g, at = w.g, f["at"]
    near = [(a.x, a.y) for a in foes if w.gap((a.x, a.y), at) <= AFRAID]
    if not near or at in g.marks:
        return False
    hid = lambda c: c not in g.marks and all(w.gap(o, c) > 2 and not g._sees(o, c) for o in near)
    bays = [c for p in parts(g, "bays") for c in p if w.gap(c, at) <= RUN]
    if at in bays and hid(at):
        return True
    far = w.reach(at, RUN, () if at in w.shut else None)
    to = min((c for c in bays if c in far and hid(c)), key=lambda c: (far[c], c), default=None)
    return bool(to) and w.dash(f, to, 1 if f.get("hurt") else 2, RUN)


class Street(Toy):
    name = "street"

    def show(self, g, known):
        """The two ends of every bay, which most of the street does not see."""
        street = getattr(g.level, "kept", {}).get("street", ())
        on = lambda c, b, i, j: (n := (c[0] + i, c[1] + j)) in street or n in b and (n[0] + i, n[1] + j) in street
        ends = [c for b in parts(g, "bays") for c in b if not any(on(c, b, i, j) for i, j in ORTH)]
        return [[*c] for c in ends if c in known] or None


TOYS = [Street]
