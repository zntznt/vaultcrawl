"""Levels of scale: a note with parts is a room with parts.

The hall stays whole and as large as it was. Off it open bays, one for each part of the note, with piers between them that nobody sees or
strikes through. A world keeps to one family, so that its rooms rhyme:

    bays       three wide, two deep
    gallery    the same, and a way round behind the piers
    posts      a post stands in every mouth: only one passes at a time, on either side of it

Behind them, where the note has headings under its headings, lies a room that only two of the bays lead to, by a narrow gap each. No part has
only one narrow way in, so nobody is held in one. A room under the open sky has no walls, and so no bays: screens set about it were tried, and in
most countries nobody could have told them from what else stands there.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

from web.patterns import Pattern

SIDES = ((0, -1), (0, 1), (-1, 0), (1, 0))         # the far wall first: it is the one you see from the front
MOST, LEAST = 6, 2
FAMILIES = ("bays", "gallery", "posts")


def parts(nodes: dict) -> dict:
    """{note: (bays, is there a room behind them)}: how the notes are divided, against each other. An older world has not counted, and has none."""
    by = sorted(v.get("length", 0) for v in nodes.values())
    if not by or not by[-1]:
        return {}
    long, usual = by[len(by) * 3 // 4], by[len(by) // 2]
    many = {}
    for n, v in nodes.items():
        k, size = v.get("headings", 0), v.get("length", 0)
        if k < LEAST:                              # one piece, on paper. Only the longest of them fall into the blocks they are written in
            k = v.get("blocks", 0) if size >= long and size > usual else 0
        if k >= LEAST:
            many[n] = k, size
    top = sorted(many, key=lambda n: (*many[n], n))[-len(nodes) // 2:]      # where every room has bays, none has
    return {n: (min(many[n][0], LEAST + round((MOST - LEAST) * (i / (len(top) - 1) if len(top) > 1 else 1))), nodes[n].get("nested", 0) > 0) for i, n in enumerate(top)}


def around(cells) -> set:
    return {(x + i, y + j) for x, y in cells for i in (-1, 0, 1) for j in (-1, 0, 1)} - set(cells)


def bays(family: str, at: tuple) -> set:
    """The floor of bays that begin at these places along a wall, as (how far along, how far out)."""
    if family == "gallery" and len(at) < 2:        # a way round needs two ends
        family = "bays"
    deep = 2 if family == "bays" else 3
    out = {(u + i, v) for u in at for i in range(3) for v in range(1, deep + 1)}
    if family == "gallery":
        out |= {(u, deep) for u in range(at[0], at[-1] + 3)}
    return out - {(u + 1, 1) for u in at} if family == "posts" else out


def behind(floor, at) -> set:
    """The room behind these bays, two steps deep, with a gap from the first of them and one from the last."""
    if len(at) < 2:
        return set()
    deep, a, b = max(v for _, v in floor), at[0], at[-1]
    return {(a + 1, deep + 1), (b + 1, deep + 1)} | {(u, deep + v) for u in range(a, b + 3) for v in (2, 3)}


class Side:
    """One wall of a hall: how far along it and how far out from it, as tiles."""
    def __init__(self, hall, way):
        (x0, y0, x1, y1), (i, j) = hall, way
        self.long = (x1 - x0 if j else y1 - y0) + 1
        self.to = (lambda c: (x0 + c[0], (y0 if j < 0 else y1) + j * c[1])) if j else (lambda c: ((x0 if i < 0 else x1) + i * c[1], y0 + c[0]))

    def places(self, k) -> list:
        """Every way of standing `k` bays along it, the evenest and closest first."""
        return sorted((at for at in combinations(range(self.long - 2), k) if all(b - a > 3 for a, b in zip(at, at[1:]))),
                      key=lambda at: (sum(abs(a + b + 3 - self.long) for a, b in zip(at, at[::-1])), at[-1] - at[0], at))


class Within(Pattern):
    name = "within"

    def asks(self, g, world, nodes):
        g.parts = {n: v for n, v in parts(nodes).items() if n in world["notes"] and world["form"] != "plain" and n not in world.get("court", ()) and n not in world.get("lone", ())}      # those have a shape of their own

    def lay(self, g, world, nodes, rng):
        family = rng.choice(FAMILIES)
        for note in sorted(g.parts):
            if note not in g.fronts and world["form"] != "maze":
                continue
            (room, _), (left, inner) = g.rooms[note], g.parts[note]
            wide = Counter(y for _, y in room)     # the hall itself: a house can have a passage to its door as well
            ys = [y for y in wide if wide[y] == max(wide.values())]
            xs = [x for x, y in room if y == ys[0]]
            for way in SIDES:                      # along the far wall, and what that has no room for along the next
                had = self.stand(g, note, Side((min(xs), min(ys), max(xs), max(ys)), way), left, family, inner)
                left, inner = left - had, inner and had < 2

    @staticmethod
    def stand(g, note, side, most, family, inner) -> int:
        """As many bays as this wall has room for, up to `most`. Returns how many."""
        for k in range(min(most, (side.long + 1) // 4), 0, -1):
            for at in side.places(k):
                for kind in dict.fromkeys((family, "bays")):
                    base = bays(kind, at)
                    for part in (base | behind(base, at), base) if inner else (base,):
                        cells = {side.to(c) for c in part}
                        if all(g.rock(c) for c in cells | {side.to(c) for c in around(part) if c[1] > 0}):
                            g.reshape(note, add=cells)
                            return k
        return 0
