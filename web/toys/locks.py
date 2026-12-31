"""Places that are shut, and how they open.

A court is a small walled yard off to one side, with a door in it that wants something. Everything in it speaks one language,
and it is the one you know: six elements, what undoes what, and crystals that hold them.

    a lamp sends light in a straight line until something stops it: a wall, a block, a body, you
    a mirror turns it, a prism sends it both ways, and light through a crystal becomes what the crystal is
    an eye wants one element and forgets it when the light goes; a brazier wants fire and never forgets
    a plate wants a weight: you, a block, a ball, a crystal, a body. What hangs on it is open for as long
    water runs down a channel until something is in the way, and a crystal of charge in it or beside it charges all of it
    ice goes when fire reaches it, fire when water does, and what grows there when light does

You do all of it by walking into things: a mirror on a post turns, a block goes one step and you after it, a ball or a mirror
on wheels goes until something stops it, a cup takes the crystal you carry or gives you the one it holds.

A court is made backwards, from the way it looks when its door is open, and then disturbed. `solve` plays it by the very
functions the game plays it by, and one that it cannot open, or opens in a single move, is thrown away. Nothing can be shoved
where it would shut you in, no slab comes up while you are behind it, and a cord at the way in puts everything back.
"""
from __future__ import annotations

import random
from collections import namedtuple
from heapq import heappop, heappush
from itertools import accumulate

from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER
from web.toys import Toy

W = 16                                 # a court is small enough to count its tiles by sixteens: tile = y * 16 + x
E, S, N = 1, W, -W
WAYS = (E, -E, S, N)
BENDS = {"/": {E: N, -E: S, N: E, S: -E}, "\\": {E: S, -E: N, N: -E, S: E}}
UNDOES = {ICE: FIRE, FIRE: WATER, ACID: LIGHT}      # what stands in the way, and what takes it away
OTHER = {"/": "\\", "\\": "/"}
SLIDE = 5                              # as far as a shoved crystal goes anywhere else

# what is loose in a court. things: (tile, kind) with kind / \ a mirror on a post, c/ c\ one on wheels, B a block, O a ball.
# gems: (tile, element). up: slabs that are down in the floor, so open. done: what has been melted, put out or set alight.
Lay = namedtuple("Lay", "things gems held up done")


class Court:
    """What does not move: the ground, and what is fixed to it."""

    def __init__(self, floor, mat, mouth, door, vault):
        self.floor, self.mat, self.mouth, self.door, self.vault = set(floor), mat, mouth, door, vault
        self.lamps, self.eyes, self.keeps, self.cups, self.prisms, self.plates, self.slabs, self.veils = {}, {}, set(), set(), set(), {}, {}, {}
        self.run, self.wants = (), None            # a channel from its spring to its basin, and whether the basin wants WATER or CHARGE
        self.kind, self.start, self.best, self.plan = "", None, 0, ()
        self.o, self.dig, self.back, self.niches = (0, 0), (), (), set()
        self.open = self.over = self.given = self.taken = False
        self.lines = None                          # see `wires`

    def xy(self, t) -> tuple:
        return self.o[0] + t % W, self.o[1] + t // W

    def tile(self, at):
        """Which tile of the court this is, or None if it is no part of its ground."""
        x, y = at[0] - self.o[0], at[1] - self.o[1]
        t = y * W + x
        return t if 0 <= x < W and 0 <= y < W and (t in self.floor or t == self.mouth or t == self.door or t in self.vault) else None

    def fix(self):
        self.solid = self.cups | self.prisms
        self.bare = bits(self.floor - self.solid - self.slabs.keys() - self.veils.keys())
        self.marked = bits({*self.plates, *self.slabs})
        self.shape = (self.kind, tuple(sorted(self.floor)), self.start.things, tuple(sorted(self.lamps)), tuple(sorted(self.eyes)), self.run)
        return self


def light(c, things, gems, up, done, bodies) -> tuple:
    """Where the light goes: [(from, to, element, how far along it starts)], and {(tile, element)} for everything it ends on."""
    out, hits, seen, todo = [], set(), set(), [(t, d, LIGHT, 0) for t, d in sorted(c.lamps.items())]
    while todo:
        t, d, e, n = todo.pop()
        at, n0 = t, n
        while True:
            t, n = t + d, n + 1
            if t not in c.floor:                   # a wall, and perhaps something set in it
                hits.add((t, e))
                break
            k = things.get(t)
            if t in c.veils and t not in done:
                hits.add((t, e))
                break
            if k in ("B", "O") or t in bodies or t in c.slabs and t not in up or (t, d, e) in seen:
                break
            seen.add((t, d, e))
            if k:
                out.append((at, t, e, n0))
                at, n0, d = t, n, BENDS[k[-1]][d]
            elif t in c.prisms:
                turn = (N, S) if d in (E, -E) else (E, -E)
                todo += [(t, q, e, n) for q in turn]
                break
            elif t in gems and gems[t] != e:
                out.append((at, t, e, n0))
                at, n0, e = t, n, gems[t]
        out.append((at, t, e, n0))
    return out, hits


def stream(c, things, gems, up, done) -> tuple:
    """How far the water runs, whether it is charged, and what it puts out on its way."""
    wet, out = [], set()
    for t in c.run[1:-1]:
        if t in things or t in c.slabs and t not in up:
            break
        if t in c.veils and t not in done:
            if c.veils[t] != FIRE:
                break
            out.add(t)
        wet.append(t)
    full = len(wet) == len(c.run) - 2
    near = {n for t in wet for n in ((t, *(t + d for d in WAYS)) if wet else ())}
    live = any(e == CHARGE and (t in wet or t in c.cups and t in near) for t, e in gems.items())
    return wet, live, full, out


def seen(c, s, me, bodies=(), hold=False) -> dict:
    """Everything that follows from where things stand, once it has all come to rest."""
    things, gems, up, done = dict(s.things), dict(s.gems), set(s.up), set(s.done)
    there = {me, *bodies}
    while True:
        held = {k for t, k in c.plates.items() if t in things or t in gems or t in there}
        now = {t for t, k in c.slabs.items() if k in held or t in there or t in things or t in gems}
        left = up | now
        for t in sorted(up - now):                 # it does not come up while that is what would shut you in
            if hold or (walk(c, things, left, done, me, True, True) & ~walk(c, things, left - {t}, done, me, True, True)) >> c.mat & 1:
                now.add(t)
            else:
                left = left - {t}
        rays, hits = light(c, things, gems, now, done, there)
        wet, live, full, out = stream(c, things, gems, now, done)
        new = {t for t, e in hits if t in c.veils and UNDOES[c.veils[t]] == e or t in c.keeps and c.eyes[t] == e} | out
        if now == up and new <= done:
            break
        up, done = now, done | new
    eyes = {t for t, e in c.eyes.items() if (t in done if t in c.keeps else (t, e) in hits)}
    ok = len(eyes) == len(c.eyes) and all(k or t in things or t in gems or t in there for t, k in c.plates.items()) \
        and (not c.run or full and (c.wants == WATER or live))
    return dict(lay=Lay(s.things, s.gems, s.held, frozenset(up), frozenset(done)), rays=rays, eyes=eyes, wet=wet, live=live, full=full, open=ok)


# ground is a number with a bit for every tile, so that filling a room takes a few additions and not a search
def bits(tiles) -> int:
    return sum(1 << t for t in tiles)


def firm(c, things, up, done) -> int:
    """The ground you can stand on."""
    m = c.bare
    for t in things:
        m &= ~(1 << t)
    for t in up:
        m |= 1 << t
    for t in done:
        m |= 1 << t if t in c.veils else 0
    return m


def yours(c, s, me, bodies=(), hold=False) -> set:
    """The bars that are down for your weight alone, and come up the moment you step off: no walk should be planned through them."""
    if me not in c.plates or hold:
        return set()
    free = firm(c, dict(s.things), s.up, s.done)
    return {t for d in (*WAYS, W + 1, W - 1, 1 - W, -1 - W) if free >> me + d & 1 and me + d not in c.slabs
            for t in s.up - seen(c, s, me + d, bodies)["lay"].up}


def walk(c, things, up, done, me, corners=False, boxed=False) -> int:
    """Where you can get to from here: by straight steps alone, or as you do walk, corners too. A tile with nothing but corners
    to it counts as boxed in, where the game may blink you away, so no answer leads over one unless `boxed`."""
    free, m, was = firm(c, things, up, done), 1 << me, 0
    if corners and not boxed:
        free &= free << 1 | free >> 1 | free << W | free >> W | 1 << c.mat
    while m != was:
        was = m
        m |= (m << 1 | m >> 1 | m << W | m >> W | ((m << W + 1 | m << W - 1 | m >> W + 1 | m >> W - 1) if corners else 0)) & free
    return m


def bump(c, s, me, t, d, bodies=()):
    """You walk into what stands on `t`, going `d`. (the court after it, where you stand, what you did) or None if it will not."""
    things, gems = dict(s.things), dict(s.gems)
    k = things.get(t)
    free = firm(c, things, s.up, s.done) & ~bits({*gems, c.mat, me, *bodies})
    if k in OTHER:
        things[t], did, to = OTHER[k], "turn", t
    elif k:
        to = t + d
        if not free >> to & 1:
            return None
        while k != "B" and free >> to + d & 1:
            to += d
        del things[t]
        things[to], me, did = k, t if k == "B" else me, "push" if k == "B" else "roll"
    elif t in c.cups:
        had, to = gems.pop(t, None), t
        if had == s.held:
            return None
        if s.held is not None:
            gems[t] = s.held
        s, did = s._replace(held=had), "take" if s.held is None else "set"
    else:
        return None
    if not walk(c, things, s.up, s.done, me) >> c.mat & 1:       # it will not go where it would shut you in
        return None
    return s._replace(things=tuple(sorted(things.items())), gems=tuple(sorted(gems.items()))), me, (did, t, to)


def reach_for(c, s, me):
    """What you can do with a crystal lying on the ground: take it where you stand, or shove one that lies beside you."""
    gems, things = dict(s.gems), dict(s.things)
    free = firm(c, things, s.up, s.done)
    if me in gems and gems[me] != s.held:
        e = gems.pop(me)
        if s.held is not None:
            gems[me] = s.held
        yield s._replace(gems=tuple(sorted(gems.items())), held=e), ("lift", me, me)
    for d in WAYS:
        t = to = me + d
        gems = dict(s.gems)
        if t in c.cups or t not in gems:
            continue
        for _ in range(SLIDE):
            if not free >> to + d & 1 or to + d in gems:
                break
            to += d
        if to != t:
            gems[to] = gems.pop(t)
            yield s._replace(gems=tuple(sorted(gems.items()))), ("shove", t, to)


def rests(c, s, at):
    """What comes of it once you have done something at `at` and stepped clear: [(how it all lies, where you are, can you walk
    in at the door)]. Usually one. Off a plate you can step to either side of what it held open."""
    lay, sill, out = seen(c, s, at)["lay"], c.door - c.out, []
    here = [(lay, at)]
    if at in c.plates or at in c.slabs:
        free = firm(c, dict(lay.things), lay.up, lay.done)
        here = [(seen(c, lay, at + d)["lay"], at + d) for d in WAYS if free >> at + d & 1]
    for lay, me in here:
        things = dict(lay.things)
        ground = walk(c, things, lay.up, lay.done, me, True)
        if c.lamps:                                # out of the light, so that nothing hangs on where you happen to be
            lit = bits({t for a, b, _, _ in light(c, things, dict(lay.gems), lay.up, lay.done, ())[0] for t in between(a, b)})
            me = low(ground & ~lit & ~c.marked) if ground & ~lit & ~c.marked else me
        lay = seen(c, lay, me)["lay"]
        out.append((lay, low(ground), bool(ground >> sill & 1) and seen(c, lay, sill)["open"]))
    return out


def low(m: int) -> int:
    return (m & -m).bit_length() - 1


def solve(c, cap=200):
    """The fewest things you have to do before you can walk in at the door, as [(where you stand, what you do, to what, which way)].
    Walking is free, standing on a plate is not. None if there is no way, or finding one means looking through more than `cap` courts."""
    back, edge, tried = {}, [], set()
    for lay, me, won in rests(c, c.start, c.mat):
        back[lay, me] = None
        edge.append((lay, me))
        if won:
            return []

    def on(key, act, got, at):
        k = got, low(walk(c, dict(got.things), got.up, got.done, at, True)), at in c.plates and at
        if k in tried:
            return None
        tried.add(k)
        for lay, me, won in rests(c, got, at):
            if won:
                return trail(back, key) + [act]
            if (lay, me) not in back:
                back[lay, me] = key, act
                nxt.append((lay, me))
        return None

    while edge and len(back) < cap:
        nxt = []
        for key in edge:
            s, me = key
            things, gems = dict(s.things), dict(s.gems)
            ground, on_plate = walk(c, things, s.up, s.done, me, True), {}
            for t in sorted(c.plates):
                if ground >> t & 1:
                    on_plate[t] = seen(c, s, t)["lay"]
                    if won := on(key, (t, "stand", t, 0), on_plate[t], t):
                        return won
            for o in sorted(things.keys() | c.cups | gems.keys()):
                if ground >> o & 1 and gems.get(o, s.held) != s.held:
                    for got, (did, what, _) in reach_for(c, on_plate.get(o, s), o):
                        if did == "lift" and (won := on(key, (o, did, o, 0), got, o)):
                            return won
                for d in WAYS:
                    t = o - d
                    if not ground >> t & 1:
                        continue
                    was = on_plate.get(t, s)
                    if o in things or o in c.cups:
                        if (got := bump(c, was, t, o, d)) and (won := on(key, (t, got[2][0], o, d), got[0], got[1])):
                            return won
                    elif got := next((g for g, did in reach_for(c, was, t) if did[:2] == ("shove", o)), None):
                        if won := on(key, (t, "shove", o, d), got, t):
                            return won
        edge = nxt
    return None


def between(a, b) -> range:
    d = (E if b > a else -E) if a // W == b // W else (S if b > a else N)
    return range(a, b + d, d)


def trail(back, k) -> list:
    out = []
    while back[k]:
        k, act = back[k]
        out.append(act)
    return out[::-1]


# ================================================================ making one
class Draft:
    """A court being built backwards. Whatever is put down says which tiles it needs, and which it needs kept clear."""

    def __init__(self, rng, w, h, side, vault, nth=None):
        self.rng, self.w, self.h = rng, w, h
        at = lambda x, y: (y + 3) * W + x + 3      # room on every side for the wall, and for what is behind it
        inner = {at(x, y) for x in range(w) for y in range(h)}
        self.slots = {}                            # places in the wall: {tile: the way it faces}
        for x in range(w):
            self.slots[at(x, -1)], self.slots[at(x, h)] = S, N
        for y in range(h):
            self.slots[at(-1, y)], self.slots[at(w, y)] = E, -E
        walls = [t for t, d in sorted(self.slots.items()) if d == side]
        mouth = rng.choice(walls) if nth is None else walls[nth]
        off = lambda t: abs(t % W - mouth % W) + abs(t // W - mouth // W)
        far = sorted((t for t, d in sorted(self.slots.items()) if d == -vault and 4 <= (t % W if vault in (N, S) else t // W) < 2 + (w if vault in (N, S) else h)), key=off)
        door = rng.choice(far[len(far) // 2:])
        side_ = E if vault in (N, S) else S
        self.c = c = Court(inner, mouth + side, mouth, door, (door + vault, door + vault + side_, door + vault - side_))
        c.out = vault
        self.full = {c.mat, door - vault}          # nothing may stand on these
        self.clear, self.things, self.gems, self.moves = set(), {}, {}, 0
        for t in (mouth, door):
            for q in (t, t + side_, t - side_) if t == door else (t,):
                self.slots.pop(q, None)
        self.start = {}

    def free(self, t) -> bool:
        return t in self.c.floor and t not in self.full and t not in self.clear

    def spot(self, ok=lambda t: True):
        """Any free tile, or None."""
        have = [t for t in sorted(self.c.floor) if self.free(t) and ok(t)]
        return self.rng.choice(have) if have else None

    def ray(self, t, d) -> list:
        """The tiles from `t`, going `d`, that light could cross to reach it."""
        out = []
        while (t := t + d) in self.c.floor and t not in self.full:
            out.append(t)
        return out

    def feed(self, t, d, bends, put="post") -> bool:
        """Bring light to `t`, which it reaches from the side `d`: through so many mirrors, back to a lamp in the wall."""
        c, mirrors, lanes = self.c, [], set()
        for k in range(bends + 1):
            way = self.ray(t, d)
            if any(q in dict(mirrors) for q in way):
                return False
            if k == bends:
                end = way[-1] + d if way else t + d
                if self.slots.get(end) != -d or not way and not k:
                    return False
                lanes.update(way)
                c.lamps[end] = -d
                break
            spots = [i for i, q in enumerate(way) if q not in self.clear and q not in lanes and i + 1 >= min(2, len(way))]
            if not spots:
                return False
            i = self.rng.choice(spots)
            lanes.update(way[:i])
            t = way[i]
            turn = self.rng.choice([q for q in WAYS if q not in (d, -d)])
            mirrors.append((t, next(m for m in BENDS if BENDS[m][-turn] == -d)))      # light comes along -turn and leaves along -d
            d = turn
        if any(q in lanes for q, _ in mirrors):
            return False
        self.slots.pop(end)
        for q, m in mirrors:
            self.full.add(q)
            self.things[q] = m
        self.clear |= lanes
        self.lane = [q for q in sorted(lanes) if q not in self.full]
        self.mirrors = mirrors
        return True

    def eye(self, element, bends, keep=False) -> bool:
        """Something in the wall that wants light of one kind."""
        for t in self.rng.sample(sorted(self.slots), min(4, len(self.slots))):
            d = self.slots.pop(t)
            if self.feed(t, d, bends):
                self.c.eyes[t] = element
                if keep:
                    self.c.keeps.add(t)
                return True
            self.slots[t] = d
        return False

    def split(self, element, bends) -> bool:
        """Two eyes, and a prism that light has to be split by to reach both."""
        c = self.c
        p = self.spot(lambda t: all(t + d in c.floor for d in WAYS))
        if p is None:
            return False
        self.full.add(p)
        c.prisms.add(p)
        axis = self.rng.choice((E, S))
        for d in (axis, -axis):
            way = self.ray(p, d)
            if len(way) > 1 and self.rng.random() < .5:                # one arm of it turns a corner
                t = self.rng.choice(way[1:])
                turn = self.rng.choice([q for q in WAYS if q not in (d, -d)])
                if self.free(t) and t + turn in c.floor:
                    self.full.add(t)
                    self.things[t] = next(m for m in BENDS if BENDS[m][d] == turn)
                    self.clear |= {*way[:way.index(t)]}
                    d, way = turn, self.ray(t, turn)
            end = (way[-1] if way else p) + d
            if self.slots.get(end) != -d or not way:
                return False
            self.clear |= {*way}
            self.slots.pop(end)
            c.eyes[end] = element
        return self.feed(p, self.rng.choice([q for q in WAYS if q not in (axis, -axis)]), bends)

    def cup(self, element, spare=1, gem=True) -> bool:
        """A cup in the light, and a crystal to put in it. Others lie about that will not do."""
        lane = [t for t in self.lane if t not in self.full]
        if not lane:
            return False
        t = self.rng.choice(lane)
        self.c.cups.add(t)
        self.full.add(t)
        return not gem or self.strew(element) and all(self.strew(self.rng.choice([e for e in range(6) if e not in (element, LIGHT, *self.gems.values())])) for _ in range(spare))

    def strew(self, element) -> bool:
        t = self.spot()
        if t is None:
            return False
        self.gems[t] = element
        self.full.add(t)
        return True

    def weight(self, link, kind, pulls) -> bool:
        """A plate, and what weighs it down, drawn away from it one push at a time."""
        t = p = self.spot(lambda t: any(self.free(t + d) and self.free(t + 2 * d) for d in WAYS))
        if t is None:
            return False
        self.c.plates[p] = link
        self.full.add(p)
        was = None
        for _ in range(pulls):
            ok = lambda q: self.free(q) or q == p
            ways = [d for d in WAYS if ok(t - d) and ok(t - 2 * d) and (was is None or d != -was)]
            if not ways:
                break
            d = self.rng.choice(ways)
            if kind == "O":                        # a ball stops only where something stops it
                if self.free(t + d):
                    if t + d in self.clear or t + d == self.c.mat:
                        break
                    self.block(t + d)
                n = 1
                while n < 4 and ok(t - (n + 2) * d) and self.rng.random() < .7:
                    n += 1
                t -= n * d
            else:
                t -= d
            was = d
        if t == p:
            return False
        self.full.add(t)
        self.things[t] = kind
        return True

    def block(self, t):
        """Leave this tile solid ground: a stone that was always there."""
        self.c.floor.discard(t)

    def slab(self, link) -> bool:
        """Something that shuts off the light, unless its plate is held down."""
        lane = [t for t in self.lane if t not in self.full]
        if not lane:
            return False
        t = self.rng.choice(lane)
        self.c.slabs[t] = link
        self.full.add(t)
        return True

    def wheels(self) -> bool:
        """Put one of the mirrors on wheels, and roll it off to where it could have come from."""
        t, m = self.rng.choice(self.mirrors)
        self.full.discard(t)
        q, was = t, None
        for _ in range(self.rng.randrange(1, 3)):
            for d in self.rng.sample([d for d in WAYS if d not in (was, -(was or 0))], 2 if was else 4):
                stop, way = q + d, []
                while len(way) < 4 and (n := q - d * (len(way) + 1)) in self.c.floor and n not in self.full:
                    way.append(n)
                if not way or stop in self.c.floor and stop not in self.full and not self.free(stop) or stop == self.c.door - self.c.out:
                    continue
                if self.free(stop):
                    self.block(stop)
                q, was = self.rng.choice(way), d
                break
            else:
                break
        if q == t:
            return False
        del self.things[t]
        self.things[q] = "c" + m
        self.full.add(q)
        return True

    def water(self, wants) -> bool:
        """A channel across the floor, from a spring in one wall to a basin in another."""
        for _ in range(6):
            a = self.rng.choice(sorted(self.slots))
            t, d, run = a, self.slots[a], [a]
            turn = self.rng.randrange(2, 5) if self.rng.random() < .6 else 99
            while True:
                t += d
                run.append(t)
                if t not in self.c.floor or t in self.full:
                    break
                if len(run) == turn + 1:
                    d = self.rng.choice([q for q in WAYS if q not in (d, -d)])
            if len(run) > 4 and self.slots.get(t) == -d and t != a:
                self.slots.pop(a)
                self.slots.pop(t)
                self.c.run, self.c.wants = tuple(run), wants
                return True
        return False

    def dam(self, veil=None) -> int:
        """Something in the channel: a block to push out of it, or ice, or something growing."""
        have = [t for t in self.c.run[1:-1] if self.free(t)]
        if not have:
            return 0
        t = self.rng.choice(have)
        self.full.add(t)
        if veil is None:
            self.things[t] = "B"
        else:
            self.c.veils[t] = veil
        return t

    def thaw(self, veil, bends) -> bool:
        """Ice or growth in the channel, and light that can be brought to it."""
        t = self.dam(veil)
        return bool(t) and any(self.feed(t, d, bends) for d in self.rng.sample(WAYS, 4))

    def cage(self, element, link=1) -> bool:
        """Shut the crystal that is needed into a corner: stone on one side of it, and a slab on the other."""
        old = next(t for t, e in sorted(self.gems.items()) if e == element)
        self.full.discard(old)
        ends = [t for t in sorted(self.c.floor) if self.free(t) and len(open_ := [t + d for d in WAYS if t + d in self.c.floor]) == 2 and all(q in self.c.floor and self.free(q) for q in (*open_, sum(open_) - t))]
        if not ends:
            return False
        t = self.rng.choice(ends)
        a, b = self.rng.sample([t + d for d in WAYS if t + d in self.c.floor], 2)
        for q in {a, a + b - t} & self.c.floor:    # and nobody slips in by the corner
            self.block(q)
        self.gems[t] = self.gems.pop(old)
        self.c.slabs[b] = link
        self.full |= {t, b}
        return True

    def current(self) -> bool:
        """A cup beside the channel, and a crystal of charge for it."""
        t = self.spot(lambda t: t not in self.c.run and any(t + d in self.c.run[1:-1] for d in WAYS))
        if t is None:
            return False
        self.c.cups.add(t)
        self.full.add(t)
        return self.strew(CHARGE)

    def ruffle(self, n=9) -> bool:
        """Turn some of the mirrors the wrong way: `n` of them, or all there are."""
        posts = [t for t, k in self.things.items() if k in OTHER]
        for t in self.rng.sample(posts, min(n, len(posts))):
            self.things[t] = OTHER[self.things[t]]
        return True

    def stray(self, n) -> bool:
        """Mirrors that have nothing to do with it, as far as anybody can tell."""
        for _ in range(n):
            if (t := self.spot(lambda t: t not in self.c.run)) is not None:
                self.full.add(t)
                self.things[t] = self.rng.choice("/\\")
        return True

    def tangle(self) -> bool:
        """Light that runs right round and meets the first mirror again, on its other side."""
        c, rng = self.c, self.rng
        for _ in range(40):
            f = rng.choice(WAYS)
            p = rng.choice([d for d in WAYS if d not in (f, -f)])
            m = rng.choice(sorted(c.floor))
            i, j, k = (rng.randrange(1, 4) for _ in range(3))
            five = {m: (f, p), m + i * p: (p, -f), m + i * p - j * f: (-f, -p), m - k * p - j * f: (-p, f), m - k * p: (f, p)}
            way, out = self.ray(m, -f), self.ray(m, f)
            a, z = (way[-1] if way else m) - f, (out[-1] if out else m) + f
            if not all(map(self.free, five)) or self.slots.get(a) != f or self.slots.get(z) != -f:
                continue
            things = {t: next(q for q in BENDS if BENDS[q][x] == y) for t, (x, y) in five.items()}
            c.lamps[a] = f
            rays, hits = light(c, things, {}, (), (), ())
            lane = {t for x, y, _, _ in rays for t in between(x, y)} - {a, z}
            if hits != {(z, LIGHT)} or lane & self.full:
                del c.lamps[a]
                continue
            c.eyes[z] = LIGHT
            self.slots.pop(a)
            self.slots.pop(z)
            self.full.update(five)
            self.clear |= lane
            self.things.update(things)
            return self.ruffle(rng.randrange(3, 6))
        return False

    def done(self, kind) -> Court:
        c, spare = self.c, [t for t in sorted(self.c.floor) if self.free(t) and t not in self.c.run and sum(t + d in self.c.floor for d in WAYS) == 2]
        for t in self.rng.sample(spare, min(len(spare), self.rng.randrange(3))):      # and a corner or two was never cleared
            self.block(t)
        c.kind, c.start = kind, Lay(tuple(sorted(self.things.items())), tuple(sorted(self.gems.items())), None, frozenset(), frozenset())
        return c.fix()


COLD = (FIRE, WATER, CHARGE, ICE, ACID)
# every kind of court, how hard it is, and how it is put together. Each step may find no room for itself, and then there is no court
KINDS = {
    # one idea
    "turning": (1, lambda d: d.eye(LIGHT, 2) and d.ruffle()),
    "colour": (1, lambda d: (e := d.rng.choice(COLD)) is not None and d.eye(e, d.rng.randrange(2)) and d.cup(e, 1) and d.ruffle()),
    "weight": (1, lambda d: d.weight(0, "B", d.rng.randrange(2, 5))),
    "dams": (1, lambda d: d.water(WATER) and d.dam() and d.dam()),
    "growth": (1, lambda d: d.water(WATER) and d.thaw(ACID, d.rng.randrange(1, 3)) and d.ruffle()),
    # two
    "corners": (2, lambda d: d.eye(LIGHT, 2 + d.rng.randrange(3)) and d.stray(1) and d.ruffle()),
    "wheels": (2, lambda d: d.eye(LIGHT, 1 + d.rng.randrange(2)) and d.wheels() and d.ruffle(1)),
    "ball": (2, lambda d: d.weight(0, "O", 2 + d.rng.randrange(3))),
    "braziers": (2, lambda d: d.eye(FIRE, d.rng.randrange(2), True) and d.cup(FIRE, 1) and d.eye(FIRE, d.rng.randrange(2), True) and d.cup(FIRE, 0, False) and d.ruffle(1)),
    "prism": (2, lambda d: d.split(LIGHT, 1 + d.rng.randrange(2)) and d.ruffle()),
    "slab": (2, lambda d: d.eye(LIGHT, 1 + d.rng.randrange(2)) and d.slab(1) and d.weight(1, "B", 2) and d.ruffle(1)),
    "thaw": (2, lambda d: d.water(WATER) and d.thaw(ICE, d.rng.randrange(1, 3)) and d.cup(FIRE, 1) and d.ruffle()),
    "current": (2, lambda d: d.water(CHARGE) and d.current() and d.dam()),
    # three
    "tangle": (3, lambda d: d.tangle() and d.stray(1)),
    "split colour": (3, lambda d: (e := d.rng.choice(COLD)) is not None and d.split(e, 2) and d.cup(e, 2) and d.ruffle()),
    "caged": (3, lambda d: (e := d.rng.choice(COLD)) is not None and d.eye(e, 1) and d.cup(e, 1) and d.cage(e) and d.weight(1, "B", 2) and d.ruffle()),
    "thaw and charge": (3, lambda d: d.water(CHARGE) and d.thaw(ICE, 1) and d.cup(FIRE, 0) and d.current() and d.ruffle()),
    "wheels and slab": (3, lambda d: d.eye(LIGHT, 2) and d.slab(1) and d.wheels() and d.weight(1, "B", 1) and d.ruffle(1)),
    "ball and light": (3, lambda d: d.eye(LIGHT, 2) and d.slab(1) and d.weight(1, "O", 2) and d.ruffle()),
    "two prisons": (3, lambda d: d.water(WATER) and d.thaw(ICE, 1) and d.cup(FIRE, 0) and d.cage(FIRE) and d.weight(1, "B", 2) and d.ruffle()),
}

SIZE = {1: ((5, 4), (4, 5), (5, 5), (6, 4)), 2: ((6, 4), (5, 5), (6, 5), (7, 4)), 3: ((7, 5), (6, 5), (6, 6), (8, 5))}
MOVES = {1: (2, 5), 2: (2, 7), 3: (3, 12)}


def court(rng, kind, w, h, side, vault, nth=None):
    """One court of this kind, or None if it did not come out: every one that does has been played to its end."""
    hard, build = KINDS[kind]
    d = Draft(rng, w, h, side, vault, nth)
    if not build(d):
        return None
    c = d.done(kind)
    if seen(c, c.start, c.mat)["eyes"] or c.mat not in c.floor or c.door - vault not in c.floor:
        return None
    plan = solve(c)
    if plan is None or not MOVES[hard][0] <= len(plan) <= MOVES[hard][1]:
        return None
    c.best, c.plan = len(plan), tuple(plan)
    return c



# ================================================================ standing them in a world
GOODS = ("choice", "matter", "sparks", "life", "window", "page")
APART = 16                             # how far from each other they stand
WAY = {"l": E, "h": -E, "j": S, "k": N}
NOUN = {"/": "mirror", "\\": "mirror", "c/": "mirror", "c\\": "mirror", "B": "block", "O": "ball"}


SIDES = {-W: 1, 1: 2, W: 4, -1: 8}                 # the sides of a tile, as the picture counts them


def wires(c) -> list:
    """The lines let into the floor, from whatever is wanted to what it opens: [(tile, the sides it runs to, whose it is, how far
    from the end)]. They run together where they meet. Only the picture asks for this, and it never changes."""
    ends = {c.door: [*sorted(c.eyes), *sorted(t for t, k in c.plates.items() if not k), *c.run[-1:]]}
    for t, k in sorted(c.slabs.items()):
        ends[t] = [q for q, n in sorted(c.plates.items()) if n == k]
    out, used = [], set()
    fixed = {*c.eyes, *c.plates, *c.slabs, *c.lamps, *c.cups, *c.prisms, *c.veils, *c.run, c.mat}
    for end, begin in ends.items():
        cost, back, edge = {end: 0}, {}, [(0, end)]
        while edge:                                # the way that keeps clear of whatever stands there, if there is one
            n, t = heappop(edge)
            for d in WAYS:
                q, m = t + d, n + 1 + 20 * (t + d in fixed) + 5 * (t + d in used)
                if (q in c.floor or q in begin) and m < cost.get(q, 999) and (t not in begin or t in c.floor):
                    cost[q], back[q] = m, t
                    heappush(edge, (m, q))
        sides, whose = {}, {}
        for b in begin:
            t = b
            while t in back:
                to = back[t]
                sides[t] = sides.get(t, 0) | SIDES[to - t]
                sides[to] = sides.get(to, 0) | SIDES[t - to]
                whose.setdefault(t, []).append(b)
                t = to
        for t in sorted(sides.keys() - {end, *begin}):
            out.append((t, sides[t], tuple(whose[t]), cost[t]))
            used.add(t)
    return out


class Locks(Toy):
    name = "locks"

    def courts(self, g) -> list:
        return g.level.__dict__.get("toys", {}).get(self.name, {}).get("courts", ())

    def solid(self, g) -> set:
        return g.level.__dict__.get("shut", ())

    # ------------------------------------------------------------ where
    def place(self, g, rooms):
        here = self.at(g)
        here.clear()
        here["courts"], g.level.shut = [], set()
        world = g.lands.get(g.land)
        if world is None or not world.get("notes"):
            return
        rng, notes = self.rng(g), len(world["notes"])
        ground = Ground(g)
        for i in range(1 + (notes > 4) + (notes > 10) + (notes > 16) if g._on_surface() else rng.randrange(2)):
            hard = 1 + min(2, (g.relit + 3 * (world.get("deep", 1) - 1) + 2 * i) // 5)
            tried = 0
            for x, y, side, vault, w, h, nth, dig in ground.sites(rng, hard, here["courts"], i == 0):
                had = {c.kind for c in here["courts"]}
                for _ in range(6):
                    tried += 1                     # the hard ones take a while to think of: after enough of them, an easy one
                    level = hard if tried < 9 else 1
                    kind = rng.choice([k for k, (n, _) in KINDS.items() if n == level and k not in had])
                    if c := court(rng, kind, w, h, side, vault, nth):
                        break
                if c is not None and c.shape not in {o.shape for o in here["courts"]}:
                    c.o, c.dig, c.hard = (x, y), dig, level
                    left = [k for k in GOODS if k not in {o.good for o in here["courts"]}]
                    c.good = rng.choice(left)
                    c.picks = tuple(rng.sample(range(6), 3))
                    ground.carve(c)
                    here["courts"].append(c)
                    here.update(dict.fromkeys(c.tiles, 1))
                    break
        shards, know = g.system("structures").crystals, g.system("knowledge")
        for c in here["courts"]:
            c.lay = c.start
            for t, e in c.start.gems:
                if t not in c.cups:
                    shards[c.xy(t)], g.level.bodies[c.xy(t)] = 0, e
            c.view = seen(c, c.start, c.mouth)
            c.lay = c.view["lay"]
        self.shut(g)
        if know is not None and not hasattr(know, "_past"):            # a shut door is not a window
            know._past = know._occludes
            know._occludes = lambda g, x, y: (x, y) in g.level.__dict__.get("doors", ()) or know._past(g, x, y)

    def shut(self, g):
        """Which tiles nobody can walk onto, now. Everybody asks this all the time, so it is worked out only when something moves."""
        out, doors = set(), set()
        for c in self.courts(g):
            things = dict(c.lay.things)
            firm_ = firm(c, things, c.lay.up, c.lay.done)
            out.update(c.xy(t) for t in c.floor if not firm_ >> t & 1)
            out.update(c.xy(t) for t in c.niches)
            if not c.open:
                doors.update((c.xy(c.door), *c.back[-1:]))
        g.level.shut, g.level.doors = out | doors, doors

    # ------------------------------------------------------------ a turn
    def inside(self, g, c):
        """Which tile of this court you are on, or none of them."""
        return c.tile((g.player.x, g.player.y))

    def look(self, g, c):
        """Read the court off the ground: what lies in it is the game's own, and anybody can have moved it."""
        loads = g.loads
        gems = {**{t: e for t, e in c.lay.gems if t in c.cups}, **{t: loads[c.xy(t)] for t in sorted(c.floor) if c.xy(t) in loads}}
        return c.lay._replace(gems=tuple(sorted(gems.items())), held=g.held)

    def turn(self, g):
        me = (g.player.x, g.player.y)
        near = [c for c in self.courts(g) if max(map(abs, g.off(me, c.xy(c.mat)))) < 14]
        g.level.yours = set()
        if not near:
            return
        alarm = bool(g.marks) or any(getattr(a, "awake", False) and max(map(abs, g.off(me, (a.x, a.y)))) < 10 for a in g.actors)
        booms = [b for f in g.fx if f["t"] == "boom" for b in f["tiles"]]
        moved = False
        for c in near:
            was, lay, at = c.view, self.look(g, c), self.inside(g, c)
            for x, y, n, has, *_ in booms if c.veils else ():          # a blast does what light does
                for t, e in c.veils.items():
                    v = c.xy(t)
                    if n and has >> UNDOES[e] & 1 and abs(v[0] - x) + abs(v[1] - y) < 2:
                        lay = lay._replace(done=lay.done | {t})
            bodies = tuple(t for a in g.actors if (t := c.tile((a.x, a.y))) is not None)
            v = c.view = seen(c, lay, c.mouth if at is None else at, bodies, alarm or c.over)
            c.lay, had = v["lay"], c.open
            g.level.yours |= {c.xy(t) for t in yours(c, c.lay, at, bodies, alarm or c.over)}
            kept = {c.door, *c.vault} & {at, *bodies} or {*c.back} & {me, *((a.x, a.y) for a in g.actors)}
            c.open = c.over or v["open"] or c.open and (alarm or bool(kept))
            for t in sorted(v["lay"].done - was["lay"].done):
                g.fx.append(dict(t="lock", what="melt" if t in c.veils else "light", at=list(c.xy(t))))
            if c.open != had:
                g.fx.append(dict(t="lock", what="open" if c.open else "close", at=list(c.xy(c.door))))
                if c.open and not c.given:
                    self.stock(g, c)
            moved = moved or v["lay"] != was["lay"] or c.open != had
            if c.given and c.good == "choice" and not c.taken:         # one of them, not all
                shards = g.system("structures").crystals
                left = [q for q in map(c.xy, c.vault) if q in shards]
                if len(left) < 3:
                    c.taken = True
                    for q in left:
                        del shards[q]
                        g.level.bodies.pop(q, None)
                        g.fx.append(dict(t="lock", what="gone", at=list(q)))
        if moved:
            self.shut(g)

    def stock(self, g, c):
        """What was behind the door."""
        c.given = True
        if c.good == "choice":
            for t, e in zip(c.vault, c.picks):
                if g.actor_at(*c.xy(t)) is None:
                    g.system("structures").crystals[c.xy(t)], g.level.bodies[c.xy(t)] = 0, e
        elif c.good == "page":
            told = g.system("history")
            if told is not None and told.read < len(told.lore):
                told.ground[c.xy(c.vault[0])] = told.lore[told.read]
            else:
                c.good = "matter"

    def entered(self, g, at):
        for c in self.courts(g):
            t = c.tile(at)
            if (t is None or t not in (c.door, *c.vault)) and at not in c.back:
                continue
            if not c.over:                         # once you have been through it, it stays open
                c.over = True
                g.fx.append(dict(t="lock", what="stay", at=list(c.xy(c.door))))
            if t == c.vault[0] and c.given and not c.taken and c.good in ("matter", "sparks", "life", "window"):
                c.taken = True
                n = {"matter": 4 + 2 * c.hard, "sparks": g.most(), "life": 6 + 3 * c.hard, "window": 0}[c.good]
                if c.good == "matter":
                    g.system("salvage").inventory(g).add({"scrap": n})
                    g.log(f"You find {n} matter, put by for somebody.")
                elif c.good == "sparks":
                    g.sparks = g.most()
                    g.log("You find a box of matches, and all your sparks are back.")
                elif c.good == "life":
                    g._mend(n)
                    g.log(f"You find something warm to drink. It mends you {n}.")
                out = dict(t="lock", what="find", at=list(at), good=c.good, n=n)
                if c.good == "window":
                    out["tiles"] = self.window(g)
                    g.log("You find a window. It does not look out on this place, but on another part of it.")
                g.fx.append(out)

    def window(self, g) -> list:
        """The ground about the nearest dark room you have not laid eyes on, as if you had been there."""
        know, me = g.system("knowledge"), (g.player.x, g.player.y)
        had = know.seen.setdefault(g.floor, set())
        spots = [(a.x, a.y) for a in g.holders.values()] or [*g.ways] or [me]
        x, y = min(spots, key=lambda q: (q in had, max(map(abs, g.off(me, q))), q))
        new = {g.lap((x + i, y + j)) for i in range(-10, 11) for j in range(-8, 9) if i * i + j * j * 1.5 < 100}
        new = {q for q in new if 0 <= q[0] < g.level.w and 0 <= q[1] < g.level.h}
        had |= new
        return sorted(q[1] * g.level.w + q[0] for q in new)

    # ------------------------------------------------------------ your hands
    def bump(self, g, at, way):
        c = next(c for c in self.courts(g) if at in c.tiles)
        t, me = c.tile(at), self.inside(g, c)
        got = me is not None and t is not None and 0 in way and bump(c, self.look(g, c), me, t, way[0] + W * way[1], self.bodies(g, c))
        if not got:
            if at in g.level.doors:
                g.log("It is shut. " + ("It opens from the other side." if at in c.back else self.wanting(c)))
            return False
        was, held, stood = c.lay, g.held, (g.player.x, g.player.y)
        c.lay, to, (did, a, b) = got
        g.held, (g.player.x, g.player.y) = c.lay.held, c.xy(to)
        self.shut(g)
        if g.marks and not g.fair():
            c.lay, g.held, (g.player.x, g.player.y) = was, held, stood
            self.shut(g)
            g.log("Not now. It would leave you no way out.")
            return False
        g.run, g.stepped = 0, False
        g.fx.append(dict(t="lock", what=did, at=list(c.xy(a)), to=list(c.xy(b))))
        g.pass_turn()
        return True

    def bodies(self, g, c) -> tuple:
        return tuple(t for a in g.actors if (t := c.tile((a.x, a.y))) is not None)

    def wanting(self, c) -> str:
        need = [f"{ELEMENTS[e]} in {'the brazier' if t in c.keeps else 'its eye'}" for t, e in sorted(c.eyes.items()) if t not in c.view["eyes"]]
        need += ["a weight on its plate"] * any(k == 0 for k in c.plates.values()) + ([f"{ELEMENTS[c.wants]} in its basin"] if c.run else [])
        return f"It wants {' and '.join(dict.fromkeys(need))}." if need else ""

    def act(self, g):
        """The cord at the way in. Everything that was in here goes back to where it was."""
        c = self.corded(g)
        if c is None:
            return False
        shards = g.system("structures").crystals
        have = [e for _, e in self.look(g, c).gems if _ in c.cups or c.xy(_) in shards]
        want = [e for _, e in c.start.gems]
        for t in c.floor:
            if c.xy(t) in shards:
                del shards[c.xy(t)]
                g.level.bodies.pop(c.xy(t), None)
        for e in have:
            if e in want:
                want.remove(e)
            elif g.held is None:                   # what you brought here yourself comes back to your hand
                g.held = e
        if g.held in want:                         # and what you took from here goes back too
            g.held = None
        for t, e in c.start.gems:
            if t not in c.cups:
                shards[c.xy(t)], g.level.bodies[c.xy(t)] = 0, e
        c.lay = c.start._replace(held=g.held)
        self.shut(g)
        g.fx.append(dict(t="lock", what="cord", at=list(c.xy(c.mat))))
        g.pass_turn()
        return True

    def corded(self, g):
        """The court whose cord hangs over you, if pulling it would change anything and nobody else is in there."""
        for c in self.courts(g):
            if self.inside(g, c) == c.mat and not c.over and not self.bodies(g, c) and (c.lay.things != c.start.things or c.lay.done or self.look(g, c).gems != c.start.gems):
                return c
        return None

    def can(self, g):
        out = []
        for c in self.courts(g):
            if (me := self.inside(g, c)) is None:
                continue
            lay, others = self.look(g, c), self.bodies(g, c)
            things, gems = dict(lay.things), dict(lay.gems)
            for k, d in WAY.items():
                t = me + d
                if t not in things and t not in c.cups or not (got := bump(c, lay, me, t, d, others)):
                    continue
                did = got[2][0]
                words = f"{did.capitalize()} the {NOUN[things[t]]}" if t in things else f"Set your crystal of {ELEMENTS[lay.held]} in the cup" + (f", and take the one of {ELEMENTS[gems[t]]}" if t in gems else "") if did == "set" \
                    else f"Take the crystal of {ELEMENTS[gems[t]]} out of the cup"
                out.append([k, "move", k, words, False])
            if self.corded(g) is c:
                out.append(["a", "act", None, "Pull the cord: everything in here goes back", False])
        return out

    # ------------------------------------------------------------ the picture
    def show(self, g, known):
        out = []
        for i, c in enumerate(self.courts(g)):
            if not known & c.tiles:
                continue
            v, lay = c.view, c.lay
            put = lambda tiles, *more: [[*c.xy(t), *(f(t) for f in more)] for t in tiles if c.xy(t) in known]
            things, gems = dict(lay.things), dict(lay.gems)
            on = lambda t: t in v["eyes"] if t in c.eyes else v["full"] and (c.wants == WATER or v["live"]) if t in c.run else t in things or t in gems or t == self.inside(g, c) or t in self.bodies(g, c)
            if c.lines is None:
                c.lines = wires(c)
            out.append(dict(
                n=i, kind=c.kind, over=c.over, inside=self.inside(g, c) is not None, moved=self.corded(g) is c, things=put(sorted(things), things.get), mat=[*c.xy(c.mat), c.mat - c.mouth],
                lamps=put(sorted(c.lamps), c.lamps.get), eyes=put(sorted(c.eyes), lambda t: ELEMENTS[c.eyes[t]], lambda t: t in v["eyes"], lambda t: t in c.keeps, lambda t: next((d for d in WAYS if t + d in c.floor), S)),
                cups=put(sorted(c.cups), lambda t: ELEMENTS[gems[t]] if t in gems else ""), prisms=put(sorted(c.prisms)),
                plates=put(sorted(c.plates), c.plates.get, lambda t: t in things or t in gems or t == self.inside(g, c) or t in self.bodies(g, c)),
                slabs=put(sorted(c.slabs), c.slabs.get, lambda t: t in lay.up, lambda t: sum(n for d, n in SIDES.items() if t + d in c.slabs or t + d not in c.floor)), veils=put(sorted(c.veils), lambda t: ELEMENTS[c.veils[t]], lambda t: t in lay.done),
                run=put(c.run, lambda t: t in v["wet"] or t == c.run[0] or v["full"]), live=v["live"], wants=ELEMENTS[c.wants] if c.run else "",
                door=put([c.door], lambda t: c.open, lambda t: c.out), back=[[*q, c.open] for q in c.back[-1:] if q in known],
                good=[*c.xy(c.vault[0]), c.good] if c.given and not c.taken and c.xy(c.vault[0]) in known and c.good in ("matter", "sparks", "life", "window") else None,
                wires=[[*c.xy(t), n, ELEMENTS[c.eyes[b[0]]] if len(b) == 1 and b[0] in c.eyes else "", all(map(on, b)), far] for t, n, b, far in c.lines if c.xy(t) in known],
                rays=[[*c.xy(a), *c.xy(b), ELEMENTS[e], n] for a, b, e, n in v["rays"] if c.xy(a) in known or c.xy(b) in known]))
        return out or None


class Ground:
    """Where a world has room for a court: solid rock beside ground you can walk, or failing that ground so open that a
    wall could go up in the middle of it and nobody have to go round."""

    def __init__(self, g):
        self.g, level = g, g.level
        self.level, self.w, self.h = level, level.w, min(level.h, getattr(level, "below", level.h) - 1)
        rock = lambda x, y: level.tiles[y][x] == "#" and (x, y) not in low
        low = getattr(level, "low", ())
        self.rock = None if getattr(level, "loop", None) else self.sums(lambda x, y: not rock(x, y))
        steps = getattr(level, "steps", {})
        keep = [*g._gates, *getattr(level, "spots", {}).values(), *getattr(level, "fronts", {}).values(), (g.player.x, g.player.y), *([g.gift] if g.gift else ())]
        near = {(x + i, y + j) for x, y in keep for i in range(-3, 4) for j in range(-3, 4)}
        room = set().union(*(p.cells for p, _ in g._places)) if g._on_surface() else {(x, y) for r in level.rooms for x in range(r.x, r.x + r.w) for y in range(r.y, r.y + r.h)}
        busy = g._busy() | near | steps.keys() | {*steps.values(), *(c for b in getattr(level, "kept", {}).get("bays", ()) for c in b)}      # a bay is one only while its ends are shut
        self.no = busy
        self.floor = self.sums(lambda x, y: level.tiles[y][x] != "." or (x, y) in busy or (x, y) in room)

    def sums(self, bad) -> list:
        out = [[0] * (self.w + 1)]
        for y in range(self.h):
            out.append([a + b for a, b in zip(out[-1], accumulate((bad(x, y) for x in range(self.w)), initial=0))])
        return out

    def clear(self, table, x0, y0, x1, y1) -> bool:
        return x0 >= 0 and y0 >= 0 and x1 < self.w and y1 < self.h and not table[y1 + 1][x1 + 1] - table[y0][x1 + 1] - table[y1 + 1][x0] + table[y0][x0]

    def sites(self, rng, hard, others, first):
        """Places for a court of this size, a few dozen at most: (where it starts, the way in, the way to the door, how wide, how
        high, which tile of its wall is the way in, what has to be dug to reach it). For the first one, near where you arrive."""
        tiles, me, out = self.level.tiles, (self.g.player.x, self.g.player.y), []
        if self.rock:
            for y in range(1, self.h - 1):
                for x in range(1, self.w - 1):
                    if tiles[y][x] != "#" and (x, y) not in self.no:
                        out += [(x, y, d, i, j) for d, i, j in ((E, 1, 0), (-E, -1, 0), (S, 0, 1), (N, 0, -1)) if tiles[y + j][x + i] == "#"]
            rng.shuffle(out)
            if first:
                out.sort(key=lambda q: (abs(q[0] - me[0]) + abs(q[1] - me[1])) // 12)
        found = 0
        for n in range(700):
            w, h = rng.choice(SIZE[hard])
            if n < min(500, len(out)):
                x, y, side, i, j = out[n]
                vault, k = rng.choice([d for d in WAYS if d != -side]), rng.randrange(3)
                nth = rng.randrange(w if side in (N, S) else h)
                mx, my = x + i * (k + 1), y + j * (k + 1)
                ox, oy = (mx - 3 - nth, my - (2 if j > 0 else 3 + h)) if j else (mx - (2 if i > 0 else 3 + w), my - 3 - nth)
                dig, table, rim = [(x + i * q, y + j * q) for q in range(1, k + 1)], self.rock, 0
            else:                                  # nowhere to dig: in the open, with a step of clear ground all round it
                if n < 500 or self.w < w + 12 or self.h < h + 12:
                    continue
                side, dig, table, rim = rng.choice(WAYS), (), self.floor, 1
                vault, nth = rng.choice([d for d in WAYS if d != -side]), rng.randrange(w if side in (N, S) else h)
                ox, oy = rng.randrange(3, self.w - w - 7), rng.randrange(3, self.h - h - 7)
            box = [ox + 2 - 2 * (vault == -E), oy + 2 - 2 * (vault == N), ox + 3 + w + 2 * (vault == E), oy + 3 + h + 2 * (vault == S)]
            if not self.clear(table, box[0] - rim, box[1] - rim, box[2] + rim, box[3] + rim):
                continue
            if dig and not all(self.clear(table, q[0] - abs(j), q[1] - abs(i), q[0] + abs(j), q[1] + abs(i)) for q in dig):
                continue
            at = (ox + 3 + w // 2, oy + 3 + h // 2)
            if any(max(map(abs, self.g.off(at, o.xy(o.mat)))) < APART for o in others):
                continue
            found += 1
            yield ox, oy, side, vault, w, h, nth, dig
            if found > 11:
                return

    def carve(self, c):
        """Cut it out of the rock, or build it where there is none, and pave it."""
        tiles, wild = self.level.tiles, getattr(self.level, "wild", set())
        c.niches = {*c.lamps, *c.eyes, *c.run[:1], *c.run[-1:]}
        inner = {c.xy(t) for t in (*c.floor, c.mouth, c.door, *c.vault, *c.niches)} | {*c.dig}
        ring = {(x + i, y + j) for x, y in map(c.xy, (*c.floor, c.door, *c.vault)) for i in (-1, 0, 1) for j in (-1, 0, 1)} - inner
        for x, y in ring:
            tiles[y][x] = "#"
        for x, y in inner:
            tiles[y][x] = "\u2591"
        c.back = self.through(c) if self.rock else ()
        for x, y in c.back:
            tiles[y][x] = "\u2591"
        c.tiles = inner | {*c.back}
        wild -= inner | ring | {(x + i, y + j) for x, y in c.back for i in (-1, 0, 1) for j in (-1, 0, 1)}
        self.g._weather_suppressed.update(dict.fromkeys(c.tiles, 1 << 30))

    def through(self, c) -> tuple:
        """Another way out of the vault, if it comes to ground a long walk from here: a short cut, once the door is open."""
        tiles, (x, y) = self.level.tiles, c.xy(c.vault[0])
        i, j = {E: (1, 0), -E: (-1, 0), S: (0, 1), N: (0, -1)}[c.out]
        dig = []
        for _ in range(5):
            x, y = x + i, y + j
            if not (0 < x < self.w - 1 and 0 < y < self.h - 1):
                return ()
            if tiles[y][x] != "#":
                break
            if (x, y) in getattr(self.level, "low", ()) or tiles[y + i][x + j] != "#" or tiles[y - i][x - j] != "#":
                return ()
            dig.append((x, y))
        else:
            return ()
        if (x, y) in self.no or not dig:
            return ()
        far, edge, n = {c.xy(c.mat)}, [c.xy(c.mat)], 0
        while edge and n < 16:                     # nearer than this and it saves nobody anything
            edge = [q for a, b in edge for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)) if tiles[q[1]][q[0]] != "#" and q not in far and not far.add(q)]
            n += 1
        return () if (x, y) in far or not edge else tuple(dig)


TOYS = [Locks]
