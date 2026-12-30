"""What can become of your torso, besides the one in web/toys/body.py.

    Leaking Ink      acid          every nose follows your trail to its end, over water too. Spit ink for a life: that square is wet
    Soaked Through   water, ice    rest does not mend you. The next blast with fire in it does you no harm, and dries you
    Flickering       fire, light   you hold a spark fewer. For a spark, vanish for a turn: marks go through you, and whoever is after you loses you

Wet ground is the ground's own business (web/marks.py): fire goes up in steam on it, charge runs through it, cold freezes it, it stops fire in dry grass, and it is one
thing more on a tile for whatever else goes off there. So nothing here says what the ink is good for: it is laid down in thought, looked at, and told.
"""
from __future__ import annotations

from web.ills import Ill
from web.marks import ACID, FIRE, ICE, LIGHT, WATER, Floor, survivable

SPIT, REACH = 1, 3                    # what a mouthful of ink costs, and how far it goes
BLOTS = 12                            # so many of your own are drawn as ink. The rest is water like any other
AGE = 11                              # turns a trail lasts: FRESH in web/toys/senses.py
EARN = 3                              # sparks that steady you
WHEN = ("now", "next turn")

far = lambda g, a, b: max(map(abs, g.off(a, b)))
me = lambda g: (g.player.x, g.player.y)
due = lambda ahead, c: ahead[0].get(c, (0,))[0] if ahead else 0


def toy(name):
    from web.toys import TOYS             # these load after this file
    return next(t for t in TOYS if t.name == name)


def short(a) -> str:
    return a.name.split(" of ")[0]


def clear(g, ahead) -> bool:
    """With this coming, is there still a walk through it from where you stand, once this turn is over?"""
    full = {(a.x, a.y) for a in g.actors}
    return survivable(me(g), ahead[1:], lambda c: g.level.walkable(*c) and c not in full)


class Ink(Ill):
    key, part, name, by = "ink", "torso", "Leaking Ink", (ACID,)
    takes = f"You leave a trail of ink. Every nose follows it for {AGE} turns, over wet ground too."
    gives = f"For {SPIT} life, spit ink on a square up to {REACH} off: that square is wet."
    ends = "ice on you, or standing on ice or where ice has just gone off"

    def tracked(self, g):
        return True

    def settled(self, g):
        c, f = me(g), g.flesh
        cold = ICE in f["on"] or c in getattr(g.level, "ice", ()) or toy("body").fresh(g).get(c, (0,))[0] >> ICE & 1
        return "The cold set the ink." if cold else ""

    # ---------------------------------------------------------------- spitting
    @staticmethod
    def _from(g):
        """The part it comes out of: the one with most in it, and never its last. None if there is no life to spare."""
        from web.toys.body import PARTS
        has = toy("body").of(g)["has"]
        part = max(PARTS, key=lambda q: has[q])      # the first of them, if two have as much
        return part if has[part] > SPIT and g.player.hp > SPIT else None

    @staticmethod
    def _kept(g):
        """Ground that is laid out for somebody to think about. Ink would spoil it."""
        mine = {c for o in toy("puzzles").those(g) if not o["done"] for c in o["tiles"]}
        courts = toy("locks").courts(g)
        return lambda c: c in mine or any(k.tile(c) is not None for k in courts)

    def _squares(self, g) -> list:
        (x, y), wet, kept = me(g), g.wet(), self._kept(g)
        out = [g.lap((x + i, y + j)) for j in range(-REACH, REACH + 1) for i in range(-REACH, REACH + 1)]
        return [c for c in out if g.level.walkable(*c) and c not in wet and c not in wet.ice and c not in g._town_tiles and c not in g.steps and c not in g._gates
                and not kept(c) and (c == (x, y) or c in g._eyes and g._sees((x, y), c))]

    def would(self, g, c, was) -> dict | None:
        """What wet ground there would do, by the ground's own arithmetic. None if it would hurt you more than what is coming anyway, or cost you your way out."""
        here, wet = me(g), g.wet()
        held, g.damp = g.damp, Floor({*wet, c}, wet.ice, wet.grass)
        try:
            now = g.ahead()
        finally:
            g.damp = held
        if due(now, here) > due(was, here) or not clear(g, now) and clear(g, was):
            return None
        hits = []
        for a in g.actors:
            at = (a.x, a.y)
            if a.allegiance != "monster" or at not in g._eyes or not g.hostile(g.player, a):
                continue
            for k, gone in enumerate(now):
                n = gone.get(at, (0,))[0]
                if n > (was[k].get(at, (0,))[0] if k < len(was) else 0) and (n := g.feels(a, n, wait=k)):
                    hits.append((not toy("ground")._sits(g, a, k), k, -n, *at, a))
                    break
        hits.sort(key=lambda h: h[:5])
        return dict(at=c, hits=hits, saves=due(was, here) > 0 and not due(now, here), out=any(gone.get(c, (0, 0, 0, 0))[3] for gone in now))

    def ways(self, g) -> list:
        """[square, what it does, is it worth doing right now, how good], the best first. The same all through one look at the page."""
        if g.still is not None and "ink" in g.still:
            return g.still["ink"]
        out, was, here = [], g.ahead(), me(g)
        near = {g.lap((x + i, y + j)) for x, y in {*g.marks}.union(*was) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        for c in self._squares(g) if self._from(g) else ():
            # away from all that is marked, wet ground changes nothing that is coming
            if (w := self.would(g, c, was) if c in near else dict(at=c, hits=[], saves=False, out=False)) is None:
                continue
            sure = [h for h in w["hits"] if not h[0]]
            good = sum(-h[2] for h in sure) + sum(-h[2] for h in w["hits"]) / 4 + 8 * w["saves"] + w["out"]
            out.append((c, self._words(w), bool(w["saves"] or any(h[1] == 0 for h in sure)), good))
        out.sort(key=lambda w: (-w[3], far(g, here, w[0]), w[0][1], w[0][0]))
        if g.still is not None:
            g.still["ink"] = out
        return out

    @staticmethod
    def _words(w) -> str:
        said = ["what is coming under you goes up in steam"] if w["saves"] else []
        for unsure, k, n, *_, a in w["hits"][:2]:
            said.append(f"{short(a)} takes {-n} {WHEN[k] if k < 2 else f'in {k + 1} turns'}" + " if it stays" * unsure)
        if not said:
            said = ["fire goes up in steam there" if w["out"] else "wet ground"]
        return ", and ".join(said)

    def offers(self, g, fight):
        for c, words, hot, _ in self.ways(g)[:1]:
            if hot:
                where = "at your feet" if c == me(g) else f"under {short(a)}" if (a := g.actor_at(*c)) is not None else f"{far(g, me(g), c)} off"
                return [[["spit", *map(str, c)], f"Spit ink {where}: {words}. Costs you {SPIT} life", True]]
        return []

    def do(self, g, arg):
        c = (int(arg[1]), int(arg[2])) if len(arg) == 3 and arg[0] == "spit" and all(v.isascii() and v.isdigit() and len(v) < 6 for v in arg[1:]) else None
        g._arrive()
        part = self._from(g)
        if c is None or c not in self._squares(g):
            return g.log("The ink does not go there.")
        if not part:
            return g.log("You have no life to spare for ink.")
        if self.would(g, c, g.ahead()) is None:
            return g.log("Wet ground there would be the end of your way out.")
        g.flesh["has"][part] -= SPIT
        g.player.hp -= SPIT
        g.system("reactions").add_prop(*c, "wet")
        its = self.its(g)
        its["blots"] = [*its.get("blots", ()), [g.land, g.current_z, *c]][-BLOTS:]
        g.deed = "torso"
        g.fx += [dict(t="body", what="price", part=part, e="", n=SPIT), dict(t="spat", at=[*me(g)], to=[*c])]
        g.log(f"You spit ink. That cost you {SPIT}.")
        g.pass_turn()

    def turns(self, g):
        """What has dried, or gone up in steam, is not drawn any more."""
        its, wet = self.its(g), g.wet()
        its["blots"] = [b for b in its.get("blots", ()) if b[:2] != [g.land, g.current_z] or tuple(b[2:]) in wet]

    def show(self, g, known):
        field, mine = g.system("senses"), id(g.player)
        trail = [[*c, s[0]] for c, s in sorted(field.scent.items()) if s[1] == mine and c in known and c != me(g)] if field and not g.sense.masked(g) else []
        return dict(trail=trail, blots=[b[2:] for b in self.its(g).get("blots", ()) if b[:2] == [g.land, g.current_z] and tuple(b[2:]) in known],
                    ways=[[["spit", *map(str, c)], [*c], words, hot] for c, words, hot, _ in self.ways(g)], can=bool(self._from(g)))


class Soaked(Ill):
    key, part, name, by = "soaked", "torso", "Soaked Through", (WATER, ICE)
    takes = "Rest does not mend you."
    gives = "The next blast with fire in it does you no harm, whatever else is in it, and dries you."
    ends = "that blast"

    def mends(self, g):
        return False

    def clings(self, g, what):
        return what & ~(1 << FIRE)

    def feels(self, g, n, what):
        return 0 if what >> FIRE & 1 and not self.its(g).get("dry") else n

    def felt(self, g, n, what):
        from web.toys import TOYS
        if not n and what >> FIRE & 1 and all(t.bears(g, 1) for t in TOYS):      # not if you hung over it, under the umbrella
            self.its(g)["dry"] = next(i["bad"] for i in g.flesh["ill"].values() if i["what"] == self.key) < 3
            g.fx.append(dict(t="dried", at=[*me(g)]))

    def settled(self, g):
        return "The fire dried you." if self.its(g).get("dry") else ""

    def _free(self, g) -> int:
        """What is about to go off under you and will do nothing to you, for the fire in it."""
        ahead = g.ahead()
        n = due(ahead, me(g))
        return int(n) if n and getattr(n, "mask", 0) >> FIRE & 1 and not g.born(n) and clear(g, ahead) and all(t.bears(g, 1) for t in _toys()) else 0

    def offers(self, g, fight):
        return [[["stay"], f"Stay: the {n} under you does you no harm, and dries you", True]] if (n := self._free(g)) else []

    def hand(self, arg):
        return "still"

    def do(self, g, arg):
        if arg != ["stay"] or not self._free(g):
            return g.log("There is no fire under you to dry you.")
        g.wait()

    def show(self, g, known):
        return dict(free=self._free(g))


class Flicker(Ill):
    key, part, name, by = "flicker", "torso", "Flickering", (FIRE, LIGHT)
    takes = "You hold one spark fewer."
    gives = "For a spark, vanish for a turn: marks go through you, and whoever goes by its senses loses you until you have taken one more turn."
    ends = f"{EARN} sparks earned, however you come by them"

    def begins(self, g):
        self.its(g)["had"] = g.earned
        g.sparks = min(g.sparks, g.most())

    def holds(self, g, n):
        return n - 1

    # `gone`: 2 in the turn you are not there at all, 1 in the one after, when nothing has found you yet
    def hidden(self, g):
        return bool(self.its(g).get("gone"))

    def feels(self, g, n, what):
        return 0 if self.its(g).get("gone") == 2 else n

    def clings(self, g, what):
        return 0 if self.its(g).get("gone") == 2 else what

    def turns(self, g):
        its = self.its(g)
        its["gone"] = max(0, its.get("gone", 0) - 1)

    def settled(self, g):
        its = self.its(g)
        return "The sparks have steadied you." if g.earned - its["had"] >= EARN and not its["gone"] else ""

    def would(self, g) -> dict | None:
        """What vanishing now is good for: the harm that goes through you, and who loses you. None for nothing."""
        ahead = g.ahead()
        n = due(ahead, me(g))
        up = sorted((a for a in g.actors if a.allegiance == "monster" and getattr(a, "awake", False) and g.hostile(g.player, a)), key=lambda a: (far(g, me(g), (a.x, a.y)), a.x, a.y))
        who = [a for a in up if g.sense.minds(g, a) and g.knows(a)]
        ear = next((a for a in up if getattr(a, "burden", "") == "deaf" and getattr(a, "ear", None)), None)      # it turns to what it hears, and is not one to look for you
        return dict(n=int(n) if g.born(n) else 0, who=who, ear=ear, way=clear(g, ahead)) if g.sparks > 0 and (n and g.born(n) or who or ear) else None

    def _says(self, g):
        """(what vanishing now does, is it worth doing), or None."""
        if (w := self.would(g)) is None:
            return None
        said = [f"the {w['n']} under you goes through you"] if w["n"] else []
        if who := w["who"]:
            said.append(short(who[0]) + (" loses you" if len(who) < 2 else f" and {len(who) - 1} more lose you"))
        if w["ear"]:
            said.append(f"{short(w['ear'])} does not hear your next step")
        return ", and ".join(said) + ("" if w["way"] else ". It leaves you no way out"), bool(w["n"] and w["way"])

    def offers(self, g, fight):
        return [[["vanish"], f"Vanish for a turn, for a spark: {w[0]}", w[1]]] if (w := self._says(g)) else []

    def do(self, g, arg):
        g._arrive()
        if arg != ["vanish"] or self.would(g) is None:
            return g.log("It takes a spark to vanish." if g.sparks < 1 else "Nobody here would lose you by it, and nothing is about to go off under you.")
        g.sparks -= 1
        self.its(g)["gone"] = 2
        g.phased, g.deed = True, "torso"
        g.fx.append(dict(t="vanished", at=[*me(g)]))
        g.pass_turn()

    def show(self, g, known):
        its = self.its(g)
        return dict(gone=its.get("gone", 0), left=max(0, EARN - g.earned + its["had"]), ways=[[["vanish"], [*me(g)], *w]] if (w := self._says(g)) else [])


def _toys():
    from web.toys import TOYS
    return TOYS


ILLS = (Ink, Soaked, Flicker)
