"""Pieces: what leads the body of whoever falls stays behind, and goes on somebody else. The trial: look/PIECES.md in the studio.

A Wisp leaves its wings, a Revenant one of its blades: which there are, where they go and what each does is in web/pieces/, a file for each. A piece does what its owner was
known for and keeps its colour. Felled by a blow it is whole; felled by a blast it is
torn, and so is a whole one that a blast finds on the floor. A torn one that is blasted is gone.

A piece goes on a free slot of its kind and nowhere else, on them as on you. Whoever is awake, has such a slot and is nearer to it than to you goes for it, and into the light for
that, but for nothing else. It stands open while it puts it on. How it is put on says how it holds:

    fold      one turn. The first hit on that part takes it off, clean. The only way for a torn one, or for whoever has no hands
    staple    two turns, and 1 matter if you do it. Three hits on that part, and it comes off torn, with 3 life
    sew       the tailor does it, for whoever is torn. It stays until its owner falls

Which part of a creature a hit finds: its arms while it stands open after its attack, its head while it winds up, its torso while it stands still, its legs while it walks. A blow into
shut wings is a hit on them.
A Revenant puts on nothing while it stands. When it gets up again it has on whatever fitted and lay beside it, stapled.

And some come with one on. A creature is a note, and notes grow and shrink between one time you open the vault and the next (web/grown.py). One that has grown is Ascendant: stapled to it is a
piece of the nearest keeper by its links that leaves one it has room for. One that has shrunk is Fading: its own piece is only folded on. The first blast that hurts it takes that off, or a blow on
that part, and without it it is not what its kind is known for: it has a jab left, and you have the piece. A kind that leaves nothing cannot fade.
"""
from __future__ import annotations

from zlib import crc32

from web.figures import CLOCK, OWN
from web.marks import ELEMENTS, NOTHING, ORTH
from web.pieces import PIECES, ROOM, has, on, yours  # noqa: F401
from web.toys import Toy

SLOT, WORDS = {k: p.slot for k, p in PIECES.items()}, {k: p.words for k, p in PIECES.items()}
FROM = {p.kind: k for k, p in PIECES.items()}
HANDS, WAITS = {"beast", "scribe", "warden"}, {"revenant"}      # who can staple; who takes nothing while it stands
HOLDS, TAKES = dict(fold=1, staple=3, sew=0), dict(fold=1, staple=2)
TEAR, COST, NEAR = 3, 1, 6            # life that goes with a stapled one, matter for the staples, and how far off a piece draws anybody
HOW = dict(fold="folded", staple="stapled", sew="sewn")


def called(p) -> str:
    return f"{'torn ' * p['torn']}{p['k']} of {ELEMENTS[p['e']]}"


def shut(a, wait=0) -> bool:
    """Is it shut up in something it has put on, now or `wait` turns from now?"""
    return any(PIECES[p["k"]].shut(a, wait) for p in on(a))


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
            lie[to] = {**{k: v for k, v in p.items() if k not in ("how", "left")}, "torn": p["torn"] or torn, "new": g.turn}
            g.fx.append(dict(t="piece", what="lies", at=[*to], k=p["k"], e=ELEMENTS[p["e"]]))

    def hurt(self, g, a, n, how):
        a.by = how
        if a.hp < 1 or getattr(a, "fixing", None):
            return
        part = "arms" if getattr(a, "open", 0) > 0 else "head" if getattr(a, "wind", None) else "torso" if getattr(a, "stood", None) == (a.x, a.y) else "legs"
        self._wear(g, a, part)
        if (p := getattr(a, "own", None)) and (how == "blast" or SLOT[p["k"]] == part) and not getattr(a, "down", 0):
            self._fades(g, a)

    def fell(self, g, a):
        """It is done for, and this is before anybody takes it away."""
        for p in on(a):
            self.drop(g, (a.x, a.y), p, p["how"] == "staple")
        a.pieces = []
        if (k := FROM.get(getattr(a, "kind", ""))) and hasattr(a, "score") and not a.is_boss and not getattr(a, "small", False) and not getattr(a, "undone", False):
            PIECES[k].left(p := dict(k=k, e=a.score[0][1], torn=getattr(a, "broken", False) or getattr(a, "by", "") == "blast"))
            self.drop(g, (a.x, a.y), p)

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
        return ROOM.get(getattr(a, "kind", ""), {}).get(s, 0) > sum(SLOT[q["k"]] == s for q in on(a))

    def wants(self, g, a):
        """The piece it goes for, or None."""
        if not self.lie(g) or a.allegiance != "monster" or a.is_boss or getattr(a, "small", False) or getattr(a, "kind", "") in WAITS or not getattr(a, "awake", False) or a.wind or a.open > 0:
            return None
        far = lambda c: max(map(abs, g.off((a.x, a.y), c)))
        c = min((c for c, p in self.lie(g).items() if self.room(a, p) and g.actor_at(*c) in (None, a)), key=lambda c: (far(c), c), default=None)
        return c if c and far(c) <= NEAR and far(c) < far((g.player.x, g.player.y)) and g.sense.minds(g, a) else None

    @staticmethod
    def nails(a) -> bool:
        """Has it hands to staple with, its own or somebody else's?"""
        return a.kind in HANDS or has(a, "hand")

    def leads(self, g, a):
        if a.allegiance == "monster" and any(PIECES[p["k"]].leads(g, a, p) for p in on(a)):
            return True
        c = self.wants(g, a)
        if not c:
            return False
        from web.relight import bfs_step, tag
        how = "staple" if self.nails(a) and not self.lie(g)[c]["torn"] else "fold"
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
        a.pieces = [*on(a), {**{k: v for k, v in p.items() if k != "new"}, "how": how, "left": HOLDS[how]}]
        a.inside = getattr(a, "inside", NOTHING)

    # ---------------------------------------------------------------- the ones that come with it
    def arms(self, g, a):
        """It has just been given its life and its attacks. Has its note grown or shrunk?"""
        if not (turned := getattr(a, "grew", "")) or a.is_boss or getattr(a, "small", False):
            return
        if turned == "Fading" and a.kind in FROM:
            if getattr(a, "undone", False):
                return self._bared(a)
            PIECES[k := FROM[a.kind]].left(p := dict(k=k, e=a.score[0][1], torn=False))
            a.own = p
        elif turned == "Ascendant" and not getattr(a, "lent_by", None):
            found = self._linked(g, a)
            if not found:
                return
            a.lent_by, p = found
            self.put(a, p, "staple")
        if a.kind in FROM or turned == "Ascendant":
            a.name = a.name if a.name.startswith(turned) else f"{turned} {a.name}"

    def _linked(self, g, a):
        """(whose, piece): the nearest keeper by the links of its note that leaves something this one has room for."""
        from web.relight import HOME
        nodes, who = g.m["graph"]["nodes"], {e["sourceNoteId"]: e for e in g.m["enemies"]}
        seen = [a.source]
        for n in seen:
            for m in sorted(nodes.get(n, {}).get("neighbors") or (), key=lambda m: (crc32(f"{a.source}{m}".encode()), m)):
                if m in seen:
                    continue
                seen.append(m)
                k = FROM.get(who.get(m, {}).get("archetype", ""))
                if k and self.room(a, dict(k=k)):
                    e = HOME.get(g.lands.get(who[m]["regionId"], {}).get("element"), crc32(m.encode()) % 6)
                    PIECES[k].left(p := dict(k=k, e=e, torn=False))
                    return m, p
        return None

    def _fades(self, g, a):
        """What it was known for comes off it."""
        from web.relight import tag
        p, a.own, a.undone = a.own, None, True
        g.fx.append(dict(t="piece", what="off", at=[a.x, a.y], b=tag(a), k=p["k"], e=ELEMENTS[p["e"]], torn=False))
        g.log(f"The {p['k']} {'come' if PIECES[p['k']].many else 'comes'} off {a.name}.")
        self.drop(g, (a.x, a.y), p)
        self._bared(a)

    @staticmethod
    def _bared(a):
        """It fights as everyone does: its own figure has become a jab."""
        jab = lambda w: "jab" if w == OWN.get(a.kind) else w
        a.shape, a.shapes = jab(a.shape), [jab(w) for w in getattr(a, "shapes", ())]
        new = [(jab(w), e) for w, e in a.score]
        a.dealt, a.score = [*new] if getattr(a, "dealt", None) == a.score else getattr(a, "dealt", None), new

    # ---------------------------------------------------------------- what the rest of the game asks (web/relight.py)
    def over(self, g, a):
        for p in [*on(a)] if a.allegiance == "monster" else ():
            PIECES[p["k"]].over(g, a, p)

    def lends(self, g, a, element):
        return next((e for p in on(a) if (e := PIECES[p["k"]].lends(g, a, p, element)) is not None), None)

    def treads(self, g, a, c, way) -> bool:
        return any(PIECES[p["k"]].treads(g, a, p, c, way) for p in [*on(a)])

    def mine(self, g) -> list:
        return [(PIECES[p["k"]], p) for _, p in sorted(yours(g).items())]

    def steps(self, g):
        for t, p in self.mine(g):
            t.steps(g, p)

    def sends(self, g) -> int:
        return max((t.sends for t, _ in self.mine(g)), default=0)

    def after(self, g, foe):
        return next((c for t, _ in self.mine(g) if (c := t.after(g, foe))), None)

    def adds(self, g) -> list:
        return [e for t, p in self.mine(g) for e in t.adds(g, p)]

    def spare(self, g):
        """What of yours has room for something you have in your hands."""
        return next(((t, p) for t, p in self.mine(g) if t.spare(p)), None)

    def stows(self, g, element) -> bool:
        if to := self.spare(g):
            to[0].stows(g, to[1], element)
        return bool(to)

    def thrown(self, g):
        """What it held went along."""
        for _, p in self.mine(g):
            p.pop("in", None)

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
        for p in on(a):
            tiles = PIECES[p["k"]].wider(g, a, p, tiles)
        return tiles

    def turn(self, g):
        for p in PIECES.values():
            p.turn(g)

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
                    self.put(a, p, "staple" if self.nails(a) and not p["torn"] else "fold")
                    g.fx.append(dict(t="piece", what="on", at=[a.x, a.y], b=tag(a), k=p["k"], e=ELEMENTS[p["e"]]))
                    g.log(f"{a.name} has the {called(p)} on now.")
            if on(a) or a.__dict__.get("pieces") is not None:
                a.stood = (a.x, a.y) if getattr(a, "was", None) == (a.x, a.y) else None
                a.was = (a.x, a.y)
        for slot in [s for s, p in sorted(yours(g).items()) if p["left"] < 1 and p["how"] != "sew"]:
            self.off(g, slot)
        for p in PIECES.values():
            p.settled(g)

    # ---------------------------------------------------------------- on you
    def keeps(self, g, n, part) -> int:
        """What is left of a wound of `n` on this part of you."""
        return PIECES[p["k"]].keeps(g, n) if n and (p := yours(g).get(part)) else n

    def found(self, g, n, what, part):
        """A wound has found this part of you."""
        p = yours(g).get(part)
        if not n or not p:
            return
        PIECES[p["k"]].found(g, p, n, what)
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
        return [o for _, p in sorted(yours(g).items()) for o in PIECES[p["k"]].sweeps(g, foe)]

    def told(self, g, foe) -> str:
        return "".join(f", and {o.name.split(' of ')[0]} for {g.takes(o, g.might(), 'blow')}" for o in self.sweeps(g, foe)) + "".join(t.told(g, foe) for t, _ in self.mine(g))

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
        out = [["e", "use", [self.name, ["fold"]], f"Fold the {called(p)} onto your {part}: the first hit there takes {'them' if PIECES[p['k']].many else 'it'} off", False]]
        if not p["torn"] and g.system("salvage").inventory(g).total() >= COST:
            again = (g.__dict__.get("flesh") or {}).get("nail") == [*me, g.turn]
            out.append(["e", "use", [self.name, ["staple"]], f"Drive in the second staple" if again else f"Staple the {called(p)} onto your {part}, for {COST} matter: two turns, and good for {HOLDS['staple']} hits", again])
        return out

    def strike(self, g):
        return self.can(g) + [o for t, p in self.mine(g) for o in t.strike(g, p)]

    @staticmethod
    def _one(arg) -> bool:
        """Is this something one of the pieces offered?"""
        return isinstance(arg, list) and len(arg) > 1 and isinstance(arg[0], str) and arg[0] in PIECES

    def hand(self, arg):
        return "step" if self._one(arg) else "take"

    def do(self, g, arg):
        if self._one(arg):
            if p := next((p for t, p in self.mine(g) if t.name == arg[0]), None):
                return PIECES[arg[0]].do(g, p, arg)
            return g.log("You have nothing like that on.")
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
        f.setdefault("pieces", {})[slot] = {**{k: v for k, v in p.items() if k != "new"}, "how": arg[0], "left": HOLDS[arg[0]]}
        g.fx.append(dict(t="piece", what="on", at=[*me], b=getattr(g.player, "_tag", 0), k=p["k"], e=ELEMENTS[p["e"]]))
        g.log(f"You have the {called(p)} on, {HOW[arg[0]]}.")
        g.wait(False)

    # ---------------------------------------------------------------- the page
    def _why(self, g, a) -> str:
        """Where it comes from that this one is more than others of its kind, or less."""
        if whose := getattr(a, "lent_by", None):
            return f"Its note has grown since the last time, and it wears what {g._title(whose)} is known for" if on(a) else ""
        k = FROM[a.kind]
        are, them = ("are", "them") if PIECES[k].many else ("is", "it")
        return f"Its {k} {are} gone, and a jab is all it has left" if getattr(a, "undone", False) else f"Its note has shrunk since the last time: its own {k} {are} only folded on, and the first blast takes {them} off"

    def show(self, g, known):
        from web.relight import tag
        held = lambda p: "" if (e := PIECES[p["k"]].holds(p)) is None else ELEMENTS[e]
        row = lambda p: [p["k"], ELEMENTS[p["e"]], p["how"], 0 if p["how"] == "sew" else p["left"], p["torn"], SLOT[p["k"]], held(p), PIECES[p["k"]].many]
        seen = [a for a in g.actors if (a.x, a.y) in known and (on(a) or self.lie(g))]
        come = [a for a in g.actors if (a.x, a.y) in known and (getattr(a, "lent_by", None) or getattr(a, "own", None) or getattr(a, "undone", False))]
        out = dict(lie=[[*c, p["k"], ELEMENTS[p["e"]], p["torn"], WORDS[p["k"]], SLOT[p["k"]], held(p)] for c, p in sorted(self.lie(g).items()) if c in known],
                   on={tag(a): dict(has=[row(p) for p in on(a)], shut=shut(a), full=sum(PIECES[p["k"]].full(a) for p in on(a)), does=[PIECES[p["k"]].theirs for p in on(a)]) for a in seen if on(a)},
                   come={tag(a): [self._why(g, a), row(dict(p, how="fold", left=1)) if (p := getattr(a, "own", None)) else None, getattr(a, "undone", False)] for a in come},
                   goes=[[tag(a), *c, bool(getattr(a, "fixing", None))] for a in seen if (c := getattr(a, "fixing", None) or self.wants(g, a)) and c in known],
                   you=[row(p) for _, p in sorted(yours(g).items())])
        return out if any(out.values()) else None


TOYS = (Pieces,)
