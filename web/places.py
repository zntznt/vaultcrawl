"""The eight kinds of country, what is different in each, and the machine that stands there.

A place changes one thing about how the ground or your hands work, so each makes a different move the
strong one. Its machine is worked by walking into it: it lays marks by the same arithmetic as everything
else (`web/marks.py`), and they go off that very turn. A blast beside a machine sets it off as well.

    foundry  marsh  garden  catacomb  observatory  spire  wastes  archive
"""
from __future__ import annotations

from web.marks import ACID, CHARGE, CORNERS, FIRE, ICE, LIGHT, ORTH, WATER, pile

#        the rule, as you are told it; the machine that stands there, and the one that sometimes joins it
PLACES = {
    "foundry": ("Fire reaches one tile further here.", "ladle", "bellows"),
    "marsh": ("Water lies in pools here, and charge runs through it.", "cask", "rod"),
    "garden": ("Acid splashes one tile further here.", "puffball", "urn"),
    "catacomb": ("Whatever falls here leaves ice all round it.", "urn", "lens"),
    "observatory": ("Three elements on one tile count as four here.", "lens", "press"),
    "spire": ("Ice holds a mixed blast one turn longer here.", "rod", "cask"),
    "wastes": ("Your shoves throw a creature two tiles here.", "bellows", "ladle"),
    "archive": ("Leaving a tile just in time earns two sparks here.", "press", "puffball"),
}
# and which part of the law it bends, where it does (`Law` in web/marks.py)
RULES = {"foundry": "fire", "spire": "cold", "garden": "splash", "observatory": "kinds"}
#        what you do to it, what it does
RIGS = {
    "ladle": ("Tip the ladle", "it pours fire four tiles ahead"),
    "cask": ("Burst the cask", "water floods all round it, and stays"),
    "puffball": ("Kick the puffball", "it bursts into acid all round it"),
    "urn": ("Crack the urn", "cold runs out of it in a cross"),
    "lens": ("Turn the lens", "a beam of light, six tiles long"),
    "rod": ("Strike the rod", "charge leaps from its four corners"),
    "bellows": ("Pump the bellows", "it blows creatures and marks two tiles along"),
    "press": ("Pull the press", "every mark near it is printed again, two tiles along"),
}
KIND = {"ladle": FIRE, "cask": WATER, "puffball": ACID, "urn": ICE, "lens": LIGHT, "rod": CHARGE}
NEAR = 3                               # how far a press or a bellows reaches
COOL = 8                               # turns before a machine can be worked again
ROUND = (*ORTH, *CORNERS)


def reach(kind: str, at, way, free) -> list:
    """The tiles a machine marks. `way` is the way it was pushed; None is a blast setting it off, every way at once."""
    def rays(ways, n):
        out = []
        for i, j in ways:
            for k in range(1, n + 1):
                c = (at[0] + i * k, at[1] + j * k)
                if not free(c):
                    break
                out.append(c)
        return out
    if kind == "ladle":
        return rays([way] if way else ORTH, 4 if way else 2)
    if kind == "lens":
        return rays([way] if way else ORTH, 6 if way else 3)
    if kind == "rod":
        return rays(CORNERS, 3)
    if kind == "urn":
        return rays(ORTH, 3)
    if kind == "cask":
        return rays(ORTH, 2) + rays(CORNERS, 1)
    return rays(ROUND, 1) if kind == "puffball" else []


def printed(marks: dict, at, way, free) -> dict:
    """The marks near a press, laid again two tiles along."""
    out = dict(marks)
    for c, (v, fuse, waited) in marks.items():
        to = (c[0] + 2 * way[0], c[1] + 2 * way[1])
        if max(abs(c[0] - at[0]), abs(c[1] - at[1])) <= NEAR and free(to):
            pile(out, to, (v, fuse, waited))
    return out


def blown(c, at, way, free):
    """Where the bellows leave whatever is on this tile: up to two along, until something stops it."""
    if max(abs(c[0] - at[0]), abs(c[1] - at[1])) > NEAR:
        return c
    for _ in range(2):
        n = (c[0] + way[0], c[1] + way[1])
        if not free(n):
            break
        c = n
    return c


def spare(c, walkable) -> bool:
    """Could something solid stand here without cutting anybody's way through?"""
    ring = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    open_ = [walkable(c[0] + i, c[1] + j) for i, j in ring]
    if all(open_):
        return True
    runs, first = 0, open_.index(False)
    straight = False
    for n in range(1, 9):                          # walk the ring from a wall: one open run that you can step into
        k = (first + n) % 8
        if open_[k]:
            straight = straight or k % 2 == 0
        else:
            runs, straight = runs + straight, False
    return runs == 1
