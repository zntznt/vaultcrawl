"""The gongs. They lie in the floor, a crystal near each, and all of them have to be struck in the same turn. You have one hand.

What makes that possible is the tailor (web/folk/tailor.py): he cannot see two loose things lie apart, and runs a seam from one to the other. What is
sewn is the floor and not the thing: the square at the far end goes off in the same turn, and what LIES there only a turn later.
So the first try is one turn out. And he takes whichever two are the least walk for him, whether those are the two you need or not.
"""
from __future__ import annotations

from collections import Counter

from web.folk import sway
from web.folk.tailor import Tailor
from web.marks import ICE, LIGHT, WATER, add, beside, step, worn
from web.puzzles import Puzzle

HAVE = (WATER, ICE, LIGHT)             # nothing here undoes anything else here, reaches on by itself, or goes off twice
ROUND = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))
APART = 6                              # steps between two gongs: more than one blast can cover
gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
walk = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])


def rung(g, loads, seams, first, gongs) -> int:
    """The most gongs that one turn strikes if this one is set off and the rest is left to itself: the game's own arithmetic, run ahead."""
    loads, wet, law, best, lit = dict(loads), g.wet(), g.law._replace(sewn=tuple(seams)), 0, [first]
    marks = {}
    while lit:
        for c in lit:
            e = loads.pop(c)
            for t in g.spread(c, e):
                add(marks, t, e, g.force(), 1)
        lit = []
        while marks and not lit:           # cold can hold it for a turn
            marks, wet, gone = step(marks, wet, law)
            law, struck = worn(law, gone), lambda t: gone.get(t, (0,))[0] > 0
            best = max(best, sum(map(struck, gongs)))
            lit = [c for c in sorted(loads) if any(map(struck, (c, *beside(c))))]
    return best


def picks(loads, tiles) -> list:
    """Every pair he might well take: from one in five of the places he could come from, or more."""
    n = Counter(tuple(sorted(p)) for at in tiles for p in [Tailor.pick(gap, at, loads, ())] if p)
    return sorted(p for p in n if n[p] * 5 >= len(tiles))


def falls(g, loads, tiles, gongs) -> bool:
    """Would it come out as it lies, with whatever he sews or with nothing, whichever one is set off?"""
    return any(rung(g, loads, seams, c, gongs) == len(gongs) for seams in ((), *((p,) for p in picks(loads, tiles))) for c in loads)


def thrown(g, loads, tiles, c) -> bool:
    """Is there somewhere to stand, out of all of it, from where a thrown thing finds this one first?"""
    from web.relight import THROW, octant
    hot = {t for o, e in loads.items() for t in g.spread(o, e)}
    for s in tiles:
        way = octant(c[0] - s[0], c[1] - s[1])
        if s not in hot and gap(s, c) <= THROW and g._sees(s, c) and c == min((o for o in loads if gap(s, o) <= THROW and octant(o[0] - s[0], o[1] - s[1]) == way and g._sees(s, o)), key=lambda o: (gap(s, o), o)):
            return True
    return False


class Seam(Puzzle):
    name, word, who = "tailor", "The gongs", "tailor"

    def lay(self, g, rng, at, size, hard):
        (x, y), (w, h) = at, size
        inner = [(i, j) for j in range(y, y + h) for i in range(x, x + w)]
        corners = [(x - 1, y - 1), (x + w, y - 1), (x - 1, y + h), (x + w, y + h)]
        box, cord = rng.sample(corners, 2)
        tiles = [(i, j) for j in range(y - 1, y + h + 1) for i in range(x - 1, x + w + 1) if (i, j) != box]
        for n in range(3000):                                    # one in three hundred comes out, and a small clearing has no room for the harder ones
            if o := self.draft(g, rng, inner, tiles, 1 if w * h < 30 or n > 2700 else hard):
                for c, e in o["laid"]:
                    self.put(g, c, e)
                him = next(f for f in g.level.toys["life"]["folk"] if f["k"] == "tailor")
                him["at"] = him["home"] = max((t for t in tiles if t not in g.loads and t != cord), key=lambda t: (min(gap(t, c) for c in g.loads if c in tiles), t))      # it is his corner
                return dict(o, box=box, cord=cord, at=[c for c, _ in o["laid"]], others=sorted(g.loads.keys() - {c for c, _ in o["laid"]}), hit=[-1] * len(o["gongs"]))
        return None

    def draft(self, g, rng, inner, tiles, hard):
        """Backwards: how it lies when one throw does it, and then each thing that matters drawn back to where it is not yet right."""
        a, b = rng.sample(inner, 2)
        near = [t for t in inner if 0 < walk(t, a) <= 2]
        gongs = [b, *rng.sample(near, min(len(near), 1 + (hard > 2)))]
        if any(walk(b, t) < APART for t in gongs[1:]) or len(gongs) > 2 and walk(*gongs[1:]) < 2:
            return None
        # what he would take instead lies where it cannot just be blown up, for another would go with it; and not where the first blast comes by, for from there its seam would do as well
        c = [t for t in inner if t not in gongs and walk(t, a) > 2 and 1 < min(walk(t, a), walk(t, b)) <= 3] if hard > 1 else []
        c = [rng.choice(c)] if c else []
        if hard > 1 and not c:
            return None
        end, kinds = [a, b], rng.sample(HAVE, 2 + (hard > 1))
        lie = lambda *where: dict(zip(where, kinds))
        if picks(lie(a, b), tiles) != [tuple(sorted(end))] or rung(g, lie(a, b), [(a, b)], a, gongs) < len(gongs) or not thrown(g, lie(a, b), tiles, a):
            return None
        full = {a, b, *c, *gongs}
        q = self.back(rng, b, tiles, full - {b}, 2)              # what must lie on its gong
        p = self.back(rng, a, tiles, full - {a} | {q}, 3) if hard > 2 else a      # and what has to strike two
        if not p or not q or c and tuple(sorted((p, q))) in picks(lie(p, q, *c), tiles):
            return None                                          # he has to be wrong about it, from nearly wherever he comes
        for way in {(p, q, *c), (p, q), (a, b, *c) if c else (p, q), (p, b), (a, q)} - {(a, b)}:
            if falls(g, lie(*way), tiles, gongs):                # and none of it is for show
                return None
        return dict(gongs=gongs, laid=[*zip((p, q, *c), kinds)], end=end)

    @staticmethod
    def back(rng, to, tiles, full, most):
        """Where it can be pulled here from, in one straight line."""
        out = []
        for i, j in ROUND:
            for n in range(1, most + 1):
                line = [(to[0] + i * k, to[1] + j * k) for k in range(-1, n + 1)]
                if walk(line[-1], to) <= most and all(t in tiles and t not in full for t in line):
                    out.append(line[-1])
        return rng.choice(out) if out else None

    # ---------------------------------------------------------------- where the things have got to
    @staticmethod
    def put(g, c, e):
        g.system("structures").crystals[c] = 0
        g.level.__dict__.setdefault("bodies", {})[c] = e

    def where(self, g, o) -> list:
        """Each of them: a tile, "hand" if you carry it, or None if it is gone."""
        loads, out, me = g.loads, [], (g.player.x, g.player.y)
        for (_, e), c in zip(o["laid"], o["at"]):
            if c == "hand" and g.held != e:
                c = me
            if c not in (None, "hand") and loads.get(c) != e:
                new = [t for t, k in loads.items() if k == e and t not in o["others"] and t not in o["at"] and gap(t, c) <= 6]
                c = min(new, key=lambda t: (gap(t, c), t)) if new else "hand" if g.held == e and gap(c, me) < 2 else None
            out.append(c)
        return out

    def settled(self, g, o):
        o["at"] = self.where(g, o)
        o["others"] = sorted(g.loads.keys() - set(o["at"]))
        self.spoken(g, o, {c for c in o["at"] if c in o["tiles"]})
        g.system("flora").plants.difference_update(o["gongs"])   # nothing takes root in brass

    @staticmethod
    def spoken(g, o, now):
        """What lies here is the tailor's work: the neighbours walk round it and carry none of it off, as with what lies in a sealed court. It is fair game again
        as soon as it lies anywhere else. Whoever is after you, a blast, and you yourself ask nobody."""
        was, life = set(o.get("kept", ())), g.level.toys["life"]
        now = now - {f["at"] for f in life["folk"]}               # whoever stands on it has to be able to get off
        if now != was:
            life["floor"] |= was
            life["floor"] -= now
            life["maps"].clear()                                 # how far it is to anywhere goes by this
            o["kept"] = sorted(now)

    def solved(self, g, o):
        self.spoken(g, o, set())
        if him := next((f for f in g.level.toys["life"]["folk"] if f["k"] == "tailor"), None):
            sway(g, "tailor", "you", 2)                          # you tore it, and it was sewn for that
            g.fx.append(dict(t="life", k="tailor", id=him["id"], what="glad", at=[*him["at"]], cry="mm-hm!"))

    def moved(self, g, o):
        return not any(t in g.marks for t in o["tiles"]) and (self.where(g, o) != [c for c, _ in o["laid"]] or self.poor(g))

    @staticmethod
    def poor(g) -> bool:
        return g.system("salvage").inventory(g).total() < 1

    def undo(self, g, o):
        for c in self.where(g, o):
            if c == "hand":
                g.held = None
            elif c:
                g.system("structures").crystals.pop(c, None)
                g.level.bodies.pop(c, None)
        o["at"] = [c for c, _ in o["laid"]]
        for c, e in o["laid"]:
            for t in [t for t in o["tiles"] if t in g.loads and t not in o["at"] and (t == c or g.loads[t] == e and 0 in (t[0] - c[0], t[1] - c[1]))]:
                room = [n for n in o["tiles"] if n not in g.loads and n not in o["at"] and n != o["box"] and not any(0 in (n[0] - a, n[1] - b) for (a, b), _ in o["laid"])]
                if room:                                         # somebody else's, or yours: it makes way, or both would go off
                    g._slide(t, min(room, key=lambda n: (gap(n, t), n)))
            self.put(g, c, e)
        o["others"], o["hit"] = sorted(g.loads.keys() - set(o["at"])), [-1] * len(o["gongs"])
        self.spoken(g, o, set(o["at"]))
        if self.poor(g):                                         # something to throw
            g.system("salvage").inventory(g).add({"scrap": 1})

    # ---------------------------------------------------------------- the gongs only listen
    def blown(self, g, o, gone):
        o["hit"] = [g.turn if gone.get(tuple(c), (0,))[0] else t for c, t in zip(o["gongs"], o["hit"])]

    def turn(self, g, o):
        return min(o["hit"]) >= 0 and len(set(o["hit"])) == 1

    def says(self, g, o):
        n, hit = len(o["gongs"]), [t for t in o["hit"] if t >= 0]
        late = max(hit, default=0) - min(hit, default=0)
        how = "Nothing has struck them yet." if not hit else f"{len(hit)} of {n} {'has' if len(hit) < 2 else 'have'} been struck." if len(hit) < n else f"Last time the last came {late} turn{'s' * (late != 1)} after the first."
        f = next((f for f in g.level.toys["life"]["folk"] if f["k"] == "tailor"), None)
        him = "The tailor is not in this world any more, and it was laid out for him." if not f else "The tailor is not about just now." if gap(f["at"], o["gongs"][0]) > 16 else f"The tailor is about, with {f.get('reel', 2)} thread{'s' * (f.get('reel', 2) != 1)}."
        return f"{'Both' if n < 3 else 'All three'} gongs in the floor want to be struck in the same turn, by whatever goes off on them. {how} {him}"

    def shows(self, g, o):
        return dict(gongs=[[*c, g.turn - t if t >= 0 else -1] for c, t in zip(o["gongs"], o["hit"])], late=max(o["hit"]) - min(o["hit"]) if min(o["hit"]) >= 0 else -1)
