"""The arithmetic of marked ground.

A mark is a vector of power, one number per element, with a fuse. Marks on one tile add up, so it
never matters who struck first. When a fuse runs out the tile goes off, and:

    damage = all the power on the tile  x  how many different elements are in it

Each element also has one habit:

    fire    sets off every mark beside it
    water   stays behind as a puddle, and wet ground is all one piece to a charge
    charge  runs through all the wet ground it touches: every tile of it gets the whole charge
    ice     on a tile with anything else, makes the fuse miss one turn
    acid    splashes the four corners around it, marked or not
    light   remembers: whatever shared its tile goes off once more, a turn later

and two pairs undo each other, leaving whatever else was there: fire on wet ground is steam, and
light unmakes acid.

What goes off changes what lies on its tile, and everybody can see what lies there. A tile holds one thing at a time (`Floor`):

    fire    does double in dry grass, walks on through it a tile a turn, and leaves none
    cold    leaves ice for a few turns. Whoever comes onto it slides on. Under it water is out of a charge's reach
    fire    on ice leaves water, and ice that has had its time gives back the water that was under it

What you can do is move the marks about, and each way is a plain map of the ground: `slide` them one
tile, turn them `about` you, `hurry` them, or lay the last blast down again.

The habits have sizes, and a `Law` holds them: the powers you collect can make fire reach further or ice
hold longer. It is one law for everyone on the ground, you included.

Everything here is a pure function of the ground. The game resolves a turn with `step`, the page draws
`forecast`, which is `step` run ahead, and a foe may only do what leaves `survivable` true.
"""
from __future__ import annotations

from collections import namedtuple

ELEMENTS = ("fire", "water", "charge", "ice", "acid", "light")
FIRE, WATER, CHARGE, ICE, ACID, LIGHT = range(6)
ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))
CORNERS = ((1, 1), (-1, 1), (1, -1), (-1, -1))
NOTHING = (0,) * 6
# how much further fire reaches, longer ice waits, further acid splashes, what three kinds together add, and which tiles are sewn together.
# `half`, {tile: Law}: ground that belongs to another country (web/toys/court.py). A habit goes by the tile it starts from.
# `folds`: which are one tile for good, before the two mouths of an open fold (web/toys/folds.py)
Law = namedtuple("Law", "fire cold splash kinds sewn half folds", defaults=(0, 0, 0, 0, (), (), ()))
PLAIN = Law()
# What somebody has set down on the ground bends the law round it (web/toys/sigils.py). A stone: where it stands, which ability, how many
# blasts it will still stand, the tiles it works on, and for a Ward and a Recall where each of those tiles leads.
Stone = namedtuple("Stone", "at kind left near to")
Bent = namedtuple("Bent", (*Law._fields, "stones"))


HOLD = 4                              # turns ice lies there


class Floor(set):
    """The wet ground, and what else lies on it: `ice` {tile: (turns it still holds, is there water under it)}, and dry `grass`.
    It goes wherever the wet ground goes, so whoever looks ahead sees all of it."""
    def __init__(self, wet=(), ice=None, grass=frozenset()):
        super().__init__(wet)
        self.ice, self.grass = ice or {}, grass


class Harm(int):
    """What a tile does, and what it is made of: `per`, the power of one kind on it, and `mask`, which kinds. A plain number to whoever does not
    ask, and something more of the same after adding to it."""
    def __new__(cls, n, per=0, mask=0):
        self = super().__new__(cls, n)
        self.per, self.mask = per, mask
        return self

    def __add__(self, n):
        return Harm(int(self) + int(n), self.per, self.mask)


def pair(e: int) -> int:
    """The element that undoes this one, or -1."""
    return {FIRE: WATER, WATER: FIRE, ACID: LIGHT, LIGHT: ACID}.get(e, -1)


def beside(t):
    return [(t[0] + dx, t[1] + dy) for dx, dy in ORTH]


def pile(marks: dict, tile, mark) -> None:
    """Put a mark on a tile. Sum the power, keep the shorter fuse: both commute, so order cannot matter."""
    v, fuse, waited = mark
    if tile in marks:
        w, f, had = marks[tile]
        v, fuse, waited = tuple(a + b for a, b in zip(v, w)), min(fuse, f), max(waited, had)
    marks[tile] = (v, fuse, waited)


def add(marks: dict, tile, element: int, power: int, fuse: int) -> None:
    pile(marks, tile, (tuple(power * (i == element) for i in range(6)), fuse, 0))


def moved(marks: dict, to) -> dict:
    """Every mark carried to `to(tile)`. Those that land together add up."""
    out = {}
    for t, m in marks.items():
        pile(out, to(t), m)
    return out


def pools(wet) -> dict:
    """Which body of water each wet tile belongs to."""
    body = {}
    for seed in sorted(wet):
        if seed in body:
            continue
        body[seed], todo = seed, [seed]
        while todo:
            for n in beside(todo.pop()):
                if n in wet and n not in body:
                    body[n] = seed
                    todo.append(n)
    return body


def on(law, t):
    """The law as it is on this tile."""
    return law.half.get(t, law) if law.half else law


def waits(mark, law) -> bool:
    """Does ice hold this one for a turn? `law` is that of its tile."""
    v, _, waited = mark
    return bool(v[ICE] and sum(map(bool, v)) > 1 and waited <= law.cold)


def sent(t, mark, law) -> tuple:
    """Where a mark lies as this turn ends, and as what. In this order: a Rally makes it due; a Recall draws it one tile its way;
    and if it is due it goes across a Ward, and from there across the next, each of them once."""
    stones = sorted(getattr(law, "stones", ()), key=lambda s: max(abs(t[0] - s.at[0]), abs(t[1] - s.at[1])))
    if any(s.kind == "Rally" and t in s.near for s in stones):
        mark = (mark[0], 1, mark[2])
    t = next((s.to[t] for s in stones if s.kind == "Recall" and t in s.to), t)
    wards = [s for s in stones if s.kind == "Ward"] if mark[1] < 2 and not waits(mark, on(law, t)) else []
    while s := next((s for s in wards if t in s.to), None):
        wards.remove(s)
        t = s.to[t]
    return t, mark


def borne(marks: dict, law) -> dict:
    """The marks where they will be when this turn's go off."""
    if not getattr(law, "stones", ()):
        return marks
    out = {}
    for t, m in marks.items():
        pile(out, *sent(t, m, law))
    return out


def worn(law, gone: dict):
    """The law after this has gone off: a stitch it reached is torn, and every stone it reached can stand one blast less."""
    if law.sewn:
        law = law._replace(sewn=tuple(ends for ends in law.sewn if not any(gone.get(t, (0,))[0] for t in ends)))
    if not getattr(law, "stones", ()):
        return law
    left = [s._replace(left=s.left - any(gone.get(t, (0,))[0] for t in s.near)) for s in law.stones]
    return Bent(*law[:-1], tuple(s for s in left if s.left > 0))


def step(marks: dict, wet: set, law: Law = PLAIN) -> tuple[dict, set, dict]:
    """One turn. Returns the marks left, the wet ground left, and what went off:
    {tile: (damage, elements, link of the chain, is it steam)}."""
    ice, dry = getattr(wet, "ice", {}), getattr(wet, "grass", frozenset())
    frost, wetter = {t: (n - 1, w) for t, (n, w) in ice.items() if n > 1}, {t for t, (n, w) in ice.items() if n < 2 and w}
    marks = borne(marks, law)
    echo = {t for s in getattr(law, "stones", ()) if s.kind == "Echo" for t in s.near}
    due, left = set(), {}
    for t, (v, fuse, waited) in marks.items():
        if waits((v, fuse, waited), on(law, t)):
            left[t] = (v, fuse, waited + 1)
        elif fuse <= 1:
            due.add(t)
        else:
            left[t] = (v, fuse - 1, waited)
    if not due:
        return left, Floor(wetter.union(wet), frost, dry), {}
    soaked = set(wet) | {t for t, m in marks.items() if m[0][WATER]}
    body = pools(soaked) if any(m[0][CHARGE] for m in marks.values()) else {}
    water = {}
    for t, b in body.items():
        water.setdefault(b, []).append(t)

    rounds = {n: [(i, j) for i in range(-1 - n, 2 + n) for j in range(-1 - n, 2 + n) if 0 < abs(i) + abs(j) <= 1 + n]
              for n in {law.fire, *(o.fire for o in (law.half or {}).values())}}
    near = lambda t: rounds[on(law, t).fire]       # how far a fire on this tile reaches

    def touched(t):                                # the bodies of water a charge on this tile runs into
        return {body[n] for n in ([t] if t in body else beside(t)) if n in body}

    # the chain: the smallest set that holds what is due and everything that sets off. It only ever
    # grows, by rules that look at the ground and not at the order, so there is exactly one.
    link, edge, n = dict.fromkeys(due, 0), due, 0
    while edge:
        n, more = n + 1, set()
        for t in edge:
            v = marks[t][0] if t in marks else NOTHING
            if v[FIRE] and t not in soaked:
                more.update(c for c in ((t[0] + i, t[1] + j) for i, j in near(t)) if c in marks)
            if v[CHARGE]:
                more.update(c for b in touched(t) for c in water[b])
        edge = more - link.keys()
        link.update(dict.fromkeys(edge, n))
    carried = {}
    for t in link:
        q = marks[t][0][CHARGE] if t in marks else 0
        for b in touched(t) if q else ():
            carried[b] = carried.get(b, 0) + q
    splash = {}
    for t in link:
        v = marks[t][0] if t in marks else NOTHING
        if v[ACID] and not v[LIGHT]:
            for dx, dy in CORNERS:
                for k in range(1, 2 + on(law, t).splash):
                    c = (t[0] + dx * k, t[1] + dy * k)
                    splash[c] = splash.get(c, 0) + v[ACID]
    out, after = {}, wetter.union(wet)
    left = {t: m for t, m in left.items() if t not in link}
    # what this does to the floor: fire walks on through dry grass and melts ice, cold freezes
    burnt, walks = set(), {}
    for t in link.keys() & marks.keys():
        v = marks[t][0]
        if v[FIRE] and t in ice:
            frost.pop(t, None)
            after.add(t)
        elif v[FIRE] and t not in soaked:
            burnt.add(t)
            for c in ((t[0] + i, t[1] + j) for i, j in near(t)) if dry else ():
                if c in dry and c not in link and c not in ice:
                    walks[c] = max(walks.get(c, 0), v[FIRE])
        elif v[ICE] and not v[FIRE]:
            frost[t] = (HOLD + on(law, t).cold, t in after)
    for t in link.keys() | splash.keys():
        own = marks[t][0] if t in link and t in marks else NOTHING
        v = list(own)
        v[ACID] += splash.get(t, 0)
        if t in link and t in body:
            v[CHARGE] = carried.get(body[t], v[CHARGE])
        has = [p > 0 for p in v]
        has[WATER] = has[WATER] or t in wet
        gone = [pair for pair in ((FIRE, WATER), (ACID, LIGHT)) if has[pair[0]] and has[pair[1]]]
        for e in (e for pair in gone for e in pair):
            v[e], has[e] = 0, False
        steam = (FIRE, WATER) in gone
        if steam:
            after.discard(t)
        elif v[WATER]:
            after.add(t)
        had = marks[t][2] if t in link and t in marks else 0
        twice = t in echo and had < 100            # beside an Echo all of it comes round again, once
        if v[LIGHT] or twice:                      # what is left of it, without the light, comes round again
            again = tuple(p if v[e] and (twice or e != LIGHT) else 0 for e, p in enumerate(own))
            if any(again):
                left[t] = (again, 1, 100 if twice else max(99, had))
        kinds = sum(has) + (t in burnt and t in dry)      # dry grass counts as wet ground does: one thing more on the tile
        mask = sum(1 << i for i, h in enumerate(has) if h)
        out[t] = (Harm(sum(v) * (kinds + on(law, t).kinds * (kinds > 2)), sum(v), mask), mask, link.get(t, 1), steam)
    for ends in (*law.sewn, *law.folds):                          # what goes off at one end goes off at the other as well
        both = [out.get(t, (0, 0, 1, False)) for t in ends]
        if hit := sum(o[0] for o in both):
            hit, mask = Harm(hit, sum(o[0].per for o in both if o[0]), both[0][1] | both[1][1]), both[0][1] | both[1][1]
            out.update({t: (hit, mask, *o[2:]) for t, o in zip(ends, both)})
    for t, power in walks.items():
        add(left, t, FIRE, power, 1)
    for t in after & frost.keys():                 # water that comes onto ice, or freezes, lies under it
        after.discard(t)
        frost[t] = (frost[t][0], True)
    return left, Floor(after, frost, dry - burnt if dry and burnt else dry), out


def forecast(marks: dict, wet: set, law: Law = PLAIN) -> list[dict]:
    """What goes off on each coming turn, if nobody lays another mark."""
    out = []
    while marks:
        marks, wet, gone = step(marks, wet, law)
        law = worn(law, gone)
        out.append(gone)
    return out


def survivable(at, ahead: list[dict], free, ways=ORTH) -> bool:
    """Can someone standing here come through all of that untouched, one step or a wait at a time? Straight steps, unless told."""
    here, last = {at}, {t: k for k, gone in enumerate(ahead) for t, hurt in gone.items() if hurt[0]}
    for k, gone in enumerate(ahead):
        if any(last.get(t, -1) < k for t in here):     # nothing comes to this one any more: wait there
            return True
        here |= {n for t in here for i, j in ways if free(n := (t[0] + i, t[1] + j))}
        here = {t for t in here if t not in gone or not gone[t][0]}
    return bool(here)
