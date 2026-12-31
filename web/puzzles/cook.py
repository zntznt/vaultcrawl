"""The shut mouth. A box that opens to the smell of one soup and no other: so many bowls, worth so much life each.

The cook makes it, and he does not ask you. He takes what is nearest, a new thing sooner than one he has; three things in the pot and it cooks,
and until it is done anybody can still put something in. The pot counts as it does everywhere: a bowl for each thing, two life for each
DIFFERENT thing, and what undoes each other is gone, both of it. The box only smells what the pot has become when he calls it soup.

He has laid out for you, so the first thing in the pot is yours, and he waits for it. It is laid by reckoning it through against him: there is a
first thing with which it can be done whichever he takes then, in whatever order, by putting in one or two more while it cooks. Left to him it
never comes out, whatever you began with; and the harder it is, the fewer beginnings are any good.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache

from web.folk import mind
from web.folk.cook import COOKS, FULL, listed
from web.marks import pair
from web.puzzles import Puzzle

BOILS, LATE = 6, 2                     # the turns it cooks, and how many things one pair of hands gets into it in that time
NEVER, QUIET, HERB = 99, 7, 6
WANTS = [(n, k) for n in range(1, FULL + 1) for k in range(1, min(n, 4) + 1)]      # (bowls, different things): of six elements no more than four can lie in one pot
WAYS4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def put(pot: tuple, e: int) -> tuple:
    """As `Cook.put`: what it undoes is gone, and so is it."""
    left = [*pot]
    left.remove(pair(e)) if pair(e) in left else left.append(e)
    return tuple(sorted(left))


def less(left: tuple, e: int) -> tuple:
    i = left.index(e) if e != HERB else len(left)
    return left[:i] + left[i + 1:]


def takes(pot: tuple, left: tuple) -> list:
    """What he may go for next, wherever he stands: anything new, and only then what he has, or what would undo it, or some weed from the lane."""
    return sorted({e for e in left if e not in pot and pair(e) not in pot} or {*left, HERB})


worth = lambda pot: (len(pot), len({*pot}))


@lru_cache(1 << 16)
def alone(pot: tuple, left: tuple) -> frozenset:
    """Every soup he could make of it without you."""
    if len(pot) >= COOKS:
        return frozenset([worth(pot)])
    return frozenset().union(*(alone(put(pot, e), less(left, e)) for e in takes(pot, left)))


@lru_cache(1 << 18)
def needs(pot: tuple, left: tuple, late: int, want: tuple) -> int:
    """How many things you have to put in while it cooks for this soup, if he took what suits you least. `late`: how many you have put in."""
    if len(pot) < COOKS and not late:
        return max(needs(put(pot, e), less(left, e), 0, want) for e in takes(pot, left))
    if worth(pot) == want:
        return 0
    return min((1 + needs(put(pot, e), less(left, e), late + 1, want) for e in sorted({*left})), default=NEVER) if late < LATE and len(pot) < FULL else NEVER


def deal(rng, hard, not_this=None) -> tuple | None:
    """(what is wanted, what lies there for it), so that it is as hard as that."""
    those = [e for e in range(6) if e != not_this]
    wants = [*WANTS]
    rng.shuffle(wants)                         # what is wanted first, then what could lie there for it: no soup is commoner than another
    for want in wants:
        for _ in range(400):
            kinds = tuple(sorted(rng.choice(those) for _ in range(4 + hard)))
            if max(Counter(kinds).values()) > 3 or any(want in alone((e,), less(kinds, e)) for e in kinds):
                continue
            begin = [needs((e,), less(kinds, e), 0, want) for e in sorted({*kinds})]
            if min(begin) == min(hard, LATE) and sum(n < NEVER for n in begin) < (9, 9, 3)[hard - 1]:
                return want, kinds
    return None


class Pot(Puzzle):
    name, word, who = "cook", "The shut mouth", "cook"
    sizes = ((5, 5),)

    def lay(self, g, rng, at, size, hard):
        f = self.cook(g)
        if not f or f["pose"] == "walk":
            return None
        pot = at[0] + size[0] // 2, at[1] + size[1] // 2
        if any(max(abs(c[0] - pot[0]), abs(c[1] - pot[1])) < QUIET for n in g.holders for c in g._room(n)):
            return None                        # next door to a held room it is no place to cook
        wish = f.get("want") or ("",)            # what he has set his heart on he would keep, and not put in
        if not (dealt := deal(rng, hard, wish[1] if wish[0] == "crystal" else None)) or not (stock := self.spread(rng, pot, dealt[1])):
            return None
        box = rng.choice([c for i in (-1, 1) if not g.level.walkable((c := (pot[0] + 3 * i, pot[1]))[0] + i, c[1])] or [(pot[0], pot[1] - 3)])      # at the side, so that it is in sight from everywhere on this ground, and not in the way in
        cord = rng.choice([(at[0] + i, at[1] + j) for i in (-1, size[0]) for j in (-1, size[1])])
        o = dict(box=box, cord=cord, pot=pot, want=dealt[0], stock=stock, last=None, mine=0, yours=[], was=[g.held, {}], tiles=[*self.ring(pot, 3), pot])
        f["at"] = f["home"] = min((c for c in self.ring(pot) if c not in dict(stock)), key=lambda c: (max(abs(c[0] - box[0]), abs(c[1] - box[1])), c))
        self.undo(g, o)
        return o

    @staticmethod
    def ring(c, r=1) -> list:
        return [(c[0] + i, c[1] + j) for j in range(-r, r + 1) for i in range(-r, r + 1) if i or j]

    def spread(self, rng, pot, kinds) -> list | None:
        """Where it all lies: within two steps of the pot, most of it not beside it, so that he has some way to go; and no two of a colour in one line, or they would go off."""
        for _ in range(60):
            free, out = self.ring(pot, 2), []
            rng.shuffle(free)
            for e in kinds:
                c = next((c for c in free if all(e != k or c[0] != d[0] and c[1] != d[1] for d, k in out)), None)
                if c is None:
                    break
                free.remove(c)
                out.append((c, e))
            if len(out) == len(kinds) and sum(max(abs(c[0] - pot[0]), abs(c[1] - pot[1])) < 2 for c, _ in out) < 3:
                return sorted(out)
        return None

    # ---------------------------------------------------------------- who cooks
    @staticmethod
    def cook(g):
        return next((f for f in g.level.__dict__.get("toys", {}).get("life", {}).get("folk", ()) if f["k"] == "cook"), None)

    def pot(self, g, o):
        """He himself, if his pot stands where it was laid out for him: what he cooks anywhere else is his own affair."""
        f = self.cook(g)
        return f if f and f["pose"] != "walk" and f.get("pot") and tuple(f["pot"]) == o["pot"] else None

    # ---------------------------------------------------------------- as it goes
    def turn(self, g, o):
        f = self.pot(g, o)
        if not f or f.get("stage") != "serve":
            o["smelt"] = 0
            return False
        if o.get("smelt"):
            return False
        o["smelt"], o["last"] = 1, worth(tuple(f["in"]))
        if o["last"] == tuple(o["want"]):
            return True
        g.log(f"Soup: {self.soup(*o['last'])}. The box stays shut.")
        return False

    def settled(self, g, o):
        """Whose is the crystal in your hand, and is one of your own lying here? So that the cord can tell."""
        (had, lay), me, now = o["was"], (g.player.x, g.player.y), g.loads
        if g.held is None:
            o["mine"] = 0
        elif me in lay and lay[me] == g.held and now.get(me) == had and me in o["tiles"]:      # you took it up here
            if had is not None and not o["mine"]:
                o["yours"].append(had)
            o["mine"] = int(g.held not in o["yours"])
            if not o["mine"]:
                o["yours"].remove(g.held)
        elif g.held != had:
            o["mine"] = 0
        o["was"] = [g.held, {c: now[c] for c in o["tiles"] if c in now}]

    def moved(self, g, o):
        f = self.cook(g)
        if not f or f["pose"] == "walk":
            return False
        return bool(f.get("in") or o["mine"] or f.get("stage") or f.get("e") is not None or f.get("pot") != o["pot"] or {c: e for c, e in g.loads.items() if c in o["tiles"]} != dict(o["stock"]))

    def undo(self, g, o):
        shards, bodies, rot = g.system("structures").crystals, g.level.__dict__.setdefault("bodies", {}), g.system("decay").corpses
        stock, f = dict(o["stock"]), self.cook(g)
        for c in o["tiles"]:
            if c in shards or c in stock:
                for lying in (shards, bodies, rot):
                    lying.pop(c, None)
        g.system("flora").plants.difference_update(o["tiles"])      # nor any of his herbs
        for c, e in o["stock"]:
            shards[c], bodies[c] = 0, e
        if o["mine"]:
            g.held = None
        corners = [c for c in self.ring(o["pot"], 3) if abs(c[0] - o["pot"][0]) == abs(c[1] - o["pot"][1]) == 3 and c not in (o["box"], o["cord"])]
        for e in o["yours"]:                   # what you left lying here yourself: into your hand, or where nothing stands in line with it
            if g.held is None:
                g.held = e
            elif corners:
                c = corners.pop()
                shards[c], bodies[c] = 0, e
        if "was" in (lines := g.level.toys.get("lines", {})):
            lines["was"] = g.loads             # put back is not come to rest: nothing goes off by the cord
        o.update(mine=0, yours=[], smelt=0, was=[g.held, {c: e for c, e in g.loads.items() if c in o["tiles"]}])
        if f and f["pose"] != "walk":          # and he is called back, with a clean pot
            f.update({"pot": o["pot"], "in": [], "stage": "", "t": 0, "bowl": 0, "fed": [], "no": [], "next": o["pot"], "go": None, "e": None, "has": None, "lost": 0, "host": 1})

    # ---------------------------------------------------------------- the picture
    @staticmethod
    def soup(n, k) -> str:
        return f"{n} bowl{'s' * (n != 1)}" + (f", {2 * k} life each" if n else "")

    def says(self, g, o):
        want, f = f"It opens to the smell of one soup: {self.soup(*o['want'])}.", self.cook(g)
        if not f:
            return want + " But there is no cook here any more."
        if f["pose"] == "walk":
            return want + " But the cook is out walking with you."
        if mind(g, "cook")["you"] <= -2:
            want += " But the cook does not let you near his pot."
        if not self.pot(g, o):
            return want + " The cook is somewhere else with his pot. The cord calls him back."
        inn, stage = f.get("in") or [], f.get("stage")
        now = f" In the pot now: {listed(inn)}. That is {self.soup(*worth(tuple(inn)))}" if inn else " The pot is empty"
        if not inn and f.get("host"):
            now += ", and the cook waits for you to put the first thing in"
        now += f", and it is done in {f['t']} turn{'s' * (f['t'] != 1)}." if stage == "cook" else "."
        if inn and not stage and f.get("e") is None and f.get("has") is None and mind(g, "cook")["you"] > 0 and all(max(abs(c[0] - g.player.x), abs(c[1] - g.player.y)) <= 2 for c in g.loads if c in o["tiles"]):
            now += " All that is left lies within two steps of you, and that he leaves to you."
        return want + (f" The last one was {self.soup(*o['last'])}." if o["last"] else "") + ("" if stage == "serve" else now)

    def shows(self, g, o):
        f = self.pot(g, o)
        n, k = worth(tuple(f.get("in") or ())) if f else (0, 0)
        return dict(pot=[*o["pot"]], want=[*o["want"]], now=[n, k], left=f["t"] if f and f.get("stage") == "cook" else 0, last=[*o["last"]] if o["last"] else None, here=bool(f), stage=(f.get("stage") or "") if f else "")
