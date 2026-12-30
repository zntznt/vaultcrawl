"""What each country gives you to play with, out in the open and between the rooms.

    foundry      a cart on rails: get in at the end of the line and it runs to the other, or send it off empty
    marsh        a sluice wheel: high water sweeps the ditch and floats a raft along it, low water shows the bed
    garden       a flower with a root: feed it, and it throws you to the other end of that root
    catacomb     a stone head as tall as you: it rolls until something stops it, and there is a neck somewhere in line
    observatory  a turning floor about a telescope: everything on it goes round, and you see far the way it looks
    spire        ice you slide on until it ends, and a bell that rings a tongue of it out over the ground
    wastes       a kite on a post, in a wind that keeps its hours, and dunes that the same wind takes apart
    archive      a card cabinet: turn to the note you want, pull the drawer and be filed there

Every one is worked by walking into it, or onto it. `plan` says what that would do and changes nothing; the offer, the
picture and the thing itself all read it. While ground is marked nothing here takes you anywhere you would not be safe.
"""
from __future__ import annotations

from runtime.game import _spend_matter
from web.marks import CORNERS, ORTH, WATER
from web.places import spare
from web.toys import Toy

KEYS = {(-1, 0): "h", (0, 1): "j", (0, -1): "k", (1, 0): "l", (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
SIDE = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
WINDS = ((1, 0), (0, 1), (-1, 0), (0, -1))
CALM, BLOW = 5, 4                      # turns without wind, and turns with it
APART = 11                             # how far one of these stands from the next
RUN = 22                               # the longest line of rails
far = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
on = lambda c, d, k=1: (c[0] + d[0] * k, c[1] + d[1] * k)
tiles = lambda n: f"{n} tile{'' if n == 1 else 's'}"


def flood(start, ground, most=1 << 30) -> dict:
    """Every tile you can walk to over this ground, and the one before it on the way."""
    back, line = {start: None}, [start]
    for c in line:
        if len(back) > most:
            break
        for d in ORTH:
            if (n := on(c, d)) in ground and n not in back:
                back[n] = c
                line.append(n)
    return back


def trail(back, c) -> list:
    out = [c]
    while back[c] is not None:
        out.append(c := back[c])
    return out


class Plaything:
    """What one country has. A piece is a plain dict; `c` is the solid tile somebody walks into."""
    who, no = "", ""                   # what it is called, and what you are told when it does nothing

    def lay(self, g, at, rng, path, n) -> dict | None:
        """A piece for this stretch of path, or None if it does not fit here."""

    def plan(self, g, at, p, c, way) -> dict | None:
        """What walking into `c` that way would do: `say`, `do`, and `to` where it puts you, `hit` who it runs into."""

    def step(self, g, at, p, c, was):
        """You have come onto `c`, one of its soft tiles, from `was`."""

    def soft(self, p) -> list:
        """The tiles that do something to whoever steps on them."""
        return ()

    def turn(self, g, at, p):
        pass

    def spots(self, g, at, p) -> list:
        """Where to stand to use it."""
        return [n for c in p["solid"] for d in ORTH if g.level.walkable(*(n := on(c, d)))]

    def draw(self, g, at, p) -> dict:
        return {}


# ---------------------------------------------------------------- foundry
class Cart(Plaything):
    who, no = "the mine cart", "Something is on the rails."

    def lay(self, g, at, rng, path, n):
        line = next((r for r in at["runs"](path, 8, RUN)), None)
        if not line or not at["stand"]([line[1], line[-2]]):
            return None
        arms, points = [line], None
        for other in at["paths"]:              # where another way leaves this one, the rails do too
            cut = [i for i, c in enumerate(other) if c in line]
            if not cut or points:
                continue
            for i, k in ((cut[-1], 1), (cut[0], -1)):
                j, rest = line.index(other[i]), other[i + 1:] if k > 0 else other[:i][::-1]
                arm = []
                for c in rest[:12]:
                    if c not in at["free"] or c in line:
                        break
                    arm.append(c)
                if 2 <= j <= len(line) - 4 and len(arm) >= 4 and at["stand"]([arm[-2]]):
                    lever = next((c for d in (*ORTH, *CORNERS) if (c := on(line[j], d)) in at["free"] and c not in line and c not in arm and at["stand"]([c])), None)
                    if lever is None:
                        continue
                    arms, points = [line[:j + 1], line[j + 1:], arm], lever
                    break
        rails = [c for a in arms for c in a]
        return dict(arms=arms, points=points, set=1, at=0, solid=[line[1], *([points] if points else [])], tiles=rails)

    def line(self, p, frm=None) -> tuple:
        """The rails as they lie, from where the cart stands: every tile to the far end, and which end that is."""
        frm = p["at"] if frm is None else frm
        if len(p["arms"]) == 1:
            return (p["arms"][0], 1) if frm == 0 else (p["arms"][0][::-1], 0)
        return (p["arms"][0] + p["arms"][p["set"]], p["set"]) if frm == 0 else ((p["arms"][0] + p["arms"][frm])[::-1], 0)

    def plan(self, g, at, p, c, way):
        me = (g.player.x, g.player.y)
        if c == p["points"]:
            def throw():
                p["set"] = 3 - p["set"]
                g.fx.append(dict(t="lever", at=list(c)))
            to = p["arms"][3 - p["set"]][-1]
            return dict(say=f"Throw the points: the rails lead {self.lead(p['arms'][0][-1], to)} instead", do=throw)
        line, end = self.line(p)
        ride, stop = me == line[0], line[-2]
        if any(a.allegiance != "monster" for a in map(lambda t: g.actor_at(*t), line) if a) or g.actor_at(*stop) or (ride and g.actor_at(*line[-1])) or me in line[1:]:
            return None
        hit = [a for t in line[1:-2] if (a := g.actor_at(*t))]
        solid = [stop, *([p["points"]] if p["points"] else [])]
        load = [t for t in line[1:-2] if t in g.system("structures").crystals]

        def go():
            p["solid"], p["at"] = solid, end
            g.fx.append(dict(t="ride", how="cart", path=[list(t) for t in line], me=ride, to=list(stop)))
            shards, bodies = g.system("structures").crystals, g.level.bodies
            for t in load[:1]:                 # it takes what lies on the rails along with it
                if ride and g.held is None:
                    g.held = bodies.pop(t, 0)
                    del shards[t]
                elif line[-1] not in shards:
                    shards[line[-1]], bodies[line[-1]] = shards.pop(t), bodies.pop(t, 0)
        words = f"Get in the cart: it runs {tiles(len(line) - 1)} {self.lead(line[0], line[-1])}" if ride else f"Send the cart off empty, {self.lead(line[0], line[-1])}"
        return dict(say=words + (f" and over {len(hit)}, for {g.force()} each" if hit else ""), do=go, to=line[-1] if ride else None, path=line, hit=hit, solid=solid, it=stop)

    lead = staticmethod(lambda a, b: SIDE[max(ORTH, key=lambda d: d[0] * (b[0] - a[0]) + d[1] * (b[1] - a[1]))])

    def spots(self, g, at, p):
        return [self.line(p)[0][0]]

    def draw(self, g, at, p):
        return dict(rails=[[list(c) for c in a] for a in p["arms"]], cart=[list(p["solid"][0]), list(self.line(p)[0][0])], points=p["points"], set=p["set"])


# ---------------------------------------------------------------- marsh
class Sluice(Plaything):
    who, no = "the sluice", "The wheel does not turn while the ground is marked."

    def lay(self, g, at, rng, path, n):
        line = next((r for r in at["runs"](path, 7, 13)), None)
        if not line:
            return None
        if rng.random() < .5:
            line = line[::-1]
        wheel = next((w for c in line[1:-1] for d in ORTH if (w := on(c, d)) in at["free"] and w not in line and at["stand"]([w])), None)
        if wheel is None:
            return None
        p = dict(line=line, raft=0, high=n % 2 == 0, bed=line[len(line) // 2], dug=False, solid=[wheel], tiles=line)
        if p["high"]:
            g.level.pools.update(line)
        return p

    def plan(self, g, at, p, c, way):
        if g.marks:                            # water is part of the sum: it may not change under a mark
            return None
        line, high = p["line"], not p["high"]
        met = [a for t in line[::-1] if (a := g.actor_at(*t)) and a.allegiance == "monster"] if high else []
        took = {(a.x, a.y) for a in g.actors} - {(a.x, a.y) for a in met}
        ends = {}
        for a in met:                          # the furthest along is carried first
            t = next((t for t in line[::-1] if t not in took and g.level.walkable(*t)), (a.x, a.y))
            t = max(t, (a.x, a.y), key=line.index)
            took.add(t)
            ends[id(a)] = t
        moved = [a for a in met if ends[id(a)] != (a.x, a.y)]

        def go():
            p["high"] = high
            g.fx.append(dict(t="water", at=list(c), high=high, line=[list(t) for t in line]))
            (g.level.pools.update if high else g.level.pools.difference_update)(line)
            for a in moved:
                a.x, a.y = ends[id(a)]
                g._rouse(a)
            if not high and not p["dug"]:
                p["dug"] = True
                at["drop"](p["bed"])
        if high:
            say = "Turn the sluice wheel: the ditch fills and the raft floats" + (f", and it sweeps {len(moved)} to the end" if moved else "")
        else:
            say = "Turn the sluice wheel: the ditch drains" + ("" if p["dug"] else ". Something lies on the bed")
        return dict(say=say, do=go, hit=[], swept=moved)

    def soft(self, p):
        return [p["line"][p["raft"]]] if p["high"] else []

    def step(self, g, at, p, c, was):
        if not p["high"] or c != p["line"][p["raft"]]:
            return None
        end = -1 if p["raft"] == 0 else 0
        line = p["line"] if end else p["line"][::-1]

        def go():
            p["raft"] = end
            g.fx.append(dict(t="ride", how="raft", path=[list(t) for t in line], me=True, to=list(line[-1])))
        return None if g.actor_at(*line[-1]) else dict(say=f"Step on the raft: it floats {tiles(len(line) - 1)} {Cart.lead(line[0], line[-1])}", do=go, to=line[-1], path=line)

    def spots(self, g, at, p):
        return [on(p["solid"][0], d) for d in ORTH if g.level.walkable(*on(p["solid"][0], d))] if not p["high"] else self.soft(p)

    def draw(self, g, at, p):
        return dict(line=[list(c) for c in p["line"]], raft=list(p["line"][p["raft"]]), high=p["high"], wheel=list(p["solid"][0]), bed=None if p["dug"] else list(p["bed"]))


# ---------------------------------------------------------------- garden
class Pod(Plaything):
    who, no = "the throwing flower", "It is not open. It takes matter, or water, and then a moment."

    def lay(self, g, at, rng, path, n):
        walked = set(at["walked"])
        beside = lambda c, not_=(): next(((s, c) for d in ORTH if (s := on(c, d)) in at["free"] and s not in walked and c not in not_ and c in at["free"] and at["stand"]([s])), None)
        a = next((s for c in path[len(path) // 2:] + path[:len(path) // 2] if (s := beside(c))), None)
        if a is None:
            return None
        back, best = flood(a[1], at["open"], 700), None
        steps = {}
        for c, was in back.items():
            steps[c] = steps[was] + 1 if was else 0
        for c in at["walked"]:                 # the further round it is on foot, the better the throw
            if 7 <= far(c, a[1]) <= 15 and at["clear"](c) and (s := beside(c, a)):
                score = steps.get(c, 200) - far(c, a[1])
                if best is None or score > best[0]:
                    best = (score, s)
        if best is None:
            return None
        b = best[1]
        return dict(ends=[a, b], stage=3 if n % 2 == 0 else 0, solid=[a[0], b[0]], tiles=[*a, *b])

    def plan(self, g, at, p, c, way):
        if p["stage"] == 3:
            i = p["solid"].index(c)
            to, me = p["ends"][1 - i][1], (g.player.x, g.player.y)
            if g.actor_at(*to) or not g.level.walkable(*to):
                return None

            def go():
                g.fx.append(dict(t="ride", how="pod", path=[list(me), list(to)], me=True, to=list(to), at=list(c)))
            return dict(say=f"Climb on the flower: it throws you {tiles(far(me, to))} {Cart.lead(me, to)}", do=go, to=to, path=[me, to])
        have = g.system("salvage").inventory(g)
        if p["stage"] or g.held != WATER and have.total() < 1:
            return None

        def feed():
            wet, p["stage"] = g.held == WATER, 1
            if wet:
                g.held, p["stage"] = None, 3
            else:
                _spend_matter(have, 1)
            g.fx.append(dict(t="feed", at=list(c), wet=wet))
        return dict(say="Give the bulb your water: it opens at once" if g.held == WATER else "Feed the bulb 1 matter: in 2 turns it is a flower that throws you", do=feed)

    def turn(self, g, at, p):
        if 0 < p["stage"] < 3:
            p["stage"] += 1

    def draw(self, g, at, p):
        return dict(ends=[[list(s), list(t)] for s, t in p["ends"]], stage=p["stage"])


# ---------------------------------------------------------------- catacomb
class Skull(Plaything):
    who, no = "the great head", "It does not budge that way."

    def lay(self, g, at, rng, path, n):
        for c in path:
            for d in sorted(ORTH, key=lambda d: rng.random()):
                ray = []
                for k in range(1, 10):
                    if on(c, d, k) not in at["free"]:
                        break
                    ray.append(on(c, d, k))
                if len(ray) > 4 and on(c, d, -1) in at["free"] and at["stand"]([c, ray[-2]]):
                    return dict(neck=ray[-2], home=False, solid=[c], tiles=[on(c, d, -1), c, *ray], turned=0)
        return None

    def plan(self, g, at, p, c, way):
        if p["home"] or way not in ORTH:
            return None
        run, hit, me = [], [], (g.player.x, g.player.y)
        for k in range(1, 13):
            t = on(c, way, k)
            if t not in at["open"] or not g.level.walkable(*t) or t in g.loads or at["shut"](t):
                break
            if a := g.actor_at(*t):
                if a.allegiance != "monster":
                    break
                hit.append(a)
            run.append(t)
            if t == p["neck"] and not g.actor_at(*t):
                break
        while run and (g.actor_at(*run[-1]) or not at["fits"](p, [run[-1]])):
            run.pop()
        hit = [a for a in hit if run and far((a.x, a.y), c) < far(run[-1], c)]
        if not run:
            return None
        home = run[-1] == p["neck"]

        def go():
            p["solid"], p["home"] = [run[-1]], home
            g.fx.append(dict(t="ride", how="skull", path=[list(c), *map(list, run)], me=False, to=list(run[-1]), home=home))
            if home:
                at["pay"](p)
        return dict(say=f"Roll the great head {SIDE[way]}, {tiles(len(run))}" + (", onto its neck" if home else "") + (f" and over {len(hit)}, for {g.force()} each" if hit else ""),
                    do=go, hit=hit, solid=[run[-1]], it=run[-1], path=[c, *run])

    def spots(self, g, at, p):
        if p["home"]:
            return []
        c, n = p["solid"][0], p["neck"]
        if (c[0] == n[0]) != (c[1] == n[1]):   # behind it, so that the first push is the one it wants
            b = on(c, (((c[0] > n[0]) - (c[0] < n[0])), ((c[1] > n[1]) - (c[1] < n[1]))))
            return [b] if g.level.walkable(*b) else []
        return super().spots(g, at, p)

    def draw(self, g, at, p):
        return dict(skull=list(p["solid"][0]), neck=list(p["neck"]), home=p["home"])


# ---------------------------------------------------------------- observatory
class Floor(Plaything):
    who, no = "the turning floor", "Something holds the floor where it is."
    RING = (*ORTH, *CORNERS)

    def lay(self, g, at, rng, path, n):
        for c in path:
            for m in (c, *(on(c, d, k) for k in (1, 2) for d in ORTH)):
                ring = [on(m, d) for d in self.RING]
                if m in at["free"] and all(t in at["free"] for t in ring) and at["stand"]([m]):
                    face = rng.randrange(4)
                    return dict(face=face, star=(face + rng.choice((1, 2, 3))) % 4, found=False, solid=[m], tiles=[m, *ring])
        return None

    def plan(self, g, at, p, c, way):
        round_ = lambda t: (c[0] - (t[1] - c[1]), c[1] + (t[0] - c[0]))
        ring, me = [on(c, d) for d in self.RING], (g.player.x, g.player.y)
        if not all(g.level.walkable(*t) or t == me for t in ring) or any(t in g.loads for t in ring) and g.marks:
            return None
        foes = [a for a in g.actors if (a.x, a.y) in ring]
        full = {round_((a.x, a.y)) if a in foes else (a.x, a.y) for a in g.actors}
        face = (p["face"] + 1) % 4
        star = face == p["star"] and not p["found"]

        def go():
            p["face"], p["found"] = face, p["found"] or star
            g.fx.append(dict(t="turned", at=list(c), face=face, star=star))
            for a in foes:
                a.x, a.y = round_((a.x, a.y))
            for lying in (g.system("structures").crystals, g.system("decay").corpses, g.level.bodies, getattr(g, "fell", {})):
                was = {t: lying.pop(t) for t in ring if t in lying}
                lying.update({round_(t): v for t, v in was.items()})
            d = WINDS[face]
            at["see"]({(c[0] + d[0] * k - d[1] * w, c[1] + d[1] * k + d[0] * w) for k in range(1, 30) for w in range(-1 - k // 4, 2 + k // 4)})
            if star:                           # the stars it is set to are the way to the nearest dark
                near = min(((far(t, c), t) for t in at["dark"](g)), default=None)
                if near:
                    at["see"]({(near[1][0] + i, near[1][1] + j) for i in range(-6, 7) for j in range(-6, 7)})
                at["pay"](p)
        return dict(say=f"Turn the floor: everything on it goes round, and the telescope looks {SIDE[WINDS[face]]}" + (", at its own star" if star else ""), do=go, to=round_(me), full=full, turn=True)

    def draw(self, g, at, p):
        return dict(c=list(p["solid"][0]), face=p["face"], star=p["star"], found=p["found"])


# ---------------------------------------------------------------- spire
class Bell(Plaything):
    who, no = "the ice", "The bell is still humming."

    def lay(self, g, at, rng, path, n):
        ice = next((r for r in at["runs"](path, 5, 11, straight=True)), None)
        if not ice:
            return None
        bell = next((b for c in sorted(ice, key=lambda c: far(c, ice[len(ice) // 2])) for d in ORTH if (b := on(c, d)) in at["free"] and b not in ice and at["stand"]([b])), None)
        return bell and dict(ice=ice, rung=0, solid=[bell], tiles=[*ice, bell])

    def plan(self, g, at, p, c, way):
        ice = []
        for k in range(1, 11):
            t = on(c, way, k)
            if t not in at["open"] or not g.level.walkable(*t) or at["shut"](t):
                break
            ice.append(t)
        if p["rung"] or len(ice) < 3:
            return None
        met = [a for t in ice if (a := g.actor_at(*t)) and a.allegiance == "monster"]

        def go():
            p["ice"], p["rung"] = ice, 7
            g.fx.append(dict(t="bell", at=list(c), ice=[list(t) for t in ice]))
            for a in met:
                a._staggered = max(1, getattr(a, "_staggered", 0))
                g._rouse(a)
        return dict(say=f"Ring the bell: ice runs out over {tiles(len(ice))} beyond it" + (f" and holds {len(met)} fast for a turn" if met else ""), do=go, swept=met, path=ice)

    def soft(self, p):
        return p["ice"]

    def step(self, g, at, p, c, was):
        """You slide only if you step on from solid ground. Whoever walks about on the ice minds their feet."""
        way = (c[0] - was[0], c[1] - was[1])
        if was in p["ice"] or c not in p["ice"] or far(c, was) != 1:
            return None
        line = [c]
        while (t := on(line[-1], way)) in p["ice"] and g.level.walkable(*t) and not g.actor_at(*t):
            line.append(t)
        return None if len(line) < 3 else dict(say=f"Step on the ice: you slide {tiles(len(line) - 1)}", to=line[-1], path=line,
                                               do=lambda: g.fx.append(dict(t="ride", how="ice", path=[list(t) for t in line], me=True, to=list(line[-1]))))

    def turn(self, g, at, p):
        p["rung"] = max(0, p["rung"] - 1)

    def spots(self, g, at, p):
        return [p["ice"][0], p["ice"][-1]]

    def draw(self, g, at, p):
        return dict(ice=[list(c) for c in p["ice"]], bell=list(p["solid"][0]), rung=p["rung"])


# ---------------------------------------------------------------- wastes
def wind(g) -> tuple:
    """(which way it blows next or now, is it blowing, turns until that changes)."""
    n, t = divmod(g.turn, CALM + BLOW)
    return WINDS[n % 4], t >= CALM, (CALM if t < CALM else CALM + BLOW) - t


class Kite(Plaything):
    who, no = "the kite", "The string only pulls."

    def lay(self, g, at, rng, path, n):
        for c in path:
            for d in ORTH:
                if (s := on(c, d)) in at["free"] and s not in path and sum(self.land(g, at, s, w) is not None for w in WINDS) > 1 and at["stand"]([s]):
                    heaps = [t for t in at["near"](c, 5) if t in at["free"] and t != s and far(t, s) > 1 and t not in path]
                    rng.shuffle(heaps)
                    drift = []
                    for t in heaps:
                        if len(drift) < 3 and all(far(t, o) > 1 for o in drift):
                            drift.append(t)
                    return dict(dunes={t: 3 for t in drift}, solid=[s], tiles=[s, *drift])
        return None

    def land(self, g, at, c, way):
        """The furthest open ground downwind. It carries you over whatever is between."""
        return next((t for k in range(14, 3, -1) if (t := on(c, way, k)) in at["open"] and at["clear"](t) and not g.actor_at(*t) and g.level.walkable(*t)), None)

    def plan(self, g, at, p, c, way):
        w, blows, left = wind(g)
        to, me = self.land(g, at, c, w), (g.player.x, g.player.y)
        if blows and to:
            return dict(say=f"Take the string: the {SIDE[(-w[0], -w[1])]} wind lifts you {tiles(far(me, to))}", to=to, path=[me, to],
                        do=lambda: g.fx.append(dict(t="ride", how="kite", path=[list(me), list(to)], me=True, to=list(to), at=list(c))))
        if blows:
            return None
        return dict(say=f"Hold the string: the wind comes from the {SIDE[(-w[0], -w[1])]} in {left}" + (f" and lifts you {tiles(far(c, to))}" if to else ", and only pulls"), do=lambda: None)

    def turn(self, g, at, p):
        w, blows, left = wind(g)
        if not blows or g.marks:               # what it uncovers is loaded, and nothing loaded may turn up in a knot
            return
        c = min((c for c, n in p["dunes"].items() if n and c != (g.player.x, g.player.y)), key=lambda c: (-c[0] * w[0] - c[1] * w[1], c), default=None)
        if c:                                  # the first dune the wind meets goes first
            p["dunes"][c] -= 1
            if not p["dunes"][c]:
                at["drop"](c)
                g.fx.append(dict(t="bare", at=list(c)))

    def draw(self, g, at, p):
        return dict(post=list(p["solid"][0]), dunes=[[*c, n] for c, n in p["dunes"].items()])


# ---------------------------------------------------------------- archive
class Cabinet(Plaything):
    who, no = "the card cabinet", "The drawer is stuck."

    def lay(self, g, at, rng, path, n):
        for c in path:
            for s in (on(c, d, k) for k in (1, 2, 0) for d in ((0, -1), (-1, 0), (1, 0), (0, 1))):
                e = on(s, (1, 0))
                if all(t in at["free"] for t in (s, e, on(s, (0, 1)), on(e, (0, 1)))) and len([1 for _, t in at["notes"] if far(t, s) > 7]) > 1 and at["stand"]([s, e]):
                    return dict(card=rng.randrange(99), solid=[s, e], tiles=[s, e, on(s, (0, 1)), on(e, (0, 1))])
        return None

    def cards(self, g, at, p) -> list:
        """What the drawers hold: every room of this world, and its doors."""
        def name(n):
            if isinstance(n, str):
                return g._title(n) or "a blank card"
            to = g._gates.get(n, "").removeprefix("land:")
            return ("the hall" if to == "hall" else f"the door to {g.lands[to]['name']}" if to in g.lands and f"land:{to}" in g._realms else "a door you have not tried")
        return [(name(n), t) for n, t in at["notes"] if far(t, p["solid"][0]) > 7 and g.level.walkable(*t) and (isinstance(n, str) or n in g._gates)]

    def plan(self, g, at, p, c, way):
        cards, me = self.cards(g, at, p), (g.player.x, g.player.y)
        if not cards:
            return None
        note, to = cards[p["card"] % len(cards)]
        if way[1] == -1:
            if g.actor_at(*to):
                return None
            return dict(say=f"Pull the drawer: it files you under {note}, {tiles(far(me, to))} off", to=to, path=[me, to],
                        do=lambda: g.fx.append(dict(t="ride", how="drawer", path=[list(me), list(to)], me=True, to=list(to), at=list(p["solid"][0]))))

        def leaf():
            p["card"] = (p["card"] + 1) % len(cards)
            g.fx.append(dict(t="card", at=list(p["solid"][0])))
        return dict(say=f"Turn to the next card: {cards[(p['card'] + 1) % len(cards)][0]}", do=leaf)

    def spots(self, g, at, p):
        return [t for t in (on(c, (0, 1)) for c in p["solid"]) if g.level.walkable(*t)]

    def draw(self, g, at, p):
        cards = self.cards(g, at, p)
        return dict(c=list(p["solid"][0]), card=cards[p["card"] % len(cards)][0] if cards else "", n=p["card"])


KINDS = dict(foundry=Cart(), marsh=Sluice(), garden=Pod(), catacomb=Skull(), observatory=Floor(), spire=Bell(), wastes=Kite(), archive=Cabinet())


class Country(Toy):
    name = "country"

    # ---------------------------------------------------------------- where it all stands
    def place(self, g, rooms):
        kind, at, level = KINDS.get(g.country()), self.at(g), g.level
        at.update(solid=set(), pieces=[], kind=g.country())
        if kind is None:
            return
        rng, low = self.rng(g), min(getattr(level, "below", level.h), level.h)
        ground = {(x, y) for y in range(low) for x in range(level.w) if level.walkable(x, y)} - g.steps.keys()
        doors = {*g._gates, *getattr(level, "spots", {}).values()} & ground
        fronts = {n: (x, y + 1) for n, (x, y) in getattr(level, "fronts", {}).items()}
        cells = {n: set(c) for n, c in rooms.items() if n not in fronts}
        inside = set().union(*cells.values(), *(p.cells for p, _ in g._places)) if g._on_surface() else set()
        goals = [*sorted(doors), *(t for _, t in sorted(fronts.items()) if t in ground),
                 *(min(c & ground, key=lambda t: (far(t, (sum(x for x, _ in c) // len(c), sum(y for _, y in c) // len(c))), t)) for _, c in sorted(cells.items(), key=lambda r: str(r[0])) if c & ground)]
        if not goals:
            return
        ground = flood(goals[0], ground).keys()
        goals = [t for t in dict.fromkeys(goals) if t in ground]
        rng.shuffle(goals)
        paths = []
        for t in goals[:24]:                       # the ways you will walk anyway: from each place to the ones nearest it
            back = flood(t, ground)
            order = {c: i for i, c in enumerate(back)}
            ends = sorted((o for o in goals if o != t), key=order.get)[:2] or [next(reversed(back))]
            paths += [t for t in (trail(back, o) for o in ends) if t not in paths]
        keep = {on(c, (i, j)) for c in (*doors, *g.steps, *g.steps.values()) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        if g.gift:
            keep |= {on(g.gift, (i, j)) for i in range(-3, 4) for j in range(-3, 4)}
        keep |= {c for n in g.lands.get(g.land, {}).get("court", ()) for c in g._room(n)} if g._on_surface() else set()      # that room is another world's as well
        free = ground - keep - g._busy() - {(g.player.x, g.player.y)}
        roads = free - inside
        level.toys[self.name].update(
            open=frozenset(ground - keep), free=roads, paths=paths, walked=list(dict.fromkeys(c for p in paths for c in p)), inside=frozenset(inside),
            notes=self.notes(g, fronts, cells, ground - keep, inside, doors), rooms=cells)
        self.lend(g, at)
        want = min(14, 3 + len(at["walked"]) // 22)
        for ring in (roads, free):                 # out on the roads first, and in the rooms only where nothing else is wide enough
            at["free"] = set(ring)
            for q in at["pieces"]:
                at["free"] -= {on(t, d) for t in q["tiles"] for d in (*ORTH, *CORNERS, (0, 0))}
            for path in sorted(paths, key=len, reverse=True):
                for i in range(0, len(path), 6):
                    part = [c for c in path[i:i + 24] if c in at["free"]]
                    if len(at["pieces"]) >= want or not part or any(far(part[0], t) < APART for q in at["pieces"] for t in q["tiles"]):
                        continue
                    held = set(at["solid"])
                    p = kind.lay(g, at, rng, path[i:i + 24], len(at["pieces"]))
                    at["solid"] = held
                    if not p:
                        continue
                    p.update(used=False, n=len(at["pieces"]))
                    at["pieces"].append(p)
                    at["solid"] |= set(p["solid"])
                    at.update(dict.fromkeys(p["tiles"], p["n"]))
                    at["free"] -= {on(t, d) for t in p["tiles"] for d in (*ORTH, *CORNERS, (0, 0))}
            if len(at["pieces"]) > 2:
                break
        for k in ("free", "paths", "walked", "runs", "stand"):
            at.pop(k, None)

    @staticmethod
    def notes(g, fronts, cells, open_, inside, doors) -> list:
        """(note, the open tile outside its room) for everything a card could name. A door goes by its own tile."""
        out = [(n, t if t in open_ else min(open_, key=lambda o: (far(o, t), o))) for n, t in sorted(fronts.items())]
        out_ = open_ - inside
        for n, room in sorted(cells.items(), key=lambda r: str(r[0])):
            if isinstance(n, str) and room and (rim := [t for t in out_ if any(on(t, d, k) in room for d in ORTH for k in (1, 2))]):
                out.append((n, min(rim)))
        return out + [(d, min(open_, key=lambda o: (far(o, d), o))) for d in sorted(doors) if open_]

    def lend(self, g, at):
        """What a plaything may ask of the ground it stands on."""
        level = g.level

        def runs(path, least, most, straight=False):
            run = []
            for c in [*path, None]:
                if c in at["free"] and len(run) < most and (not straight or len(run) < 2 or (c[0] - run[-1][0], c[1] - run[-1][1]) == (run[1][0] - run[0][0], run[1][1] - run[0][1])):
                    run.append(c)
                    continue
                if len(run) >= least:
                    yield run
                run = [c] if c in at["free"] else []

        def stand(cells):
            """Can all of these be solid at once, with nobody's way cut? If so they are, until the piece is laid."""
            was = set(at["solid"])
            for c in cells:
                if c in at["solid"] or c not in at["free"] or not spare(c, level.walkable):
                    at["solid"] = was
                    return False
                at["solid"] = at["solid"] | {c}
            return True

        def fits(p, cells):
            """The same for something on the move: with where it stood open again."""
            was = at["solid"]
            at["solid"] = was - set(p["solid"])
            ok = all(spare(c, level.walkable) for c in cells)
            at["solid"] = was
            return ok

        def drop(c):
            """What lay under it: something of the game's own."""
            r = self.rng(g, c)
            if c in g._busy() - {c} or c in g.loads:
                return
            if r.random() < .6:
                g.system("structures").crystals[c] = 0
                level.bodies[c] = r.randrange(6)
            else:
                g.system("salvage").ground.setdefault(c, {"scrap": 2})

        def pay(p):
            """The first time a thing does what it was made for."""
            if p["used"]:
                return
            p["used"] = True
            if g.sparks < g.most() and p["n"] % 2 == 0:
                g.sparks += 1
                g.log("A spark comes loose. It is yours.")
            else:
                g.system("salvage").inventory(g).add({"scrap": 2})
                g.log("Two pieces of matter fall out of it.")

        def see(cells):
            g.system("knowledge").seen.setdefault(g.floor, set()).update(c for c in cells if 0 <= c[0] < level.w and 0 <= c[1] < min(level.h, getattr(level, "below", level.h)))
        at.update(runs=runs, stand=stand, fits=fits, drop=drop, pay=pay, see=see,
                  shut=lambda c: c in g.ways or c in g._gates or c in g.steps,
                  clear=lambda c: c not in at["inside"] and c not in g.system("structures").traps and all(far(c, (a.x, a.y)) > 2 for a in g.actors if a.allegiance == "monster"),
                  near=lambda c, r: sorted((c[0] + i, c[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1)),
                  dark=lambda g: [(a.x, a.y) for a in g.holders.values() if a.y < getattr(level, "below", level.h)])

    # ---------------------------------------------------------------- what it does
    def solid(self, g):
        return getattr(g.level, "toys", {}).get(self.name, {}).get("solid", ())

    def skirt(self, g):
        """Soft tiles that carry off whoever steps on them: a walk to somewhere else goes round."""
        at = self.at(g)
        kind = KINDS.get(at.get("kind"))
        return {c for p in at.get("pieces", ()) for c in kind.soft(p)}

    def slick(self, g):
        """Whatever is shoved over these goes on sliding."""
        at = self.at(g)
        return {c for p in at.get("pieces", ()) for c in p["ice"]} if at.get("kind") == "spire" else ()

    def fine(self, g, at, p, w) -> bool:
        """Would you be safe after it, and still have a way out of whatever is marked?"""
        was, to = at["solid"], w.get("to")
        if to and (to in {t for s in g.systems for t in s.hazard_tiles(g)} or to in g.system("caches").caches or g.system("reactions").is_hazard(*to)):    # a chest may bite
            return False
        at["solid"] = was - set(p["solid"]) | set(w.get("solid", p["solid"]))
        try:
            if to and to != (g.player.x, g.player.y):
                full = w.get("full") or {(a.x, a.y) for a in g.actors}
                return to not in full and to not in at["solid"] and (w.get("turn") or g.level.walkable(*to)) and g._lands(to, full)
            return g.fair()
        finally:
            at["solid"] = was

    def would(self, g, c, way=None, was=None) -> dict | None:
        """What happens if you walk into this tile that way, or onto it from `was`. Nothing is changed by asking."""
        at = self.at(g)
        for p in at.get("pieces", ()):
            kind = KINDS[at["kind"]]
            if c in (p["solid"] if was is None else kind.soft(p)) and (w := kind.plan(g, at, p, c, way) if was is None else None if g.marks else kind.step(g, at, p, c, was)):
                if (to := w.get("to")) and not w.get("turn") and any(g.hostile(g.player, a) and far((a.x, a.y), to) < 6 for a in g.actors):
                    w["say"] += ". Something waits there"
                return dict(w, p=p) if self.fine(g, at, p, w) else None
        return None

    def do(self, g, w):
        from web.relight import tag
        p, at = w["p"], self.at(g)
        w["do"]()
        at["solid"] = {c for q in at["pieces"] for c in q["solid"]}
        for a in w.get("hit", ()):
            g.fx.append(dict(t="hit", a=0, b=tag(a), at=[a.x, a.y], n=g.feels(a, g.force())))
            g._rouse(a)
            g._ping(a, g.force())
        if to := w.get("to"):
            g.player.x, g.player.y = to
            g.phased = True                        # it carried you: that is not a dodge
            if not w.get("turn"):
                at["pay"](p)
        at["see"]({(x + i, y + j) for x, y in w.get("path", ()) for i in range(-4, 5) for j in range(-3, 4)})
        p["tried"] = True

    def bump(self, g, c, way):
        w = self.would(g, c, way)
        if w is None:
            at = self.at(g)
            w = next((KINDS[at["kind"]].plan(g, at, p, c, way) for p in at["pieces"] if c in p["solid"]), None)
            g.log("You had better not. Look where it would leave you." if w else KINDS[at["kind"]].no)
            return False
        self.do(g, w)
        g.pass_turn()
        return True

    def entered(self, g, c):
        if c in self.skirt(g) and (w := self.would(g, c, was=on(c, g.heading, -1))):
            self.do(g, w)
            g.at = w["to"]                         # and it is there that the next turn finds you
            g._come_round()
            g.system("knowledge").on_player_act(g)

    def turn(self, g):
        at = self.at(g)
        for p in at.get("pieces", ()):
            KINDS[at["kind"]].turn(g, at, p)

    # ---------------------------------------------------------------- what you are told
    def lines(self, g) -> list:
        """(way, tile, plan) for all you could work or step on from here."""
        me, soft, out = (g.player.x, g.player.y), self.skirt(g), []
        for d in (*ORTH, *CORNERS):
            c = on(me, d)
            w = self.would(g, c, d) if c in self.solid(g) and not g.actor_at(*c) else self.would(g, c, was=me) if c in soft and not g.actor_at(*c) else None
            if w:
                out.append((d, c, w))
        return out

    def can(self, g):
        at, me, said, out = self.at(g), (g.player.x, g.player.y), set(), []
        if not at.get("pieces") or g.indoors:
            return []
        for d, c, w in self.lines(g):
            if w["say"] not in said:
                said.add(w["say"])
                out.append([KEYS[d], "move", KEYS[d], w["say"], False])
        kind, seen = KINDS[at["kind"]], g.system("knowledge").seen.get(g.floor, ())
        near = [p for p in at["pieces"] if not p.get("tried") and any(t in seen and far(t, me) < 13 for t in p["tiles"])]
        if near and not out:
            reach = g._reach(me)
            best = min(((reach[t], t, p["n"]) for p in near for t in kind.spots(g, at, p) if 0 < reach.get(t, 99) < 18), default=None)
            if best:
                out.append(["g", "goto", list(best[1]), f"Walk to {kind.who}, {tiles(best[0])} off", False])
        return out[:3]

    def strike(self, g):
        """What of it would do somebody harm right now. This is offered in a fight."""
        return [[KEYS[d], "move", KEYS[d], w["say"], True] for d, _, w in self.lines(g) if w.get("hit") or w.get("swept")][:1]

    def show(self, g, known):
        at = self.at(g)
        if not at.get("pieces") or g.indoors:
            return None
        kind, me = KINDS[at["kind"]], (g.player.x, g.player.y)
        out = dict(kind=at["kind"], list=[dict(kind.draw(g, at, p), n=p["n"], tried=bool(p.get("tried"))) for p in at["pieces"] if any(t in known for t in p["tiles"]) and min(max(map(abs, g.off(me, t))) for t in p["tiles"]) < 17],
                   aims=[[list(c), list(w["to"]) if w.get("to") else None, list(w["it"]) if w.get("it") else None, w["say"], [list(t) for t in w.get("path", ())]] for _, c, w in self.lines(g)])
        if at["kind"] == "wastes":
            out["wind"] = [*wind(g)]
        return out


TOYS = [Country]
