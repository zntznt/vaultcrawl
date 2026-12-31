"""The cook. He cannot see a thing lie there without wondering what it tastes like.

He sets his pot down and goes round for what lies about: crystals, bodies, weeds, a fish. Three things and it cooks, then he carries it out by the
bowl: first to whoever is hurt, then to whoever he likes. The pot keeps the arithmetic of the ground. A bowl is worth two life for each DIFFERENT thing
that went in; fire and water undo each other and go up in steam, acid and light just undo each other; and if the pot goes over, all that is in it lies marked round it at once.

When ground is marked he does not run from it but to his pot, and ladles the marks into it, one a turn. He never knows when to stop: FULL is full.
"""
from __future__ import annotations

from web.folk import FAR, Person, mind, sway
from web.marks import ELEMENTS, FIRE, ICE, LIGHT, WATER, add as pile, forecast, pair

COOKS, FULL = 3, 5                     # so many things and it cooks; one more than this and it boils over
STRONG, FUSE = 2, 2                    # what each thing adds to the marks when it goes over, and the turns until they go off
REACH, WAITS = 12, 7                   # how far from the pot he looks, and how long he keeps a bowl for somebody
DULL = {"weed": "weed", "fish": "fish"}      # good in a soup, and no harm in a blast
FALLEN = {"fish": "fish", "ember": FIRE, "candle": FIRE, "star": LIGHT, "rime": ICE}      # what the weather and the heron leave lying


def people():
    from web.folk import PEOPLE
    return PEOPLE


def named(kind) -> str:
    return DULL.get(kind) or ELEMENTS[kind]


def listed(kinds) -> str:
    out = [named(k) for k in kinds]
    return " and ".join([", ".join(out[:-1]), out[-1]] if len(out) > 1 else out)


class Cook(Person):
    name = "cook"
    likes = {"post": 2, "diver": 2, "cage": -1}

    # ---------------------------------------------------------------- the pot
    def put(self, w, f, kind):
        """Into the pot with it. What it undoes is gone, and so is it."""
        inn, anti = f.setdefault("in", []), pair(kind) if kind not in DULL else -1
        if anti not in inn:
            inn.append(kind)
            return w.did(f, "plop", to=[*f["pot"]])
        inn.remove(anti)
        if FIRE in (kind, anti):
            from web.relight import STEAM
            w.g.steam.update({c: STEAM for c in [f["pot"], *w.about(f["pot"])] if w.g.level.walkable(*c)})
        w.did(f, "flat", cry="pfff", to=[*f["pot"]])

    def over(self, w, f, turns, spare=()):
        """What the pot would do if it went over now: (tiles, {element: power}, damage, turns), or None if there is nothing in it or it would shut you in."""
        what, marks = {e: STRONG * f["in"].count(e) for e in sorted(k for k in f.get("in", ()) if k not in DULL)}, dict(w.g.marks)
        tiles = [c for c in (f["pot"], *w.about(f["pot"])) if w.g.level.walkable(*c) and c not in spare] if what and f.get("pot") else []
        for e, n in what.items():              # one after the other, as they will be laid: each has to leave you a way
            for c in tiles:
                pile(marks, c, e, n, turns)
            if not w.g.fair(marks):
                return None
        return (tiles, what, sum(what.values()) * len(what), turns + (ICE in what and len(what) > 1)) if tiles else None

    def foretold(self, w, f, turns) -> str:
        """The same in words, read off the ground as it will lie: wet, marked by others, or neither."""
        would, marks = self.over(w, f, turns), dict(w.g.marks)
        if not would or would[2] <= STRONG:
            return ""
        for e, n in would[1].items():
            for c in would[0]:
                pile(marks, c, e, n, turns)
        ahead = forecast(marks, w.g.wet(), w.g.law)[1:]      # asking him takes the first of these turns
        n, gone = next(((n, [g.get(c, (0,))[0] for c in would[0]]) for n, g in enumerate(ahead, 1) if any(g.get(c, (0,))[0] for c in would[0])), (0, []))
        lo, hi = min(gone, default=0), max(gone, default=0)
        return f"{listed(would[1])} on every square round it, {hi if lo == hi else f'{lo} to {hi}'} in {n} turn{'s' * (n != 1)}" if hi else ""

    def tip(self, w, f, turns=FUSE, spare=()) -> bool:
        would = self.over(w, f, turns, spare)
        if would:
            for e, n in would[1].items():
                w.mark(would[0], e, n, turns)
            f["tipped"] = w.g.turn + would[3] + 1
            w.did(f, "tip", cry="oh no", to=[*f["pot"]])
        f.update({"in": [], "stage": "", "t": 0, "bowl": 0, "fed": [], "thanked": 0})
        return bool(would)

    def lies(self, w, f) -> list:
        """What there is to cook: (where, what, which hen)."""
        gone = {*w.s["dark"], *w.g.marks, w.me, f.get("pot")}
        out = [(c, e, 0) for c, e in w.g.loads.items()] + [(d["at"], FALLEN[d["k"]], 0) for d in w.s["drops"] if d["k"] in FALLEN]
        out += [(c, "weed", 0) for c in w.plants] if w.g.turn >= f.get("sown", 0) else []
        wet = [c for c in getattr(w.g.level, "pools", ()) if w.gap(c, f["at"]) <= REACH]
        out += [(c, WATER, 0) for c in wet] if len(wet) > 4 and WATER not in f.get("in", ()) else []      # some has to stay for the diver
        out += [(h["at"], FIRE, h["id"]) for h in w.folk if h["k"] == "hen" and not h["pose"] and not h.get("rest") and not h.get("cold") and FIRE not in f.get("in", ())]
        return sorted((o for o in out if o[0] in w.s["floor"] and o[0] not in gone), key=lambda o: (o[0], o[2]))

    # ---------------------------------------------------------------- nothing is wrong
    def live(self, w, f) -> bool:
        pot, inn = f.get("pot"), f.setdefault("in", [])
        if pot and w.gap(pot, f["at"]) > REACH + 4:
            pot = f["pot"] = None              # he went off with somebody, and it came along on his back
        if not pot:
            f["host"] = 0
            return self.settle(w, f)
        if f.get("host") and not inn:          # he has laid out for somebody (web/puzzles/cook.py): after you
            return w.gap(f["at"], pot) > 1 and w.to(f, pot)
        f["host"] = 0
        if f.get("stage") == "serve":
            return self.serve(w, f)
        if f.get("stage") == "cook":
            f["t"] -= 1
            if f["t"] > 0:
                if w.gap(f["at"], pot) > 1:
                    w.to(f, pot)
                elif f["t"] % 3 == 0:
                    w.did(f, "stir", to=[*pot])
                return True
            f["wet"] = WATER in inn
            f.update(stage="serve", t=0, n=len({*inn}), fed=[], bowl=0)
            w.did(f, "ready", cry="soup!", to=[*pot])
            return True
        if (load := f["e"] if f.get("e") is not None else f.get("has")) is not None:
            if w.gap(f["at"], pot) > 1:
                return w.to(f, pot) or self.stuck(f)
            f["e"] = f["has"] = None
            f["t"] = f["lost"] = 0
            self.put(w, f, load)
            if len(inn) >= COOKS:
                f.update(stage="cook", t=6)
            return True
        return self.gather(w, f)

    def stuck(self, f) -> bool:
        f["lost"] = f.get("lost", 0) + 1
        if f["lost"] > 6:                      # no way back to it: he has another
            f.update({"pot": None, "in": [], "lost": 0, "stage": ""})
        return True

    def gather(self, w, f) -> bool:
        you, inn, no = mind(w.g, "cook")["you"], f["in"], f.setdefault("no", [])

        def worth(o):
            c, kind, _ = o
            return (w.gap(c, f["at"]) + 10 * (kind in inn) + 14 * (kind not in DULL and pair(kind) in inn) - 3 * (c == f.get("go"))
                    - 8 * (you < 0 and w.gap(c, w.me) <= 4), c)      # who thinks little of you clears away what you were going for
        near = [o for o in self.lies(w, f) if w.gap(o[0], f["pot"]) <= REACH and o[0] not in no and not (you > 0 and w.gap(o[0], w.me) <= 2)]
        if not near:
            if self.left_to_you(w, f) and w.g.turn % 3 == 0:
                w.did(f, "yours", cry="yours?", to=[*w.me])
            return self.sow(w, f)
        c, kind, hen = min(near, key=worth)
        f["go"] = c
        if w.gap(c, f["at"]) > 1:
            if not w.to(f, c):
                f["no"] = [*no, c][-6:]
            return True
        if hen:                                # she is a kettle, after all
            h = next(h for h in w.folk if h["id"] == hen)
            h["rest"] = 25
            for k in ("cage", "scarf"):
                if (o := w.person(k)) and w.gap(o["at"], f["at"]) <= FAR:
                    sway(w.g, k, "cook", -1)
            w.did(f, "hen", cry="tok!", e=FIRE, to=[*c])
        elif d := next((d for d in w.s["drops"] if d["at"] == c and FALLEN.get(d["k"]) == kind), None):
            w.s["drops"].remove(d)
        elif kind == "weed":
            w.plants.discard(c)
        elif c not in w.g.loads:
            w.g.level.pools.discard(c)
            w.g.system("reactions").clear_prop(*c, "wet")
        elif c in w.rot and c not in w.shards:
            w.rot.pop(c, None)
            w.g.level.bodies.pop(c, None)
            f["bones"] = 1
        else:
            w.lift(c)
        f["has" if kind in DULL else "e"] = kind
        if not hen:
            w.did(f, "pick", to=[*c])
        return True

    def left_to_you(self, w, f) -> bool:
        """Is all there would be for him beside you? He likes you, and so he leaves it."""
        lies = [c for c, _, _ in self.lies(w, f) if w.gap(c, f["pot"]) <= REACH and c not in f.get("no", ())] if f.get("pot") and mind(w.g, "cook")["you"] > 0 else []
        return bool(lies) and all(w.gap(c, w.me) <= 2 for c in lies)

    def sow(self, w, f) -> bool:
        """Nothing about. Then he puts in a few herbs round the pot, and minds them: birds are not welcome."""
        f["t"] = f.get("t", 0) + 1
        if w.g.turn >= f.get("sown", 0):
            f["sown"], f["beds"] = w.g.turn + 14, 3
        for b in w.folk:
            if b["k"] == "birds" and b["pose"] != "up" and w.gap(b["at"], f["pot"]) <= 5:
                if w.gap(b["at"], f["at"]) > 2:
                    return w.to(f, b["at"])
                from web.toys.life import rise
                w.did(f, "shoo", cry="shoo!", to=[*b["at"]])
                rise(w, b)
                return True
        if f.get("beds") and f["t"] % 3 == 0 and f["at"] not in {*w.plants, *w.s["busy"], *w.g.loads, f["pot"]}:
            f["beds"] -= 1
            w.plants.add(f["at"])
            w.did(f, "sow", to=[*f["at"]])
            return True
        w.wander(f, .8, 4)
        return True

    def guests(self, w, f) -> list:
        """Who gets the next bowl: whoever is hurt, then whoever he likes best. You are one of them once he likes you."""
        m, fed = mind(w.g, "cook"), f.get("fed", ())
        out = [(not o.get("hurt"), -m[o["k"]], w.gap(o["at"], f["at"]), o["k"], o["at"]) for o in w.folk
               if o["k"] in people() and o is not f and o["k"] not in fed and m[o["k"]] >= 0 and w.gap(o["at"], f["pot"]) <= FAR]
        p = w.g.player
        if m["you"] >= 2 and p.hp < p.max_hp and "you" not in fed and w.gap(w.me, f["pot"]) <= FAR:
            out.append((p.hp * 2 > p.max_hp, -m["you"], w.gap(w.me, f["at"]), "you", w.me))
        return sorted(out)

    def serve(self, w, f) -> bool:
        pot, inn = f["pot"], f["in"]
        who = next(iter(self.guests(w, f)), None) if inn or f["bowl"] else None
        if f["bowl"] and who:
            _, _, d, k, at = who
            if d > 1:
                if not w.to(f, at):
                    f["fed"].append(k)         # no way to them
                return True
            f["fed"].append(k)
            f["bowl"] = 0
            if k == "you":
                w.give("life", 2 * f["n"], w.me)
                w.did(f, "bowl", cry="eat", to=[*w.me])
                return True
            o, better = w.person(k), ""
            if o.pop("hurt", None):
                better = "mended"
            if k == "twins" and inn:           # one for each head
                inn.pop()
            w.news("helped", "cook", k, o["at"])
            w.did(f, "bowl", cry=better or "eat", to=[*at])
            return True
        if w.gap(f["at"], pot) > 1:
            return w.to(f, pot) or self.stuck(f)
        f["lost"] = 0
        if who:
            inn.pop()
            f["bowl"] = 1
            return True
        f["t"] += 1
        if inn and f["t"] < WAITS:
            return True
        if inn or f["bowl"]:                   # nobody left: then it is his
            f.pop("hurt", None)
            w.did(f, "eat", cry="mmm", to=[*pot])
        self.leave(w, f)
        return True

    def leave(self, w, f):
        """What is left in the pot goes on the ground, and something comes up there. Then he is off with it, to where there is more."""
        pot = f["pot"]
        if f.get("stage") == "serve":
            for _ in range(2):
                if (c := w.spot(pot)) and sum(w.gap(n, pot) < 7 for n in w.plants) < 8:
                    w.plants.add(c)
            if f.pop("wet", 0) and (c := w.spot(pot)):
                w.g.level.pools.add(c)         # and the diver has another way up
                w.g.system("reactions").add_prop(*c, "wet")
            if f.pop("bones", 0) and (c := w.spot(pot)):
                w.drop(c, "scrap", 40)
            w.did(f, "dregs", to=[*pot])
        f.update({"pot": None, "in": [], "stage": "", "t": 0, "bowl": 0, "fed": [], "no": [], "next": None, "left": pot, "thanked": 0})

    def settle(self, w, f) -> bool:
        if not f.get("next"):
            lies = [c for c, _, _ in self.lies(w, f)]
            far = sorted(c for c in w.field(f["at"], 1000) if 5 <= w.gap(c, f["at"]) <= 20 and w.bare(c))
            far = w.rng.sample(far, min(12, len(far)))
            near = f.get("left") is None and any(w.gap(c, f["at"]) < 7 for c in lies)      # the first time he starts where he is
            f["next"], f["t"] = f["at"] if near or not far else max(far, key=lambda c: (sum(w.gap(c, o) < 7 for o in lies), c)), 0
        f["t"] += 1
        if w.gap(f["at"], f["next"]) > 1 and f["t"] < 40 and w.to(f, f["next"]):
            return True
        if c := w.spot(f["at"]):
            f.update(pot=c, home=f["at"], t=0, next=None)
            w.did(f, "set", to=[*c])
        return True

    def settled(self, w, f):
        self.live(w, f)

    # ---------------------------------------------------------------- something is
    def danger(self, w, f, foes) -> bool:
        g, pot, at = w.g, f.get("pot"), f["at"]
        if not g.marks and g.turn >= f.get("tipped", 0) and not any(e["t"] == "boom" for e in g.fx) and all(w.gap((a.x, a.y), at) > 3 for a in foes):
            return f["pose"] != "walk" and self.live(w, f)      # something is awake over there. He has something on the fire
        if not pot or g.turn < f.get("tipped", 0) or w.gap(at, pot) > REACH:
            return False
        if any(e["t"] == "boom" and any((t[0], t[1]) == pot for t in e["tiles"]) for e in g.fx) and f.get("in"):
            self.tip(w, f)                     # it was struck
            return True
        folk = {o["at"] for o in w.folk if o["k"] in people()}
        if at != pot and len({k for k in f.get("in", ()) if k not in DULL}) > 1 and any(a.allegiance == "monster" and w.gap((a.x, a.y), pot) <= 1 for a in foes) and self.tip(w, f, spare=folk):
            return True                        # nobody comes near that pot
        if w.gap(at, pot) <= 2:
            you = mind(g, "cook")["you"]
            for c in [at] if at in g.marks and g.marks[at][1] < 2 else sorted((c for c in [at, *w.about(at)] if c in g.marks), key=lambda c: (c != at, you < 0 or c != w.me, c != pot, c not in folk, w.gap(c, w.me), c)):
                v = g.marks[c][0]
                if not g.fair({n: m for n, m in g.marks.items() if n != c}):
                    continue                   # what holds the others back is part of your way out
                g._sweep({c})
                w.did(f, "ladle", cry="hm!", e=next(e for e in range(6) if v[e]), to=[*c])
                for e in range(6):
                    if v[e]:
                        self.put(w, f, e)
                if len(f["in"]) > FULL:
                    self.tip(w, f)
                return True
        if at in g.marks or f.get("hurt"):
            return False                       # that one he could not have; and once bitten he runs like anybody
        if w.gap(at, pot) > 1 and w.to(f, pot):
            return True
        return at not in g.marks and w.gap(at, pot) <= 2

    def caught(self, w, f, by, yours) -> bool:
        if w.g.turn <= f.get("tipped", -1) and by is None:
            w.did(f, "singed", cry="ow")       # his own soup never did him any harm
            return True
        if f.get("hurt") and f.get("in") and f.get("pot"):
            self.tip(w, f)                     # he falls, and takes the pot with him
        return False

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight) -> list:
        g, you, inn, out = w.g, mind(w.g, "cook")["you"], f.get("in") or [], []
        if not f.get("pot") or f["pose"] == "walk" or w.gap(f["at"], f["pot"]) > 4:
            return out
        if f.get("stage") == "serve" and inn and g.player.hp < g.player.max_hp and you >= 0 and ("you" not in f["fed"] or you >= 2):
            price = int(not you and f["n"] > 1)      # nobody pays for boiled weeds

            def eat():
                if price:
                    from runtime.game import _spend_matter
                    _spend_matter(w.bag, price)
                inn.pop()
                f["fed"].append("you")
                w.did(f, "bowl", to=[*w.me])
                w.give("life", 2 * f["n"], w.me)
            if w.bag.total() >= price:
                out.append((7, f"Take a bowl of the cook's soup{' for 1 matter' if price else ''}: {w.words('life', 2 * f['n'])}", eat))
        held = g.held
        if held is not None and f.get("stage") != "serve" and len(inn) < FULL and you >= -1:
            anti = pair(held)

            def add():
                g.held = None
                self.put(w, f, held)
                if not f.get("thanked"):
                    f["thanked"] = 1
                    sway(g, "cook", "you", 1)
                if len(f["in"]) >= COOKS and not f.get("stage"):
                    f.update(stage="cook", t=6)
            then = f"it undoes the {ELEMENTS[anti]} in it" + (", and steam comes up on every square round it, to hide in" if held in (FIRE, WATER) else "") if anti in inn else f"{len(inn) + 1} thing{'s' * bool(inn)} in it, {len({*inn, held})} different"
            out.append((5, f"Put your crystal of {ELEMENTS[held]} into the cook's pot: {then}", add))
        if you >= 2 and (told := self.foretold(w, f, FUSE + 1)):
            def tip():
                self.tip(w, f, FUSE + 1)
                sway(g, "cook", "you", -1)
            out.append((8 if fight else 3, f"Ask the cook to kick his pot over: {told}", tip))
        return out

    def says(self, w, f) -> str:
        inn, stage, load = f.get("in") or [], f.get("stage"), f["e"] if f.get("e") is not None else f.get("has")
        pot = f"In the pot: {listed(inn)}." if inn else "The pot is empty."
        if not f.get("pot"):
            return "Looking for a place to put his pot down."
        if f.get("host") and not inn:
            return f"After you: he waits for the first thing in his pot. {pot}"
        if stage == "cook":
            return f"Stirring. {pot}"
        if stage == "serve":
            return f"Soup is ready, {len(inn)} bowl{'s' * (len(inn) != 1)} left, {2 * f['n']} life each."
        return (f"Bringing a {'crystal of ' * (load not in DULL)}{named(load)} to his pot. " if load is not None else "Looking for something to cook. ") + pot + (" What lies within two steps of you he leaves to you." if mind(w.g, "cook")["you"] > 0 else "")

    def show(self, w, f) -> dict:
        pot = f.get("pot")
        out = dict(stage=f.get("stage", ""), n=2 * f.get("n", 0), bowl=f.get("bowl", 0), has=f.get("has") or "", **{"in": [named(k) for k in f.get("in", ())]})
        if pot and f["pose"] != "walk" and w.gap(pot, f["at"]) <= REACH + 4:
            hot = [k for k in f.get("in", ()) if k not in DULL]
            out.update(pot=[*pot], boom=STRONG * len(hot) * len({*hot}))
        return out

