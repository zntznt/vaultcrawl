"""The promenade: what most ways lead through becomes the street. What it does in play; its ground is laid in web/patterns/street.py.

It has no rule of its own for you: five wide there is a step aside from whatever comes down it, and a bay is a wall between you and
everybody who is not before its mouth. The senses, the marks and the hunters do the rest. What is here is what the ten make of it.
They live in its squares and bays, and when something is awake that could see them they slip into the nearest bay where it cannot.
So a bay with somebody in it is the one you were looking for.

In the middle of every square stands the machine of the country, the one its rooms have (web/places.py), and round it the ring of posts. Neither has a rule
of its own either. What a post does is what a wall does: nobody sees through it, nothing goes on behind it, and whoever is shoved against it stands
winded. What the machine does it does along the open rows. So you keep the machine between you and what follows you, and the posts between you and
the machine. The ten go behind a post as they go into a bay, and round it as the other comes round.
"""
from __future__ import annotations

from web.marks import CORNERS, ORTH
from web.places import PLACES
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


def lee(g) -> list:
    """The squares right beside a post."""
    return sorted({(x + i, y + j) for x, y in parts(g, "posts") for i, j in (*ORTH, *CORNERS)})


def duck(w, f, foes) -> bool:
    """Into the nearest bay, or behind the nearest post, where none of them sees you. True if they are on the way there, or in it and staying."""
    g, at = w.g, f["at"]
    near = [(a.x, a.y) for a in foes if w.gap((a.x, a.y), at) <= AFRAID]
    if not near or at in g.marks:
        return False
    hid = lambda c: c not in g.marks and all(w.gap(o, c) > 2 and not g._sees(o, c) for o in near)
    bays = [c for c in (*(c for p in parts(g, "bays") for c in p), *lee(g)) if w.gap(c, at) <= RUN]
    if at in bays and hid(at):
        return True
    far = w.reach(at, RUN, () if at in w.shut else None)
    to = min((c for c in bays if c in far and hid(c)), key=lambda c: (far[c], c), default=None)
    return bool(to) and w.dash(f, to, 1 if f.get("hurt") else 2, RUN)


class Street(Toy):
    name = "street"

    def place(self, g, rooms):
        """The machine in the middle of each square, or as near to it as there is room all round."""
        what, busy = PLACES.get(g.country()), g._busy() | {*g.steps, *g.steps.values()}
        for square in parts(g, "squares") if what else ():
            x, y = (sum(v) // len(square) for v in zip(*square))
            free = lambda c: g.level.walkable(*c) and c not in busy
            if at := next((c for c in sorted(((x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)), key=lambda c: ((c[0] - x) ** 2 + (c[1] - y) ** 2, c))
                           if free(c) and all(free((c[0] + i, c[1] + j)) for i, j in (*ORTH, *CORNERS))), None):
                g.rigs[at] = [PLACES[g.country(at)][1], 0]

    def show(self, g, known):
        """The two ends of every bay, which most of the street does not see."""
        street = getattr(g.level, "kept", {}).get("street", ())
        on = lambda c, b, i, j: (n := (c[0] + i, c[1] + j)) in street or n in b and (n[0] + i, n[1] + j) in street
        ends = [c for b in parts(g, "bays") for c in b if not any(on(c, b, i, j) for i, j in ORTH)]
        return [[*c] for c in ends if c in known] or None


TOYS = [Street]
