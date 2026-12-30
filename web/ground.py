"""The lay of a world: a road, a town, a maze or a plain, and the hall every world has a door to.

Each takes a world from `web/worlds.py` and gives back the ground, the rooms its notes live in and the spots its doors
stand on. The page draws it and the engine peoples it; nothing here knows what a note is about.
"""
from __future__ import annotations

import math
import random
from collections import deque

from runtime.arch.carve import _ensure_connected
from runtime.arch.interiors import CATALOGUE
from runtime.arch.model import Center
from runtime.dungeon import Level
from web.patterns import all_of
from web.patterns.street import STRIP, route, seam

ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))
ROAD = "░"
EDGE = 15                              # rooms on a plain keep this far from where it repeats: nothing chases you as far as that


def disc(at, r, squash=1.0) -> set:
    n = math.ceil(r)
    return {(at[0] + x, at[1] + y) for x in range(-n, n + 1) for y in range(-n, n + 1) if x * x + (y / squash) ** 2 <= r * r + .5}


class Ground:
    def __init__(self, rng):
        self.rng, self.open, self.wall, self.paved, self.rooms, self.exits = rng, set(), set(), set(), {}, []
        # houses: where each front stands, where stepping through a door puts you, and the rooms that are nowhere near them
        self.fronts, self.steps, self.apart, self.below = {}, {}, [], None
        self.near = {}                             # {note: those of this world it links to}
        self.courts, self.halves = {}, {}          # rooms that lie in two worlds: where the corner of each is, and {tile: the other country} for their other halves
        self.kept = {}                             # what a pattern wants to find again on the level, by name: a set or list of tiles, or a list of those
        self.hall = None                           # a maze: where there is room for its gallery (web/patterns/street.py)
        self.parts = {}                            # {note: (how many bays its room has, is there a room behind them)}: web/patterns/within.py
        self.loop = None                           # how far you walk before you are back, if the world has no edge

    def house(self, note, at) -> tuple:
        """A small front with a door in it. The room behind the door is somewhere else, and larger. Returns the step outside."""
        x, y = at
        self.wall |= {(x + i, y - j) for i in range(-2, 3) for j in range(3)} - {at}
        self.open |= {at, *disc((x, y + 1), 2)}
        self.fronts[note] = at
        return x, y + 1

    def inside(self, note, at, size, shape) -> set:
        """The room behind a front, its door in the middle of the south wall. Some of them are not what you would expect."""
        w, h = size
        box = lambda x, y, w, h: {(at[0] + x + i, at[1] + y + j) for i in range(w) for j in range(h)}
        way, mid = w // 2, (at[0] + w // 2, at[1] + h // 2)
        if shape == "ell":
            room = box(0, 0, w, h // 2 + 1) | box(0 if self.rng.random() < .5 else way - 1, 0, way + 2, h)
        elif shape == "ring":                      # nobody says what the middle is
            room = box(0, 0, w, h) - box(way - 1, h // 2 - 1, 3, 3)
            mid = (at[0] + 2, at[1] + h // 2)
        elif shape == "long":                      # a passage much longer than the house, then the room
            room, h = box(0, 0, w, h) | box(way, h, 2, 9), h + 9
        else:
            room = box(0, 0, w, h)
        mat = (at[0] + way, at[1] + h)
        self.rooms[note] = (room, mid)
        self.steps[self.fronts[note]], self.steps[mat] = (mat[0], mat[1] - 1), (self.fronts[note][0], self.fronts[note][1] + 1)
        self.apart.append((room | {mat}, mat))
        return room

    def rock(self, c) -> bool:
        """Is there nothing here yet, in the world or inside its houses?"""
        return c not in self.open and c not in self.wall and not any(c in room for room, _ in self.apart)

    def reshape(self, note, add=(), cut=()):
        """Make a room larger, smaller or otherwise: its own tiles, wherever they are. Its middle and its mat are left standing."""
        room, mid = self.rooms[note]
        new = room | set(add) - self.wall
        for i, (cells, mat) in enumerate(self.apart):
            if cells & room:
                self.apart[i] = (cells | new) - (set(cut) - {mid, mat, (mat[0], mat[1] - 1)}), mat
                new = self.apart[i][0] - {mat}
                break
        else:
            new -= set(cut) - {mid}
            self.open = (self.open - set(cut)) | new
        self.rooms[note] = new, mid

    def insides(self, size):
        """Set down every room that has a front, well below the world and out of sight of each other."""
        if not self.fronts:
            return
        left, right = min(x for x, _ in self.open), max(x for x, _ in self.open)
        x, y, deep = left, max(y for _, y in self.open) + 14, 0
        self.below = y - 7
        for n in self.fronts:
            w, h = size(n)
            w, h, shape = w + 4, h + 2, self.rng.choice(("box", "box", "ell", "ring", "long"))
            shape = "box" if n in self.parts else shape          # it is divided as its note is, and not by a die
            if x > left and x + w > right:
                x, y, deep = left, y + deep + 7 + 5 * bool(self.parts), 0
            self.inside(n, (x, y), (w, h), shape)
            x, deep = x + w + 9, max(deep, h + 9 * (shape == "long"))

    def clear(self, note, at, r):
        """A room with no walls: a round of ground with a few stones left standing about it."""
        room = disc(at, r)
        self.open |= disc(at, r + 3)
        for k in range(self.rng.randint(3, 6)):
            a = self.rng.random() * math.tau
            self.wall.add((round(at[0] + math.cos(a) * (r + 1.6)), round(at[1] + math.sin(a) * (r + 1.6))))
        self.wall -= room
        self.rooms[note] = (room, at)

    def ragged(self, cells, much=.45) -> set:
        """The same ground with an edge that nobody measured."""
        out = set(cells)
        for _ in range(2):
            out |= {(x + i, y + j) for x, y in sorted(out) for i, j in ORTH if (x + i, y + j) not in out and self.rng.random() < much}
        return out

    def exit(self, at):
        self.open |= disc(at, 2)
        self.wall -= disc(at, 2)
        self.exits.append(at)

    def roads(self, start, ends):
        """One set of ways from `start` to every end, sharing whatever they can."""
        free, back, q = self.open - self.wall, {start: None}, deque([start])
        while q:
            x, y = q.popleft()
            for i, j in ORTH if (x + y) & 1 else ORTH[::-1]:
                n = (x + i, y + j)
                if n in free and n not in back:
                    back[n] = (x, y)
                    q.append(n)
        for e in ends:
            while e is not None and e in back:
                self.paved.add(e)
                e = back[e]


def road(g: Ground, notes, size, ways):
    y, x, line, steps = 0.0, 0, [], []
    lean = 0.0
    end = 14 + 9 * len(notes) + 12
    while x < end:
        lean = max(-.8, min(.8, lean + g.rng.uniform(-.3, .3) - y * .01))
        y += lean
        line.append((x, round(y)))
        x += 1
    for p in line[2:-2:2]:
        g.open |= disc(p, g.rng.choice((3, 4, 4, 5)))
    g.open = g.ragged(g.open)
    for i, n in enumerate(notes[:-1]):             # houses along the north side; now and then a field to the south instead
        x, y = line[14 + 9 * i]
        if i % 4 == 2:
            g.clear(n, (x, y + 9), 4)
            g.open |= {(x + k, y + j) for k in (0, 1) for j in range(9)}
        else:
            steps.append(g.house(n, (x, min(v for _, v in line[12 + 9 * i:17 + 9 * i]) - 4)))
            g.open |= {(x + k, v) for k in (0, 1) for v in range(steps[-1][1], y + 1)}
    g.clear(notes[-1], line[-9], 5)
    g.exit(line[3])
    for k in range(ways):                          # the others leave from the far end, and from bends along the way
        p = line[-3] if k == 0 else line[14 + (len(line) - 30) * k // ways]
        g.exit(p if k == 0 else (p[0] + 4, p[1] + g.rng.choice((-7, 7))))
        if k:
            g.open |= {(p[0] + 4 + i, v) for i in (0, 1) for v in range(min(p[1], g.exits[-1][1]), max(p[1], g.exits[-1][1]) + 1)}
    g.paved |= {(x, y + k) for x, y in line[2:-2] for k in (0, 1)}
    g.roads(line[3], steps)


def neighbours(notes, spots, near) -> list:
    """The same notes in another order, one for each spot, so that those which link lie close: swapped two by two for as long as that shortens the way."""
    out, far = list(notes), lambda a, b: math.dist(spots[a], spots[b])
    where = {n: i for i, n in enumerate(out)}
    cost = lambda n, i, but: sum(far(i, where[m]) for m in near.get(n, ()) if m in where and m != but)
    for _ in range(12):
        was = list(out)
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                a, b = out[i], out[j]
                if cost(a, j, b) + cost(b, i, a) < cost(a, i, b) + cost(b, j, a) - 1e-6:
                    out[i], out[j], where[a], where[b] = b, a, j, i
        if out == was:
            break
    return out


def town(g: Ground, notes, size, ways):
    *notes, heart = notes
    g.clear(heart, (0, 0), 5)
    spots, r = [], 0
    while len(spots) < len(notes):
        r = r + 9 if r else 12
        ring, turn = min(int(math.tau * r / 11), len(notes) - len(spots)), g.rng.random() * math.tau
        spots += [(round(math.cos(a) * r * 1.15), round(math.sin(a) * r * .9) + 1) for k in range(ring) for a in [turn + math.tau * k / ring]]
    steps = [g.house(n, at) for n, at in zip(neighbours(notes, spots, g.near), spots)]
    land = max(r, 9) + 8
    g.open |= g.ragged(disc((0, 0), land, .9))
    turn = math.pi / 2
    for k in range(ways + 1):
        a = turn + math.tau * k / (ways + 1)
        at = (round(math.cos(a) * (land + 1)), round(math.sin(a) * (land + 1) * .9))
        g.exit(at)
    for x, y in list(g.exits):
        g.open |= {(round(x * (1 - t / 20)), round(y * (1 - t / 20)) + k) for t in range(5) for k in (0, 1)} - g.wall
    g.paved |= disc((0, 0), 7) - disc((0, 0), 5)
    g.roads((0, 0), [*steps, *g.exits])


def maze(g: Ground, notes, size, ways):
    *some, heart = notes
    cells = len(notes) + ways + 1
    wide = math.ceil((cells * 1.2) ** .5)
    grid = [(i % wide, i // wide) for i in range(cells)]
    link, seen, stack = set(), {grid[0]}, [grid[0]]
    while stack:                                   # every room is reached one way, and a good few another way as well
        c = stack[-1]
        on = [n for i, j in ORTH if (n := (c[0] + i, c[1] + j)) in grid and n not in seen]
        if on:
            n = g.rng.choice(on)
            link.add((min(c, n), max(c, n)))
            seen.add(n)
            stack.append(n)
        else:
            stack.pop()
    link |= {(c, n) for c in grid for n in ((c[0] + 1, c[1]), (c[0], c[1] + 1)) if n in grid and g.rng.random() < .35}
    far, q = {grid[0]: 0}, deque([grid[0]])
    while q:
        c = q.popleft()
        for a, b in sorted(link):
            for n in ((b,) if a == c else (a,) if b == c else ()):
                if n not in far:
                    far[n] = far[c] + 1
                    q.append(n)
    order = sorted(grid[1:], key=lambda c: (far[c], c))
    end = order.pop()
    spots = [order.pop(g.rng.randrange(len(order) // 2, len(order))) for _ in range(ways)]
    g.rng.shuffle(order)
    k, last = seam(grid, link)                     # between two rows, or two columns, there is room left for the gallery
    box, room_at, more = {}, {}, 4 * bool(g.parts)  # bays need somewhere to go
    for c, n in [(grid[0], None), (end, heart), *zip(spots, [None] * ways), *zip(order, neighbours(some, order, g.near))]:
        w, h = size(n) if n is not None else (5, 5)
        x, y = c[0] * (14 + more) + g.rng.randint(-1, 1) + STRIP * (not k and c[0] > last), c[1] * (11 + more) + g.rng.randint(-1, 1) + STRIP * (k and c[1] > last)
        room = {(i, j) for i in range(x - w // 2, x - w // 2 + w) for j in range(y - h // 2, y - h // 2 + h)}
        box[c], room_at[c] = (x, y), room
        g.open |= room
        if n is not None:
            g.rooms[n] = (room, (x, y))
    by, doors = {last: [], last + 1: []}, []
    for c in grid:
        by.get(c[k], []).append(c)
    for a, b in sorted(link):
        (x0, y0), (x1, y1) = box[a], box[b]
        if (a[k], b[k]) == (last, last + 1):
            doors.append((box[a][1 - k] + box[b][1 - k]) // 2)
        if a[1] == b[1]:
            v = (y0 + y1) // 2
            g.open |= {(x, v + k) for x in range(x0, x1 + 1) for k in (0, 1)}
        else:
            v = (x0 + x1) // 2
            g.open |= {(v + k, y) for y in range(y0, y1 + 1) for k in (0, 1)}
    both = sorted(by[last] + by[last + 1], key=lambda c: (box[c][1 - k], c))
    mid = (max(t[k] for c in by[last] for t in room_at[c]) + min(t[k] for c in by[last + 1] for t in room_at[c])) // 2
    g.hall = k, mid, box[both[0]][1 - k], box[both[-1]][1 - k], doors, [(box[c][1 - k], box[c][k]) for c in (both[0], both[-1])]
    for c in (grid[0], *spots):
        g.exits.append(box[c])


def lap(c, loop) -> tuple:
    """The one true place of a tile in a world that repeats every `loop` tiles. Without a loop it is where it is."""
    return ((c[0] - 1) % loop[0] + 1, (c[1] - 1) % loop[1] + 1) if loop else tuple(c)


def plain(g: Ground, notes, size, ways):
    w = 46 + int(18 * len(notes) ** .5)
    h = int(w * .64)
    g.open = {(x, y) for x in range(w) for y in range(h)}
    g.loop = w - 2, h - 2                          # walk off any side or corner and you are walking in from the other
    g.steps.update({c: lap(c, g.loop) for c in g.open if lap(c, g.loop) != c})
    at = [(w // 2, h - 7)]
    g.exit(at[0])
    inside = lambda: (g.rng.randrange(EDGE, w - EDGE), g.rng.randrange(EDGE, h - EDGE))
    for k in range(ways):
        at.append(max((inside() for _ in range(30)), key=lambda c: min(math.dist(c, o) for o in at)))
        g.exit(at[-1])
    for n in notes[::-1]:                          # the heart first: it gets the emptiest place
        at.append(max((inside() for _ in range(60)), key=lambda c: min(math.dist(c, o) for o in at)))
        g.clear(n, at[-1], size(n)[1] // 2)
    for k in range(w * h // 260):
        c = inside()
        if min(math.dist(c, o) for o in at) > 8:
            g.wall.update({c, (c[0] + 1, c[1])} if k % 3 else {c})


def hall(doors: list, rng) -> tuple:
    """The quiet place in the middle of everything: a round floor, with a spot for the door to each world."""
    g, spots, r, left = Ground(rng), {}, 0, list(doors)
    while left:
        r += 7 if not r else 5
        n = int(math.tau * r / 5.4)
        ring, left = left[:n], left[n:]
        skip = next(s for s in range(round(n * .38), n) if math.gcd(s, n) == 1)      # so that a few doors still stand all round you
        for k, d in enumerate(ring):
            a = math.tau * (k * skip % n) / n - math.pi / 2
            spots[d] = (round(math.cos(a) * r * 1.35), round(math.sin(a) * (r * .7 - 1.4)))
    g.open = {(x, y) for x, y in disc((0, 0), 2 * r + 9) if (x / 1.35) ** 2 + (y / .72) ** 2 < (r + 5) ** 2}
    level, _, (start, *at) = settle(g, (0, 0), {}, [(0, 0), *spots.values()])
    return level, dict(zip(spots, at))


def lay(world: dict, nodes: dict, seed) -> tuple:
    """(level, rooms, exits): exits[0] is the way home, the rest are for `world["to"]` in order."""
    rng = random.Random(f"{seed}:lay:{world['id']}")
    g, notes, heart = Ground(rng), [n for n in world["notes"] if n != world["sourceNoteId"] and n not in world.get("court", ()) and n not in world.get("lone", ())], world["sourceNoteId"]
    g.near = {n: sorted({*nodes[n].get("neighbors", ())} & {*world["notes"]} - {n}) for n in world["notes"]}
    for p in all_of():
        p.asks(g, world, nodes)
    by = sorted(n.get("pagerank", 0) for n in nodes.values())
    rank = lambda n: by.index(nodes[n].get("pagerank", 0)) / len(by)
    size = lambda n: (7 + round(3 * rank(n)) + rng.randint(0, 1), 6 + round(2 * rank(n)))
    dict(road=road, town=town, maze=maze, plain=plain)[world["form"]](g, [*notes, heart], size, len(world["to"]))
    g.insides(size)
    free = [k for k, to in enumerate(world["to"], 1) if all(c["to"] != to for c in world.get("court", {}).values())]
    if g.fronts and free and len(g.exits) > 1 + (rng.random() < .5):   # one door out is in the back of somebody's house, unless it has a court to stand in
        room, _ = g.apart[rng.randrange(len(g.apart))]
        g.exits[free[-1]] = min(room, key=lambda c: (c[1], c[0]))
    for p in all_of():
        p.lay(g, world, nodes, random.Random(f"{seed}:{p.name}:{world['id']}"))
    x, y = g.exits[0]
    start = min((c for c in g.open - g.wall if c not in g.exits), key=lambda c: (abs(math.dist(c, (x, y)) - 1), -c[1], c))
    return settle(g, start, nodes, g.exits, f"{seed}:{world['id']}")


def whole(tiles, cells, start):
    """Make one piece of these tiles, leaving every other tile out of it."""
    h, w = len(tiles), len(tiles[0])
    part = [[tiles[y][x] if (x, y) in cells else "#" for x in range(w)] for y in range(h)]
    _ensure_connected(part, start, [], w, h)
    for y in range(h):
        for x in range(w):
            if part[y][x] != "#":
                tiles[y][x] = part[y][x]


def past_doors(tiles, start, doors, walls, inside):
    """Nobody walks across a doorstep: whoever treads on it is indoors. What hangs together only by one gets a way of its own, and not through a wall if that can be."""
    h, w = len(tiles), len(tiles[0])
    free = lambda n: 0 <= n[0] < w and 0 <= n[1] < h and n not in doors and n not in inside

    def piece(at):
        got, q = {at}, [at]
        for x, y in q:
            for n in ((x + i, y + j) for i, j in ORTH):
                if n not in got and free(n) and tiles[n[1]][n[0]] != "#":
                    got.add(n)
                    q.append(n)
        return got
    far = piece(start)
    for c in [(x, y) for x in range(w) for y in range(h) if tiles[y][x] != "#" and free((x, y))]:
        if c not in far:
            for x, y in route(lambda n: None if not free(n) else 1 if tiles[n[1]][n[0]] != "#" else 40 if n in walls else 3, c, far):
                if tiles[y][x] == "#":
                    tiles[y][x] = "."
            far |= piece(c)


def settle(g: Ground, start, nodes, spots, seed="") -> tuple:
    """Put the ground on a grid, dress the rooms, and make sure all of it is one piece."""
    free = (g.open - g.wall).union(*(c for c, _ in g.apart))
    rim = 0 if g.loop else 3                       # a world without an edge has nothing beyond it
    x0, y0 = min(x for x, _ in free) - rim, min(y for _, y in free) - rim
    w, h = max(x for x, _ in free) - x0 + 1 + rim, max(y for _, y in free) - y0 + 1 + rim
    tiles = [["#"] * w for _ in range(h)]
    for x, y in free:
        tiles[y - y0][x - x0] = ROAD if (x, y) in g.paved else "."
    to = lambda c: (c[0] - x0, c[1] - y0)
    rooms, top = [], max((v.get("pagerank", 0) for v in nodes.values()), default=0) or 1
    for n, (cells, at) in sorted(g.rooms.items()):
        v = nodes[n]
        c = Center(id=n, source_note=n, intensity=v.get("pagerank", 0) / top, members=tuple(v.get("members") or ()), age=float(v.get("activity", 0)),
                   role=v.get("role", "cluster"), pos=to(at), footprint={to(c) for c in cells})
        rng, c.motifs = random.Random(f"{seed}:interior:{n}"), []
        for name, words, make in CATALOGUE:
            if name != "sanctum" and n not in g.courts and (put := make(c, tiles, w, h, rng)) is not None:    # a fight needs the floor a sanctum walls off
                c.motifs.append((name, words, list(put)))
        rooms.append(c)
    spots = [to(s) for s in spots]
    for x, y in [to(start), *spots]:
        tiles[y][x] = "."
    steps = {to(a): to(b) for a, b in g.steps.items()}
    for x, y in [*steps, *steps.values()]:
        tiles[y][x] = "."
    apart = [({to(c) for c in cells}, to(mat)) for cells, mat in g.apart]
    whole(tiles, {(x, y) for x in range(w) for y in range(h)}.difference(*(c for c, _ in apart)), to(start))
    for cells, mat in apart:
        whole(tiles, cells, mat)
    past_doors(tiles, to(start), {to(c) for c in g.fronts.values()}, {to(c) for c in g.wall}, set().union(*(c for c, _ in apart)))
    level = Level(w=w, h=h, tiles=tiles, rooms=[], player_start=to(start), stairs=(0, 0))
    built = {to(c) for c in g.wall}.union(*(c.footprint for c in rooms))
    level.steps, level.fronts, level.below = steps, {n: to(c) for n, c in g.fronts.items()}, h if g.below is None else g.below - y0
    level.loop = g.loop
    level.courts, level.halves = {n: to(c) for n, c in g.courts.items()}, {to(c): b for c, b in g.halves.items()}
    level.kept = {k: type(v)(to(c) if isinstance(c[0], int) else [to(t) for t in c] for c in v) for k, v in g.kept.items()}
    level.low = {(x + i, y - j) for x, y in level.fronts.values() for i in range(-2, 3) for j in range(3)}
    level.wild = {(x, y) for y in range(level.below) for x in range(w) if tiles[y][x] == "#" and (x, y) not in built}    # nobody built this: it is where the world stops
    return level, rooms, spots
