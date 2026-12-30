"""Folds: two rooms whose notes link are one sheet, folded so that they touch.

However far apart they lie, there is a crease in the wall of each, and whoever steps into one stands in the other. It is pressed
flat until light falls on it from one side: a fold opens for good once either of its two rooms is lit. So every room you win
opens ways into the dark ones it links to, from behind, and every pair of lit rooms is a short cut for whoever is running.
A note with many links has several, up to MOST, and they make rings: this is the one place where a world is not a tree.
"""
from __future__ import annotations

from web.toys import Toy

ORTH = ((0, -1), (-1, 0), (1, 0), (0, 1))          # the far wall first: it is the one you see from the front, and the one across from a house's door
MOST, HEART = 3, 5                                 # so many in one room, and in the room of the note everything hangs on
APART = 3


class Folds(Toy):
    name = "folds"

    def place(self, g, rooms):
        if not g._on_surface() or not g.lands.get(g.land, {}).get("notes"):
            return
        nodes, level, have = g.m["graph"]["nodes"], g.level, self.at(g)
        alone = g.lands[g.land].get("lone", ())      # those are found another way (web/patterns/lone.py), and nothing hangs on their walls
        here = {n: set(g._room(n)) for n in g.lands[g.land]["notes"] if n not in alone}
        near = {n: set(nodes[n].get("neighbors", ())) & here.keys() - {n} for n in here}
        ties = sorted(((a, b) for a in near for b in near[a] if a < b or a not in near[b]), key=lambda t: (-len(near[t[0]] & near[t[1]]), t))
        ties, many = [t for i, t in enumerate(ties) if t not in ties[:i]], dict.fromkeys(here, 0)
        busy, low = g._busy() | set(g.steps) | set(g.steps.values()), getattr(level, "low", set()) | {(x + i, y + j) for n in alone for x, y in g._room(n) for i in range(-3, 4) for j in range(-3, 4)}
        # the links that nothing else stands in for come first, or a crowd would use up all its walls among itself
        root = {n: n for n in here}

        def top(n):
            while root[n] != n:
                n = root[n]
            return n
        first, rest = [], []
        for a, b in ties:
            (rest if top(a) == top(b) else first).append((a, b))
            root[top(a)] = top(b)
        for a, b in first + rest:
            if any(many[n] >= (HEART if n in g.hearts else MOST) for n in (a, b)):
                continue
            ends = [self._spot(level, here[n], busy, low, have) for n in (a, b)]
            if None in ends:
                continue
            for (p, to), (_, out), n, o in ((ends[0], ends[1], a, b), (ends[1], ends[0], b, a)):
                level.tiles[p[1]][p[0]] = "."
                level.steps[p] = out
                have[p], have[to] = (n, o), None
                many[n] += 1

    @staticmethod
    def _spot(level, room, busy, low, have):
        """(the tile in the wall, the one before it inside the room), or None: as little else about it as can be, and not beside another."""
        free = lambda c: 0 < c[0] < level.w - 1 and 0 < c[1] < level.h - 1 and level.tiles[c[1]][c[0]] != "#"
        # a room without walls has a few stones about it: one of those will do
        floor = {c for c in room | {(x + i, y + j) for x, y in room for i, j in ORTH} if free(c) and c not in busy and c not in have and level.walkable(*c)}
        best = None
        for x, y in sorted(floor):
            for k, (i, j) in enumerate(ORTH):
                p = x + i, y + j
                if not (0 < p[0] < level.w - 1 and 0 < p[1] < level.h - 1) or level.tiles[p[1]][p[0]] != "#" or p in low \
                        or any(max(abs(p[0] - c[0]), abs(p[1] - c[1])) < APART for c in have if have[c]):
                    continue
                open_ = sum(free((p[0] + a, p[1] + b)) for a, b in ORTH) - 1
                mid = sum(abs(p[0] - c[0]) + abs(p[1] - c[1]) for c in room) if k in (0, 3) else 0
                best = min(best or (99,), (open_, k, mid, p, (x, y)))
        return best and best[3:]

    def shut(self, g, c) -> bool:
        ends = self.at(g).get(c)
        return bool(ends) and not (ends[0] in g.lit or ends[1] in g.lit)

    def solid(self, g):
        return {c for c, ends in self.at(g).items() if ends and self.shut(g, c)}

    stops = shut

    def bump(self, g, c, way):
        g.log("A fold in the wall, pressed flat. It opens when light falls on one side of it.")
        return False

    def settled(self, g):
        """Say it once when some come open."""
        now = sorted(c for c, ends in self.at(g).items() if ends and not self.shut(g, c))
        was = g.level.__dict__.setdefault("unfolded", None)
        if was is not None and (new := [c for c in now if c not in was]):
            g.fx.append(dict(t="fold", at=[list(c) for c in new]))
        g.level.unfolded = now

    def show(self, g, known):
        nodes = g.m["graph"]["nodes"]
        out = []
        for c, ends in sorted(self.at(g).items(), key=lambda t: t[0]):
            to = g.steps.get(c)
            if not ends or c not in known and not known & {(c[0] + i, c[1] + j) for i, j in ORTH if (c[0] + i, c[1] + j) in g._room(ends[0])}:
                continue
            side = next(k for k, (i, j) in enumerate(ORTH) if self.at(g).get((c[0] - i, c[1] - j), 0) is None)
            out.append(dict(at=[*c], to=[*to], side=side, open=not self.shut(g, c), title=nodes[ends[1]].get("title", ends[1]).strip("_ "), dark=ends[1] not in g.lit, note=ends[1]))
        return out or None


TOYS = [Folds]
