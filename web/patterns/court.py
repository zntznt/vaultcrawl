"""The shared court: a note that belongs to two worlds is a room that belongs to two worlds.

`courts` in web/worlds.py says which notes these are. The same room is laid in both worlds, tile for tile: half its floor, its walls
and one pillar are of the country to the west, the rest of the one to the east, and the only door between the two worlds stands on the
seam. What differs is the way out: in each world it is on that world's own side.
"""
from __future__ import annotations

import random

from web.patterns import Pattern

W, H, DOOR = 11, 7, (5, 3)
ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))
FAR = 22                                           # how far from where the door would have stood it may come to lie


def shape(note) -> tuple:
    """(floor, walls, the tiles of the west), all counted from its own corner. The same wherever it lies."""
    rng = random.Random(f"court:{note}")
    cut, up = rng.choice((0, 1, 2)), rng.random() < .5
    box = {(x, y) for x in range(-1, W + 1) for y in range(-1, H + 1)}
    floor = {(x, y) for x in range(W) for y in range(H) if min(x, W - 1 - x) + min(y, H - 1 - y) >= cut} - {(2, 1 if up else 5), (8, 5 if up else 1)}
    a, b, out = rng.choice((1, 2, 3)), rng.choice((4, 5)), rng.choice((5, 6))      # the seam steps aside by a tile, and back: the two halves hold each other
    return floor, box - floor, {(x, y) for x, y in box if x < (out if y < a or y >= b else 11 - out)}


class Court(Pattern):
    name = "court"

    def lay(self, g, world, nodes, rng):
        for n, c in sorted(world.get("court", {}).items()):
            self.stand(g, n, c, world["to"].index(c["to"]) + 1, world["form"] == "maze")

    def stand(self, g, n, c, k, tight):
        floor, walls, west = shape(n)
        old = g.exits[k]
        o = (old[0] - DOOR[0], old[1] - DOOR[1]) if tight else self.spot(g, old, k)
        at = lambda cells, o=o: {(x + o[0], y + o[1]) for x, y in cells}
        if not tight:                              # out in the open one can walk all round it
            g.open |= g.ragged(at((x, y) for x in range(-3, W + 3) for y in range(-3, H + 3)))
        cells, ring, own = at(floor), at(walls), at(west if c["west"] else {*floor, *walls} - west)
        g.open = g.open - ring | cells
        g.wall = g.wall - cells | ring
        g.paved -= cells | ring
        ways = self.open_up(g, o, cells, own, g.exits[0])
        g.rooms[n], g.exits[k] = (cells, (o[0] + DOOR[0], o[1] + DOOR[1])), (o[0] + DOOR[0], o[1] + DOOR[1])
        g.courts[n] = o
        g.halves.update(dict.fromkeys((cells | ring) - own, c["biome"]))
        if ways and not tight and g.paved:         # the way that led to the door leads to its mouth
            g.roads(min(g.paved, key=lambda p: (abs(p[0] - ways[0][0]) + abs(p[1] - ways[0][1]), p)), ways[:1])

    @staticmethod
    def spot(g, old, k) -> tuple:
        """The nearest place where it takes nobody's room, house or road."""
        full = g.wall | g.paved | {c for cells, _ in g.rooms.values() for c in cells if g.below is None or c[1] < g.below} | {
            (x + i, y + j) for n, (x, y) in enumerate(g.exits) if n != k for i in range(-2, 3) for j in range(-2, 3)}
        fits = lambda x, y, by: (g.below is None or y + H + 4 < g.below) and (not g.loop or 8 < x < g.loop[0] - W - 8 and 8 < y < g.loop[1] - H - 8) and full.isdisjoint(
            (x + i, y + j) for i in range(-by, W + by) for j in range(-by, H + by))
        near = sorted(((i, j) for i in range(-FAR, FAR + 1) for j in range(-FAR, FAR + 1)), key=lambda t: (t[0] ** 2 + t[1] ** 2, t))
        x, y = old[0] - DOOR[0], old[1] - DOOR[1]
        return next(((x + i, y + j) for by in (2, 1) for i, j in near if fits(x + i, y + j, by)), (x, y))

    @staticmethod
    def open_up(g, o, cells, own, home) -> list:
        """Break a way in through the wall for every piece of ground that would be cut off without it, on this world's side if there is one."""
        out, ways, met = g.open - g.wall - cells, [], set()
        def flood(c):
            far, q = {c: 0}, [c]
            for x, y in q:
                for i, j in ORTH:
                    if (n := (x + i, y + j)) in out and n not in far:
                        far[n] = far[x, y] + 1
                        q.append(n)
            return far
        far = flood(home)
        mouths = []                                # (tiles of the wall to take away, the one outside)
        for y in range(H):
            for x, i in ((-1, -1), (W, 1)):
                mouths += [((x, y), (x, y + 1)), ((x, y),)] if y < H - 1 else [((x, y),)]
        for x in range(W):
            for y, j in ((-1, -1), (H, 1)):
                mouths += [((x, y), (x + 1, y)), ((x, y),)] if x < W - 1 else [((x, y),)]
        good = []
        for gap in mouths:
            i, j = (-1 if gap[0][0] < 0 else gap[0][0] == W), (-1 if gap[0][1] < 0 else gap[0][1] == H)
            gap = [(x + o[0], y + o[1]) for x, y in gap]
            if all((x + i, y + j) in out and (x - i, y - j) in cells for x, y in gap):
                good.append((gap, (gap[0][0] + i, gap[0][1] + j)))
        rank = lambda m, f: (not all(c in own for c in m[0]), -len(m[0]), f.get(m[1], 1 << 20), m[0])
        while left := [m for m in good if m[1] not in met]:
            here = far if any(m[1] in far for m in left) and not met else flood(left[0][1])
            if not met and not any(m[1] in far for m in left):
                far = here
            gap, mouth = min((m for m in left if m[1] in here), key=lambda m: rank(m, here))
            g.wall -= {*gap}
            g.open |= {*gap}
            met |= here.keys()
            ways.append(mouth)
        return ways
