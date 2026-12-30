"""What can become of your arms, besides the one in web/toys/body.py.

    Unstitched        one arm comes off. While it is, your blows do half. You can send it two or three squares off: it strikes with your whole blow, or tosses you
                      what lies there, and then it lies there itself until you step on it
    Frostbound        to throw the crystal you hold costs a life. While you hold it, your blows lay its element under what they hit
    Restless Hands    to make anything takes 1 matter more. They pick up, work and pull what is two squares off

What an arm finds on a square is asked of everybody (`Toy.lies`), so whatever comes to lie about in this game can be had from afar as well.
"""
from __future__ import annotations

from web.ills import Ill
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, survivable, step

SEW = 2                               # matter it takes to sew the arm on at a workbench
RIME = 4                              # of the element in your hand, under what you strike
THINGS = 3                            # different ones to make until your hands are quiet


def short(a) -> str:
    return a.name.split(" of ")[0]


def lying(g, c) -> tuple:
    """What a hand of yours could bring you from this square: (in words, what bringing it does). Nothing, if nothing lies there."""
    from web.toys import TOYS
    out, sig, salv = [], g.system("sigils"), g.system("salvage")

    def there(do):                             # the engine picks up whatever is under you
        def go():
            with g.as_if([], c):
                do()
        return go
    if c in g.system("structures").crystals and c not in g.system("sacrifice").shrines and g.held != g.loads[c]:
        out.append((f"the crystal of {ELEMENTS[g.loads[c]]}" + (f", and leave your {ELEMENTS[g.held]} there" if g.held is not None else ""), lambda: g.lift(c)))
    if any((i.x, i.y) == c for i in g.items):
        out.append(("what somebody dropped", there(g._pickup)))
    if c in sig.ground and len(sig.slots) < sig.max_slots(g):
        out.append((f"the sigil of {sig.ground[c].get('base', sig.ground[c]['ability'])}", there(lambda: sig._pickup(g))))
    if c in salv.ground:
        out.append(("the salvage", there(lambda: salv._collect(g))))
    if c in salv.heaps and not salv.heaps[c]["depleted"]:
        out.append(("the scrap", there(lambda: salv._collect_heaps(g))))
    out += [(words, lambda t=t: t.brings(g, c)) for t in TOYS if (words := t.lies(g, c))]
    return (" and ".join(words for words, _ in reversed(out)), lambda: [do() for _, do in out]) if out else ()


class Afar(Ill):
    """An injury that lets a hand of yours do something further off than beside you."""
    near = far = 2                             # squares

    def squares(self, g):
        """Every square it can get to: ("2,-1", the square, which way it lies)."""
        from web.relight import octant
        x, y = g.player.x, g.player.y
        for j in range(-self.far, self.far + 1):
            for i in range(-self.far, self.far + 1):
                if max(abs(i), abs(j)) >= self.near and g._sees((x, y), (x + i, y + j)) and (c := g.lap((x + i, y + j))) not in g.steps and c not in g._gates:
                    yield f"{i},{j}", c, octant(i, j)

    def ways(self, g) -> list:
        """Everything it could do from here: dict(arg, at, say, hot, go), and `ahead` if it changes the marks. `go` does it and spends the turn."""
        return []

    def hand(self, arg):
        return {"strike": "strike", "take": "take", "pull": "take", "work": "arms"}.get(arg[0], "") if arg and isinstance(arg[0], str) else ""

    def offers(self, g, fight):
        best = max((w for w in self.ways(g) if w["hot"]), key=lambda w: w["hot"], default=None)
        return [[best["arg"], best["say"], True]] if best else []

    def do(self, g, arg):
        way = next((w for w in self.ways(g) if w["arg"] == arg), None)
        if way is None:
            return g.log("There is nothing like that to do now.")
        g._arrive()
        g.deed = self.hand(arg)
        way["go"]()

    def show(self, g, known):
        from web.relight import BODY
        out = []
        for w in sorted(self.ways(g), key=lambda w: -w["hot"]):
            n = BODY.price(g, self.hand(w["arg"]))
            marks = {c: [*c, k, *v] for k, gone in reversed([*enumerate(w.get("ahead") or (), 1)]) for c, v in gone.items() if g.level.walkable(*c)}
            out.append([w["arg"], [*w["at"]], w["say"] + (f". Costs you {n} life" if n else ""), bool(w["hot"]), [*marks.values()]])
        return dict(ways=out)


class Unstitched(Afar):
    key, part, name, by = "unstitched", "arms", "Unstitched", (WATER, ACID)
    takes = "One arm comes off. While it is off, your blows do half."
    gives = "Send it two or three squares off: it strikes what stands there with your whole blow, or tosses you what lies there. Then it lies there until you step on it."
    ends = f"a thread of the tailor's, or a workbench and {SEW} matter, once your arm is on"
    near, far = 2, 3

    # ---------------------------------------------------------------- where it is
    def lies(self, g):
        """Where it lies on this ground: None if it is on you, () if it is somewhere else altogether."""
        its = self.its(g)
        return None if not its.get("at") else tuple(its["at"]) if its["land"] == [g.land, g.current_z] else ()

    def _off(self, g, c, sent):
        self.its(g).update(at=[*c], land=[g.land, g.current_z], sent=sent)

    def begins(self, g):
        from web.figures import CLOCK
        if self.lies(g) is not None:
            return
        me, shut = (g.player.x, g.player.y), {*g.steps, *g._gates, *g.rigs}
        c = next((c for i, j in sorted(CLOCK, key=lambda w: w[1] < 0) if g.level.walkable(*(c := g.lap((me[0] + i, me[1] + j)))) and c not in shut and g.actor_at(*c) is None), None)
        if c:                                      # with no room for it, it stays on you by its last thread
            self._off(g, c, -1)
            g.fx.append(dict(t="arm", at=[*me], to=[*c], what="falls"))

    def entered(self, g, c):
        if self.lies(g) == c:
            self.its(g).update(at=None)
            g.fx.append(dict(t="arm", at=[*c], to=[*c], what="on"))

    def settled(self, g):
        self.entered(g, (g.player.x, g.player.y))      # something else than a step may have brought you there
        return ""

    def keeps(self, g):
        return self.lies(g) is not None

    def might(self, g, n):
        its = self.its(g)
        return n if not its.get("at") or g.deed == "strike" and g.turn == its["sent"] + 1 else n - n // 2      # the turn in which it strikes is all one blow

    def walk(self, g):
        c = self.lies(g)
        return (c, "Fetch your arm") if c and 0 < g._reach((g.player.x, g.player.y)).get(c, 99) <= 16 else None

    # ---------------------------------------------------------------- sent out
    def ways(self, g):
        out = []
        for key, c, _ in self.squares(g) if self.lies(g) is None else ():
            if a := g.actor_at(*c):
                if a.hp > 0 and g.hostile(g.player, a) and (says := g.blow(a, "Send your arm at")):
                    d = g.takes(a, g.might(), "blow")
                    free = getattr(a, "open", 0) > 0 or not getattr(a, "awake", True)
                    out.append(dict(arg=["strike", key], at=c, say=says, hot=(free or d >= a.hp) * (1 + d + 99 * (d >= a.hp)), go=lambda a=a, c=c: self._strikes(g, a, c)))
            elif g.level.walkable(*c) and (it := lying(g, c)):
                out.append(dict(arg=["take", key], at=c, say=f"Have your arm toss you {it[0]}", hot=0, go=lambda c=c, do=it[1]: self._tosses(g, c, do)))
        return out

    def _strikes(self, g, a, c):
        g.fx.append(dict(t="arm", at=[g.player.x, g.player.y], to=[*c], what="strikes"))
        g.attack(g.player, a)
        self._off(g, c, g.turn)
        g.pass_turn()

    def _tosses(self, g, c, do):
        g.fx.append(dict(t="arm", at=[g.player.x, g.player.y], to=[*c], what="tosses"))
        do()
        self._off(g, c, g.turn)
        g.pass_turn()

    # ---------------------------------------------------------------- sewn on again
    def thread(self, g):
        return "sew your arm on for good" if self.lies(g) is None else ""

    def _bench(self, g):
        """The part to sew, if there is a workbench beside you and matter for it."""
        from web.relight import BODY
        return self.lies(g) is None and BODY._benches(g) and g.system("salvage").inventory(g).total() >= SEW and BODY.curable(g, self.key)

    def offers(self, g, fight):
        return super().offers(g, fight) + ([[["sew"], f"Sew your arm on at the workbench, for {SEW} matter", True]] if not fight and self._bench(g) else [])

    def do(self, g, arg):
        if arg != ["sew"] or not (part := self._bench(g)):
            return super().do(g, arg)
        from runtime.game import _spend_matter     # the engine loads after this file
        from web.relight import BODY
        _spend_matter(g.system("salvage").inventory(g), SEW)
        BODY.heal(g, part, "The workbench held it still, and you sewed.")
        g.pass_turn()

    def show(self, g, known):
        c = self.lies(g)
        return dict(super().show(g, known), off=c is not None, at=[*c] if c and c in known else None, land="" if c != () else g.lands.get(self.its(g)["land"][0], {}).get("name", "the hall"))


class Frostbound(Ill):
    key, part, name, by = "frostbound", "arms", "Frostbound", (ICE,)
    takes = "Throwing the crystal you hold costs 1 life."
    gives = f"While you hold one, your blows lay {RIME} of its element under what they hit, wherever none of it lies or has just gone off. It is not used up."
    ends = "standing beside fire as it goes off"

    def price(self, g, does):
        return int(does == "hurl")

    def takes_to(self, g, at) -> bool:
        """Would what you hold go under whoever is there?"""
        from web.relight import BODY
        return g.held is not None and not (at in g.marks and g.marks[at][0][g.held]) and not BODY.fresh(g).get(at, (0,))[0] >> g.held & 1

    def lays(self, g, at):
        if self.takes_to(g, at):
            g._sow("rime", (at, g.held, RIME))

    def blown(self, g, gone):
        me = g.player.x, g.player.y
        if any(what[1] >> FIRE & 1 and max(map(abs, g.off(c, me))) < 2 for c, what in gone.items()):
            self.its(g)["warm"] = g.turn

    def settled(self, g):
        return "The fire beside you thawed your fingers." if self.its(g).get("warm") == g.turn else ""

    def shown(self, g, at, after) -> bool:
        """And will it stay there? Nothing of yours is laid where it would go off on you."""
        left, wet, _ = after
        laid = g._fit(left, wet, (g.player.x, g.player.y), g._seeds([(at, g.held, RIME)]))
        return laid is not None and laid.get(at) != left.get(at)

    def show(self, g, known):
        me, after = (g.player.x, g.player.y), step(g.marks, g.wet(), g.law)
        return dict(holds="" if g.held is None else ELEMENTS[g.held], n=RIME,
                    under=[[a.x, a.y] for a in g.actors if a.hp > 0 and max(map(abs, g.off(me, (a.x, a.y)))) == 1 and g.hostile(g.player, a) and self.takes_to(g, (a.x, a.y)) and self.shown(g, (a.x, a.y), after)])


class Restless(Afar):
    key, part, name, by = "restless", "arms", "Restless Hands", (CHARGE, LIGHT)
    takes = "Making anything takes 1 matter more."
    gives = "They pick up, work and pull what is two squares off."
    ends = "making three different things"

    def costs(self, g, n):
        return n + 1

    def made(self, g, what):
        if what not in (had := self.its(g).setdefault("made", [])):
            had.append(what)

    def settled(self, g):
        return "Three different things made, and your hands are quiet." if len(self.its(g).get("made", ())) >= THINGS else ""

    # ---------------------------------------------------------------- two squares off
    def ways(self, g):
        out, now = [], (g.ahead() or [{}])[0]
        for key, c, way in self.squares(g):
            if g.actor_at(*c) is None and g.level.walkable(*c) and (it := lying(g, c)):
                out.append(dict(arg=["take", key], at=c, say=f"Take {it[0]}", hot=0, go=lambda do=it[1]: (do(), g.pass_turn())))
            if w := self._works(g, c, way, now) if c in g.rigs else self._pulls(g, c, way, now):
                out.append(dict(w, arg=["work" if c in g.rigs else "pull", key], at=c))
        return out

    def _works(self, g, c, way, now):
        """The machine there, pushed as from this side of it."""
        from web.places import RIGS
        if g.rigs[c][1] or not (w := g.tipped(c, way)) or not w["way"]:
            return None
        base = sum(g.feels(a, now.get((a.x, a.y), (0,))[0]) for a in g.actors if a.allegiance == "monster")
        return dict(say=f"{RIGS[g.rigs[c][0]][0]}: does {w['hurt'] or 'no harm'}" + f", but hits you for {w['me']}" * bool(w["me"]), hot=0 if w["me"] else max(0, w["hurt"] - base), ahead=w["ahead"], go=lambda: g.work(c, way))

    def _pulls(self, g, c, way, now):
        """Whoever or whatever is there, one square nearer. What stands in between is what it comes down on."""
        from web.toys import TOYS
        a, to = g.actor_at(*c), g.lap((c[0] - way[0], c[1] - way[1]))
        due, met = lambda t: now.get(t, (0,))[0], g.actor_at(*to)
        if to in g.steps or to in g._gates or not g.level.walkable(*to) or any(t.stops(g, to) for t in TOYS):
            return None
        if a is None:
            if c not in g.loads or to in g.loads or met is not None and not g.hostile(g.player, met):
                return None
            it, e = f"the {g.lying(c)} of {ELEMENTS[g.loads[c]]}", g.loads[c]
            if met is None:
                return None if lying(g, c) else dict(say=f"Pull {it} a square nearer" + "".join(t.rests(g, to, e, c) for t in TOYS), hot=0, go=lambda: self._comes(g, None, c, to))
            w = dict(g.goes(to, e, c), element=e)
            return dict(say=f"Pull {it} into {short(met)}: {g.tale(w)}", hot=w["gain"], go=lambda: (g._burst(c, to), g.pass_turn()))
        if met is not None or not g.hostile(g.player, a) or a.is_boss or getattr(a, "kind", "") == "warden" or getattr(a, "dug", 0) or getattr(a, "braced", False) or to in g._town_tiles:
            return None
        me, ahead, full = (g.player.x, g.player.y), g.ahead(), {(o.x, o.y) for o in g.actors if o is not a} | {to}
        if ahead and not survivable(me, ahead[1:], lambda t: g.level.walkable(*t) and t not in full):
            return None                            # it would stand in your only way out
        n = due(to) + 4 * (g.system("structures").traps.get(to) == "spike")
        with g.as_if([(a, to)]):
            there = g.feels(a, n)
        gain = there - g.feels(a, due(c))
        return dict(say=f"Pull {short(a)} onto the {n}" + g.more((a, there)) if gain > 0 else f"Pull {short(a)} a square nearer", hot=max(0, gain), go=lambda: self._comes(g, a, c, to))

    @staticmethod
    def _comes(g, a, c, to):
        from web.relight import tag
        g.fx.append(dict(t="pull", b=tag(a) if a else 0, at=[*c], to=[*to], way=[to[0] - c[0], to[1] - c[1]]))
        if a:
            a.x, a.y, a.dug = *to, 1 + bool(getattr(a, "wind", None))
            g.log(f"You pull {a.name} nearer.")
        else:
            g._slide(c, to)
        g.pass_turn()

    def show(self, g, known):
        return dict(super().show(g, known), made=len(self.its(g).get("made", ())), of=THINGS)


ILLS = (Unstitched, Frostbound, Restless)
