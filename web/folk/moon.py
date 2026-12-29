"""The paper moon.

It wants to see its own face, and for that it needs water. It has a place in mind, goes there, and pulls: whatever is loose creeps up to it a
tile at a time, puddles from furthest off. The longer it pulls the fuller it gets, and twice as fast while somebody looks at it. Full, it opens the crystals
of water it has beside it, and if there is water at its feet it sees itself and leaves its light there. Then it goes, and what it gathered stays.
It is paper, and what it gathers is loaded: it leaves when there is fire beside it, and has never yet thought of not pulling it in.
Among marks it pulls marks, all but fire. They heap up at its feet, away from whoever stood in them.
"""
from __future__ import annotations

from web import folk
from web.folk import Person, mind, sway
from web.marks import FIRE, LIGHT, ORTH, WATER, forecast, moved

FULL = 6                               # pulls until it is full
LOOK = 6                               # turns it stays, full
LOOSE, WET = 8, 12                     # from how many steps off a thing comes, and water
NEAR, WIDE = 3, 6                      # from how far it pulls marks, and for a friend
SPENT = 30                             # turns it is dark after it has turned its back


def near(field, at, c, down=True):
    """The tiles next to this one that are nearer to the moon, or further from it, the straightest first."""
    here, straight = field.get(c, 0), lambda n: ((n[0] - at[0]) ** 2 + (n[1] - at[1]) ** 2) * (1 if down else -1)
    return sorted((n for i, j in ORTH for n in [(c[0] + i, c[1] + j)] if n in field and (field[n] < here if down else field[n] > here)), key=lambda n: (field[n], straight(n), n))


def wash(w, f):
    """One pull: everything loose comes a tile nearer, and as many times as it is called. What moved, for the page."""
    g, at, field, out = w.g, f["at"], w.field(f["at"]), []
    apart = g.system("sacrifice").shrines
    far = lambda c: (field[c], c)
    pools = g.level.__dict__.setdefault("pools", set())
    for c in sorted((c for c in pools if 0 < field.get(c, 99) <= WET), key=far):
        n = next((n for n in near(field, at, c) if n not in pools and g.level.walkable(*n) and n not in getattr(g.level, "ice", ())), None)
        if n:
            pools.discard(c)
            pools.add(n)
            out.append([*c, *n, 1])
    for c in sorted((c for c in {**w.shards, **w.rot} if 1 < field.get(c, 99) <= LOOSE and c != w.me and c not in apart), key=far):
        n = next((n for n in near(field, at, c) if n != at and w.bare(n)), None)
        if n:
            g._slide(c, n)
            out.append([*c, *n, 0])
    for d in sorted((d for d in w.s["drops"] if 1 < field.get(d["at"], 99) <= LOOSE), key=lambda d: (field[d["at"]], d["id"])):
        n = next((n for n in near(field, at, d["at"]) if n != at and w.bare(n)), None)
        if n:
            out.append([*d["at"], *n, 0])
            d["at"] = n
    return out


def heap(w, f, r, down=True):
    """The marks as they would lie one tile nearer to it, or further off: (marks, {from: to}). Never onto you, never onto itself. It does not pull fire."""
    g, field = w.g, w.field(f["at"])
    to = {}
    for c, m in g.marks.items():
        if 0 < w.gap(c, f["at"]) <= r and field.get(c, 0) > down and not (down and m[0][FIRE]):
            n = next((n for n in near(field, f["at"], c, down) if n not in (w.me, f["at"]) and g.level.walkable(*n)), None)
            if n:
                to[c] = n
    return moved(g.marks, lambda c: to.get(c, c)), to


def carry(g, marks, to):
    """Whose they are goes with them."""
    g.marks = marks
    g.signed = {to.get(c, c): a for c, a in g.signed.items()}
    for a in g.actors:
        if getattr(a, "wind", None):
            a.wind = [to.get(c, c) for c in a.wind]


class Moon(Person):
    name = "moon"
    likes = {"diver": 2, "chart": 1}

    # ---------------------------------------------------------------- the tide
    def watched(self, w, f):
        """You, standing still. Or the man with the map, who cannot help it."""
        if w.still and w.gap(w.me, f["at"]) <= 4 and w.g._sees(w.me, f["at"]):
            return "you"
        him = w.person("chart")
        return "chart" if him and w.gap(him["at"], f["at"]) <= 4 else None

    def beside(self, w, f, e):
        return [c for c in [f["at"], *w.about(f["at"])] if c in w.shards and w.g.level.bodies.get(c) == e]

    def wet(self, w, f):
        return any(c in w.g.level.__dict__.get("pools", ()) for c in [f["at"], *w.about(f["at"])])

    def place(self, w, f):
        """Where most is lying about, in the open, and not where it has just been. By the diver, if she is anywhere near: she can use the water."""
        g, her, been = w.g, w.person("diver"), f.get("been", [])
        loose = [(c, 1) for c in sorted(g.level.__dict__.get("pools", ()))] + [(c, 2) for c in sorted({*w.shards, *w.rot})] + [(d["at"], 1) for d in w.s["drops"]]
        loose = [(c, n) for c, n in loose if w.gap(c, f["at"]) <= 18]
        hot = [c for c in w.shards if g.level.bodies.get(c) == FIRE]
        best, top = None, -99
        for c, far in w.field(f["at"], 900).items():
            if w.free(c) and w.gap(c, f["at"]) > 4 and not any(w.gap(c, o) < 2 for o in hot):
                much = min(16, sum(n for o, n in loose if w.gap(o, c) <= 5)) + sum(n in w.s["floor"] for n in w.about(c)) / 2 - far / 6 - sum(6 * (i + 1) for i, b in enumerate(been) if w.gap(c, tuple(b)) <= LOOSE) + (8 if her and w.gap(her["at"], c) <= 3 else 0)
                if much > top:
                    best, top = c, much
        return best

    def leave(self, w, f):
        f["been"] = [*f.get("been", []), f["at"]][-3:]
        f.update(spot=None, fill=0, look=0, kept=[])

    def pardon(self, w, f):
        """Somebody stands in a narrow place: they change places."""
        field = w.field(f["spot"])
        o = next((o for n in near(field, f["spot"], f["at"]) for o in w.folk if o["at"] == n and o["k"] in folk.PEOPLE), None)
        if o:
            f["at"], o["at"] = o["at"], f["at"]
        return bool(o)

    def robbed(self, w, f):
        """What lies at its feet it counts as its own, for as long as it stands there."""
        if any(c not in w.shards and c == w.me for c in map(tuple, f.get("kept", []))) and w.g.held is not None:
            sway(w.g, "moon", "you", -1)
            w.did(f, "minds", cry="mine")
        f["kept"] = [c for c in w.about(f["at"]) if c in w.shards]

    def moved(self, w, f):
        """Here, then."""
        for k in ("spot",):
            f.pop(k, None)

    def live(self, w, f):
        f["drew"] = f.pop("asked", [])
        if f.get("rest"):
            f["rest"] -= 1
            w.wander(f, .3)
            return True
        if not f.get("look") and f["at"] == f.get("spot") and self.beside(w, f, FIRE):
            self.leave(w, f)
            w.did(f, "singed", cry="hot")
        if not f.get("spot"):
            f["spot"], f["t"] = self.place(w, f), 0
            if not f["spot"]:
                w.wander(f, .5)
                return True
        if f["at"] != f["spot"]:
            w.field(f["spot"], 1400)           # it is a long way sometimes
            if not w.to(f, f["spot"]) and not self.pardon(w, f):
                f["t"] += 1
                if f["t"] > 2:
                    if self.beside(w, f, FIRE):
                        f["been"], f["spot"] = [*f.get("been", []), f["spot"]][-3:], None
                    else:
                        f["spot"] = f["at"]    # somebody is in the way. Here, then
            return True
        self.robbed(w, f)
        who = self.watched(w, f)
        if f.get("look"):
            f["look"] -= 1
            if not f["look"]:
                self.leave(w, f)
            return True
        if who or w.g.turn % 2:
            f["drew"] = wash(w, f)
            f["fill"] = f.get("fill", 0) + 1
            f["kept"] = [c for c in w.about(f["at"]) if c in w.shards]
            if not f["drew"] and not f["kept"] and not self.wet(w, f):
                return self.leave(w, f) or True      # nothing here comes to it
            if f["fill"] >= FULL:
                self.full(w, f, who)
            elif f["drew"]:
                w.did(f, "pull")
        return True

    def full(self, w, f, who):
        """Whatever water it has got hold of runs out round it. If there is any, it sees its face, and its light stays there."""
        pools = w.g.level.__dict__.setdefault("pools", set())
        for c in self.beside(w, f, WATER):
            w.lift(c)
            pools.update(n for n in [c, *((c[0] + i, c[1] + j) for i, j in ORTH)] if n in w.s["floor"] and w.g.level.walkable(*n))
        f.update(fill=FULL, look=LOOK, kept=[c for c in w.about(f["at"]) if c in w.shards], saw=int(self.wet(w, f)))
        if f["saw"] and not self.beside(w, f, LIGHT) and (c := w.spot(f["at"])) and w.lay(c, LIGHT):
            f["kept"].append(c)
        w.did(f, "full", cry="there I am" if f["saw"] else "no water", e=LIGHT if f["saw"] else None)
        if who == "you" and mind(w.g, "moon")["you"] < 2:
            sway(w.g, "moon", "you", 1)        # you were there for it

    def settled(self, w, f):
        """At home it goes on, slowly. Everything loose washes up there in the end."""
        f["drew"] = wash(w, f) if w.g.turn % 4 == 0 else []
        if f["drew"]:
            w.did(f, "pull")

    # ---------------------------------------------------------------- marks
    def reach(self, w, f):
        you = mind(w.g, "moon")["you"]
        return 0 if f.get("rest") or you < 0 else WIDE if you >= 2 else NEAR

    def danger(self, w, f, foes):
        g, at = w.g, f["at"]
        f["drew"] = f.pop("asked", [])         # what you had it do is still to be seen
        if any(w.gap((a.x, a.y), at) <= 1 for a in foes):
            return False
        hot = [c for c, m in g.marks.items() if m[0][FIRE] and w.gap(c, at) <= 2]
        if hot and at not in g.wet():          # paper. Into the water, or away
            field = w.field(at)
            pool = min((c for c in g.level.__dict__.get("pools", ()) if field.get(c, 99) <= 5 and w.free(c)), key=lambda c: (field[c], c), default=None)
            if pool and w.to(f, pool):
                return True
            away = lambda c: min(w.gap(c, o) for o in hot)
            c = max((c for c in w.about(at) if w.free(c)), key=lambda c: (away(c), c), default=None)
            if c and away(c) > away(at):
                w.put(f, c)
                return True
            return False
        if at in g.marks and at not in g.wet():
            return False
        marks, to = heap(w, f, self.reach(w, f)) if self.reach(w, f) else (None, None)
        if to:
            hurts = lambda m: (forecast(m, g.wet(), g.law) or [{}])[0].get(w.me, (0,))[0]
            if g.fair(marks) and hurts(marks) <= hurts(g.marks):
                carry(g, marks, to)
                f["drew"] = [[*c, *n, 2] for c, n in to.items()]
                w.did(f, "draw")
        elif f.get("spot") and at != f["spot"]:
            w.field(f["spot"], 1400)
            w.to(f, f["spot"])                 # it has not noticed
        return True

    def caught(self, w, f, by, yours):
        """Light does not hurt a moon. It fills it."""
        v = w.g.last.get(f["at"], ((0,) * 6,))[0]
        if not v[LIGHT] or v[FIRE]:
            return False
        f.update(fill=FULL - 1, rest=0, look=0, spot=f["at"], t=0)
        if yours:
            sway(w.g, "moon", "you", 1)
        w.did(f, "lit", cry="ah", e=LIGHT)
        return True

    # ---------------------------------------------------------------- you
    def turned(self, w, f):
        """The marks after it has turned its back, two tiles further off: (marks, {from: to}), or None if that would do you harm."""
        g, was, all_ = w.g, w.g.marks, {}
        try:
            for _ in range(2):
                marks, to = heap(w, f, WIDE, down=False)
                all_ = {c: to.get(n, n) for c, n in (all_ or {c: c for c in was}).items()}
                g.marks = marks
            ok = g._lands(w.me, {(a.x, a.y) for a in g.actors})
        finally:
            g.marks = was
        gone = {c: n for c, n in all_.items() if c != n}
        return (marks, gone) if ok and gone else None

    def offers(self, w, f, fight):
        g, out = w.g, []
        if f["pose"] == "walk":
            return out
        if fight and self.reach(w, f) == WIDE and g.marks and (then := self.turned(w, f)):
            def turn():
                carry(g, *then)
                f.update(rest=SPENT, asked=[[*c, *n, 2] for c, n in then[1].items()])
                self.leave(w, f)
                w.did(f, "turned", cry="away")
            n = len(then[1])
            out.append((8, f"Ask the moon to turn its back: {n} mark{'s go' * (n > 1) or ' goes'} up to 2 tiles away from it, now. Then it pulls nothing for {SPENT} turns", turn))
        if not fight and g.held == LIGHT:
            def shine():
                g.held = None
                f["rest"], f["asked"] = 0, [m for _ in range(3) for m in wash(w, f)]
                f.update(spot=f["at"], t=0)
                self.full(w, f, "you")
            out.append((6, f"Hold your crystal of light to the moon: it is full at once, and what is loose within {LOOSE} steps comes up to 3 tiles nearer to it. The crystal is gone", shine))
        return out

    def says(self, w, f):
        if f["pose"] == "walk":
            return ""
        if f.get("rest"):
            return f"Has turned its back. It pulls nothing for {f['rest']} turns."
        if w.fight:
            r = self.reach(w, f)
            return f"Pulls every mark within {r} tiles one tile nearer each turn, but not fire." if r else "Pulls no marks for you."
        if f["pose"] == "glad":
            return "Whatever is loose comes to it here, slowly."
        if f.get("look"):
            return "Full. It sees its own face, and what lies round it is its own until it goes." if f.get("saw") else "Full, and no water to see itself in."
        if f.get("spot") == f["at"]:
            return "Pulls in what is loose, water from furthest. It wants to see its own face. It goes faster if you stand still and look."
        return "Looks for a place with loose things round it."

    def show(self, w, f):
        pulls = w.fight and self.reach(w, f)
        return {k: v for k, v in dict(fill=FULL if f["pose"] == "glad" else f.get("fill", 0), look=f.get("look"), saw=f.get("saw"), rest=f.get("rest"), pulls=pulls, drew=f.get("drew")).items() if v}
