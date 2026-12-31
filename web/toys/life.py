"""Who lives here, and what they want.

Two kinds of small folk belong to each country, one more is a long way from home, and birds go everywhere. Each has one
habit you can learn by watching it, and a use. They act on what lies about (bodies, crystals, weeds, scrap, light) and on each
other, whether you are looking or not. One or two people in each world want something, and show it over their head. Bring it, and
they settle: a place to rest that was not there before, and a face you will meet again in the hall. Now and then the weather of
the country itself happens, told of three turns ahead.

None of them is an actor: they cannot be struck or block a way. What goes off under them does hurt them. They see a mark like you
do and run for clear ground, two steps a turn, the slow ones one. A small one that is caught is gone, and leaves what it carried; somebody
who wants something takes one wound and falls at the second, and if that was your doing the house of this country holds it against you.
They keep off thresholds and out of rooms that are still held. Every one is a dict in `at(g)["folk"]`:
id, k (what it is), at, home, pose (how it is drawn), and whatever its kind needs.
"""
from __future__ import annotations

import random
import re
from collections import deque

from web.folk import FAR, PEOPLE, mind, sway
from web.marks import CHARGE, ELEMENTS, FIRE, LIGHT, ORTH, WATER, add as pile
from web.toys import Toy

HALL = "hall"
ROUND = (*ORTH, (1, 1), (-1, 1), (1, -1), (-1, -1))
KEYS = {(1, 0): "l", (-1, 0): "h", (0, 1): "j", (0, -1): "k", (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
NATIVE = {"archive": ("moth", "silverfish"), "garden": ("hare", "snail"), "foundry": ("hen", "dog"), "marsh": ("heron", "hermit"), "catacomb": ("rat", "bearers"),
          "observatory": ("owl", "jelly"), "spire": ("mitten", "elk"), "wastes": ("tent", "fin"), HALL: ("chair", "porter")}
ROAM = ("moth", "silverfish", "hare", "snail", "hen", "hermit", "rat", "owl", "jelly", "tent", "heron")      # who you may meet a long way from home
FEW = {"dog": 2, "owl": 2, "elk": 1, "tent": 2, "bearers": 1, "chair": 1, "porter": 1, "mitten": 2, "heron": 3}
CALLED = {"moth": "the moth", "silverfish": "the silverfish", "hare": "the hedge hare", "snail": "the watering snail", "hen": "the kettle hen", "dog": "the furnace dog",
          "heron": "the heron", "hermit": "the hermit", "rat": "the rat", "bearers": "the bearers", "owl": "the owl", "jelly": "the jellyfish", "mitten": "the mitten", "elk": "the elk",
          "tent": "the tent", "fin": "the fin", "chair": "the chair", "porter": "the porter", "birds": "the birds", "camel": "the paper camel"}
SOULS = ("diver", "cage", "post", "twins", "cook", "chart", "moon", "tailor", "scarf", "horn")
WHO = {"diver": "the diver", "cage": "the one with the cage", "post": "the letter carrier", "twins": "the two in one coat", "cook": "the cook", "chart": "the one with the map",
       "moon": "the paper moon", "tailor": "the tailor", "scarf": "the little one with the scarf", "horn": "the horn player"}
ROAMS = 8                              # turns out of your reach before one of the ten sets out
SLOW = ("snail", "hermit", "tent", "chair", "bearers", *SOULS)       # one step a turn when they run
ALOFT = ("birds", "fin")               # over it or under it: nothing on the ground reaches them
THRICE = 3                             # what somebody short of matter is short of
SIGNS, LASTS = 3, 12                   # turns an hour is told of before it comes, and turns it stays
SKY = {"archive": "paper", "garden": "bloom", "foundry": "ash", "marsh": "tide", "catacomb": "candles", "observatory": "stars", "spire": "frost", "wastes": "herd"}
# what lies on the ground for whoever steps on it first
GIVES = {"scrap": ("matter", 1), "bundle": ("matter", 2), "float": ("matter", 2), "ember": ("spark", 1), "star": ("spark", 1), "fish": ("life", 4), "candle": ("life", 1),
         "rime": ("life", 2), "page": ("sight", 5), "bottle": ("sight", 5)}


class Turn:
    """One look at the ground: where you are, who is about, and what there is to go for."""

    def __init__(self, g, s):
        p = g.player
        self.g, self.s, self.me, self.folk = g, s, (p.x, p.y), s["folk"]
        self.run, self.still = s["run"], s["still"]
        self.shards, self.plants, self.rot = g.system("structures").crystals, g.system("flora").plants, g.system("decay").corpses
        self.bag = g.system("salvage").inventory(g)
        self.fight = bool(g.marks) or any(getattr(a, "awake", False) and self.gap((a.x, a.y), self.me) <= 9 for a in g.actors)

    # ---- where things are
    def gap(self, a, b) -> int:
        i, j = abs(a[0] - b[0]), abs(a[1] - b[1])
        if self.g.loop:
            i, j = min(i, self.g.loop[0] - i), min(j, self.g.loop[1] - j)
        return max(i, j)

    def off(self, a, b) -> tuple:
        return self.g.off(a, b)

    def begin(self):
        """What only a turn needs: a die of its own, who stands where, and which rooms are still held."""
        g, s = self.g, self.s
        self.rng = random.Random(f"{g.seed}:{g.land}:{g.current_z}:{g.turn}")
        if s["held"] != len(g.holders):
            s["held"], s["dark"], s["maps"] = len(g.holders), frozenset(c for n in g.holders for c in g._room(n)), {}
        self.full = {(a.x, a.y) for a in g.actors} | {f["at"] for f in self.folk} | {self.me}
        self._mine = self._ways = None
        self.shut = s["dark"]
        if self.me in s["dark"]:               # where you are fighting, the bold ones follow
            self.shut = s["dark"] - {c for n in g.holders for room in [g._room(n)] if self.me in room for c in room}
        return self

    def free(self, c) -> bool:
        return c in self.s["floor"] and c not in self.full and c not in self.s["dark"] and self.g.level.walkable(*c) and c not in self.g.marks

    def bare(self, c) -> bool:
        """Free, and with nothing of the game's own lying there."""
        return self.free(c) and c not in self.shards and c not in self.rot and c not in self.plants and c not in self.s["busy"] and all(d["at"] != c for d in self.s["drops"])

    def field(self, goal, most=420) -> dict:
        """How far each tile about here is from the goal, on foot. Kept, since most goals stay where they are."""
        maps = self.s["maps"]
        if goal in maps:
            return maps[goal]
        floor, dark, far, q = self.s["floor"], self.s["dark"], {goal: 0}, deque([goal])
        while q and len(far) < most:
            x, y = q.popleft()
            n = far[x, y] + 1
            for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if c not in far and c in floor and c not in dark:
                    far[c] = n
                    q.append(c)
        while len(maps) > 11:
            del maps[next(iter(maps))]
        maps[goal] = far
        return far

    def mine(self) -> dict:
        """The same, from where you stand. You move every turn, so this one is not kept."""
        if self._mine is None:
            self._mine = self.field(self.me, 260)
            self.s["maps"].pop(self.me, None)
        return self._mine

    def about(self, c, r=1) -> list:
        return [(c[0] + i, c[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if i or j]

    def spot(self, c, r=1, bare=True):
        """A tile beside this one to put something on, the nearest first."""
        ok = self.bare if bare else self.free
        return next((n for n in sorted(self.about(c, r), key=lambda n: (self.gap(n, c), abs(n[0] - c[0]) + abs(n[1] - c[1]), n)) if ok(n)), None)

    def sees(self, c) -> bool:
        return c in self.g._eyes

    # ---- getting about
    def put(self, f, c):
        self.full.discard(f["at"])
        f["at"] = c
        self.full.add(c)

    def ways(self) -> dict:
        """{tile: (how far to you, the next tile on the way)} from everywhere, over thresholds and past whoever is asleep. Found once a turn, and only if somebody asks."""
        if self._ways is None:
            g, back = self.g, {}
            for p, to in sorted(s for s in g.steps.items() if g.level.walkable(*s[0])):
                back.setdefault(to, []).extend((p[0] + i, p[1] + j) for i, j in ORTH)
            far, q = {self.me: (0, self.me)}, deque([self.me])
            while q and len(far) < 5000:
                x, y = at = q.popleft()
                for c in (*((x + i, y + j) for i, j in ORTH), *back.get(at, ())):
                    if c not in far and c in self.s["floor"] and g.level.walkable(*c):
                        far[c] = far[at][0] + 1, at
                        q.append(c)
            self._ways = far
        return self._ways

    def leave(self, f) -> bool:
        """Out of a room that is somebody else's: on foot, or over its threshold."""
        out = min((c for c in self.reach(f["at"], 30, ()) if c not in self.s["dark"]), key=lambda c: (self.gap(c, f["at"]), c), default=None)
        if out:
            return self.dash(f, out, 1, 30)
        room = next((r for n in self.g.holders for r in [self.g._room(n)] if f["at"] in r), ())
        out = next((c for p, to in sorted(self.g.sills.items()) if to not in self.s["dark"] and any((p[0] + i, p[1] + j) in room for i, j in ORTH) for c in [self.spot(to, 3, bare=False)] if c), None)
        if out:
            self.put(f, out)
        return bool(out)

    def step(self, f, field, down=True) -> bool:
        """One step along a field, down it or up it."""
        x, y = f["at"]
        here, best = field.get((x, y)), None
        if here is None:
            return False
        for i, j in ROUND:
            c, floor = (x + i, y + j), self.s["floor"]
            n = field.get(c)
            if n is None or (n >= here if down else n <= here) or i and j and not ((x + i, y) in floor and (x, y + j) in floor):
                continue
            if (best is None or (n < best[0] if down else n > best[0])) and self.free(c):
                best = n, c
        if best:
            self.put(f, best[1])
        return best is not None

    def to(self, f, goal, steps=1) -> bool:
        """Toward a tile, as far as the last step before standing on it if it is taken. False when there is no way."""
        went = False
        for _ in range(steps):
            went = f["at"] != goal and self.step(f, self.field(goal)) or went
        return went

    def flee(self, f, steps=1):
        for _ in range(steps):
            if not self.step(f, self.mine(), down=False):
                self.wander(f, 1)

    def reach(self, at, most=6, shut=None) -> dict:
        """How far each tile is from this one for somebody in a hurry: over marked ground as well, and into the room you are in."""
        shut = self.shut if shut is None else shut
        far, q = {at: 0}, deque([at])
        while q:
            x, y = q.popleft()
            for c in ((x + i, y + j) for i, j in ROUND) if far[x, y] < most else ():
                if c not in far and c in self.s["floor"] and c not in shut and self.g.level.walkable(*c) and c not in self.full:
                    far[c] = far[x, y] + 1
                    q.append(c)
        return far

    def dash(self, f, goal, steps=1, most=10) -> bool:
        """Toward a tile, marks or no marks, as far as beside it if it is taken."""
        far, went = self.reach(goal, most, () if f["at"] in self.shut else None), False
        for _ in range(steps):
            x, y = f["at"]
            here = min((c for c in ((x + i, y + j) for i, j in ROUND) if c in far and c not in self.full), key=lambda c: (far[c], c), default=None)
            if here is None or f["at"] == goal or far[here] >= min((far[c] for c in [f["at"]] if c in far), default=99):
                break
            self.put(f, here)
            went = True
        return went

    def clear(self, f, steps, foes):
        """Off the mark it stands on, to the nearest clear ground and as far as it gets; or away from whoever is within two steps."""
        at, marks = f["at"], self.g.marks
        near = [(a.x, a.y) for a in foes]
        if at not in marks and min((self.gap(at, c) for c in near), default=9) > 2:
            return
        far = self.reach(at, shut=() if at in self.shut else None)
        away = lambda c: -min(2, min((self.gap(c, o) for o in near), default=9))
        self.dash(f, min((c for c in far if c not in marks), key=lambda c: (far[c] if at in marks else 0, away(c), far[c], c), default=at), steps)

    def wander(self, f, much=.35, reach=6):
        if self.rng.random() < much:
            i, j = self.rng.choice(ORTH)
            c = f["at"][0] + i, f["at"][1] + j
            if self.free(c) and self.gap(c, f["home"]) <= reach:
                self.put(f, c)

    # ---- what happens
    def did(self, f, what, **more):
        """Somebody did what they do. If you saw it, now you know that about them."""
        if self.sees(f["at"]) or self.gap(f["at"], self.me) < 3:
            self.g.__dict__.setdefault("life_known", {})[f["k"]] = 1
            self.g.fx.append(dict(t="life", k=f["k"], id=f["id"], what=what, at=[*f["at"]], **more))

    def tell(self, what, **more):
        self.g.fx.append(dict(t="hour", what=what, at=[*self.me], **more))

    def prize(self, what, n) -> tuple:
        """What you would really get: a spark is matter to somebody whose hands are full of them, and so is life to the well."""
        g = self.g
        if what == "spark" and g.sparks >= g.most() or what == "life" and g.player.hp >= g.player.max_hp:
            return "matter", 1
        return what, n

    def words(self, what, n) -> str:
        what, n = self.prize(what, n)
        return {"matter": f"{n} matter", "spark": "a spark", "life": f"{min(n, self.g.player.max_hp - self.g.player.hp)} life"}[what]

    def give(self, what, n, at):
        g = self.g
        what, n = self.prize(what, n)
        if what == "matter":
            self.bag.add({"scrap": n})
        elif what == "spark":
            g.sparks += 1
        elif what == "life":
            g._mend(n)
        g.fx.append(dict(t="gave", what=what, n=n, at=[*at]))

    def show(self, at, r=5):
        """The ground round a tile, put on your map as if you had been."""
        g, know = self.g, self.g.system("knowledge")
        w, h = g.level.w, g.level.h
        know.seen.setdefault(g.floor, set()).update((x, y) for i in range(-r, r + 1) for j in range(-r, r + 1) if i * i + j * j <= r * r + 2
                                                    for x, y in [g.lap((at[0] + i, at[1] + j))] if 0 <= x < w and 0 <= y < h)

    def lay(self, c, e) -> bool:
        """A crystal of this element, here, like any other."""
        if len(self.shards) > 60 or not hasattr(self.g.level, "bodies"):
            return False
        self.shards[c], self.g.level.bodies[c] = 0, e
        return True

    def lift(self, c) -> int:
        self.shards.pop(c, None)
        return self.g.level.bodies.pop(c, CHARGE)

    def person(self, k):
        """Somebody by name, if they are in this world and on their feet."""
        return next((f for f in self.folk if f["k"] == k), None)

    def news(self, what, by=None, to=None, at=None):
        """Something happened: "hurt", "fell", "glad", "helped", or a word of your own. `by` and `to` are "you", a person's name, or a house. Whoever sees it hears of it next turn."""
        self.s.setdefault("news", []).append(dict(what=what, by=by, to=to, at=at or self.me))

    def mark(self, tiles, element, n, turns) -> bool:
        """Mark ground, as anything else here does: to go off in so many turns. Not where it would leave you no way out, or on you with less than two turns to go."""
        g, marks = self.g, dict(self.g.marks)
        tiles = [c for c in tiles if g.level.walkable(*c)]
        if not tiles or turns < 2 and self.me in tiles:
            return False
        for c in tiles:
            pile(marks, c, element, n, turns)
        if not g.fair(marks):
            return False
        g.marks = marks
        g.fx.append(dict(t="lay", a=0, what=element, tiles=[[*c, 0] for c in tiles]))
        return True

    def drop(self, c, k, left):
        self.s["next"] += 1
        self.s["drops"].append(dict(id=self.s["next"], at=c, k=k, left=left))

    def crystal(self, f, r, ok=lambda e: True, spare=True):
        """The nearest crystal on foot. In a room that is still held, or near you when you mean to have it, they leave them be."""
        far = None
        for c in self.shards:
            if self.gap(c, f["at"]) <= r and c in self.s["floor"] and c not in self.s["dark"] and c != self.me and ok(self.g.level.bodies.get(c, CHARGE)):
                key = self.gap(c, f["at"]), c
                far = key if far is None or key < far else far
        return far and far[1]

    def onward(self, at):
        """The nearest thing you have yet to see to: a room still held, somebody who wants something, a door."""
        g = self.g
        best = min(((self.gap(at, (a.x, a.y)), (a.x, a.y)) for a in g.holders.values()), default=None) \
            or min(((self.gap(at, f["at"]), f["at"]) for f in self.folk if f.get("want") and f["pose"] != "glad"), default=None) \
            or min(((self.gap(at, c), c) for c in g.ways if self.gap(at, c) > 3), default=None)
        return best and best[1]

    def startle(self, at, r=5):
        """A noise. Birds go up, hands let go, and nobody asleep stays so, nor any keeper as near: to one awake it is as loud as this twice over (web/toys/senses.py)."""
        if hasattr(self.g, "emit"):                # a letterbox tried out on paper is heard by nobody
            self.g.emit("noise", pos=tuple(at), volume=2 * r)
        for f in self.folk:
            if self.gap(f["at"], at) <= r and f["at"] != at:
                if f["k"] == "birds" and f["pose"] != "up":
                    rise(self, f)
                elif f["k"] == "dog" and f["pose"] == "sleep":
                    f["pose"], f["t"] = "wake", 1
                elif f["k"] == "owl":
                    f["pose"], f["to"] = "", [*self.off(f["at"], at)]


# ================================================================ what each of them does with a turn
def birds(w, f):
    """Seven paper birds. Walk among them and they go up, and come down again nearer to something you have not seen to."""
    if f["pose"] == "up":
        f["pose"] = ""
    d = w.gap(f["at"], w.me)
    if d <= 2 and w.run:
        return rise(w, f)
    seed = next((c for c in sorted(w.plants) if w.gap(c, f["at"]) <= 5), None) if w.g.turn % 3 == f["id"] % 3 else None
    if f["at"] in w.plants:
        w.plants.discard(f["at"])
        w.did(f, "peck")
    elif not (seed and w.to(f, seed)):
        w.wander(f, .3)


def rise(w, f):
    goal, at = w.onward(f["at"]), f["at"]
    if goal:
        w.show(goal, 4)
    f["pose"], f["home"] = "up", f["at"]
    far = [c for c in w.field(goal, 900) if 7 <= w.gap(c, at) <= 13 and w.free(c)] if goal and goal not in w.s["dark"] else []
    if not far:
        i, j = w.off(at, goal) if goal else (w.rng.choice((-1, 1)), w.rng.choice((-1, 1)))
        k = 10 / (max(abs(i), abs(j)) or 1)
        end = w.g.lap((at[0] + round(i * k), at[1] + round(j * k)))
        far = [c for c in w.about(end, 3) if w.free(c)] or [c for c in w.mine() if 6 <= w.gap(c, at) and w.free(c)]
    w.did(f, "rise", to=[*goal] if goal else None)
    if far:
        end = min(far, key=lambda c: (w.gap(c, goal) if goal else 0, c)) if goal and goal not in w.s["dark"] else min(far, key=lambda c: (w.gap(c, goal or c), c))
        w.put(f, end)
        f["home"] = end


def moth(w, f):
    """It comes to whatever is lit: a lamp that stands still, a crystal of fire or light, a hearth. Its wings are the map of where it came from."""
    d = w.gap(f["at"], w.me)
    if f["pose"] == "perch":
        f["t"] += 1
        if w.run > 1 or f["t"] > 9:
            f["pose"], f["rest"], f["home"] = "", 40, f["at"]
            spot = w.spot(w.me, 2, bare=False)
            return w.put(f, spot) if spot else None
        return w.put(f, w.me)
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if w.run > 1 and d <= 2:
        return w.flee(f, 2)
    if not f["rest"] and w.still and d <= 8:
        if d <= 1 and w.still > 1:
            f["pose"], f["t"] = "perch", 0
            w.show(f["far"], 6)
            w.did(f, "perch", to=[*f["far"]])
            return w.put(f, w.me)
        return w.to(f, w.me, 2)
    lit = next((c["at"] for c in w.s["camps"] if w.gap(c["at"], f["at"]) < 9), None) or w.crystal(f, 7, lambda e: e in (FIRE, LIGHT))
    if lit and w.gap(lit, f["at"]) > 1:
        w.to(f, lit)
    elif lit and w.g.turn % 5 == 0:
        w.did(f, "circle")
    else:
        w.wander(f, .6)


def silverfish(w, f):
    """It eats ink, and leaves what the ink was holding."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    body = min((c for c in w.rot if w.gap(c, f["at"]) <= 12 and c not in w.s["dark"] and c != w.me), key=lambda c: (w.gap(c, f["at"]), c), default=None)
    if f["pose"] == "eat":
        f["t"] -= 1
        if f["t"] > 0:
            return
        f["pose"] = ""
        if f["at"] in w.rot:
            e = w.g.loads.get(f["at"])
            w.rot.pop(f["at"], None)
            w.g.level.bodies.pop(f["at"], None)
            w.lay(f["at"], e) if e is not None else w.drop(f["at"], "scrap", 40)
            return w.did(f, "ate", e=e)
        return None
    if body and body == f["at"]:
        f["pose"], f["t"] = "eat", 3
        return w.did(f, "eat")
    if body:
        return w.to(f, body, 2)
    page = None if f["rest"] else next((d for d in w.s["drops"] if d["k"] == "page" and w.gap(d["at"], f["at"]) <= 5), None)
    if page and page["at"] == f["at"]:
        page["k"], page["left"], f["rest"] = "scrap", 40, 40      # one page fills it for a while, as a crumb does the hen
        return w.did(f, "ate")
    if page:
        return w.to(f, page["at"])
    if f.get("with", 0):
        f["with"] -= 1
        return w.gap(f["at"], w.me) > 2 and w.to(f, w.me, 2)
    if w.run > 1 and w.gap(f["at"], w.me) <= 2:
        return w.flee(f, 2)
    if w.g.turn % 4 < 2:                       # a dash, and a stop
        w.wander(f, .9)
        w.wander(f, .9)


def hare(w, f):
    """Clipped out of a hedge. It moves when you do not, and it has something buried."""
    if w.me == f["den"]:
        return None
    f["pose"] = "sit" if f["at"] == f["den"] else ""
    if f["pose"] or not w.still and not w.s["on"] == "bloom":
        return None
    if w.to(f, f["den"], 2):
        w.did(f, "hop")
    elif w.rng.random() < .3:
        den(w, f)


def den(w, f):
    near = [c for c in w.field(f["at"], 200) if 4 <= w.gap(c, f["at"]) <= 9 and w.bare(c)]
    if near:
        f["den"] = f["home"] = w.rng.choice(near)


def snail(w, f):
    """Its shell is a watering can. Something comes up behind it."""
    if f["pose"] == "tuck":
        f["t"] -= 1
        f["pose"] = "tuck" if f["t"] > 0 else ""
        return
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if w.g.turn % 2:
        return
    was = f["at"]
    if f["at"] == f["home"] or not w.to(f, f["home"]):
        near = [c for c in w.field(was, 160) if 4 <= w.gap(c, was) and w.free(c)]
        f["home"] = w.rng.choice(near) if near else was
    f["n"] = f.get("n", 0) + (f["at"] != was)
    if f["at"] != was and f["n"] % 4 == 0 and w.bare(was) and sum(w.gap(c, was) < 7 for c in w.plants) < 8:
        w.plants.add(was)
        w.did(f, "water", to=[*was])


def hen(w, f):
    """She is a kettle. She eats scrap, wherever it is, and lays it again as fire."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if f["pose"] == "lay":
        f["pose"], c = "", w.spot(f["at"])
        if c and w.lay(c, FIRE):
            f["rest"] = 25
            w.did(f, "laid", to=[*c])
        return
    if w.run > 1 and w.gap(f["at"], w.me) <= 1:
        w.did(f, "cluck")
        w.startle(f["at"], 3)
        return w.flee(f, 2)
    heaps = w.g.system("salvage").heaps
    if heaps.get(f["at"], {}).get("depleted") is False and not f["rest"]:
        heaps[f["at"]]["depleted"] = True
        w.g.system("salvage")._heap_timers[f["at"]] = w.g.turn + 90
        f["pose"] = "lay"
        return w.did(f, "ate")
    crumb = next((d for d in w.s["drops"] if d["k"] == "scrap" and w.gap(d["at"], f["at"]) <= 6), None)
    if crumb and crumb["at"] == f["at"] and not f["rest"]:
        w.s["drops"].remove(crumb)
        f["pose"] = "lay"
        return w.did(f, "ate")
    heap = crumb["at"] if crumb else min((c for c, h in heaps.items() if not h["depleted"] and w.gap(c, f["at"]) <= 9 and c not in w.s["dark"]), key=lambda c: (w.gap(c, f["at"]), c), default=None)
    if heap and not f["rest"]:
        return w.to(f, heap)
    if not f["rest"] and w.bag.total() > 3 and 1 < w.gap(f["at"], w.me) <= 6:
        return w.to(f, w.me)                   # she can hear it in your pocket
    f["pose"] = "peck" if w.rng.random() < .4 else ""
    w.wander(f, .4)


def dog(w, f):
    """Asleep on the warm floor, breathing out sparks. Come one step at a time, and stand still between."""
    if f.get("with", 0):
        f["with"] -= 1
        f["pose"] = "lit" if f["with"] else ""
        f["home"] = f["at"]
        return w.gap(f["at"], w.me) > 1 and w.to(f, w.me, 2)
    d = w.gap(f["at"], w.me)
    if f["pose"] == "sleep":
        if w.run > 1 and d <= 3:
            f["pose"], f["t"] = "wake", 1
        elif w.g.turn % 9 == f["id"] % 9 and sum(w.gap(o["at"], f["at"]) < 3 for o in w.s["drops"] if o["k"] == "ember") < 2 and (c := w.spot(f["at"])):
            w.drop(c, "ember", 24)
            w.did(f, "breathe", to=[*c])
        if f["pose"] == "sleep":
            return
    if f["pose"] == "wake":
        f["pose"], f["t"] = "", 20
        w.s["drops"][:] = [o for o in w.s["drops"] if o["k"] != "ember" or w.gap(o["at"], f["at"]) > 3]
        w.did(f, "bark")
        w.startle(f["at"], 7)
        near = [c for c in w.field(f["at"], 400) if 6 <= w.gap(c, f["at"]) <= 11 and w.gap(c, w.me) > 5 and w.free(c)]
        f["home"] = w.rng.choice(near) if near else f["home"]
    f["t"] = f.get("t", 0) - 1                 # one that has walked with you never barked, and lies down where it is
    if f["at"] == f["home"] or f["t"] < 0 or not w.to(f, f["home"], 2):
        f["pose"], f["home"] = "sleep", f["at"]
        w.did(f, "sleep")


def heron(w, f):
    """It stands in one place until there is a fish. Stand with it and half of the fish is yours."""
    d = w.gap(f["at"], w.me)
    if w.run > 1 and d <= 2:
        f["t"] = 0
        return rise(w, f)
    f["pose"] = "" if f["pose"] == "up" else f["pose"]
    f["rest"] = max(0, f.get("rest", 0) - 1)
    pool = min((c for c in getattr(w.g.level, "pools", ()) if w.gap(c, f["at"]) <= 6 and w.free(c)), key=lambda c: (w.gap(c, f["at"]), c), default=None)
    if f["rest"]:
        return pool and f["at"] not in w.g.level.pools and w.to(f, pool)
    f["pose"], quiet = "fish", w.still and d <= 3
    f["t"] = f.get("t", 0) + (3 if quiet else 1)
    if f["t"] >= 12:
        f["t"], f["rest"], f["pose"] = 0, 30, ""
        c = w.me if quiet else w.spot(f["at"])
        if c:
            w.did(f, "catch", to=[*c])
            w.give("life", 4, c) if quiet else w.drop(c, "fish", 12)


def hermit(w, f):
    """It lives in a crystal. Any other crystal looks better."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if f["pose"] == "tuck":
        f["t"] -= 1
        f["pose"] = "tuck" if f["t"] > 0 else ""
        return
    bare = f.get("e") is None
    if f["rest"] and not bare:
        return w.wander(f, .4)
    c = w.crystal(f, 14 if bare else 8, lambda e: e != f.get("e"))
    if c == f["at"]:
        e = w.lift(c)
        if not bare:
            w.lay(c, f["e"])
        f["e"], f["rest"], f["home"] = e, 30, c
        return w.did(f, "swap", e=e)
    if c:
        w.to(f, c, 2 if bare else 1)
    elif bare and w.g.turn % 20 == 0:
        f["e"] = w.rng.randrange(6)            # it found something. Nobody saw what
    else:
        w.wander(f, .5)


def rat(w, f):
    """It has two nests, and whatever is in the one ought to be in the other."""
    if f.get("e") is not None:
        there = f["home"] if w.gap(f["at"], f["home"]) > 1 else None
        if there and w.to(f, there, 2):
            return
        c = w.spot(f["at"])
        if c and w.lay(c, f["e"]):
            f["e"], f["rest"], f["home"], f["far"] = None, 6, f["far"], f["home"]
            w.did(f, "stow", to=[*c])
        return
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if w.run > 1 and w.gap(f["at"], w.me) <= 2:
        return w.flee(f, 2)
    c = None if f["rest"] else w.crystal(f, 12)
    if c == f["at"]:
        f["e"] = w.lift(c)
        w.did(f, "steal", e=f["e"])
    elif c:
        w.to(f, c, 2)
    else:
        w.wander(f, .6)


def bearers(w, f):
    """Four of them and what they carry. They have been going from one end to the other for some time."""
    f.setdefault("tail", [])
    if w.me == f.get("next"):
        f["t"] = f.get("t", 0) + 1
        f["pose"] = "wait"
        if f["t"] < 5:
            return w.did(f, "halt") if f["t"] == 1 else None
    f["t"], f["pose"], was = 0, "", f["at"]
    if w.gap(f["at"], f["home"]) <= 1 or not w.to(f, f["home"]):
        if f.get("e") is not None and (c := w.spot(f["at"])) and w.lay(c, f["e"]):
            f["e"] = None                      # what was laid on the bier goes where they were going
            w.did(f, "stow", to=[*c])
        ends = [c for c in w.field(f["at"], 900) if w.gap(c, f["at"]) >= 8 and w.free(c)]
        f["home"] = w.rng.choice(ends) if ends else f["at"]
    if f["at"] != was:
        f["tail"] = [was, *f["tail"]][:4]
        i, j = f["at"][0] - was[0], f["at"][1] - was[1]
        f["next"] = f["at"][0] + i, f["at"][1] + j
    if w.run and any(w.gap(w.me, c) <= 1 for c in f["tail"][2:]):
        f["n"] = f.get("n", 0) + 1
        if f["n"] == 4:
            w.did(f, "joined")
            w.give("spark", 1, w.me)
    elif w.gap(w.me, f["at"]) > 6:
        f["n"] = 0
    if w.s["on"] == "candles" and w.s["n"] % 2 == 0 and f["tail"] and w.bare(f["tail"][-1]):
        w.drop(f["tail"][-1], "candle", 14)


def owl(w, f):
    """It looks at the nearest thing you have not seen to. It has never looked at anything else."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    goal = w.onward(f["at"])
    i, j = w.off(f["at"], goal) if goal else (0, 0)
    f["to"] = [i, j]
    if w.run > 1 and w.gap(f["at"], w.me) <= 1:
        f["pose"] = "shut"
        w.did(f, "blink")
        return w.flee(f, 1)
    f["pose"] = ""
    if w.g.turn % 11 == f["id"] % 11:
        w.wander(f, 1, 9)
        w.did(f, "look")


def jelly(w, f):
    """A star chart that drifts. It goes out when anything moves, and drinks whatever shines."""
    d = w.gap(f["at"], w.me)
    if f.get("with", 0):
        f["with"] -= 1
        f["pose"] = "full"
        w.show(w.me, 9)
        return d > 1 and w.to(f, w.me, 2)
    f["rest"] = max(0, f.get("rest", 0) - 1)
    f["pose"] = "" if f["rest"] or w.run and d <= 4 else "lit"
    c = None if f["rest"] else w.crystal(f, 9, lambda e: e in (LIGHT, CHARGE))
    if c == f["at"]:
        f["with"], f["e"] = 24, w.lift(c)
        return w.did(f, "drink", e=f["e"])
    if c:
        w.to(f, c)
    elif w.g.turn % 2:
        w.wander(f, .8, 8)


def mitten(w, f):
    """One of two. The other one is somewhere."""
    other = next((o for o in w.folk if o["k"] == "mitten" and o is not f), None)
    if f["pose"] == "pair":
        if other and f["id"] < other["id"]:
            w.wander(f, .5)
        elif other and w.gap(f["at"], other["at"]) > 1:
            w.to(f, other["at"], 2)
        return
    if other and w.gap(f["at"], other["at"]) <= 4:
        w.to(f, other["at"], 2)
        if w.gap(f["at"], other["at"]) <= 1:
            f["pose"] = other["pose"] = "pair"
            f["with"] = other["with"] = 0
            other["home"] = f["home"] = f["at"]
            w.did(f, "found", to=[*other["at"]])
            if w.gap(f["at"], w.me) <= 5:
                w.give("life", 8, w.me)
                w.give("spark", 1, w.me)
        return
    if f.get("with"):
        f["pose"] = "held"
        return w.gap(f["at"], w.me) > 1 and w.to(f, w.me, 2)
    f["pose"] = "beg" if w.gap(f["at"], w.me) <= 2 else ""
    if not f["pose"]:
        w.wander(f, .5)


def elk(w, f):
    """Candles for antlers. It is passing through, and has been for as long as anybody remembers."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    d = w.gap(f["at"], w.me)
    if w.run > 1 and d <= 2 and f["pose"] != "out":
        f["pose"], f["t"] = "out", 40
        w.did(f, "bolt")
        w.startle(f["at"], 4)
    if f["pose"] == "out":
        f["t"] -= 1
        f["pose"] = "out" if f["t"] > 0 else ""
        return w.flee(f, 1) if d < 7 else w.wander(f, .4)
    f["pose"] = "bow" if w.still and d <= 2 and not f["rest"] else ""
    if f["pose"]:
        return w.did(f, "bow")
    if f.get("lead"):
        goal = w.onward(f["at"])
        f["lead"] -= 1
        if goal and w.gap(f["at"], w.me) <= 5:
            field = w.field(next((c for c in w.about(goal, 9) if w.free(c)), goal), 1400)
            return w.step(f, field)
        return
    was = f["at"]
    if w.g.turn % 2 and (w.gap(f["at"], f["home"]) <= 1 or not w.to(f, f["home"])):
        ends = [c for c in w.field(f["at"], 700) if w.gap(c, f["at"]) >= 7 and w.free(c)]
        f["home"] = w.rng.choice(ends) if ends else f["at"]
    f["n"] = f.get("n", 0) + (f["at"] != was)
    if f["at"] != was and f["n"] % 5 == 0 and w.bare(was) and sum(w.gap(c, was) < 7 for c in w.plants) < 6:
        w.plants.add(was)                      # where it has stood, the snow is gone
        w.did(f, "thaw", to=[*was])


def tent(w, f):
    """Somebody lives in it. It walks up, sits down, and shows you what it has."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if f["pose"] == "shut":
        f["t"] -= 1
        f["pose"] = "shut" if f["t"] > 0 else ""
        return
    d = w.gap(f["at"], w.me)
    f["pose"] = "sit" if d <= 1 and not f["rest"] else ""
    if f["pose"]:
        return
    if not f["rest"] and d <= 8 and w.g.turn % 2:
        return w.to(f, w.me)
    c = w.crystal(f, 8, lambda e: e != f["e"]) if f["rest"] else None      # nobody about: it does business with the ground
    if c == f["at"]:
        f["e"], e = w.lift(c), f["e"]
        w.drop(c, "bundle", 40)
        return w.did(f, "deal", e=f["e"], gone=e)
    w.to(f, c) if c else w.wander(f, .5, 9)


def fin(w, f):
    """Something swims under the sand. It cannot bear a footstep, and throws up what it swallows."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    d = w.gap(f["at"], w.me)
    if w.run > 1 and d <= 4:
        f["pose"] = "deep"
        return w.flee(f, 2)
    f["pose"] = ""
    if f["rest"]:
        return w.wander(f, .8, 8)
    if w.still and d <= 5:                     # round you, once
        i, j = w.off(w.me, f["at"])
        c = w.me[0] + max(-2, min(2, i - (j > 0) + (j < 0))), w.me[1] + max(-2, min(2, j + (i > 0) - (i < 0)))
        if w.free(c):
            w.put(f, c)
    else:
        w.wander(f, .9, 8)
    f["t"] = f.get("t", 0) + (3 if w.still and d <= 5 else 1)
    if f["t"] >= 14:
        f["t"], f["rest"], f["pose"] = 0, 40, "leap"
        c = w.spot(f["at"])
        if c:
            w.drop(c, "bundle", 40)
            w.did(f, "leap", to=[*c])


def chair(w, f):
    """It comes after you when your back is turned."""
    d = w.gap(f["at"], w.me)
    f["rest"] = max(0, f.get("rest", 0) - 1)
    back = d > w.gap(f["at"], w.s["was"])
    if back and d > 2 and w.to(f, w.me, 2):
        w.did(f, "creep")


def porter(w, f):
    """He goes from door to door trying the handles."""
    if f.get("ask"):
        door = tuple(f["ask"])
        if w.gap(f["at"], door) > 2 and w.to(f, door, 2):
            return
        f["pose"], f["t"] = "point", f.get("t", 0) + 1
        if f["t"] > 14:
            f["ask"], f["pose"], f["t"] = None, "", 0
        return
    ways = sorted(w.g.ways)
    if not ways:
        return
    door = ways[f.get("n", 0) % len(ways)]
    if w.gap(f["at"], door) > 2 and w.to(f, door):
        return
    f["n"] = f.get("n", 0) + (w.rng.random() < .25)
    w.did(f, "try", to=[*door])


def camel(w, f):
    """Folded out of one very large sheet. There were more of them once."""
    x, y = f["at"]
    f["t"] -= 1
    for j in (0, 1, -1, 2, -2):
        if w.free(c := (x + f["way"], y + j)):
            w.put(f, c)
            break
    else:
        f["t"] -= 3
    if f["t"] <= 0 and not (w.sees(f["at"]) and f["t"] > -14):
        f["gone"] = 1


def soul(w, f):
    """Somebody who wants something."""
    who = PEOPLE[f["k"]]
    if f["pose"] == "glad":
        return who.settled(w, f)
    if f["pose"] != "walk" and mind(w.g, f["k"])["you"] <= -2 and w.gap(f["at"], w.me) <= 4:
        return w.flee(f, 1)                    # they have seen what you do to people
    if f["pose"] != "walk" and who.live(w, f):
        return
    if f["pose"] == "walk":
        d = w.gap(f["at"], w.me)
        if d > 1:
            w.to(f, w.me, 2 if d > 2 else 1)
        if w.gap(f["at"], f["want"][1]) <= 2:
            glad(w, f)
    elif f["pose"] == "" and w.gap(f["at"], w.me) <= 6 and w.g.turn % 4 == 0:
        w.did(f, "wave")


from web.toys.nerves import NERVE, pressed, spared  # noqa: E402
from web.toys.street import duck, stands  # noqa: E402

GO = {k: v for k, v in globals().items() if k in {*sum(NATIVE.values(), ()), "birds", "camel"}} | dict.fromkeys(SOULS, soul)


def trod(w, f):
    """You have walked onto somebody. They make way: onto the tile you came from, or whichever is free."""
    k, was = f["k"], w.s["was"]
    if k == "birds" or k == "heron":
        return rise(w, f)
    if k == "moth" and f["pose"] == "perch":
        return
    if f.get("e") is not None and k == "rat":
        c = w.spot(w.me, 2)
        if c and w.lay(c, f["e"]):
            f["e"], f["rest"] = None, 30
            w.did(f, "drop", to=[*c])
    if k == "hare" and f["pose"] == "sit":
        what = ("matter", 2) if f["id"] % 2 else ("spark", 1)
        w.did(f, "dug", to=[*w.me])
        w.give(*what, w.me)
        den(w, f)
        f["pose"] = ""
    if k in ("snail", "hermit") or k == "tent":
        f["pose"], f["t"] = "shut" if k == "tent" else "tuck", 5
        w.did(f, "tuck")
    if k == "dog" and f["pose"] == "sleep":
        f["pose"] = "wake"
    w.full.discard(f["at"])
    c = was if was != w.me and w.gap(was, w.me) <= 1 and w.free(was) else w.spot(w.me, 2, bare=False)
    if c:
        w.put(f, c)


# ================================================================ people
def glad(w, f):
    """They have what they wanted. They settle where they are, and it is light there from now on."""
    g, s = w.g, w.s
    ok = lambda c: w.gap(c, f["at"]) <= 5 and sum(n in s["floor"] for n in w.about(c)) > 5 and c not in s["busy"] and not any(w.gap(c, o) < 2 for o in g._gates) and not any(w.gap(c, o["at"]) < 6 for o in s["camps"])
    near = [c for c in w.field(f["at"], 160) if ok(c)]
    c = next((c for c in near if not any(n in s["dark"] for n in w.about(c, 3))), near[0] if near else None)
    f["pose"] = "glad"
    if c:
        s["camps"].append(dict(at=c, who=f["k"], since=g.turn))
        if g._on_surface():
            g._town_tiles |= {n for n in [c, *w.about(c, 2)] if n in s["floor"]}
        w.put(f, next((n for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1)) if w.free(n)), f["at"]))
        f["home"] = f["at"]
    met = g.__dict__.setdefault("life_met", [])
    met.append([f["k"], g.land])
    w.news("glad", "you", f["k"], f["at"])
    sway(g, f["k"], "you", 2)
    name = WHO[f["k"]]
    w.did(f, "glad", to=[*c] if c else None, say=f"{name[0].upper()}{name[1:]} settles here. " + ("There is a light now, and you can rest by it." if c and g._on_surface() else "They will remember it."))
    w.give("spark", 1, w.me)
    w.give("life", 6, w.me)


def word(g, note) -> str:
    """One word off the floor of a room: the longest in its name."""
    title = g.m["graph"]["nodes"].get(note, {}).get("title", note).strip("_ ")
    return max(re.findall(r"\w+", title), key=len, default=title)[:14]


def crave(g, s, rng, at, used) -> list:
    """Something this world can really give them."""
    out = []
    for kind in rng.sample(("walk", "matter", "crystal", "word"), 4):
        if kind in used:
            continue
        if kind == "walk":
            doors = sorted(c for c in g.ways if 8 <= abs(c[0] - at[0]) + abs(c[1] - at[1]) and c[1] < getattr(g.level, "below", 1 << 30))
            if doors:
                out.append([kind, rng.choice(doors)])
        elif kind == "matter":
            out.append([kind, THRICE])
        elif kind == "crystal" and (have := sorted(set(getattr(g.level, "bodies", {}).values()))):
            out.append([kind, rng.choice(have)])
        elif kind == "word" and g.level.__dict__.get("room_of"):
            out.append([kind, 0])
    return out[0] if out else ["matter", THRICE]


# ================================================================ the hours
def omen(w):
    """The country's own weather. It is told of, it comes, it goes, and it waits for you to finish fighting."""
    s, g = w.s, w.g
    kind = SKY.get(g.country())
    if not kind or not g._on_surface() or w.me[1] >= getattr(g.level, "below", 1 << 30):
        return
    s["n"] += 1
    if s["n"] == s["due"] - SIGNS:
        s["on"], s["sky"] = "", kind
        w.tell(kind, n=SIGNS)
        if kind == "stars":
            near = [c for c in w.mine() if 2 <= w.gap(c, w.me) <= 5 and w.bare(c)]
            s["rings"] = w.rng.sample(near, min(3, len(near)))
    elif s["n"] == s["due"]:
        s["on"] = kind
        w.tell(kind, n=0)
        START.get(kind, lambda w: None)(w)
    elif s["on"] and s["n"] < s["due"] + LASTS:
        DURING.get(kind, lambda w: None)(w)
    elif s["on"]:
        s["on"] = s["sky"] = ""
        s["prints"].clear()
        w.tell(kind, n=-1)
        s["due"] = s["n"] + w.rng.randint(45, 70)


def scatter(w, k, n, left, lo=2, hi=7):
    near = [c for c in w.mine() if lo <= w.gap(c, w.me) <= hi and w.bare(c)]
    for c in w.rng.sample(near, min(n, len(near))):
        w.drop(c, k, left)


def flood(w):
    """What the water brings goes by, one step a turn."""
    s = w.s
    for d in s["drops"]:
        if d["k"] in ("float", "bottle"):
            c = d["at"][0] + s["way"], d["at"][1]
            if w.gap(c, w.me) == 0 or not (c in s["floor"] and w.g.level.walkable(*c)):
                c = next((n for n in ((d["at"][0], d["at"][1] + 1), (d["at"][0], d["at"][1] - 1)) if n in s["floor"] and w.g.level.walkable(*n) and n != w.me), d["at"])
            d["at"] = c
    if s["n"] % 3 == 0:
        near = [c for c in w.mine() if w.off(w.me, c)[0] * s["way"] < -2 and w.gap(c, w.me) <= 7 and w.bare(c)]
        if near:
            w.drop(w.rng.choice(near), "bottle" if w.rng.random() < .3 else "float", 11)


def fall(w):
    if w.s["n"] - w.s["due"] < 3 and w.s["rings"]:
        c = w.s["rings"].pop()
        c = c if w.bare(c) else w.spot(c, 2)
        if c:
            first = len(w.s["rings"]) == 2 and w.lay(c, LIGHT)
            if not first:
                w.drop(c, "star", 9)
            w.g.fx.append(dict(t="hour", what="star", at=[*c], n=0))


def track(w):
    """Ash keeps the feet of everybody, seen or not."""
    s = w.s
    if w.run:
        s["prints"].append([*s["was"], *w.off(s["was"], w.me), 0])
    for f in w.folk:
        if (old := f.get("was")) and old != f["at"] and w.gap(old, f["at"]) < 4:
            s["prints"].append([*old, *w.off(old, f["at"]), 1])
    del s["prints"][:-70]
    if s["n"] % 4 == 1:
        scatter(w, "ember", 1, 5, 2, 5)


def bloom(w):
    if w.run and w.bare(w.s["was"]) and sum(w.gap(c, w.me) < 6 for c in w.plants) < 12:
        w.plants.add(w.s["was"])


def toll(w):
    f = next((f for f in w.folk if f["k"] == "bearers"), None)
    far = [c for c in w.mine() if 5 <= w.gap(c, w.me) <= 9 and w.free(c)]
    if f is None:
        f = add(w.s, "bearers", w.me)
        w.folk[-1]["guest"] = 1
    if far and w.gap(f["at"], w.me) > 8:
        w.put(f, w.rng.choice(far))
        f["tail"] = []
    goal = w.onward(f["at"])
    side = goal and min((c for c in w.mine() if w.free(c)), key=lambda c: (w.gap(c, goal), c), default=None)
    f["home"] = side or f["home"]


def gather(w):
    """A herd, from over there to over there."""
    way = w.rng.choice((-1, 1))
    near = [c for c in w.s["floor"] if w.off(w.me, c)[0] * way <= -6 and w.gap(c, w.me) <= 11 and w.free(c)]
    near.sort()
    for k, c in enumerate(w.rng.sample(near, min(6, len(near)))):
        w.full.add(c)
        f = add(w.s, "camel", c)
        f.update(way=way, t=24, load=k % 2 == 0)


START = {"paper": lambda w: scatter(w, "page", 6, 16), "tide": lambda w: w.s.update(way=w.rng.choice((-1, 1))), "stars": fall, "candles": toll, "herd": gather,
         "frost": lambda w: scatter(w, "rime", 4, 13)}
DURING = {"tide": flood, "stars": fall, "ash": track, "bloom": bloom, "paper": lambda w: w.s["n"] % 4 == 0 and scatter(w, "page", 1, 10)}


def add(s, k, at, **more) -> dict:
    f = dict(id=s["next"], k=k, at=at, home=at, pose="", **more)
    s["next"] += 1
    s["folk"].append(f)
    return f


class Life(Toy):
    name = "life"

    # ---------------------------------------------------------------- who is here to begin with
    def place(self, g, rooms):
        from web.toys import TOYS             # it is what loads this file
        s, rng, level, land = self.at(g), self.rng(g), g.level, g.country()
        floor = {(x, y) for y in range(level.h) for x in range(level.w) if level.tiles[y][x] != "#" and level.walkable(x, y)} - set(g.steps) - set(g._gates)
        floor -= {c.xy(t) for toy in TOYS if hasattr(toy, "courts") for c in toy.courts(g) for t in c.floor}      # what lies in a sealed court is its lock: they would carry it off
        floor -= g.level.__dict__.get("nook", set())      # and what nobody has found, they have not found either
        busy = g._busy() | set(getattr(level, "spots", {}).values())
        s.update(folk=[], drops=[], camps=[], prints=[], rings=[], maps={}, floor=floor, dark=frozenset(), busy=frozenset(busy - set(g.system("structures").crystals)), held=-1, next=1,
                 run=0, still=0, hid=0, lone=0, me=(g.player.x, g.player.y), was=(g.player.x, g.player.y), n=0, due=SIGNS + rng.randint(12, 24), on="", sky="", way=1)
        if not floor:
            return
        dark = {c for n in g.holders for c in g._room(n)}
        roof = getattr(level, "below", 1 << 30)
        pool = sorted(c for c in floor if c not in dark and c not in busy and c[1] < roof) or sorted(floor - dark) or sorted(floor)
        rng.shuffle(pool)
        size, surface = len(pool), g._on_surface()
        native = NATIVE.get(land, NATIVE["archive"])
        cast = [k for k in native for _ in range(min(FEW.get(k, 6), 2 + size // 260))]
        if land != HALL:
            cast += [rng.choice([k for k in ROAM if k not in native])] * (1 + size // 700) + ["birds"] * min(4, 1 + size // 400)
        if "bearers" in cast and surface is False:
            cast.remove("bearers")
        if land == "spire" and cast.count("mitten") < 2:
            cast.append("mitten")
        for k in cast:
            at = next((c for c in pool if all(max(abs(c[0] - f["at"][0]), abs(c[1] - f["at"][1])) > 4 for f in s["folk"])), pool[0])
            pool.remove(at) if len(pool) > 1 else None
            f = add(s, k, at)
            near = [c for c in pool if 4 <= max(abs(c[0] - at[0]), abs(c[1] - at[1])) <= 10] or [at]
            if k == "hare":
                f["den"] = rng.choice(near)
            elif k in ("moth", "rat"):
                f["far"] = rng.choice(near)
            elif k == "dog":
                f["pose"] = "sleep"
            if k in ("hermit", "tent"):
                f["e"] = rng.randrange(6)
            if k == "rat" and surface:         # something to begin with
                g.system("structures").crystals[at] = 0
                level.bodies[at] = rng.randrange(6)
        if surface and land != HALL and g.room_notes:
            self.people(g, s, rng, pool, dark)

    def people(self, g, s, rng, pool, dark):
        """One or two of them, out in the open, not far from where you come in."""
        n, start = sorted(g.lands).index(g.land), g.level.player_start
        wide = [c for c in pool if all((c[0] + i, c[1] + j) in s["floor"] for i, j in ROUND) and not any(max(abs(c[0] - d[0]), abs(c[1] - d[1])) < 6 for d in list(g._gates))]
        about = stands(g)
        wide = [c for c in wide if c in about] or wide      # where the ways meet, if there is such a place
        used = []
        for k in range(1 + (len(g.room_notes) > 3)):
            close = sorted(wide or pool, key=lambda c: (abs(max(abs(c[0] - start[0]), abs(c[1] - start[1])) - (9 + 12 * k)), c))[:12]
            at = rng.choice([c for c in close if all(f["at"] != c for f in s["folk"])] or close)
            want = crave(g, s, rng, at, used)
            used.append(want[0])
            who = SOULS[(2 * n + k) % len(SOULS)]
            if who not in g.__dict__.get("folk_gone", ()):
                add(s, who, at, want=want)
        rest = [k for i in range(len(SOULS)) for k in [SOULS[(2 * n + 5 + i) % len(SOULS)]] if k not in g.__dict__.get("folk_gone", ()) and all(f["k"] != k for f in s["folk"])]
        for who in rest[:1 + (len(g.room_notes) > 3)]:      # and who wants nothing of you, and is about their own business
            far = sorted((c for c in wide or pool if all(max(abs(c[0] - f["at"][0]), abs(c[1] - f["at"][1])) > 2 for f in s["folk"])), key=lambda c: (max(abs(c[0] - start[0]), abs(c[1] - start[1])), c))[:80]
            if far:
                add(s, who, rng.choice(far), want=None)

    def ready(self, g):
        s = self.at(g)
        return s if s.get("folk") is not None else None

    def aims(self, g, a):
        """Somebody who lives here can have a creature after them in place of you: `a.baited` = (their name, the last turn of it)."""
        who, till = getattr(a, "baited", ("", -1))
        return next((f["at"] for f in (self.ready(g) or {}).get("folk", ()) if f["k"] == who), None) if g.turn <= till else None

    # ---------------------------------------------------------------- once a turn
    def entered(self, g, c):
        s = self.ready(g)
        if not s:
            return
        s["me"] = c
        if g.land == HALL:
            self.guests(g, s)
        self.brings(g, c)

    def lies(self, g, c):
        from web.folk.post import THINGS          # it is loaded after this file
        return " and ".join(THINGS[d["k"]] for d in (self.ready(g) or {}).get("drops", ()) if d["at"] == c)

    def brings(self, g, c):
        s = self.ready(g) or dict(drops=())
        for d in [d for d in s["drops"] if d["at"] == c]:
            s["drops"].remove(d)
            w, (what, n) = Turn(g, s), GIVES[d["k"]]
            goal = what == "sight" and w.onward(c)
            if goal:
                w.show(goal, n)
                g.fx.append(dict(t="gave", what="sight", n=0, at=[*c], to=[*goal]))
            else:
                w.give(what if what != "sight" else "matter", n if what != "sight" else 1, c)

    def guests(self, g, s):
        """Everybody you have helped finds the way to the hall, and waits by the door you met them behind."""
        here = {(f["k"], f.get("from")) for f in s["folk"]}
        for who, land in getattr(g, "life_met", ()):
            door = g.level.spots.get(land)
            if (who, land) not in here and door:
                w = Turn(g, s).begin()
                if at := w.spot(door, 3):
                    add(s, who, at, want=None)["from"] = land
                    s["folk"][-1]["pose"] = "glad"

    def turn(self, g):
        s = self.ready(g)
        if not s:
            return
        me = g.player.x, g.player.y
        moved = me != s["me"]
        s["was"], s["me"] = s["me"], me
        s["run"], s["still"] = (s["run"] + 1, 0) if moved else (0, s["still"] + 1)
        w = Turn(g, s)
        self.tidings(w)
        w.begin()
        for f in s["folk"]:
            if f["k"] in PEOPLE and f["pose"] == "" and (w.gap(f["at"], me) > 16 or w.ways().get(f["at"], (0,))[0] > 30):
                self.roam(w, f)
        for f in s["folk"] if g.crossed else ():       # whoever was walking with you comes through the fold behind you
            if f["pose"] == "walk" and w.gap(f["at"], me) > 3 and (c := w.begin().spot(me, 2, bare=False)):
                f["at"] = c
        if w.fight:                            # nothing of their own now: they look to their skins
            s["hid"] = 2
            self.panic(w.begin())
            return
        if s["hid"]:
            s["hid"] -= 1
            for f in s["folk"]:                # whoever was walking with you is still walking with you
                if f["pose"] == "walk" and not s["hid"] and w.gap(f["at"], me) > 3 and (c := w.begin().spot(me, 2, bare=False)):
                    f["at"] = c
            w.begin()
            for f in s["folk"]:                # the animals have forgotten already
                if f["k"] not in PEOPLE and not f.get("cold") and f["at"] not in s["dark"]:
                    f["was"] = f["at"]
                    GO[f["k"]](w, f)
            return
        w.begin()
        for d in s["drops"]:
            d["left"] -= 1
        s["drops"][:] = [d for d in s["drops"] if d["left"] > 0]
        frost = s["on"] == "frost"
        omen(w)
        seen = False
        for f in list(s["folk"]):
            d = w.gap(f["at"], me)
            f["was"] = f["at"]
            if d > 16:
                continue
            if f.pop("off", 0) > ROAMS:        # they have come a long way, and are at home here now
                f["home"] = f["at"]
                PEOPLE[f["k"]].moved(w, f)
            if d and frost and f["k"] not in ("elk", *SOULS) and f.get("warm") != s["due"]:
                f["cold"] = 1                  # nobody moves in a frost but the elk
            elif f["at"] in s["dark"] and f["pose"] not in ("perch", "walk") and w.leave(f):
                pass                           # it came in after you, and has no business here
            elif not d and f["pose"] != "perch":
                f.pop("cold", None)
                trod(w, f)
            else:
                f.pop("cold", None)
                GO[f["k"]](w, f)
            seen = seen or f["at"] in g._eyes and f["k"] not in SOULS
        s["folk"][:] = [f for f in s["folk"] if not f.get("gone")]
        s["lone"] = 0 if seen else s["lone"] + 1
        if s["lone"] > 3:
            self.stray(w)

    def roam(self, w, f):
        """Out of your sight they do not stand about: after a while they pack up and go where something is going on, which is where you are. Two at a time are company enough."""
        f["off"] = f.get("off", 0) + 1
        if f["off"] <= ROAMS or sum(o["k"] in PEOPLE and w.ways().get(o["at"], (99,))[0] <= 16 for o in w.folk) >= 2:      # on foot: behind a wall is no company
            return
        c = w.ways().get(f["at"], (0, None))[1]
        if c in w.full and w.gap(c, f["at"]) > 1:      # somebody stands behind the door
            c = w.spot(c, 2, bare=False)
        if not c or c in w.full or c in w.g.marks or c in w.s["dark"] and f["at"] not in w.s["dark"] and w.gap(c, f["at"]) > 1 and (c in w.shut or mind(w.g, f["k"])["you"] < 1):
            return                             # into a room that is still held they come only after a friend
        w.put(f, c)

    def tidings(self, w):
        """Who has fallen in one world is gone from the others, and what happened last turn is known to whoever saw it."""
        g, s = w.g, w.s
        if gone := g.__dict__.get("folk_gone"):
            s["folk"][:] = [f for f in s["folk"] if f["k"] not in gone]
        for n in s.pop("news", ()):
            for f in s["folk"]:
                if f["k"] in PEOPLE and w.gap(f["at"], n["at"]) <= FAR and (f["at"] == n["at"] or g._sees(f["at"], n["at"])):
                    PEOPLE[f["k"]].heard(w, f, n)

    def panic(self, w):
        """Whoever stands on a mark runs for the nearest clear ground, as far as it gets; who has one of them close by backs off."""
        g, s = w.g, w.s
        foes = [a for a in g.actors if getattr(a, "awake", False)]
        for f in s["folk"]:
            f["was"] = at = f["at"]
            if f["k"] == "fin" or f["pose"] == "perch" or f.get("cold") or w.gap(at, w.me) > 16:
                continue
            if (who := PEOPLE.get(f["k"])) and who.danger(w, f, foes):
                continue
            if f["k"] in NERVE and NERVE[f["k"]](w, f, foes):
                continue
            if who and duck(w, f, foes):
                continue
            if not pressed(w, f, foes):        # none of its business: it goes on with what it was at
                if f["k"] not in PEOPLE or not any(w.gap(c, f["at"]) <= FAR for c in (*g.marks, *((a.x, a.y) for a in foes))):
                    GO[f["k"]](w, f)
                continue
            f["pose"] = "" if f["pose"] in ("sleep", "sit", "eat", "peck", "fish", "beg", "bow") else f["pose"]
            w.clear(f, 1 if f["k"] in SLOW and not (who and who.steps > 1) or f.get("hurt") else 2, foes)

    def blown(self, g, gone):
        """What goes off under them."""
        from web.toys import TOYS
        s = self.ready(g)
        for ends in getattr(g.level, "sewn", ()) if s else ():        # a seam goes with what went off along it, and whoever sewed it may see that
            if hit := next((c for c in ends if gone.get(c, (0,))[0] and c in g.went), next((c for c in ends if gone.get(c, (0,))[0]), None)):
                g.level.sewn, by = tuple(e for e in g.level.sewn if e != ends), g.went.get(hit)
                if [*ends] != (g.level.__dict__.get("toys", {}).get("brews", {}).get("stitch") or [])[:2]:      # your own stitch is nobody's work but yours
                    Turn(g, s).news("torn", "you" if by is None or by.allegiance == "companion" else getattr(by, "faction", None), "tailor", hit)
        for f in list(s["folk"]) if s else ():
            c = f["at"]
            if f["k"] in ALOFT or f["pose"] == "perch" or not gone.get(c, (0,))[0]:
                continue
            who, by = CALLED.get(f["k"]) or WHO.get(f["k"], "somebody"), g.went.get(c)
            soul, yours = f["k"] in WHO, (by is None and c not in g.strays) or getattr(by, "allegiance", "") == "companion"
            w = Turn(g, s).begin()
            if f["k"] == "hare" and c == f["den"]:
                continue                       # down its hole
            if not soul and (say := spared(w, f)):
                g.fx.append(dict(t="life", k=f["k"], id=f["id"], what="spared", at=[*c], **(dict(say=say) if c in g._eyes else {})))
                continue
            if f["k"] == "moth" and f.get("far"):
                w.show(tuple(f["far"]), 6)     # its wings, open, for once
            if soul:
                if PEOPLE[f["k"]].caught(w, f, by, yours):
                    continue
                w.news("fell" if f.get("hurt") else "hurt", "you" if yours else getattr(by, "faction", None), f["k"], c)
                if f.get("hurt"):
                    g.__dict__.setdefault("folk_gone", []).append(f["k"])
            f.pop("cold", None)
            who, be = who[0].upper() + who[1:], "are" if f["k"] in ("bearers", "twins") else "is"
            if soul and not f.get("hurt"):
                f["hurt"] = 1
                say = f"{who} {be} hurt."
            else:
                s["folk"].remove(f)
                say = f"{who} {be} gone."
                if f.get("e") is not None and c not in g.loads:      # what it carried stays, and is as good as any other
                    g.system("structures").crystals[c] = 0
                    g.level.__dict__.setdefault("bodies", {})[c] = f["e"]
                if soul and yours and (house := g.lands.get(g.land, {}).get("factionId")):
                    next(t for t in TOYS if t.name == "hunters")._sway(g, house, 1)
                    say = f"{who} {be} gone, and that was you. The house here holds it against you."
            g.fx.append(dict(t="life", k=f["k"], id=f["id"], what="hurt" if f.get("hurt") and f in s["folk"] else "caught", at=[*c], **(dict(say=say) if c in g._eyes or "that was you" in say else {})))

    def stray(self, w):
        """Nobody has been about for a while. Somebody comes by."""
        s = w.s
        far = sorted((f for f in s["folk"] if f["k"] not in (*SOULS, "bearers", "camel") and not w.sees(f["at"]) and f["pose"] != "pair" and not f.get("with")), key=lambda f: (-w.gap(f["at"], w.me), f["id"]))
        i, j = w.off(s["was"], w.me)
        near = [c for c in w.mine() if 5 <= w.gap(c, w.me) <= 11 and w.free(c)]
        near = [c for c in near if (c[0] - w.me[0]) * i + (c[1] - w.me[1]) * j > 0] or near      # ahead of you, if you are going anywhere
        near = [c for c in near if not w.sees(c)] or [c for c in near if w.gap(c, w.me) > 6]
        if far and near:
            f, c = w.rng.choice(far[:4]), w.rng.choice(near)
            w.put(f, c)
            f["home"] = f["was"] = c
            f["rest"] = 0
            if f["k"] == "hare":
                den(w, f)
                f["home"] = c
            elif f["k"] == "rat" and f.get("far"):
                f["far"] = c
            s["lone"] = 0

    # ---------------------------------------------------------------- what you can do about them
    def deeds(self, g) -> list:
        """[how much it matters, key, verb, argument, words, what it does], best first. `act` does the first of these with an `a` on it."""
        s = self.ready(g)
        if not s:
            return []
        w, out = Turn(g, s), []
        for f in s["folk"]:                    # what they themselves have to offer, in a fight as well
            if f["k"] in PEOPLE and w.gap(f["at"], w.me) <= 2 and mind(g, f["k"])["you"] > -2:
                out += [(much, "a", "act", None, words, lambda do=do: (w.begin(), do()), f) for much, words, do in PEOPLE[f["k"]].offers(w, f, w.fight)]
        if s["hid"] or w.fight:
            return sorted(out, key=lambda o: (-o[0], o[6]["id"]))
        have, held = w.bag.total(), g.held
        pay = lambda n: _spend(g, n)
        crystal = lambda e: f"crystal of {ELEMENTS[e]}"

        def hold(e):
            g.held = e
        near = [f for f in s["folk"] if w.gap(f["at"], w.me) <= 2]
        for f in near:
            k, d, name, pose = f["k"], w.off(w.me, f["at"]), CALLED.get(f["k"]) or WHO[f["k"]], f["pose"]
            by, way = max(map(abs, d)) <= 1, KEYS.get(d)
            a = lambda much, words, do, f=f: out.append((much, "a", "act", None, words, do, f))
            into = lambda much, words: way and out.append((much, way, "move", way, words, None, f))
            wait = lambda much, words: out.append((much, "Space", "wait", None, words, None, f))
            if f.get("cold"):
                if by:
                    def warm(f=f):
                        f.pop("cold")
                        f["warm"] = s["due"]
                        w.did(f, "thaw")
                        w.give("matter", 1, f["at"])
                    a(5, f"Breathe on {name}: it thaws, and lets go of 1 matter", warm)
                continue
            if k in WHO and by:
                want = f.get("want")
                if pose == "glad":
                    def speak(f=f):
                        note = g.lands.get(f.get("from") or g.land, {}).get("sourceNoteId")
                        said = g._weave_note(note, salt=f"life:{f['id']}") if note else ""
                        w.did(f, "speak")
                        g.log(f'{name[0].upper()}{name[1:]} knows you. "{said}"' if said else f"{name[0].upper()}{name[1:]} knows you, and nods.")
                    a(2, f"Listen to {name}", speak)
                elif pose == "walk":
                    a(1, f"Ask {name} to wait here", lambda f=f: f.update(pose=""))
                elif not want or mind(g, k)["you"] <= -2:
                    pass
                elif want[0] == "walk":
                    to = g.ways.get(tuple(want[1]))
                    known = to == HALL or f"land:{to}" in g._realms
                    a(9, f"Walk with {name} to the door to {'the hall' if to == HALL else g.lands[to]['name'] if known else 'somewhere you have not been'}", lambda f=f: (f.update(pose="walk"), w.did(f, "come")))
                elif want[0] == "matter" and have >= want[1]:
                    a(9, f"Give {name} the {want[1]} matter", lambda f=f: (pay(f["want"][1]), glad(w.begin(), f)))
                elif want[0] == "crystal" and held == want[1]:
                    a(9, f"Give {name} your {crystal(held)}", lambda f=f: (hold(None), glad(w.begin(), f)))
                elif want[0] == "word" and s.get("word"):
                    a(9, f'Say the word to {name}: "{s["word"]}"', lambda f=f: (s.pop("word"), glad(w.begin(), f)))
                continue
            rest = f.get("rest", 0)
            if k == "birds":
                into(4, "Walk in among the birds: they show you what lies ahead") if by else None
            elif k == "moth" and pose != "perch" and not rest:
                wait(3, "Keep still: the moth lands on you" if by and w.still else "Keep still: the moth comes to your lamp")
            elif k == "silverfish" and by and have and not f.get("with"):
                a(2, "Give the silverfish 1 matter: it comes with you, and clears up bodies", lambda f=f: (pay(1), f.update({"with": 40}), w.did(f, "ate")))
            elif k == "hare" and by:
                into(6, f"Step where the hare sits: it has {'2 matter' if f['id'] % 2 else w.words('spark', 1)} under it") if pose == "sit" else wait(2, "Keep still: the hare moves when you do not")
            elif k == "snail" and by and pose != "tuck":
                if held == WATER:
                    def pour(f=f):
                        hold(None)
                        w.begin()
                        for c in [c for c in sorted(w.about(f["at"], 2)) if w.bare(c) and c != w.me][:9]:
                            w.plants.add(c)
                        w.did(f, "pour")
                    a(6, "Pour your crystal of water into the snail: weeds come up all round it", pour)
                elif g.player.hp < g.player.max_hp and not rest:
                    a(4, f"Drink from the snail: {w.words('life', 3)}", lambda f=f: (f.update(rest=40), w.did(f, "drink"), w.give("life", 3, w.me)))
            elif k == "hen" and by and have >= 2 and pose != "lay":
                a(4, "Feed the hen 2 matter: she lays a crystal of fire", lambda f=f: (pay(2), f.update(pose="lay"), w.did(f, "ate")))
            elif k == "dog" and by and pose == "sleep" and held == FIRE:
                a(6, "Feed the dog your crystal of fire: it walks with you", lambda f=f: (hold(None), f.update({"with": 60, "pose": "lit"}), w.did(f, "fed")))
            elif k == "dog" and pose == "sleep" and any(o["k"] == "ember" and w.gap(o["at"], f["at"]) < 3 for o in s["drops"]) and not w.still:
                wait(3, "Stand still a turn: another step now wakes the dog")
            elif k == "heron" and pose == "fish":
                wait(3, f"Fish with the heron: {(12 - f.get('t', 0) + 2) // 3} turns, and {w.words('life', 4)}")
            elif k == "hermit" and by and pose != "tuck" and f.get("e") is not None:
                e = f["e"]
                if held is not None and held != e:
                    a(5, f"Swap shells with the hermit: your {crystal(held)} for its {crystal(e)}", lambda f=f, e=e: (f.update(e=held, rest=20), hold(e), w.did(f, "swap", e=held)))
                elif held is None and have:
                    a(4, f"Give the hermit 1 matter for its shell: a {crystal(e)}, in your hand", lambda f=f, e=e: (pay(1), f.update(e=None, rest=0), hold(e), w.did(f, "strip", e=e)))
            elif k == "rat" and by and f.get("e") is not None:
                if held is None and have:
                    a(5, f"Give the rat 1 matter for the {crystal(f['e'])}", lambda f=f: (pay(1), hold(f["e"]), f.update(e=None, rest=30), w.did(f, "trade")))
                into(4, f"Step on its tail: it drops the {crystal(f['e'])}")
            elif k == "bearers" and by and held is not None and f.get("e") is None:
                a(4, f"Lay your {crystal(held)} on the bier: {w.words('life', 6)}, and they carry it to where they are going", lambda f=f: (f.update(e=held), hold(None), w.did(f, "bier"), w.give("life", 6, w.me)))
            elif k == "owl" and by and not rest and (goal := w.onward(f["at"])):
                a(4, f"Look where the owl looks: it shows you {'the nearest dark room' if g.holders else 'what is over there'}", lambda f=f, goal=goal: (w.show(goal, 6), f.update(rest=12), w.did(f, "through", to=[*goal])))
            elif k == "jelly" and by and not f.get("with"):
                if held is not None:
                    a(5, f"Let the jellyfish drink your {crystal(held)}: it lights your way", lambda f=f: (f.update({"with": 40, "e": held, "pose": "full"}), hold(None), w.did(f, "drink", e=f["e"])))
                elif pose == "lit":
                    a(4, f"Touch the jellyfish while it shines: {w.words('spark', 1)}", lambda f=f: (f.update(rest=40, pose=""), w.did(f, "touch"), w.give("spark", 1, w.me)))
                elif not rest:
                    wait(3, "Keep still: the jellyfish lights up again")
            elif k == "mitten" and by and pose != "pair":
                a(1 if f.get("with") else 6, "Let go of the mitten" if f.get("with") else "Take the mitten by the hand: it is looking for the other one", lambda f=f: f.update({"with": 0 if f.get("with") else 1}))
            elif k == "elk" and pose == "out" and by and held == FIRE:
                a(6, "Light the elk again with your crystal: it leads you on", lambda f=f: (hold(None), f.update(pose="", lead=40, rest=20), w.did(f, "light")))
            elif k == "elk" and pose == "bow" and by:
                a(5, f"Take a candle from the elk: {w.words('life', 6)}", lambda f=f: (f.update(rest=40, pose=""), w.did(f, "candle"), w.give("life", 6, w.me)))
            elif k == "elk" and pose == "" and not rest:
                wait(3, "Stand still: the elk bows its head to you")
            elif k == "tent" and by and pose != "shut" and not rest:
                nxt = lambda f: f.update(e=(f["e"] + 1 + f["id"]) % 6, rest=25, pose="")
                if held is not None:
                    a(5, f"Sell the tent your {crystal(held)} for 2 matter", lambda f=f: (hold(None), w.did(f, "deal", e=f["e"]), nxt(f), w.give("matter", 2, w.me)))
                elif have >= 2:
                    a(5, f"Buy a {crystal(f['e'])} from the tent for 2 matter", lambda f=f: (pay(2), hold(f["e"]), w.did(f, "deal", e=f["e"]), nxt(f)))
            elif k == "fin" and not rest:
                wait(3, "Keep still: whatever swims there comes round you")
            elif k == "chair" and by and not rest:
                def sit(f=f):
                    f.update(rest=60)
                    note = next((g.lands[r]["sourceNoteId"] for r in sorted(g.known) if g.lands[r]["sourceNoteId"]), None)
                    said = g._weave_note(note, salt=f"chair:{g.turn}") if note else ""
                    w.did(f, "sit")
                    w.give("spark", 1, w.me)
                    g.log(f'You sit down. Behind you somebody reads aloud: "{said}"' if said else "You sit down. It is warm.")
                a(4, f"Sit down on the chair: {w.words('spark', 1)}", sit)
            elif k == "porter" and by and not f.get("ask") and (door := self.pointed(g)):
                a(4, f"Ask the porter where you are wanted: he goes and stands by the door", lambda f=f, door=door: (f.update(ask=[*door], t=0), w.did(f, "ask")))
            elif k == "camel" and by and f.get("load"):
                a(5, "Lift a bundle off the camel: 2 matter", lambda f=f: (f.update(load=False), w.did(f, "lift"), w.give("matter", 2, w.me)))
        if not s.get("word") and any((f.get("want") or [0])[0] == "word" and f["pose"] != "glad" for f in s["folk"]):
            note = next((n for n in g.level.__dict__.get("room_of", ()) if n in g.lit and w.me in g._room(n)), None)
            if note is not None:
                at = f = dict(k="word", id=0, at=w.me)
                out.append((8, "a", "act", None, f'Take a word off this floor for somebody: "{word(g, note)}"', lambda: (s.update(word=word(g, note)), g.fx.append(dict(t="life", k="word", id=0, what="word", at=[*w.me], word=s["word"]))), f))
        me = w.me
        if me in w.shards or me in w.plants or me in g.system("sacrifice").shrines:
            out = [o for o in out if o[1] != "a"]      # what is underfoot comes first
        return sorted(out, key=lambda o: (-o[0], o[6]["id"]))

    def pointed(self, g):
        """The door he would go and stand by: somebody behind it is waiting for you, or you have not been through it."""
        waits = lambda r: any(f.get("want") and f["pose"] != "glad" for snap in [g._realms.get(f"land:{r}")] if snap
                              for f in snap["levels"][snap["current_z"]].__dict__.get("toys", {}).get("life", {}).get("folk", ()))
        doors = sorted(g.ways.items())
        return next((c for c, r in doors if waits(r)), None) or next((c for c, r in doors if f"land:{r}" not in g._realms), None)

    def act(self, g):
        from web.toys import TOYS
        do = next((o[5] for o in self.deeds(g) if o[1] == "a"), None)
        if do is None or any(o[0] == "a" for t in TOYS if t is not self for o in t.can(g)):      # what the page offers is what is done: `can` steps back for these as well
            return False
        do()
        g.pass_turn()
        return True

    def can(self, g):
        from web.toys import TOYS
        out, keys = [], set()
        for _, key, verb, arg, words, _, _ in self.deeds(g):
            if verb in keys or key == "a" and any(o[0] == "a" for t in TOYS if t is not self for o in t.can(g)):
                continue
            keys.add(verb)
            out.append([key, verb, arg, words, False])
        return out[:2]

    # ---------------------------------------------------------------- what the page is told
    def show(self, g, known):
        s = self.ready(g)
        if not s:
            return None
        cast = sorted({f["k"] for f in s["folk"]} | ({"camel"} if g.country() == "wastes" else set()) | ({"bearers"} if g.country() == "catacomb" else set()) | ({who for who, _ in getattr(g, "life_met", ())} if g.land == HALL else set()))
        folk = []
        for f in s["folk"]:
            if f["at"] not in known:
                continue
            want = f.get("want")
            more = dict(e=ELEMENTS[f["e"]]) if f.get("e") is not None else {}
            if want and f["pose"] != "glad":
                more["want"] = [want[0], ELEMENTS[want[1]] if want[0] == "crystal" else g.ways.get(tuple(want[1])) if want[0] == "walk" else want[1]]
            for k in ("tail", "to", "load", "ask", "cold", "with", "hurt"):
                if f.get(k):
                    more[k] = f[k]
            if who := PEOPLE.get(f["k"]):
                w = Turn(g, s)
                more.update(who.show(w, f), says=who.says(w, f), you=mind(g, f["k"])["you"])
            if f["k"] == "mitten":
                more["side"] = f["id"] % 2
            folk.append([f["id"], f["k"], *f["at"], f["pose"], more])
        left = s["due"] - s["n"] if not s["on"] else s["due"] + LASTS - s["n"]
        return dict(cast=cast, hid=int(bool(s["hid"] or g.marks)), folk=folk, drops=[[*d["at"], d["k"], d["left"], d["id"]] for d in s["drops"] if d["at"] in known], camps=[[*c["at"], c["who"]] for c in s["camps"] if c["at"] in known],
                    seams=[[*a, *b] for a, b in getattr(g.level, "sewn", ()) if a in known or b in known],
                    sky=s["sky"], on=s["on"], left=left, rings=[[*c] for c in s["rings"] if s["sky"] == "stars" and c in known], prints=[p for p in s["prints"] if s["on"] == "ash"], knows=sorted(getattr(g, "life_known", ())), word=s.get("word", ""))


def _spend(g, n):
    from runtime.game import _spend_matter
    _spend_matter(g.system("salvage").inventory(g), n)


TOYS = [Life]
