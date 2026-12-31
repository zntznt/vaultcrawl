"""All in one go. Some crystals lie about. Two are of one colour, and they are the only spark there is: in one line they go off, with all between
them. What a burst reaches goes off in its turn, and so on. All of them have to go in one such run, and the box counts the shoves.

Nothing here is its own: `heft` says where a shove ends, web/toys/lines.py what meets in a line, `goes` and `spread` how far each burst reaches,
and `step` in web/marks.py which of them undo each other. The box only counts: shoves, and what went off since the last pause.
"""
from __future__ import annotations

from web.marks import ACID, CHARGE, CORNERS, ELEMENTS, FIRE, ICE, LIGHT, ORTH, WATER, beside, on, step, worn
from web.puzzles import Puzzle

MANY = {1: ((1, 0, 0), 2), 2: ((1, 0, 0, 0), 3), 3: ((1, 1, 0, 0), 3)}      # by how hard it is: which colours there are (1 for one that is there twice), and how many shoves
HUES = (FIRE, WATER, ICE, ACID, LIGHT)         # no charge: it leaps to whatever is in sight, and there is nothing left to think about
BOXES, TRIES = 4, 1000
PAUSE = 3                                     # so many turns with nothing going off, and that run is over
ROUND = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))


class Board:
    """The same shoves and the same bursts as in the game, reckoned on a dict {tile: element}, and nothing is touched."""

    def __init__(self, g):
        self.g, self._far, self._met, self._free = g, {}, {}, {}

    def free(self, c) -> bool:
        if c not in self._free:
            self._free[c] = self.g.level.walkable(*c) and c not in self.g._gates and c not in self.g.steps
        return self._free[c]

    def shoves(self, lie, paired=False) -> list:
        """[(what lies there, which way, where it ends, was it pulled)], as `heft` and `hauled` have it. Or only of what has another of its colour."""
        from web.relight import SLIDE
        out, have = [], [*lie.values()]
        for c in sorted(c for c in lie if not paired or have.count(lie[c]) > 1):
            for way in ROUND:
                to = c
                for _ in range(SLIDE if self.free((c[0] - way[0], c[1] - way[1])) else 0):
                    n = (to[0] + way[0], to[1] + way[1])
                    if n in lie or not self.free(n):
                        break
                    to = n
                if to != c:
                    out.append((c, way, to, False))
                me, n = (c[0] + way[0], c[1] + way[1]), (c[0] + 2 * way[0], c[1] + 2 * way[1])
                if me not in lie and n not in lie and self.free(me) and self.free(n):
                    out.append((c, way, me, True))
        return out

    def meets(self, lie, c):
        """What this one finds in its line, and the squares between."""
        from web.toys.lines import MEET
        if c not in self._met:
            self._met[c] = lines = []
            for i, j in ORTH:
                line, t = [], c
                while len(line) < MEET and self.g.level.walkable(*(t := (t[0] + i, t[1] + j))):
                    line.append(t)
                lines.append(line)
        found = [(i, t, line[:i]) for line in self._met[c] for i, t in enumerate(line) if lie.get(t) == lie[c]]
        return min(found)[1:] if found else None

    def reach(self, c, e) -> frozenset:
        """Where something has to lie to be set off by this, if nothing undoes it on the way."""
        from web.relight import THROW
        if (c, e) not in self._far:
            g, hit = self.g, {*self.g.spread(c, e)}
            if e == ACID:                          # and it splashes on from each of them
                hit |= {(x + i * k, y + j * k) for x, y in hit for i, j in CORNERS for k in range(1, 2 + on(g.law, c).splash)}
            near = {n for t in hit for n in (t, *beside(t))}
            if e == CHARGE:
                near |= {n for x in range(c[0] - THROW, c[0] + THROW + 1) for y in range(c[1] - THROW, c[1] + THROW + 1) if (n := (x, y)) != c and g.level.walkable(x, y) and g._sees(c, n)}
            self._far[c, e] = frozenset(near)
        return self._far[c, e]

    def most(self, lie, first, mid=()) -> int:
        """How many could go with these, if none undid another: quick, and never too few."""
        left, todo = {c for c in lie if c not in first}, [*first]
        near = {n for t in mid for n in (t, *beside(t))}
        for c in todo:
            near |= self.reach(c, lie[c])
            more = [n for n in left if n in near]
            left.difference_update(more)
            todo += more
        return len(todo)

    def goes(self, lie, first, mid=(), me=None) -> list:
        """What does go, link by link, turn after turn as in the game: [[tiles], ...]. `me` is where you stand, and stay."""
        from web.relight import THROW
        g, left, out, fumes = self.g, dict(lie), [], []
        marks, wet, law, power = {}, g.wet(), g.law, g.force()

        def lay(seeds):
            nonlocal marks
            if me:
                marks = g._fit(marks, wet, me, g._seeds(seeds), set()) or marks
            else:
                g._seeds(seeds)(marks)

        def burst(these):
            link = []
            for c in these:
                todo, seeds = [c], []
                for c in todo:
                    if c in left:
                        e = left.pop(c)
                        link.append(c)
                        seeds += [(t, e, power) for t in g.spread(c, e)]
                        if e == CHARGE:
                            todo += [n for n in sorted(left) if max(abs(n[0] - c[0]), abs(n[1] - c[1])) <= THROW and g._sees(c, n)]
                        elif e == ACID:
                            fumes.append([c, 2])
                if seeds:
                    lay(seeds)
            if link:
                out.append(link)
        burst(first)
        if mid:
            lay([(t, lie[first[0]], power) for t in mid])
        while marks or fumes:
            marks, wet, gone = step(marks, wet, law)
            law = worn(law, gone)
            burst([c for c in sorted(left) if any(gone.get(t, (0,))[0] for t in (c, *beside(c)))])
            for f in fumes:
                lay([(t, ACID, power) for t in (f[0], *beside(f[0]))])
                f[1] -= 1
            fumes[:] = [f for f in fumes if f[1] > 0]
        return out

    def after(self, lie, move) -> tuple:
        """How it lies then, and what goes off: (both of them, the squares between), or None."""
        c, _, to, _ = move
        lie = dict(lie)
        lie[to] = lie.pop(c)
        met = self.meets(lie, to)
        return lie, met and ((to, met[0]), met[1])

    def ways(self, lie, n):
        """The ways to have all of it go in at most `n` shoves, the shortest first, each a list of moves. The same lay is looked at once."""
        now, had = [(lie, [])], {frozenset(lie.items())}
        for k in range(n):
            then = []
            for was, path in now:
                for m in self.shoves(was, k == n - 1):
                    new, met = self.after(was, m)
                    if met:
                        if self.all_go(new, met, m):
                            yield [*path, m]
                    elif k < n - 1 and (key := frozenset(new.items())) not in had:
                        had.add(key)
                        then.append((new, [*path, m]))
            now = then

    def all_go(self, lie, met, move) -> bool:
        c, way, to, pulled = move
        me = (to[0] + way[0], to[1] + way[1]) if pulled else (c[0] - way[0], c[1] - way[1])
        return self.most(lie, *met) == len(lie) and sum(map(len, self.goes(lie, *met, me))) == len(lie)

    def best(self, lie) -> int:
        """The most that hang together as they lie: set one off, and so many go."""
        return max((sum(map(len, self.goes(lie, [c]))) for c in sorted(lie)), default=0)

    # ---------------------------------------------------------------- made from its end
    def back(self, lie, c) -> list:
        """The shoves that could have brought this one here."""
        from web.relight import SLIDE
        out = []
        for way in ROUND:
            n, t = (c[0] + way[0], c[1] + way[1]), c
            held = n in lie or not self.free(n)
            for k in range(1, SLIDE + 1):
                t = (t[0] - way[0], t[1] - way[1])
                if t in lie or not self.free(t):
                    break
                if (held or k == SLIDE) and self.free((t[0] - way[0], t[1] - way[1])):
                    out.append((k, t, way, c, False))
                elif k == 1 and not held:
                    out.append((k, t, way, c, True))
        return out

    def draft(self, rng, cells, colours, n):
        """A lay that comes out in `n` shoves, and the shoves. Two of a colour in line, the others where it reaches them, and then each slid back to where it came from."""
        a, e, inside = rng.choice(cells), colours[0], {*cells}
        self.meets({a: e}, a)
        m = rng.choice([t for line in self._met[a] for t in line if t in inside] or [a])
        if a == m or not (met := self.meets(lie := {a: e, m: e}, a)):
            return None
        near = {n for t in met[1] for n in (t, *beside(t))} | self.reach(a, e) | self.reach(m, e)
        for f in colours[2:]:
            if not (free := sorted((near & inside).difference(lie))):
                return None
            lie[c := rng.choice(free)] = f
            near |= self.reach(c, f)
        end, c, path, left = (lie, ((a, m), met[1])), a, [], {*lie}
        for k in range(n):
            if not (came := self.back(lie, c)):
                return None
            move = max(rng.sample(came, min(3, len(came))))[1:]      # rather from far off
            lie = dict(lie)
            lie[move[0]] = lie.pop(c)
            if move[0] not in inside or any(self.meets(lie, t) for t in lie):
                return None
            path.insert(0, move)
            left.discard(c)
            c = rng.choice(sorted(left))
        return lie, path, end

    def thinks(self, lie, path, end) -> bool:
        """Is there something to work out? Not if nearly all of it hangs together already, or fewer shoves do it, or one crystal thrown among the others,
        and not if there is no wrong spark to be struck at once."""
        many = len(lie)
        if any(self.most(lie, [c]) > many - 2 for c in lie) or not self.all_go(*end, path[-1]) or not any(self.after(lie, m)[1] for m in self.shoves(lie, True)) \
                or next(self.ways(lie, len(path) - 1), None):
            return False
        for c, e in lie.items():
            left = {t: f for t, f in lie.items() if t != c}
            if any(self.most({**left, t: e}, [t]) == many for t in self._met if t not in left):
                return False
        return True


class Heave(Puzzle):
    name = "shove"
    word = "All in one go"
    sizes = ((9, 6), (6, 9), (7, 5), (5, 7), (5, 5))      # the first two only for the hard ones: they want room

    def lay(self, g, rng, at, size, hard):
        (x, y), (w, h) = at, size
        if hard < 2 and w * h > 35:
            return None
        cells = [(i, j) for j in range(y - 1, y + h + 1) for i in range(x - 1, x + w + 1)]
        out = lambda c: [t for t in beside(c) if t not in cells and g.level.walkable(*t)]
        way_in = [c for c in cells if out(c)]
        apart = lambda c, d: max(abs(c[0] - d[0]), abs(c[1] - d[1]))
        spots = [c for c in cells if all(apart(c, d) > 1 for d in way_in)]
        if not spots or g.wet() & {*cells}:
            return None
        for level in range(hard, 0, -1):
            n = MANY[level][1]
            for _ in range(BOXES):
                box = rng.choice(spots)
                g.level.tiles[box[1]][box[0]] = "#"            # it is as good as a wall, and the proof has to know
                try:
                    if got := self._think(Board(g), rng, [c for c in cells if c != box], *MANY[level]):
                        break
                finally:
                    g.level.tiles[box[1]][box[0]] = "."
            else:
                continue
            lie, path, _ = got
            used = {*lie, *(m[2] for m in path)}
            cord = min((c for c in cells if c not in used and c != box and (c[0] in (x - 1, x + w) or c[1] in (y - 1, y + h))), key=lambda c: (min(apart(c, d) for d in way_in), c))
            g._weather_suppressed.update(dict.fromkeys(cells, 1 << 30))
            o = dict(box=box, cord=cord, start=[(*c, e) for c, e in sorted(lie.items())], n=len(lie), most=n, way=path, kept=[])
            self._set(g, o)
            return o
        return None

    @staticmethod
    def _think(b, rng, cells, kinds, n, tries=TRIES):
        for _ in range(tries):
            hues = rng.sample(HUES, len(kinds))
            if (got := b.draft(rng, cells, [e for e, twice in zip(hues, kinds) for _ in range(1 + twice)], n)) and b.thinks(*got):
                return got
        return None

    def _set(self, g, o):
        """As it was laid."""
        for i, j, e in o["start"]:
            g.system("structures").crystals[i, j], g.level.bodies[i, j] = 0, e
        o.update(lie={(i, j): e for i, j, e in o["start"]}, used=0, went=0, since=-99, hand=None, lost=[])
        self._look(g, o)

    @staticmethod
    def _look(g, o):
        b, lie = Board(g), o["lie"]
        o["best"], o["links"] = b.best(lie), [[*c, *t] for c in sorted(lie) for t in sorted(lie) if t != c and t in b.reach(c, lie[c])]

    def turn(self, g, o):
        lie, loads, me, fell, hand, was = o["lie"], g.loads, (g.player.x, g.player.y), 0, None, dict(o["lie"])
        slid = {(*f["at"],): (*f["to"],) for f in g.fx if f["t"] == "shove" and f["what"] == "body" or f["t"] == "pull" and not f["b"]}
        went = {(*f["at"], f["what"]) for f in g.fx if f["t"] == "burst"}
        for c, e in sorted(was.items()):
            if loads.get(c) == e:
                continue
            del lie[c]
            if c in slid:
                o["used"], c = o["used"] + 1, slid[c]
            if loads.get(c) == e:
                lie[c] = e
            elif (*c, e) in went:
                fell += 1
            elif c == me and g.held == e:
                hand = e
            else:
                o["lost"].append(e)
        if hand is None and g.held == o["hand"]:
            hand = o["hand"]
        elif (e := o["hand"]) is not None:                     # what you had taken up is out of your hand again
            if loads.get(me) == e:
                lie[me] = e
            elif any(f == e for *_, f in went):
                fell += 1
            else:
                o["lost"].append(e)
        o["hand"] = hand
        for c, e in sorted(loads.items()) if o["lost"] else ():     # somebody carried it off, and here it is again
            if e in o["lost"] and c in o["tiles"] and c not in lie:
                o["lost"].remove(e)
                lie[c] = e
        if fell:
            o["went"], o["since"] = fell + (o["went"] if g.turn - o["since"] <= PAUSE else 0), g.turn
        if lie != was:
            self._look(g, o)
        # who lives here takes what lies about, but not from under your hands: while you are on this ground nobody of them steps onto one
        floor = g.level.toys.get("life", {}).get("floor", set())
        floor |= {*o["kept"]}
        o["kept"] = [c for c in sorted(lie) if me in o["tiles"] and c in floor]
        floor -= {*o["kept"]}
        return o["went"] == o["n"] and o["used"] <= o["most"]

    def moved(self, g, o):
        return bool(o["used"] or o["went"] or o["lost"] or o["hand"] is not None) or o["lie"] != {(i, j): e for i, j, e in o["start"]}

    def undo(self, g, o):
        shards, bodies = g.system("structures").crystals, g.level.bodies
        if o["hand"] is not None and g.held == o["hand"]:
            g.held = None
        for c in o["lie"]:
            shards.pop(c, None), bodies.pop(c, None)
        for c in [(i, j) for i, j, _ in o["start"] if (i, j) in shards]:      # something of yours lies where one of these goes
            if g.held is None:
                g.held = g.loads[c]
            else:
                to = next(t for t in o["tiles"] if g.level.walkable(*t) and t not in g.loads and all(t != (i, j) for i, j, _ in o["start"]))
                shards[to], bodies[to] = 0, g.loads[c]
        for c in o["tiles"]:                                   # it was dry: a puddle left from the last try would put out what has to burn
            g.system("reactions").clear_prop(*c, "wet")
            g.level.pools.discard(c), g.level.ice.pop(c, None)
        self._set(g, o)

    def can(self, g, o):
        from web.serve import DIRS
        from web.toys import TOYS
        out = []
        for k, way in DIRS.items():
            if (w := g.heft(*way)) and w["foe"] is None and w["at"] in o["lie"]:
                e, far = ELEMENTS[w["element"]], max(map(abs, g.off(w["at"], w["to"])))
                words = f"Pull the crystal of {e} after you" if w["kind"] == "pull" else f"Slide the crystal of {e} {far} square{'s' * (far > 1)}"
                out.append(["p " + k, "shove", k, words + "".join(t.rests(g, w["to"], w["element"], w["at"]) for t in TOYS), False])
        return sorted(out, key=lambda q: q[3][0] == "P")

    @staticmethod
    def _over(g, o) -> bool:
        """Something went, and nothing is under way any more."""
        return bool(o["went"]) and (g.turn - o["since"] > PAUSE or not (g.marks or g.sown or g.fumes))

    def says(self, g, o):
        left, n = o["most"] - o["used"], o["n"]
        want = f"All {n} have to go off in one go, each setting off the next, after {o['most']} shoves at most. "
        if self._over(g, o):
            return want + f"{o['went']} went" + (f", and {n - o['went']} did not." if o["went"] < n else f", but it took {o['used']} shoves.")
        if o["went"]:
            return want + f"{o['went']} have gone."
        if o["lost"]:
            return want + f"Now {len(o['lost'])} of them {'is' if len(o['lost']) == 1 else 'are'} gone: somebody carried it off."
        return want + (f"You have {left} left." if left > 0 else "You have none left." if not left else f"That was {o['used']}.") + f" Set one off as they lie now, and at most {o['best']} go."

    def shows(self, g, o):
        me, b = (g.player.x, g.player.y), Board(g)
        far = [[*t, ELEMENTS[e]] for c, e in sorted(o["lie"].items()) if 0 < max(abs(c[0] - me[0]), abs(c[1] - me[1])) < 2 for t in sorted(b.reach(c, e)) if t != c and b.free(t)]
        return dict(lie=[[*c, ELEMENTS[e]] for c, e in sorted(o["lie"].items())], links=o["links"], n=o["n"], most=o["most"], used=o["used"], went=o["went"], over=self._over(g, o), far=far,
                    left=[[i, j, ELEMENTS[e]] for i, j, e in o["start"]])
