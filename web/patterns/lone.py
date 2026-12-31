"""The discovery: a note that hardly hangs on anything is found from the one place that comes nearest to it.

Three by three squares, walled all round, behind one wall of one other room. One tile of that wall, the leaf, is only paper.
Nobody keeps it and its light never went out. The rest is in web/toys/lone.py.
"""
from __future__ import annotations

from collections import deque

from web.patterns import Pattern

SIDES = ((0, -1), (-1, 0), (1, 0), (0, 1))         # the far wall first: it is the one you see from the front
SPARE = 4                                          # a world with fewer rooms than this has none to give away


def lonely(notes, adj, nodes, heart) -> dict:
    """{the loneliest note of a world: the others that come near to it, the nearest first}. Nothing, if none has half as few links as an ordinary one."""
    ties = {n: set(adj[n]) for n in notes}
    for n in notes:
        for m in adj[n]:
            if m in ties:
                ties[m].add(n)
    many = sorted(map(len, ties.values()))
    here = [n for n in notes if n != heart and 0 < 2 * len(ties[n]) <= many[len(many) // 2]]
    if not here or len(notes) < SPARE:
        return {}
    tags = {n: {str(t) for t in nodes[n].get("tags") or ()} for n in notes}
    close = lambda n, m: (m in ties[n], len(ties[n] & ties[m]), len(tags[n] & tags[m]))
    for n in sorted(here, key=lambda n: (len(ties[n]), nodes[n].get("pagerank", 0), n)):
        if near := sorted((m for m in notes if m != n and any(close(n, m))), key=lambda m: (*(-v for v in close(n, m)), m)):
            return {n: near}
    return {}


def round_(cells) -> set:
    return {(x + i, y + j) for x, y in cells for i in (-1, 0, 1) for j in (-1, 0, 1)} - set(cells)


class Lone(Pattern):
    name = "lone"

    def lay(self, g, world, nodes, rng):
        for note, near in sorted(world.get("lone", {}).items()):
            rest = [n for n in sorted(g.rooms) if n not in near]
            where = next((s for n in near + rest if (s := self.spot(g, g.rooms[n][0]))), None) or self.spot(g, g.open - g.wall)
            leaf, mid, cells = where
            room = next((i for i, (tiles, _) in enumerate(g.apart) if any((leaf[0] + i, leaf[1] + j) in tiles for i, j in SIDES)), None)
            if room is None:
                g.open |= cells | {leaf}
            else:
                g.apart[room] = g.apart[room][0] | cells | {leaf}, g.apart[room][1]
            g.wall = g.wall - cells - {leaf} | round_(cells) - {leaf}
            g.rooms[note] = cells, mid

    def spot(self, g, room):
        """(the leaf, the middle, the squares), as far from the ways into the room as can be: dug where there is nothing yet, or else built beside it in the open."""
        mats = {(x, y - 1) for _, (x, y) in g.apart}
        ways = [c for c in sorted(room) if c in mats or any((c[0] + i, c[1] + j) in g.open and (c[0] + i, c[1] + j) not in room for i, j in SIDES)]
        far = lambda c: min((abs(c[0] - x) + abs(c[1] - y) for x, y in ways), default=0)
        taken = g.paved | set(g.steps) | set(g.steps.values()) | round_(g.exits) | set(g.exits)
        taken = taken.union(*(cells for cells, _ in g.rooms.values()), *({(x + i, y + j) for i in range(-3, 4) for j in range(-3, 3)} for x, y in g.fronts.values()))
        some = []
        for k, (i, j) in enumerate(SIDES):
            for x, y in sorted(room):
                leaf = x + i, y + j
                if leaf in room or leaf in g.wall and leaf not in g.open:
                    continue
                for aside in (0, 1, -1):
                    mid = leaf[0] + 2 * i + aside * j, leaf[1] + 2 * j + aside * i
                    cells = {(mid[0] + a, mid[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
                    whole = cells | round_(cells)
                    dug = all(map(g.rock, whole))
                    if dug or leaf in g.open and not whole & taken:
                        some.append(((not dug, k, -far((x, y)), abs(aside), leaf, mid), leaf, mid, cells))
        return next((s[1:] for s in sorted(some, key=lambda s: s[0]) if not s[0][0] or self.passes(g, s[3])), None)

    @staticmethod
    def passes(g, cells) -> bool:
        """Built here, does it cut nobody's way? What lies about it still hangs together without it."""
        built = cells | round_(cells)
        free, about = g.open - g.wall - built, round_(built)
        seen = set(sorted(about & free)[:1])
        q = deque(seen)
        while q:
            x, y = q.popleft()
            for i, j in SIDES:
                if (x + i, y + j) in free and (x + i, y + j) not in seen:
                    seen.add((x + i, y + j))
                    q.append((x + i, y + j))
        return about & free <= seen
