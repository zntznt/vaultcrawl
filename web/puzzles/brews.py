"""The punched roll: a crank, a strip of paper with holes, and a floor that marks itself as the strip says, once, beat after beat, always the same.
In the middle stands a scale that wants to be struck with exactly so much in one go. For every run a brew or two are lent (web/toys/brews.py), and
they are the ordinary ones: a drawstring puts what lies round a tile together, where it adds up and the soonest decides when; a paperweight makes
what is near wait two turns; a cup takes one away. What marks do to each other is web/marks.py and nothing else, so the number wanted is the clue:
all the power times how many kinds, and fire and water, acid and light undo each other.

`explore` plays every use of what is lent, everywhere and at every beat, by the brews' own code and the game's own arithmetic, from the crank on foot.
What is asked is a number that comes out of few of them, and of none that leaves something lent unused."""
from __future__ import annotations

import random
from collections import Counter

from web.marks import ELEMENTS, Floor, Law, add, beside, pair, step
from web.puzzles import Puzzle

FAR = 4                                # as far as one can set a brew down (web/toys/brews.py loads after this)

W = 5
MID, CRANK, CORD, BOX = (2, 2), (W, -1), (W, 0), (W, W)          # counted from the corner of the clear ground
ROOM = frozenset((x, y) for x in range(-1, W + 1) for y in range(-1, W + 1)) - {CRANK, BOX}
NEAR = {t: frozenset((t[0] + i, t[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) & ROOM for t in ROOM}
SIDES, CORNERS = ((2, 1), (3, 2), (2, 3), (1, 2)), ((1, 1), (3, 1), (3, 3), (1, 3))
# by how hard: what is lent, how many marks, how many beats they come in, and where they may come down
ASKS = {1: ((("string", "weight"), 3, 4, SIDES), (("cup", "string"), 4, 3, SIDES)),
        2: ((("string", "weight"), 5, 5, SIDES + (MID,)), (("string", "string"), 5, 4, SIDES + CORNERS), (("cup", "string"), 5, 4, SIDES + CORNERS)),
        3: ((("cup", "string", "weight"), 5, 4, SIDES + (MID,)), (("string", "string", "weight"), 5, 5, SIDES + CORNERS))}
SPOTS = sorted(ROOM, key=lambda c: (max(abs(c[0] - MID[0]), abs(c[1] - MID[1])), c))
BESIDE = {t: frozenset(beside(t)) & ROOM for t in ROOM}
REACH = {t: frozenset(c for c in ROOM if max(abs(t[0] - c[0]), abs(t[1] - c[1])) <= FAR) for t in ROOM}


class Bare:
    """The marked ground and nothing else: as much of the game as the brews look at."""
    loads: dict = {}

    def __init__(self, marks, wet, law):
        self.marks, self.wet, self.law = marks, wet, law

    def ahead(self):
        return [step(self.marks, self.wet, self.law)[2]]


def brews():
    from web.relight import Relit
    from web.toys import TOYS
    Bare._sweep = Relit._sweep
    return next(t for t in TOYS if t.name == "brews")


def uses(toy, bare, kit, used, stood) -> list:
    """Everything that is still lent, wherever it does something: [(kind, tile, the marks then, where you may stand, was it all of them)]."""
    out, seen = [], set()
    for kind in sorted(set((Counter(kit) - Counter(used)).elements())):
        for c in SPOTS if kind != "cup" else sorted(bare.marks):
            me = stood & (BESIDE[c] & bare.marks.keys() if kind == "string" else REACH[c])
            new = me and getattr(toy, f"_{kind}_at")(bare, c, min(me), {}, {})
            if new and (kind, now := repr(sorted(new["marks"].items()))) not in seen:
                seen.add((kind, now))
                out.append((kind, c, new["marks"], me, len(new.get("held", ())) == len(bare.marks) > 1))
    return out


def explore(roll, kit, law) -> dict:
    """{what the scale would show: [all the ways to it, each ((beat, kind, tile, was it all of them), ...)]}, and under None how many ways there are."""
    toy, out, t, ways = brews(), {}, 1, 0
    first = {}
    for x, y, e, n, beat, fuse in roll:
        if beat == 1:
            add(first, (x, y), e, n, fuse)
    nodes, last = {0: (first, Floor(), {(): frozenset([CORD])})}, max(r[4] for r in roll)
    while nodes:
        new = {}
        for marks, wet, ways_ in nodes.values():    # for every way here its own tiles: where one can stand depends on what one did
            some = next(iter(ways_))
            used, bare = [u[1] for u in some], Bare(marks, wet, law)
            cups = [u[2] for u in some if u[1] == "cup"]
            does = [(marks, {p: frozenset().union(*(NEAR[c] for c in stood)) for p, stood in ways_.items()})]
            for kind, c, then, me, whole in uses(toy, bare, kit, used, frozenset().union(*ways_.values())) if len(used) < len(kit) else ():
                does.append((then, {(*p, (t, kind, c, whole)): stood & me for p, stood in ways_.items()}))
            for then, stands in does:
                left, now, gone = step(then, wet, law)
                stands = {p: on for p, stood in stands.items() if (on := frozenset(c for c in stood if not gone.get(c, (0,))[0]))}
                if not stands:
                    continue
                plans = [*stands]
                if n := gone.get(MID, (0,))[0]:
                    out.setdefault(n, []).extend(plans)
                cups_ = [u[2] for u in plans[0] if u[1] == "cup"] or cups
                if any(gone.get(q, (0,))[0] for c in cups_ for q in (c, *BESIDE[c])):
                    ways += len(plans)              # the crystal in the cup goes off now: from here on it is not only marks
                    continue
                for x, y, e, n, beat, fuse in roll:
                    if beat == t + 1:
                        add(left, (x, y), e, n, fuse)
                if not left and t >= last:
                    ways += len(plans)
                    continue
                key = repr((sorted(u[1] for u in plans[0]), cups_, sorted(left.items()), sorted(now), sorted(now.ice.items())))
                had = new.setdefault(key, (left, now, {}))[2]
                had.update({p: had.get(p, frozenset()) | on for p, on in stands.items()})
        nodes, t = new, t + 1
    out[None] = ways
    return out


def sums(roll, law, least) -> set:
    """What comes of some of these marks lying on one tile, no two of them undoing each other: the numbers one can work out standing there."""
    out = set()
    for bits in range(1 << len(roll)):
        some = [r for i, r in enumerate(roll) if bits >> i & 1]
        if len(some) >= least and not any(pair(r[2]) == q[2] for r in some for q in some):
            out.add(sum(r[3] for r in some) * (len(some) + law.kinds * (len(some) > 2)))
    return out


def wants(roll, kit, law, hard):
    """The number to ask for, and one way to it, or None: one that says which marks make it, out of few ways, all of them with everything that is
    lent, and past the first difficulty not by holding all there is."""
    out = explore(roll, kit, law)
    many, clear = out.pop(None), sums(roll, law, 2 + (hard > 1))
    if not any(0 < len(p) < len(kit) for plans in out.values() for p in plans):
        return None                                # whoever starts with half of it must see a number too: it is what tells him the rest
    good = [(n, plans) for n, plans in sorted(out.items()) if n > 9 and n in clear and all(len(p) == len(kit) for p in plans) and len(plans) <= max(2, many // 25)
            and not (hard > 1 and len(kit) < 3 and any(u[3] for p in plans for u in p))]
    return max(good, key=lambda g: g[0], default=None)


def punch(rng, law, hard):
    """A roll, what is lent with it, what is wanted, and how it can be done."""
    for n in range(240):
        level = hard if n < 160 else 1
        kit, many, beats, spots = rng.choice(ASKS[level])
        roll = [[*c, e, rng.randint(2, 6), rng.randint(1, beats), rng.randint(2, 4)] for c, e in zip(rng.sample(spots, min(many, len(spots))), rng.sample(range(6), many))]
        early = min(r[4] for r in roll) - 1
        roll = sorted([*r[:4], r[4] - early, r[5]] for r in roll)
        if got := wants(roll, kit, law, level):
            return roll, kit, got[0], min(got[1])
    return None


class Bench(Puzzle):
    name, word = "brews", "The punched roll"
    sizes = ((W, W),)

    def lay(self, g, rng, at, size, hard):
        put = lambda c: (at[0] + c[0], at[1] + c[1])
        was = g.law, g.marks                       # the law of this place, which will only hold from the next turn on
        g.marks = {}
        g._legislate()
        law, (g.law, g.marks) = g.law, was
        if not (made := punch(rng, Law(*law[:4]), hard)):
            return None
        return dict(box=put(BOX), cord=put(CORD), crank=put(CRANK), mid=put(MID), at=at, beat=0, last=0, hit=False, left={}, cups=[], hard=hard, **self.asks(law, made))

    @staticmethod
    def asks(law, made) -> dict:
        roll, kit, want, way = made
        return dict(roll=roll, kit=kit, want=want, way=way, law=tuple(law[:4]))

    def solid(self, g, o):
        return {o["crank"]}

    def bump(self, g, o, c, way):
        if c != o["crank"]:
            return False
        if o["beat"] or any(t in g.marks for t in o["tiles"]):
            g.log("The roll is still running." if o["beat"] else "Not while something here is about to go off.")
            return False
        self.again(g, o)
        self.clear(g, o)
        o.update(beat=1, last=0, left=dict(Counter(o["kit"])))
        g.fx.append(dict(t="puzzle", what="crank", at=list(c)))
        g.pass_turn()
        return True

    def clear(self, g, o):
        """The ground is swept dry, and what came out of a cup that was lent goes back."""
        shards, fire, ice = g.system("structures").crystals, g.system("reactions"), getattr(g.level, "ice", {})
        for c in o["tiles"]:
            fire.clear_prop(*c, "wet")
            getattr(g.level, "pools", set()).discard(c)
            ice.pop(c, None)
        for c in o["cups"]:
            if c in shards:
                del shards[c]
                g.level.bodies.pop(c, None)
        o.update(beat=0, left={}, cups=[])
        g.level.lent = {}

    def blown(self, g, o, gone):
        if n := gone.get(o["mid"], (0,))[0]:
            o["last"], o["hit"] = n, o["hit"] or n == o["want"]

    def turn(self, g, o):
        if o["hit"]:
            return True
        if o["beat"]:
            if Counter(o["kit"])["cup"] - o["left"].get("cup", 0) > len(o["cups"]):
                o["cups"] += next(([tuple(f["at"])] for f in reversed(g.fx) if f["t"] == "made" and f["what"] == "cup"), [])
            due, new = [r for r in o["roll"] if r[4] == o["beat"]], dict(g.marks)
            tiles = [[o["at"][0] + r[0], o["at"][1] + r[1]] for r in due]
            for (x, y), (_, _, e, n, _, fuse) in zip(tiles, due):
                add(new, (x, y), e, n, fuse)
            if due and g.fair(new):                # it never shuts anybody in: then this beat stays blank
                g.marks = new
                g.fx += [dict(t="lay", a=0, what=r[2], tiles=[[*c, 0]]) for c, r in zip(tiles, due)]
            o["beat"] += 1
            if o["beat"] > max(r[4] for r in o["roll"]) and not any(c in g.marks for c in o["tiles"]):
                o["beat"], o["left"] = 0, {}
        else:
            self.again(g, o)
        self.lend(g, o)
        return False

    def again(self, g, o):
        """You have learned something, and marks no longer do what they did: another number, or another roll."""
        if o["law"] != tuple(g.law[:4]):
            law, rng = Law(*g.law[:4]), random.Random(f"{g.seed}:{g.land}:{o['at']}:{g.law[:4]}")
            got = wants(o["roll"], o["kit"], law, o["hard"])
            made = (o["roll"], o["kit"], got[0], min(got[1])) if got else punch(rng, law, o["hard"])
            o.update(self.asks(law, made) if made else dict(law=tuple(g.law[:4])))

    @staticmethod
    def lend(g, o):
        """While it runs and you are on its ground, what is lent lies ready with everything else you can make."""
        g.level.lent = o["left"] if o["beat"] and (g.player.x, g.player.y) in o["tiles"] else {}

    def solved(self, g, o):
        o["beat"], g.level.lent = 0, {}

    def moved(self, g, o):
        return bool(o["beat"] or o["last"] or any(c in g.loads for c in o["cups"]))

    def undo(self, g, o):
        self.clear(g, o)
        o["last"] = 0

    def says(self, g, o):
        lent = [f"{'a' if n < 2 else 'two'} {NAMES[k]}{'s' * (n > 1)}" for k, n in sorted((o["left"] if o["beat"] else Counter(o["kit"])).items())]
        lent = " and ".join([", ".join(lent[:-1]), lent[-1]] if len(lent) > 1 else lent) or "nothing more"
        return f"The scale in the middle wants exactly {o['want']} to go off on it in one go. " + (f"The last to go off there was {o['last']}. " if o["last"] else "") \
            + (f"The roll is running: {lent} still lent to you." if o["beat"] else f"Turn the crank and the roll runs once. For each run you are lent {lent}, to make with W.")

    def shows(self, g, o):
        x, y = o["at"]
        return dict(at=[x, y], mid=[*o["mid"]], crank=[*o["crank"]], want=o["want"], last=o["last"], beat=o["beat"], kit=[*o["kit"]], left=[k for k in sorted(o["left"]) for _ in range(o["left"][k])],
                    roll=[[x + a, y + b, ELEMENTS[e], n, beat, fuse] for a, b, e, n, beat, fuse in o["roll"]])


NAMES = dict(string="drawstring", weight="paperweight", cup="paper cup")
