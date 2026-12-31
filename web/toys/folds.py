"""Folds: two rooms whose notes link are one sheet, folded so that they touch.

However far apart they lie, there is a crease in the wall of each, and whoever steps into one stands in the other. It is pressed
flat until light falls on it from one side: a fold opens for good once either of its two rooms is lit. So every room you win
opens ways into the dark ones it links to, from behind, and every pair of lit rooms is a short cut for whoever is running.
A note with many links has several, up to MOST, and they make rings: this is the one place where a world is not a tree.

Once it is open the two squares before its mouths lie on each other, and three things follow:

    what slides    goes in at one and comes out of the other: a crystal, a body, whoever is shoved or sent flying. Somebody who holds a room is put out of
                   it that way, and comes back as whoever follows you through a door does: `BEHIND` turns later, out of the mouth it went in by, and open
    a blast        on one of the two squares is on both (`Law.folds` in web/marks.py)
    a noise        goes through as well, and whoever hears it hears it come out of the fold. It goes to its own mouth to look, and nobody walks through:
                   an open fold always has light on one side, and they do not walk on lit ground
"""
from __future__ import annotations

from web.toys import Toy
from web.toys.senses import spot

ORTH = ((0, -1), (-1, 0), (1, 0), (0, 1))          # the far wall first: it is the one you see from the front, and the one across from a house's door
MOST, HEART = 3, 5                                 # so many in one room, and in the room of the note everything hangs on
APART = 3
GLIMPSE = 3                                        # from how far beyond an open one somebody's eyes are seen in it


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
        busy, low = g._busy() | set(g.steps) | set(g.steps.values()), getattr(level, "low", set()) | {(x + i, y + j) for n in alone for x, y in g._room(n) for i in range(-3, 4) for j in range(-3, 4)} | {*getattr(level, "kept", {}).get("posts", ())}      # a post stays shut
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
        """(the tile in the wall, the one before it inside the room), or None: as little else about it as can be, a clear line up to it, and not beside another."""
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
                near = any(not free(c) or c in busy or not level.walkable(*c) for c in ((x - i, y - j), (x - 2 * i, y - 2 * j)))      # no room to put anybody through it
                best = min(best or (99,), (open_, near, k, mid, p, (x, y)))
        return best and best[4:]

    def shut(self, g, c) -> bool:
        ends = g.level.toys["folds"].get(c) if "toys" in g.level.__dict__ and "folds" in g.level.toys else None      # asked for every tile of every walk
        return bool(ends) and not (ends[0] in g.lit or ends[1] in g.lit)

    def solid(self, g):
        return {c for c, ends in self.at(g).items() if ends and self.shut(g, c)}

    stops = shut

    # ---------------------------------------------------------------- one sheet
    def open(self, g) -> dict:
        """{mouth: (the tile in its wall, the way in, the other mouth)} of every fold that stands open. A mouth is the square before it."""
        have, out = self.at(g), {}
        for p, ends in have.items():
            if ends and not self.shut(g, p):
                m, w = next(((p[0] - i, p[1] - j), (i, j)) for i, j in ORTH if have.get((p[0] - i, p[1] - j), 0) is None)
                out[m] = p, w, g.steps[p]
        return out

    def past(self, g, c, way, who=None):
        """Going this way from here into an open fold: the square you come out on, and the way you are going then. None if there is no fold, or it is not for this one."""
        if (c[0] + way[0], c[1] + way[1]) not in self.at(g) or not (o := (all_ := self.open(g)).get(tuple(c))) or o[1] != tuple(way) or who is not None and not self.goes(who):
            return None
        i, j = all_[o[2]][1]
        return o[2], (-i, -j)

    @staticmethod
    def goes(a) -> bool:
        """Whom one can put out: whoever has a room to come back to, but for a warden, who keeps to its hall."""
        return a.allegiance == "monster" and not a.is_boss and getattr(a, "kind", "") != "warden" and bool(getattr(a, "_home", None)) and not getattr(a, "abroad", False)

    def by(self, g, c, way, to):
        """The mouth by which something sent this way from `c` got to `to`, or None if it went through no fold."""
        mouth, c = None, tuple(c)
        for _ in range(12) if self.at(g) else ():
            if c == tuple(to):
                return mouth
            if past := self.past(g, c, way):
                mouth, (c, way) = mouth or c, past
            else:
                c = g.lap((c[0] + way[0], c[1] + way[1]))
        return None

    def puts(self, g, a, mouth):
        """It is out of its room, and comes back by the way it went. What it has laid on the ground stays there."""
        from web.relight import BEHIND
        a.wind, a.commit, a.of, a.outside = None, 0, g._realm, True
        g.behind = [b for b in g.behind if b[0] is not a] + [[a, BEHIND, mouth, spot(a)]]

    def turn(self, g):
        for a in g.actors:
            if getattr(a, "outside", False):       # on lit ground, which is not for it: it does nothing but find its way back
                a.outside = any(b[0] is a for b in g.behind)
                a._staggered = 1 if a.outside else 0

    def stays(self, g, a, to, after) -> bool:
        """You step out of a fold, and this one was up and about on that side: it is still there."""
        from web.relight import LEASH
        if to not in self.at(g) or any(o is a for _, o in after) or g._walked(to).get(spot(a), 99) > LEASH:
            return False
        a.wind, a.open, a.commit = None, 0, 0
        return True

    def law(self, g, law):
        return law._replace(folds=tuple(sorted((m, o) for m, (_, _, o) in self.open(g).items() if m < o)))

    def echo(self, g, c, loud) -> list:
        """What a noise made here is on the far side of a fold: [(the other mouth, how loud it still is)]."""
        near = [(m, o) for m, (_, _, o) in sorted(self.open(g).items()) if max(map(abs, g.off(c, m))) < loud - 1]
        far = g.sense.carry(g, c, loud) if near else {}
        return [(o, loud - far[m] - 1) for m, o in near if far.get(m, loud) < loud - 1]

    @staticmethod
    def eyes(g, o) -> int:
        """Whom one sees through it, close to the mouth on the other side: nobody, somebody asleep, or somebody awake."""
        return max((1 + bool(getattr(a, "awake", True)) for a in g.actors if a.allegiance == "monster" and max(map(abs, g.off(o, spot(a)))) <= GLIMPSE
                    and (spot(a) == o or g._sees(o, spot(a)))), default=0)

    def bump(self, g, c, way):
        g.log("A fold in the wall, pressed flat. It opens when light falls on one side of it.")
        return False

    def settled(self, g):
        """Say it once when some come open."""
        now = sorted(c for c, ends in self.at(g).items() if ends and not self.shut(g, c))
        was = g.level.__dict__.setdefault("unfolded", None)
        if was is not None and (new := [c for c in now if c not in was]):
            g.fx.append(dict(t="unfold", at=[list(c) for c in new]))
        g.level.unfolded = now

    def show(self, g, known):
        nodes = g.m["graph"]["nodes"]
        out = []
        for c, ends in sorted(self.at(g).items(), key=lambda t: t[0]):
            to = g.steps.get(c)
            if not ends or c not in known and not known & {(c[0] + i, c[1] + j) for i, j in ORTH if (c[0] + i, c[1] + j) in g._room(ends[0])}:
                continue
            side = next(k for k, (i, j) in enumerate(ORTH) if self.at(g).get((c[0] - i, c[1] - j), 0) is None)
            out.append(dict(at=[*c], to=[*to], side=side, open=not self.shut(g, c), title=nodes[ends[1]].get("title", ends[1]).strip("_ "), dark=ends[1] not in g.lit, note=ends[1],
                            eyes=0 if self.shut(g, c) else self.eyes(g, to)))
        return out or None


TOYS = [Folds]
