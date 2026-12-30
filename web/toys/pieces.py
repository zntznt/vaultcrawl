"""Pieces: what leads the body of whoever falls stays behind, and goes on somebody else. The trial: look/PIECES.md in the studio.

A Wisp leaves its wings, a Revenant one of its blades. A piece does what its owner was known for and keeps its colour. Felled by a blow it is whole; felled by a blast it is
torn, and so is a whole one that a blast finds on the floor. A torn one that is blasted is gone.

A piece goes on a free slot of its kind and nowhere else, on them as on you. Whoever is awake, has such a slot and is nearer to it than to you goes for it, and into the light for
that, but for nothing else. It stands open while it puts it on. How it is put on says how it holds:

    fold      one turn. The first hit on that part takes it off, clean. The only way for a torn one, or for whoever has no hands
    staple    two turns, and 1 matter if you do it. Three hits on that part, and it comes off torn, with 3 life
    sew       the tailor does it, for whoever is torn. It stays until its owner falls

    wings     torso. Stand still, and they shut: what would hit you goes in. Then it comes out, as a cross round you
    blade     arms. A blow, or an attack, finds the square on either side as well

Which part of a creature a hit finds: its arms while it stands open after its attack, its torso while it stands still, its legs while it walks. A blow into shut wings is a hit on them.
A Revenant puts on nothing while it stands. When it gets up again it has on whatever fitted and lay beside it, stapled.
"""
from __future__ import annotations

from web.figures import CLOCK
from web.marks import ELEMENTS, NOTHING, ORTH, pile
from web.toys import Toy

SLOT = dict(wings="torso", blade="arms")
FROM = dict(wisp="wings", revenant="blade")
FREE = dict(beast=dict(arms=2, torso=1, legs=1), wisp=dict(head=1), revenant=dict(head=1, torso=1, legs=1))      # what each has room for beside its own
HANDS, WAITS = {"beast"}, {"revenant"}      # who can staple; who takes nothing while it stands
HOLDS, TAKES = dict(fold=1, staple=3, sew=0), dict(fold=1, staple=2)
TEAR, COST, NEAR = 3, 1, 6            # life that goes with a stapled one, matter for the staples, and how far off a piece draws anybody
HOW = dict(fold="folded", staple="stapled", sew="sewn")
WORDS = dict(wings="Stand still and they shut: what would hit you goes in, and comes out as a cross round you", blade="Your blow finds the square on either side as well")


def on(who) -> list:
    """The pieces this creature has put on."""
    return getattr(who, "pieces", [])


def yours(g) -> dict:
    """{slot: piece}"""
    return (g.__dict__.get("flesh") or {}).get("pieces", {})


def has(who, k) -> bool:
    return any(p["k"] == k for p in on(who))


def called(p) -> str:
    return f"{'torn ' * p['torn']}{p['k']} of {ELEMENTS[p['e']]}"


def shut(a, wait=0) -> bool:
    """Are the wings it has put on shut now, or `wait` turns from now? For certain, that is: while it winds up it does not move."""
    if not has(a, "wings") or not getattr(a, "awake", False) or getattr(a, "open", 0) > 0 or getattr(a, "_staggered", 0) > 0:
        return False
    return bool(a.wind) and a.commit > wait if wait else getattr(a, "stood", None) == (a.x, a.y)


def beside(at, me) -> list:
    """The squares on either side of the one you strike, as you stand."""
    way = (at[0] - me[0], at[1] - me[1])
    if way not in CLOCK:
        return []
    i = CLOCK.index(way)
    return [(me[0] + x, me[1] + y) for x, y in (CLOCK[i - 1], CLOCK[(i + 1) % 8])]


class Pieces(Toy):
    name = "pieces"

    def lie(self, g) -> dict:
        return self.at(g).setdefault("lie", {})

    # ---------------------------------------------------------------- off
    def drop(self, g, c, p, torn=False):
        """It comes to lie here, or as near as there is room."""
        lie = self.lie(g)
        ok = lambda t: g.level.walkable(*t) and t not in lie and t not in g.steps and t not in g._gates and t not in g.loads and t not in g.rigs
        near = [c, *((c[0] + i * n, c[1] + j * n) for n in (1, 2) for i, j in (*ORTH, *CLOCK))]
        if to := next((t for t in near if ok(t)), None):
            lie[to] = dict(k=p["k"], e=p["e"], torn=p["torn"] or torn, new=g.turn)
            g.fx.append(dict(t="piece", what="lies", at=[*to], k=p["k"], e=ELEMENTS[p["e"]]))

    def hurt(self, g, a, n, how):
        a.by = how
        if a.hp > 0 and getattr(a, "open", 0) > 0 and not getattr(a, "fixing", None):
            self._wear(g, a, "arms")

    def fell(self, g, a):
        """It is done for, and this is before anybody takes it away."""
        for p in on(a):
            self.drop(g, (a.x, a.y), p, p["how"] == "staple")
        a.pieces = []
        if (k := FROM.get(getattr(a, "kind", ""))) and hasattr(a, "score") and not a.is_boss and not getattr(a, "small", False):
            self.drop(g, (a.x, a.y), dict(k=k, e=a.score[0][1], torn=getattr(a, "broken", False) or getattr(a, "by", "") == "blast"))

    def _wear(self, g, a, slot):
        """A hit has found this part of it."""
        from web.relight import tag
        for p in [p for p in on(a) if SLOT[p["k"]] == slot and p["how"] != "sew"]:
            p["left"] -= 1
            if p["left"] < 1:
                a.pieces.remove(p)
                torn = p["how"] == "staple"
                if torn:
                    a.hp = max(1, a.hp - TEAR)
                g.fx.append(dict(t="piece", what="off", at=[a.x, a.y], b=tag(a), k=p["k"], e=ELEMENTS[p["e"]], torn=torn))
                g.log(f"The {p['k']} {'tears' if torn else 'comes'} off {a.name}.")
                self.drop(g, (a.x, a.y), p, torn)

    def blown(self, g, gone):
        for c, p in sorted(self.lie(g).items()):
            if c in gone and gone[c][0] and p["new"] != g.turn:
                if p["torn"]:
                    del self.lie(g)[c]
                p["torn"] = True
                g.fx.append(dict(t="piece", what="torn", at=[*c], k=p["k"], e=ELEMENTS[p["e"]]))

    # ---------------------------------------------------------------- on, for them
    @staticmethod
    def room(a, p) -> bool:
        s = SLOT[p["k"]]
        return FREE.get(getattr(a, "kind", ""), {}).get(s, 0) > sum(SLOT[q["k"]] == s for q in on(a))

    def wants(self, g, a):
        """The piece it goes for, or None."""
        if not self.lie(g) or a.allegiance != "monster" or a.is_boss or getattr(a, "small", False) or getattr(a, "kind", "") in WAITS or not getattr(a, "awake", False) or a.wind or a.open > 0:
            return None
        far = lambda c: max(map(abs, g.off((a.x, a.y), c)))
        c = min((c for c, p in self.lie(g).items() if self.room(a, p) and g.actor_at(*c) in (None, a)), key=lambda c: (far(c), c), default=None)
        return c if c and far(c) <= NEAR and far(c) < far((g.player.x, g.player.y)) and g.sense.minds(g, a) else None

    def leads(self, g, a):
        c = self.wants(g, a)
        if not c:
            return False
        from web.relight import bfs_step, tag
        how = "staple" if a.kind in HANDS and not self.lie(g)[c]["torn"] else "fold"
        if max(map(abs, g.off((a.x, a.y), c))) <= 1:
            a.fixing, a.open = c, TAKES[how]
            g.fx.append(dict(t="piece", what="fix", at=[*c], b=tag(a), k=self.lie(g)[c]["k"], e=ELEMENTS[self.lie(g)[c]["e"]]))
            g.log(f"{a.name} is putting on the {called(self.lie(g)[c])}.")
            return True
        d = bfs_step(g.level, (a.x, a.y), c, {(o.x, o.y) for o in g.actors if o is not a})      # into the light as well
        to = d and (a.x + d[0], a.y + d[1])
        if not to or d == (0, 0) or g.actor_at(*to) or to == (g.player.x, g.player.y) or to in g.marks:
            return False
        a.x, a.y = to
        return True

    def put(self, a, p, how):
        a.pieces = [*on(a), dict(k=p["k"], e=p["e"], torn=p["torn"], how=how, left=HOLDS[how])]
        a.inside = getattr(a, "inside", NOTHING)

    def rises(self, g, a, c):
        """A Revenant gets up from here."""
        from web.relight import tag
        for t in sorted(t for t in self.lie(g) if max(map(abs, g.off(c, t))) <= 1):
            if self.room(a, p := self.lie(g)[t]):
                del self.lie(g)[t]
                self.put(a, p, "fold" if p["torn"] else "staple")
                g.fx.append(dict(t="piece", what="on", at=[a.x, a.y], b=tag(a), k=p["k"], e=ELEMENTS[p["e"]]))
                g.log(f"{a.name} gets up with the {called(p)} on.")

    # ---------------------------------------------------------------- what they do on a creature
    def felt(self, g, a, n, how, wait):
        return 0 if shut(a, wait) else n

    def wider(self, g, a, tiles):
        if not has(a, "blade"):
            return tiles
        x, y = me = g.prey(a)
        dx, dy = [(v > 0) - (v < 0) for v in g.off((a.x, a.y), me)]
        return tiles if me not in tiles else {**{c: tiles[me] for c in ((x - dy, y + dx), (x + dy, y - dx)) if g.level.walkable(*c)}, **tiles}

    def turn(self, g):
        """Everything has gone off, and nobody has moved yet: what was meant for shut wings is in there now."""
        from web.trades.wisp import Wisp
        at, way, gone = self.at(g), None, {}
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx[:]
        at.update(fx=g.fx, n=len(g.fx))
        for f in new:
            if f["t"] in ("shove", "throw"):
                way = f
            elif f["t"] == "boom":
                gone = {(x, y): (n, mask) for x, y, n, mask, *_ in f["tiles"]}
            elif f["t"] == "hit" and (a := next((a for a in g.actors if getattr(a, "_tag", 0) == f["b"] and shut(a)), None)):
                v = Wisp._blast(g, a, gone) if not f["a"] and gone.get((a.x, a.y), (0,))[0] else [0] * 6
                if not any(v):
                    v[next(p["e"] for p in on(a) if p["k"] == "wings")] = Wisp._blow(g, f, way)
                a.inside = tuple(map(sum, zip(a.inside, v)))
                g.fx.append(dict(t="fold", b=f["b"], at=[a.x, a.y], what=max(range(6), key=lambda e: v[e]), n=sum(v)))
                self._wear(g, a, "torso")

    def settled(self, g):
        from web.relight import tag
        for a in g.actors:
            if c := getattr(a, "fixing", None):
                p = self.lie(g).get(c)
                if not p or not a.awake or a.hp < 1 or max(map(abs, g.off((a.x, a.y), c))) > 1:      # taken away from it, or it from there
                    a.fixing, a.open = None, 0
                elif a.open < 1:
                    a.fixing = None
                    del self.lie(g)[c]
                    self.put(a, p, "staple" if a.kind in HANDS and not p["torn"] else "fold")
                    g.fx.append(dict(t="piece", what="on", at=[a.x, a.y], b=tag(a), k=p["k"], e=ELEMENTS[p["e"]]))
                    g.log(f"{a.name} has the {called(p)} on now.")
            if on(a) or a.__dict__.get("pieces") is not None:
                a.stood = (a.x, a.y) if getattr(a, "was", None) == (a.x, a.y) else None
                a.was = (a.x, a.y)
                if any(getattr(a, "inside", NOTHING)) and getattr(a, "kind", "") != "wisp" and not shut(a) and self._out(g, (a.x, a.y), a.inside, True, a):
                    a.inside = NOTHING
        for slot in [s for s, p in sorted(yours(g).items()) if p["left"] < 1 and p["how"] != "sew"]:
            self.off(g, slot)
        f = g.__dict__.get("flesh") or {}
        if any(f.get("inside", NOTHING)) and self._out(g, (g.player.x, g.player.y), f["inside"], False):
            f["inside"] = NOTHING

    @staticmethod
    def _out(g, c, v, under, a=None) -> bool:
        """What was in there comes out as a cross, and goes off with the next turn. Not before that leaves you a way."""
        from web.relight import tag
        me = (g.player.x, g.player.y)
        tiles = [*[c] * under, *(t for i, j in ORTH for t in [(c[0] + i, c[1] + j)] if g.level.walkable(*t))]
        marks = dict(g.marks)
        for t in tiles:
            pile(marks, t, (tuple(v), 1, 99))
        if not g.fair(marks) or not a and me in marks and me not in g.marks:
            return False
        g.marks = marks
        if a:
            g.signed.update(dict.fromkeys(tiles, a))
        g.fx.append(dict(t="lay", a=tag(a) if a else tag(g.player), what=max(range(6), key=lambda e: v[e]), tiles=[[*t, 0] for t in tiles]))
        return True

    # ---------------------------------------------------------------- on you
    def keeps(self, g, n, part) -> int:
        """What is left of a wound of `n` on this part of you."""
        return 0 if n and part == "torso" and yours(g).get("torso", {}).get("k") == "wings" else n

    def found(self, g, n, what, part):
        """A wound has found this part of you."""
        p = yours(g).get(part)
        if not n or not p:
            return
        f = g.flesh
        if p["k"] == "wings":
            last = g.last.get((g.player.x, g.player.y), (NOTHING,))[0]
            v = [k if what >> e & 1 else 0 for e, k in enumerate(last)]
            if not any(v):
                v[next((e for e in range(6) if what >> e & 1), p["e"])] = int(n)
            f["inside"] = tuple(map(sum, zip(f.get("inside", NOTHING), v)))
            g.fx.append(dict(t="fold", b=getattr(g.player, "_tag", 0), at=[g.player.x, g.player.y], what=max(range(6), key=lambda e: v[e]), n=sum(v)))
        if p["how"] != "sew":
            p["left"] = max(0, p["left"] - 1)      # it comes off when the turn is over: what it tears was not in what you were told you would feel

    def off(self, g, slot):
        from web.relight import BODY
        p, f = yours(g).pop(slot), g.flesh
        torn = p["how"] != "fold"
        g.fx.append(dict(t="piece", what="off", at=[g.player.x, g.player.y], b=getattr(g.player, "_tag", 0), k=p["k"], e=ELEMENTS[p["e"]], torn=torn))
        self.drop(g, (g.player.x, g.player.y), p, torn)
        if torn and (n := min(TEAR, f["has"][slot], g.player.hp - 1)) > 0:
            gone = BODY._take(f, slot, n)
            g.player.hp -= n
            g.fx.append(dict(t="body", what="price", part=slot, e=ELEMENTS[p["e"]], n=n))
            for q in gone:
                BODY._harm(g, f, q)
        g.log(f"The {p['k']} {'tears' if torn else 'comes'} off you.")

    def sweeps(self, g, foe) -> list:
        """Whoever else your blow at this one would find."""
        if yours(g).get("arms", {}).get("k") != "blade":
            return []
        return [o for c in beside((foe.x, foe.y), (g.player.x, g.player.y)) if (o := g.actor_at(*c)) and o is not foe and hasattr(o, "awake") and o.allegiance == "monster"]

    def told(self, g, foe) -> str:
        return "".join(f", and {o.name.split(' of ')[0]} for {g.takes(o, g.might(), 'blow')}" for o in self.sweeps(g, foe))

    def _here(self, g):
        return self.lie(g).get((g.player.x, g.player.y))

    def can(self, g):
        p = self._here(g)
        if not p:
            return []
        slot, me = SLOT[p["k"]], (g.player.x, g.player.y)
        was = yours(g).get(slot)
        place = f" in place of the {called(was)}" + f", which costs you {TEAR} life" * (was["how"] != "fold") if was else ""
        part = f"{slot}{place}"
        out = [["e", "use", [self.name, ["fold"]], f"Fold the {called(p)} onto your {part}: the first hit there takes {'them' if p['k'] == 'wings' else 'it'} off", False]]
        if not p["torn"] and g.system("salvage").inventory(g).total() >= COST:
            again = (g.__dict__.get("flesh") or {}).get("nail") == [*me, g.turn]
            out.append(["e", "use", [self.name, ["staple"]], f"Drive in the second staple" if again else f"Staple the {called(p)} onto your {part}, for {COST} matter: two turns, and good for {HOLDS['staple']} hits", again])
        return out

    strike = can

    def hand(self, arg):
        return "take"

    def do(self, g, arg):
        p, me = self._here(g), (g.player.x, g.player.y)
        if arg not in (["fold"], ["staple"]) or not any(o[2][1] == arg for o in self.can(g)):
            return g.log("There is nothing here to put on like that.")
        from web.relight import BODY
        f, slot = BODY.of(g), SLOT[p["k"]]
        if arg == ["staple"]:
            if f.get("nail") != [*me, g.turn]:
                g.log("The first staple is in.")
                g.wait(False)
                f["nail"] = [g.player.x, g.player.y, g.turn]
                return None
            from runtime.game import _spend_matter
            _spend_matter(g.system("salvage").inventory(g), COST)
        del self.lie(g)[me]
        f.pop("nail", None)
        if slot in yours(g):
            self.off(g, slot)
        f.setdefault("pieces", {})[slot] = dict(k=p["k"], e=p["e"], torn=p["torn"], how=arg[0], left=HOLDS[arg[0]])
        g.fx.append(dict(t="piece", what="on", at=[*me], b=getattr(g.player, "_tag", 0), k=p["k"], e=ELEMENTS[p["e"]]))
        g.log(f"You have the {called(p)} on, {HOW[arg[0]]}.")
        g.wait(False)

    # ---------------------------------------------------------------- the page
    def show(self, g, known):
        from web.relight import tag
        row = lambda p: [p["k"], ELEMENTS[p["e"]], p["how"], 0 if p["how"] == "sew" else p["left"], p["torn"]]
        seen = [a for a in g.actors if (a.x, a.y) in known and (on(a) or self.lie(g))]
        out = dict(lie=[[*c, p["k"], ELEMENTS[p["e"]], p["torn"], WORDS[p["k"]]] for c, p in sorted(self.lie(g).items()) if c in known],
                   on={tag(a): dict(has=[row(p) for p in on(a)], shut=shut(a), full=sum(getattr(a, "inside", NOTHING))) for a in seen if on(a)},
                   goes=[[tag(a), *c, bool(getattr(a, "fixing", None))] for a in seen if (c := getattr(a, "fixing", None) or self.wants(g, a)) and c in known],
                   you=[row(p) for _, p in sorted(yours(g).items())])
        return out if any(out.values()) else None


TOYS = (Pieces,)
