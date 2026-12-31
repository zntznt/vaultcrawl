"""The two scales. Each reads as the ground does: how many things lie on it, times how many different ones, and what undoes each other is nothing. Both are to read
nine, and to go on reading it. The two in one coat are at it as well, the way they are anywhere: what lies alone they carry to something it goes with that lies
alone too, and what has company, or you beside it, or is in your hand, they leave. You can pick a thing up but never set it down again; they can. So nothing gets to where it
is wanted as long as everybody there has company: something good has to be taken apart first.

It is proved before it is laid: `known` plays every hand of six crystals through, never counting on the two where they have a choice, and only what can be done for certain,
and not by the first two things one tries, is kept. `holds` then plays that on the squares themselves.
"""
from __future__ import annotations

from functools import lru_cache

from web.folk import mind
from web.folk.twins import goes
from web.marks import ELEMENTS, forecast
from web.puzzles import Puzzle

NEAR = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
ASKS = 9                                                         # three on each, all different and nothing undone: it takes all six of them, so nothing that is lost or carried off ever helps
DEALS = {1: ((3,), 0), 2: ((4,), .8), 3: ((5, 6), .5)}           # by difficulty: how many deeds it takes (a thing picked up is one, handing it over is one), and how often one of the six is there twice
add = lambda p, *es: tuple(sorted((*p, *es)))                    # noqa: E731


@lru_cache(4096)
def reads(p: tuple) -> int:
    """What it would do if all of this went off on one square: the ground's own sum."""
    one = {(0, 0): (tuple(p.count(e) for e in range(6)), 1, 0)}
    return next((gone[0, 0][0] for gone in forecast(one, set()) if gone), 0) if p else 0


def less(p, e) -> tuple:
    p = [*p]
    p.remove(e)
    return tuple(p)


def alone(p) -> list:
    return sorted({e for e in p if not any(goes(e, x) for x in p)})


@lru_cache(1 << 15)
def after(pans, pocket) -> tuple:
    """However the two may go about it, starting from here: every way it can lie once there is nothing left for them to do."""
    done, todo, seen = set(), [(pans, pocket)], set()
    while todo:
        s = todo.pop()
        if s in seen:
            continue
        seen.add(s)
        (pans, pocket), lone = s, [alone(p) for p in s[0]]
        on = lambda k, p: tuple(p if i == k else q for i, q in enumerate(pans))      # noqa: E731, B023
        if pocket is not None:
            new = [(on(k, add(pans[k], pocket)), None) for k in (0, 1) if any(goes(pocket, e) for e in lone[k])]
        else:
            new = [(on(k, less(pans[k], e)), e) for k in (0, 1) for e in lone[k] if any(goes(e, x) for x in lone[1 - k])]
        todo += new
        if not new:
            done.add(s)
    return tuple(sorted(done, key=repr))


@lru_cache(256)
def known(pans, deep, hand=None, pocket=None) -> tuple:
    """Everything you can bring about in so many deeds: ({state: deeds} for certain, what two deeds can do with luck, {state: (the one before, the deed)})."""
    first, back, out = (pans, hand, pocket), {}, []
    for certain in (True, False):
        have, edge = {first: 0}, [first]
        for n in range(1, (deep if certain else 2) + 1):
            nxt = []
            for s in edge:
                pans, hand, pocket = s
                for deed in [(k, e) for k in (0, 1) for e in sorted({*pans[k]} - {hand})] + ([None] if hand is not None and pocket is None else []):
                    if deed is None:
                        ends = [(p, None, q) for p, q in after(pans, hand)]
                    else:
                        left = less(pans[deed[0]], deed[1])
                        left = left if hand is None else add(left, hand)
                        ends = [(p, deed[1], q) for p, q in after(tuple(left if i == deed[0] else p for i, p in enumerate(pans)), pocket)]
                    for t in ends if len(ends) < 2 or not certain else ():
                        if t not in have:
                            have[t] = n
                            nxt.append(t)
                            if certain:
                                back[t] = s, deed
            edge = nxt
        out.append(have)
    return (*out, back)


def level(pans, n) -> bool:
    return all(reads(p) == n for p in pans)


def way(pans, n, deep=8, hand=None, pocket=None) -> list | None:
    """The fewest deeds that are sure to do it from here: (which scale, what to pick up there), or None for handing it over."""
    sure, _, back = known(pans, deep, hand, pocket)
    s = min((s for s in sure if level(s[0], n)), key=lambda s: (sure[s], repr(s)), default=None)
    out = []
    while s in back:
        s, deed = back[s]
        out.append(deed)
    return out[::-1] if s else None


def holds(pans, lies, deeds) -> bool:
    """The same on the squares: whichever they go to first, and even if somebody stands in the way once, nothing comes to lie where it was not meant to."""
    seen, todo = set(), [(tuple(sorted(lies.items())), None, None, 0, False, (tuple(add((), *(lies[c] for c in p if c in lies)) for p in pans), None))]
    while todo:
        if (s := todo.pop()) in seen:
            continue
        seen.add(s)
        lies, hand, pocket, n, met, want = s
        lies, at = dict(lies), lambda c: next((k for k, p in enumerate(pans) if c in p), None)
        if any(c < d and lies[c] == lies[d] and at(c) == at(d) and (c[0] == d[0] or c[1] == d[1]) for c in lies for d in lies):      # two of a kind in line go off (web/toys/lines.py); the beam is between the scales
            return False
        lone = [c for c, e in sorted(lies.items()) if not any(goes(e, lies.get((c[0] + i, c[1] + j), e)) for i, j in NEAR)]
        go = [(c, d) for c in lone for d in lone if goes(lies[c], lies[d])] if pocket is None else [(None, d) for d in lone if goes(pocket, lies[d])]
        for c, d in go:
            rest = {t: e for t, e in lies.items() if t != c}
            bare = [t for t in sorted(((d[0] + i, d[1] + j) for i, j in NEAR), key=lambda t: (abs(t[0] - d[0]) + abs(t[1] - d[1]), t)) if t not in rest][:2 - met]
            if any(at(t) != at(d) for t in bare):
                return False
            todo += [(tuple(sorted({**rest, t: pocket if c is None else lies[c]}.items())), hand, None, n, met or t != bare[0], want) for t in bare]
        if go:
            continue
        if (tuple(add((), *(e for c, e in lies.items() if at(c) == k)) for k in (0, 1)), pocket) != want:
            return False
        if n == len(deeds):
            continue
        if deeds[n] is None:
            (end,) = after(want[0], hand)
            todo.append((tuple(sorted(lies.items())), None, hand, n + 1, met, end))
            continue
        k, e = deeds[n]
        left = less(want[0][k], e) if hand is None else add(less(want[0][k], e), hand)
        (end,) = after(tuple(left if i == k else p for i, p in enumerate(want[0])), pocket)
        for c in [c for c in lies if lies[c] == e and at(c) == k]:
            left = {t: x for t, x in lies.items() if t != c} | ({c: hand} if hand is not None else {})
            todo.append((tuple(sorted(left.items())), e, pocket, n + 1, met, end))
    return True


class Scales(Puzzle):
    name = who = "twins"
    word = "The two scales"
    sizes = ((7, 5), (5, 5))

    def lay(self, g, rng, at, size, hard):
        f = self.two(g)
        if not f or f.get("half"):
            return None
        (x, y), (w, _), (deeds, twice) = at, size, DEALS[hard]
        wide = w == 7
        pans = [[(x + k + i, y + 1 + j) for i in range(3) for j in range(3)] for k in ((0, 4) if wide else (-1, 3))]
        beam = [(x + 2 + wide, y + 1 + j) for j in range(3)]       # stands between them, and the box in it: nothing is shoved straight across
        for _ in range(600):
            es = rng.sample(range(6), 6)
            if rng.random() < twice:
                es[0] = es[1]
                rng.shuffle(es)
            k = rng.randint(1, len(es) - 1)
            start = add((), *es[:k]), add((), *es[k:])
            if after(start, None) != ((start, None),):              # it stands still until somebody touches it
                continue
            sure, maybe, _ = known(start, deeds[-1])
            first = lambda have, n: min((d for s, d in have.items() if level(s[0], n)), default=99)      # noqa: E731
            if first(sure, ASKS) not in deeds or first(maybe, ASKS) < 3:
                continue
            plan = way(start, ASKS, deeds[-1])
            for _ in range(60):
                lies = {c: e for p, es in zip(pans, start) for c, e in zip(rng.sample(p, len(es)), es)}
                if holds(pans, lies, plan):
                    break
            else:
                continue
            mid = beam[0][0], y
            f.update(e=None, found=6, want=None, at=mid, home=mid)      # what lies there came out of their pockets, and this is what they want now
            o = dict(box=beam[1], cord=(mid[0], y + 4), beam=beam, pans=pans, mid=mid, asks=ASKS, laid=lies, deeds=len(plan), had=None, lent=False, was=lies)
            self.put(g, lies)
            return o
        return None

    def solid(self, g, o):
        return {*o["beam"]} - {o["box"]}

    # ---------------------------------------------------------------- how it lies
    @staticmethod
    def two(g):
        return next((f for f in g.level.__dict__.get("toys", {}).get("life", {}).get("folk", ()) if f["k"] == "twins" and not f.get("gone")), None)

    @staticmethod
    def put(g, lies):
        for c, e in lies.items():
            g.system("structures").crystals[c], g.level.bodies[c] = 0, e

    @staticmethod
    def lies(g, o) -> dict:
        loads = g.loads
        return {c: loads[c] for c in o["tiles"] if c in loads}

    def now(self, g, o) -> list:
        loads = g.loads
        return [add((), *(loads[c] for c in p if c in loads)) for p in o["pans"]]

    def still(self, g, o) -> bool:
        """Is there nothing left here for the two to do?"""
        loads, f = g.loads, self.two(g) or {}
        lone = [loads[c] for c in o["tiles"] if c in loads and not any(goes(loads[c], loads.get((c[0] + i, c[1] + j), loads[c])) for i, j in NEAR)]
        return not any(goes(a, b) for a in lone for b in (*lone, *([f["e"]] if f.get("e") is not None else [])))

    def turn(self, g, o):
        return level(self.now(g, o), o["asks"]) and self.still(g, o)

    def settled(self, g, o):
        """Whether what you have in your hand is from here."""
        if g.held != o["had"]:
            me = g.player.x, g.player.y
            o["had"], o["lent"] = g.held, g.held is not None and o["was"].get(me) == g.held
        o["was"] = self.lies(g, o)

    # ---------------------------------------------------------------- the cord
    def moved(self, g, o):
        return self.lies(g, o) != o["laid"] and not any(c in g.marks for c in o["tiles"])      # what is laid on a mark would only go off again

    def undo(self, g, o):
        lies, f, short = self.lies(g, o), self.two(g), sorted(o["laid"].values())
        for e in lies.values():
            if e in short:
                short.remove(e)
        for c in lies:
            for lying in (g.system("structures").crystals, g.system("decay").corpses, g.level.bodies):
                lying.pop(c, None)
        if o["lent"] and g.held in short:
            short.remove(g.held)
            g.held = o["had"] = None
            o["lent"] = False
        if f and f.get("e") in short:
            f["e"] = None
        self.put(g, o["laid"])

    # ---------------------------------------------------------------- what is said and shown
    def says(self, g, o):
        f, (a, b), n = self.two(g), map(reads, self.now(g, o)), o["asks"]
        out = f"Both scales are to read {n}, and to go on reading it. The left one reads {a}, the right one {b}. " \
              "They read as the ground does: how many lie there, times how many different ones, and what undoes each other is nothing."
        if (a, b) == (n, n):
            out += " Something there does not lie still yet."
        if not f:
            return out + " It takes the two in one coat, and they are not here any more."
        if f["pose"] or g.__dict__.get("twins_lone"):
            return out + " The two in one coat have other things on their mind now."
        return out + (" They belong to the two in one coat, who cannot leave them alone, but the two will have nothing to do with you just now." if mind(g, "twins")["you"] <= -2 else " They belong to the two in one coat, who cannot leave them alone.")

    def shows(self, g, o):
        now, loads = self.now(g, o), g.loads
        gone = [{e for e in p for x in p if (min(e, x), max(e, x)) in ((0, 1), (4, 5))} for p in now]
        return dict(pans=[[*map(list, p)] for p in o["pans"]], beam=[*map(list, o["beam"])], asks=o["asks"], reads=[*map(reads, now)], n=[*map(len, now)], still=self.still(g, o),
                    kinds=[[ELEMENTS[e] for e in sorted({*p} - x)] for p, x in zip(now, gone)], void=[[*c] for p, x in zip(o["pans"], gone) for c in p if loads.get(c) in x])
