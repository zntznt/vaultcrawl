"""Levels of scale: a note with parts is a room with parts.

The hall stays whole and as large as it was. Off it open bays, one for each part of the note, with piers between them that nobody sees or
strikes through. A world keeps to one family, so that its rooms rhyme:

    bays       three wide, two deep
    gallery    the same, and a way round behind the piers
    posts      a post stands in every mouth: only one passes at a time, on either side of it

Behind them, where the note has headings under its headings, lies a room that only two of the bays lead to, by a narrow gap each. Under the open
sky a room has no walls to put a bay in: there they bring their own. No part has only one narrow way in, so nobody is held in one.
"""
from __future__ import annotations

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


class Side:
    """One wall of a hall: how far along it and how far out from it, as tiles."""
    def __init__(self, hall, way):
        (x0, y0, x1, y1), (i, j) = hall, way
        self.long = (x1 - x0 if j else y1 - y0) + 1
        self.to = (lambda c: (x0 + c[0], (y0 if j < 0 else y1) + j * c[1])) if j else (lambda c: ((x0 if i < 0 else x1) + i * c[1], y0 + c[0]))

    def places(self, k) -> list:
        """Every way of standing `k` bays along it, the evenest and closest first."""
        off = lambda at: abs(at[0] + at[-1] + 3 - self.long)
        return sorted((at for at in combinations(range(self.long - 2), k) if all(b - a > 3 for a, b in zip(at, at[1:]))),
                      key=lambda at: (off(at) + sum(abs(a + b + 3 - self.long) for a, b in zip(at, at[::-1])), at[-1] - at[0], at))


class Within(Pattern):
    name = "within"

    def asks(self, g, world, nodes):
        g.parts = {n: v for n, v in parts(nodes).items() if n in world["notes"] and n not in world.get("court", ()) and n not in world.get("lone", ())}      # those have a shape of their own

    def lay(self, g, world, nodes, rng):
        family = rng.choice(FAMILIES)
        for note in sorted(g.parts):
            (room, _), (many, inner) = g.rooms[note], g.parts[note]
            wide = max(sum(y == v for _, y in room) for v in {y for _, y in room})
            ys = sorted(v for v in {y for _, y in room} if note in g.fronts and sum(y == v for _, y in room) == wide) or sorted({y for _, y in room})
            xs = [x for x, y in room if y in (ys[0], ys[-1], ys[len(ys) // 2])]
            hall, sky = (min(xs), ys[0], max(xs), ys[-1]), note not in g.fronts and world["form"] != "maze"
            if sky:
                self.sweep(g, hall)
            keep = g.paved if sky and world["form"] != "town" else ()
            sides, had = [Side(hall, way) for way in SIDES], [0] * 4
            # indoors along the far wall, and what is left over along the others. In the open all round
            want = [0] * 4
            for k in range(many):
                fits = [i for i, s in enumerate(sides) if (s.long + 1) // 4 > want[i]]
                if fits:
                    want[min(fits, key=(lambda i: (want[i], i)) if sky else (lambda i: i))] += 1
            left = many
            for turn in (0, 1):                    # what one wall has no room for, the next may
                for i, s in enumerate(sides):
                    if not had[i] and left:
                        had[i] = self.stand(g, note, s, min(left, want[i] if not turn else (s.long + 1) // 4), family, inner, sky, keep)
                        left -= had[i]
                        inner = inner and had[i] < 2
        if world["form"] == "town" and g.parts and world["sourceNoteId"] in g.parts:      # the ways go round what stands there now
            from web.ground import disc
            g.paved = (disc((0, 0), 7) - disc((0, 0), 5)) & g.open
            g.roads((0, 0), [*((x, y + 1) for x, y in g.fronts.values()), *g.exits])

    @staticmethod
    def sweep(g, hall):
        """The odd stones about a place in the open make way."""
        from web.ground import disc               # it is what loads this file
        houses = {(x + i, y - j) for x, y in g.fronts.values() for i in range(-2, 3) for j in range(3)}
        x0, y0, x1, y1 = hall
        about = disc(((x0 + x1) // 2, (y0 + y1) // 2), (x1 - x0) // 2 + 6.5)
        g.wall -= about - houses
        if g.loop is None:
            g.open |= g.ragged(about) - around(houses)

    def stand(self, g, note, side, most, family, inner, sky, keep) -> int:
        """As many bays as this wall has room for, up to `most`. Returns how many."""
        room = g.rooms[note][0]
        for k in range(most, 0, -1):
            for at in side.places(k):
                for kind in dict.fromkeys((family, "bays")):
                    base = bays(kind, at)
                    deep = max(v for _, v in base)
                    ends = [(a, b) for a, b in zip(at, at[::-1]) if b - a in (4, 8)][:1] if inner and k > 1 else []
                    for a, b in [*ends, (None, None)]:
                        part = base | ({(a + 1, deep + 1), (b + 1, deep + 1)} | {(u, deep + v) for u in range(a, b + 3) for v in (2, 3)} if a is not None else set())
                        cells = {side.to(c) for c in part}
                        walls = {side.to(c) for c in around(part) if c[1] > 0}
                        if self.room_for(g, room, cells, walls, sky, keep):
                            for u, v in base if sky else ():       # a round floor is brought up to them
                                while v == 1 and side.to((u, v - 1)) not in room | cells:
                                    cells.add(side.to((u, v - 1)))
                                    v -= 1
                            g.reshape(note, add=cells)
                            if sky:
                                g.wall |= walls
                            return k
        return 0

    @staticmethod
    def room_for(g, room, cells, walls, sky, keep) -> bool:
        """Nothing else is there, and in the open one can walk all round it."""
        own = cells | walls
        if not sky:
            return all(g.rock(c) for c in own)
        ways = {c for e in g.exits for c in around([e])} | {*g.exits}
        return not own & room and own.isdisjoint(keep) and all(c in g.open and c not in g.wall and c not in ways for c in own | (around(own) - room))
