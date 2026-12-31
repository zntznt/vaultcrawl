"""The promenade: what most ways lead through becomes the street.

Every walk between two rooms of a world is counted along the way it takes, and once more for each link between their notes. The stretch
that carries the most of them is the street: five wide and straight, walled, with bays in its walls by turns, one side and then the
other, and a square where the ways that join it carry the most. What carries little stays a lane, one wide. In a maze the street is a
gallery between two rows of rooms. A plain has none: nothing there leads through anything.

A bay has a mouth two wide and is four wide inside, so each end of it lies behind the wall and is seen only from before the mouth and slantwise
across the street: from about three squares in ten of those near it.

In every square stand posts, one tile each: two pairs on each side of the street or, where there is no room for them, four with gaps between, and in a town a circle round its heart.
From the ground behind them one is seen from about half of the square, and there is something hard to be thrown against.
"""
from __future__ import annotations

from collections import Counter, deque
from heapq import heappop, heappush

from web.patterns import Pattern
from web.places import spare

HALF = 2                               # so far the street goes to each side of its middle
STRIP = 9                              # what a gallery needs between two rows of rooms, beyond what lies there anyway
LEAST = 14                             # a street shorter than this is a doorstep
EACH = 6                               # steps from one bay to the next, across the street
SQUARE, APART = 4, 18                  # half a square, and how far it is to the next
WAYS = ((1, 0), (-1, 0), (0, 1), (0, -1))
ROWS = [sorted({(i * a, j * b) for i, j in half for a in (-1, 1) for b in (-1, 1)})      # where posts stand about the middle of a square, in three ways: the one that has room for the most
        for half in (((2, 3), (1, 3)), ((3, 2), (3, 1)), ((3, 3), (1, 3), (3, 1)))]
ROUND = sorted((i * a, j * b) for i, j in ((5, 1), (5, 3), (3, 5), (1, 5)) for a in (-1, 1) for b in (-1, 1))      # and at the rim of the heart of a town, inside its round place


def brush(cells, r) -> set:
    return {(x + i, y + j) for x, y in cells for i in range(-r, r + 1) for j in range(-r, r + 1)}


def seam(grid, links):
    """Between which rows (1) or columns (0) of a maze a long gallery is crossed by the most walks from room to room: (0 or 1, the last one before it)."""
    load, on, long = Counter(), {c: [] for c in grid}, (14 * (1 + max(x for x, _ in grid)), 11 * (1 + max(y for _, y in grid)))
    for a, b in sorted(links):
        on[a].append(b)
        on[b].append(a)
    for start in grid:
        back, order = {start: None}, [start]
        for c in order:
            for n in on[c]:
                if n not in back:
                    back[n] = c
                    order.append(n)
        under = dict.fromkeys(order, 1)
        for c in reversed(order[1:]):
            up = back[c]
            under[up] += under[c]
            k = int(up[0] == c[0])
            load[k, min(up[k], c[k])] += under[c]
    return max(load, key=lambda s: (load[s] * long[1 - s[0]], s))


def route(cost, start, goals, turn=5) -> list:
    """The cheapest way to the nearest of these that turns as little as it can. `cost(c)`: None is no way at all."""
    best, back, q = {}, {}, [(0, start, -1, None)]
    while q:
        d, c, way, was = heappop(q)
        if (c, way) in back:
            continue
        back[c, way] = was
        if c in goals:
            out, at = [], (c, way)
            while at is not None:
                out.append(at[0])
                at = back[at]
            return out[::-1]
        for k, (i, j) in enumerate(WAYS):
            n = c[0] + i, c[1] + j
            if (n, k) in back or (p := cost(n)) is None:
                continue
            e = d + p + turn * (way not in (-1, k))
            if e < best.get((n, k), 1e9):
                best[n, k] = e
                heappush(q, (e, n, k, (c, way)))
    return []


class Street(Pattern):
    name = "street"

    def lay(self, g, world, nodes, rng):
        if world["form"] == "plain":
            return
        if world["form"] == "maze":
            return self.gallery(g, rng)
        held = set().union(*(room for room, _ in g.rooms.values()))
        houses = {(x + i, y - j) for x, y in g.fronts.values() for i in range(-2, 3) for j in range(3)}
        ends = {n: (g.fronts[n][0], g.fronts[n][1] + 1) if n in g.fronts else mid for n, (_, mid) in g.rooms.items() if n in g.fronts or mid in g.open}
        ends |= {i: c for i, c in enumerate(g.exits) if c in g.open}
        stiff = brush(held | houses, HALF) | brush(g.exits, 1)          # the middle of it keeps clear of all this
        doors = brush([(x, y + HALF + 1) for n, (x, y) in ends.items() if n in g.fronts], 1)      # and likes to pass a doorstep
        way = lambda start, goals, close: route(lambda c: None if c in stiff else (1 if c in close else 3) + (c not in g.open) - .6 * (c in doors), start, goals)
        if world["form"] == "road":
            busy = self.busiest(g, ends, held)
            while busy and busy[0] in stiff:
                busy.pop(0)
            while busy and busy[-1] in stiff:
                busy.pop()
            lines = [way(busy[0], {busy[-1]}, brush(busy, 3))] if len(busy) >= LEAST else []
            g.paved -= brush(busy, 4) if lines and lines[0] else set()
            round_ = set()
        else:
            lines, round_ = self.arms(g, ends, stiff, way, g.rooms[world["sourceNoteId"]])
            g.paved = set(g.paved if not lines else ())
        if sum(map(len, lines)) < LEAST:
            return
        band = (set().union(*(brush(line, HALF) for line in lines)) | round_) - held - houses
        g.open |= band
        lanes, joins = self.lanes(g, ends, band | g.paved & g.open, [c for line in lines for c in line], held)
        self.build(g, lines, band, lanes, joins, held | houses, rng, round_ - held - houses, heart=g.rooms[world["sourceNoteId"]][1])

    # ---------------------------------------------------------------- which way it goes
    @staticmethod
    def arms(g, ends, stiff, way, heart) -> tuple:
        """In a town every way leads over its heart: the street comes in from the door you came by, opens there into a round place, and goes on to the other end."""
        (room, (x, y)), home = heart, g.exits[0]
        off = lambda c: (c[0] - x, c[1] - y)
        far = lambda c: -(off(home)[0] * off(c)[0] + off(home)[1] * off(c)[1])
        there = max((c for n, c in ends.items() if c != home and far(c) > 0), key=lambda c: (c in g.exits, far(c), c), default=None)
        rim, lines = brush(room, HALF + 1) - brush(room, HALF) - stiff, []
        for end in (home, there):
            start = end and min((c for c in brush([end], 4) & g.open - stiff), key=lambda c: (abs(c[0] - end[0]) + abs(c[1] - end[1]), c), default=None)
            if start and (line := way(start, rim, ())):
                lines.append(line)
        return lines, {c for c in brush(room, HALF + 1) if off(c)[0] ** 2 + off(c)[1] ** 2 < 72} if lines else set()

    @staticmethod
    def busiest(g, ends, held) -> list:
        """The stretch of a road that carries the most walks between these places: the middle of it, mostly."""
        free, start = g.open - g.wall, g.exits[0]
        back, far, q, order = {}, {start: 0}, [(0, start, None)], []
        while q:
            d, c, was = heappop(q)
            if c in back:
                continue
            back[c] = was
            order.append(c)
            for i, j in WAYS:
                n = c[0] + i, c[1] + j
                if n in free and n not in back and (e := d + (1 if n in g.paved else 2.5) + 6 * (n in held)) < far.get(n, 1e9):
                    far[n] = e
                    heappush(q, (e, n, c))
        ends = {n: c for n, c in ends.items() if c in back}
        under, flow = Counter(ends.values()), Counter()
        for c in reversed(order):
            if back[c]:
                under[back[c]] += under[c]
        for c in order:
            flow[c] = under[c] * (len(ends) - under[c])
        for a in sorted(n for n in ends if n in g.near):                 # whoever is written of together goes to and fro more
            for b in g.near[a]:
                if a < b and b in ends:
                    up = {}
                    for n in (ends[a], ends[b]):
                        while n is not None:
                            up[n] = up.get(n, 0) + 1
                            n = back[n]
                    for n in up:
                        flow[n] += up[n] == 1
        most, best = {}, (0, None)                                       # the heaviest path through this tree
        for c in reversed(order):
            one, two = (sorted(most.pop(c, []), reverse=True) + [(0, None)] * 2)[:2]
            best = max(best, (one[0] + two[0] + flow[c], c, one[1], two[1]), key=lambda t: t[0])
            most.setdefault(back[c], []).append((one[0] + flow[c], (c, one[1])))
        if best[1] is None:
            return []
        out = deque([best[1]])
        for arm, put in ((best[2], out.append), (best[3], out.appendleft)):
            while arm:
                put(arm[0])
                arm = arm[1]
        peak = max(flow[c] for c in out)
        while out and flow[out[0]] * 2 < peak:
            out.popleft()
        while out and flow[out[-1]] * 2 < peak:
            out.pop()
        return list(out)

    @staticmethod
    def lanes(g, ends, net, line, held) -> tuple:
        """A lane from every place to the street, one wide, sharing what it can: (their tiles, {where one joins the street: how many come that way})."""
        free, net, lanes, joins, of = g.open - g.wall, set(net), set(), Counter(), {}
        near = lambda c: min(abs(c[0] - x) + abs(c[1] - y) for x, y in line)
        for n, c in sorted(ends.items(), key=lambda t: (near(t[1]), t[1])):
            way = route(lambda c: 1 if c in free else None, c, net, 3) if c not in net else [c]
            if way:
                of[c] = of.get(way[-1], way[-1])
                of.update(dict.fromkeys(way, of[c]))
                joins[of[c]] += 1
                lanes.update(way)
                net.update(way)
        g.paved |= lanes - held
        return lanes, joins

    # ---------------------------------------------------------------- how it is built
    def build(self, g, lines, band, lanes, joins, keep, rng, round_=(), walls=True, heart=None, bends=False):
        """Squares first, then the walls, and a bay in them by turns."""
        was = set(g.wall), set(g.open)
        weigh = {c: sum(n for o, n in joins.items() if max(abs(c[0] - o[0]), abs(c[1] - o[1])) <= SQUARE + 1) for line in lines for c in line[SQUARE:-SQUARE]}
        squares, long = [], sum(map(len, lines))
        bent = set() if bends else {c for line in lines for a, c, b in zip(line, line[SQUARE:], line[2 * SQUARE:]) if a[0] != b[0] and a[1] != b[1]}      # there the street itself takes most of the room
        for x, y in sorted(weigh, key=lambda c: (c in bent, -weigh[c], c)):
            if weigh[x, y] and len(squares) < (not round_) + long // 60 and all(max(abs(x - a), abs(y - b)) >= APART for a, b in squares):
                squares.append((x, y))
        wide = {(x + i, y + j) for x, y in squares for i in range(-SQUARE, SQUARE + 1) for j in range(-SQUARE, SQUARE + 1) if abs(i) + abs(j) < 2 * SQUARE} - keep
        still = keep | lanes | brush(g.exits, 2)
        if walls:
            g.wall |= (brush([c for line in lines for c in line[HALF + 3:-HALF - 3]], HALF + 2) | brush(squares, SQUARE + 1)) - band - wide - still
        g.wall -= band | wide
        g.open |= band | wide
        bays, side = [], rng.choice((1, -1))
        for line in lines:
            due = HALF + 1
            for i in range(due, len(line) - 4):
                (x, y), (u, v) = line[i], line[i + 1]
                d = u - x, v - y
                if i < due or any((x + d[0] * k, y + d[1] * k) != line[i + k] for k in range(-2, 4)):
                    continue
                for s in (side, -side) if i > due + 2 else (side,):
                    n = -d[1] * s, d[0] * s
                    spot = lambda along, out: (x + d[0] * along + n[0] * out, y + d[1] * along + n[1] * out)
                    all_ = {spot(a, o) for a in range(-2, 4) for o in (HALF + 1, HALF + 2, HALF + 3)}
                    if all_ & (still | wide | band) or any(all_ & brush(b, 1) for b in bays):
                        continue
                    bay = {spot(0, HALF + 1), spot(1, HALF + 1), *(spot(a, HALF + 2) for a in range(-1, 3))}
                    g.wall = (g.wall | all_) - bay
                    g.open |= bay
                    bays.append(sorted(bay))
                    side, due = -s, i + EACH
                    break
        if bent and not bays:                                            # on a short street the straight stretch goes to the bay
            g.wall, g.open = was
            return self.build(g, lines, band, lanes, joins, keep, rng, round_, walls, heart, True)
        g.paved |= (band | wide | set().union(*bays)) - g.wall
        q = [lines[0][0]]                                                # ground that the walls have cut off goes back to whatever grows there
        left = (g.open - g.wall) - {q[0]}
        for x, y in q:
            for i, j in WAYS:
                if (n := (x + i, y + j)) in left:
                    left.discard(n)
                    q.append(n)
        g.open -= left - keep
        g.paved -= left
        ways = brush([c for line in lines for c in line], HALF) | brush(joins, 1) | brush(g.fronts.values(), 2) | still
        posts, ground = set(), (wide | set(round_)) - ways

        def stand(x, y, ring) -> set:
            up = set()
            for c in ((x + i, y + j) for i, j in ring):
                if c in ground and (c[0], c[1] + 1) not in g.wall and spare(c, lambda *n: n in g.open and n not in g.wall and n not in up):      # it closes no way, stands in none, and no wall hides its foot
                    up.add(c)
            return up
        for c, rings in [(c, ROWS) for c in squares] + [(heart, [ROUND])] * bool(round_):
            posts |= max((stand(*c, ring) for ring in rings), key=len)
        g.wall |= posts
        g.paved -= posts
        wide -= posts
        near = lambda x, y: [c for c in brush([(x, y)], SQUARE) if c in wide]
        g.kept.update(street=(band | wide) - posts, squares=[sorted(near(*c)) for c in squares] + [sorted(set(round_) - posts)] * bool(round_), bays=bays, posts=sorted(posts))

    def gallery(self, g, rng):
        """In a maze: along the strip that was left free for it between two rows of rooms."""
        if not g.hall:
            return
        k, mid, lo, hi, doors, ends = g.hall
        put = lambda along, over: (along, over) if k else (over, along)
        line = [put(a, mid) for a in range(lo, hi + 1)]
        if len(line) < LEAST:
            return
        band, lanes, joins = brush(line, HALF), set(), Counter()
        band = {c for c in band if lo - HALF <= c[1 - k] <= hi + HALF}
        for a, over in ends:                                             # both ends of it lead somewhere
            lanes |= {put(a + i, o) for i in (0, 1) for o in range(min(over, mid), max(over, mid) + 1)}
        for a in doors:
            joins[put(a, mid + HALF)] += 1
            lanes |= {put(a + i, mid + o) for i in (0, 1) for o in range(-HALF - 4, HALF + 5)}
        for a, over in ends:
            joins[put(a, mid + (HALF if over > mid else -HALF))] += 1
        g.open |= lanes
        self.build(g, [line], band, lanes, joins, set().union(*(room for room, _ in g.rooms.values())), rng, walls=False)
