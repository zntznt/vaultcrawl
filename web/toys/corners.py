"""Four squares pay into a corner. What goes off on any of them is kept there, colour by colour, each square once; and whatever comes
onto the corner, by any means, sets all of it off a turn later. Then it begins anew.

What is kept is a mark that has no fuse yet: it is worth what `web/marks.py` says such a mark is worth, on the ground it lies on. So
two colours double it, fire and water in one corner undo each other, and light comes round again. Nobody owns it and it asks nobody
what they are: you, them, one of yours, a beast, a body and a crystal all set it off, and it is felt by whoever is there when it goes.
"""
from __future__ import annotations

from web.marks import NOTHING, WATER, borne, forecast, pile, step, survivable
from web.toys import Toy
from web.toys.ground import Ground

WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
SMALL, WIDE = 12, 45                                  # a room with fewer squares has none, one with more has two
MINDS = 3                                             # from this danger on one that stands beside you pushes you onto it
LOAD = object()                                       # something loaded lies there, whatever it is
gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Corners(Toy):
    name = "corners"

    def place(self, g, rooms):
        have = self.at(g)
        for name, room in sorted(rooms.items(), key=lambda r: str(r[0])):
            busy, rng, lord = g._busy() | set(g.steps) | set(g._gates), self.rng(g, name), g.holders.get(name)
            free = {c for c in room if g.level.walkable(*c) and c not in busy}
            for n in range(0 if len(room) < SMALL else 1 + (len(room) > WIDE)):
                spots = [(c, four) for c in sorted(free) for i in (1, -1) for j in (1, -1)
                         if free.issuperset(four := [c, (c[0] + i, c[1]), (c[0], c[1] + j), (c[0] + i, c[1] + j)])
                         and all(gap(c, o) > 3 for o in have)]
                # where its keeper will be fighting: the first beside where it waits, the other three squares further off; the second near by
                near = [s for s in spots if lord and gap(s[0], (lord.x, lord.y)) in ((3, 4, 5) if n else (1,)) and gap(s[1][3], (lord.x, lord.y)) > 1]
                if spots:
                    c, four = rng.choice(near or spots)
                    have[c] = dict(four=four, kept=NOTHING, paid=[], there=[], off=False)

    # ---------------------------------------------------------------- paying in
    @staticmethod
    def _pay(g, it, c, gone, own) -> dict:
        """The corner after this has gone off, `own` being the marks that did. Of one colour a square brings no more than a single crystal
        lays, or every chain of them would be saved up whole. Nothing is changed by asking."""
        kept, paid = it["kept"], [*it["paid"]]
        for t in it["four"]:
            n, has, *_ = gone.get(t, (0, 0))
            if not n or t in paid or t == c and it["off"]:      # what it lets go of does not come back to it
                continue
            v = [p if has >> e & 1 else 0 for e, p in enumerate(own.get(t, (NOTHING,))[0])]
            if not any(v):                            # no mark lay here: a splash of acid, or a charge that came through water
                e = next((e for e in range(6) if has >> e & 1 and e != WATER), WATER)
                v[e] = n // max(1, has.bit_count())
            kept, paid = tuple(a + min(b, g.force()) for a, b in zip(kept, v)), [*paid, t]
        return dict(it, kept=kept, paid=paid, off=it["off"] and c not in gone)

    def blown(self, g, gone):
        have = self.at(g)
        for c in have:
            have[c] = self._pay(g, have[c], c, gone, g.last)

    # ---------------------------------------------------------------- setting it off
    def turn(self, g):
        """Looked at twice a turn, before the creatures move and after, so that nothing gets across unseen."""
        have = self.at(g)
        for c in sorted(have):
            if c in g._town_tiles:                    # its room is lit: the ground there is done with this
                del have[c]
                continue
            it, a = have[c], g.actor_at(*c)
            there = [w for w, on in ((a, a), (g.player, c == (g.player.x, g.player.y)), (LOAD, c in g.loads)) if on]
            if any(it["kept"]) and any(all(w is not o for o in it["there"]) for w in there):
                marks = dict(g.marks)
                pile(marks, c, (it["kept"], 1, 99))   # cold has kept it waiting long enough
                if not g.fair(marks):                 # it would shut you in: it goes when it can
                    continue
                g.marks = marks
                g.fx.append(dict(t="corner", at=[*c], n=self._worth(g, c, it["kept"])))
                it.update(kept=NOTHING, paid=[], off=True)
            it["there"] = there

    settled = turn

    def skirt(self, g):
        return {c for c, it in self.at(g).items() if any(it["kept"])}

    def leads(self, g, a) -> bool:
        """What you can do with it, so can they: from danger 3 one that is free and stands beside you pushes you onto a corner with something
        in it. That costs it its turn, and you what you saved. You always have the step off it."""
        p = g.player
        me, (i, j) = (p.x, p.y), g.off((a.x, a.y), (p.x, p.y))
        if a.allegiance != "monster" or a.is_boss or getattr(a, "small", False) or a.danger < MINDS or gap((i, j), (0, 0)) != 1 or g.prey(a) != me:
            return False
        to = g.lap((p.x + i, p.y + j))
        if to not in self.skirt(g) or not self._worth(g, to, self.at(g)[to]["kept"]) or not g.level.walkable(*to) or g.actor_at(*to) or to in g.system("structures").traps:
            return False
        if g.firm():
            return g.stops(a, f"{a.name.split(' of ')[0]} pushes, and you do not budge.")
        marks = dict(g.marks)
        pile(marks, to, (self.at(g)[to]["kept"], 1, 99))
        p.x, p.y = to
        if not g.fair(marks):
            p.x, p.y = me
            return False
        g.run, g.stepped = 0, False
        g.fx.append(dict(t="shove", what="you", at=[*me], way=[i, j], to=[*to]))
        g.log(f"{a.name} pushes you onto the corner. Step off it.")
        return True

    # ---------------------------------------------------------------- what it is worth, and saying so
    @staticmethod
    def _worth(g, c, kept) -> int:
        return step({c: (kept, 1, 99)}, g.wet(), g.law)[2].get(c, (0,))[0] if any(kept) else 0

    def _would(self, g, a, c, less=0) -> int:
        """What this one would feel a turn after it has been sent onto the corner now, if it stays. 0 if it must wait for your sake."""
        me = (g.player.x, g.player.y)
        left, wet, gone = step(g.marks, g.wet(), g.law)
        kept = self._pay(g, self.at(g)[c], c, gone, borne(g.marks, g.law))["kept"]
        if not any(kept):
            return 0
        pile(left, c, (kept, 1, 99))
        ahead, full = forecast(left, wet, g.law), {(o.x, o.y) for o in g.actors if o is not a} | {c}
        if not survivable(me, ahead, lambda t: g.level.walkable(*t) and t not in full):
            return 0
        with g.as_if([(a, c)]):
            return min(a.hp - less, g.takes(a, ahead[0].get(c, (0,))[0], wait=1))

    def strike(self, g):
        have, out = self.skirt(g) | {c for c, it in self.at(g).items() if any(t in g.marks for t in it["four"])}, []
        for k, d in WAYS.items() if have else ():
            a = g.actor_at(g.player.x + d[0], g.player.y + d[1])
            if a is None or not g.hostile(g.player, a) or not hasattr(a, "awake"):
                continue
            name, stays = a.name.split(" of ")[0], Ground._sits(g, a, 1)
            tail = lambda n: f"onto the corner: {n} next turn" + ("" if stays else " if it stays")
            for j, e in WAYS.items() if stays and not getattr(a, "dug", 0) else ():     # stand on it yourself, and take it along next turn
                c, on = g.lap((g.player.x + e[0], g.player.y + e[1])), None
                if c in have and gap(c, (a.x, a.y)) == 1 and g.haven(c):
                    on = c[0] * 2 - a.x, c[1] * 2 - a.y
                if on and g.level.walkable(*on) and g.actor_at(*on) is None and not (a.is_boss or getattr(a, "kind", "") == "warden" or getattr(a, "braced", False)) and (n := self._would(g, a, c)) > 0:
                    out.append([j, "move", j, f"Step onto the corner, then pull {name} onto it for {n}", False])
            if (w := g.heft(*d)) and w["kind"] == "along" and w["to"] in have and (n := self._would(g, a, w["to"])) > 0:
                out.append(["p " + k, "shove", k, f"Shove {name} " + tail(n), stays])
            hit = g.takes(a, g.might(), "blow")
            if (w := g.flies(a)) and not w["body"] and w["to"] in have and w["far"] and (n := self._would(g, a, w["to"], hit + w["hurt"])) > 0:
                out.append([k, "move", k, f"Strike {name}: it flies " + tail(n), stays])
        return out

    def show(self, g, known):
        return [[*c, [[*t] for t in it["four"]], [[*t] for t in it["paid"]], self._worth(g, c, it["kept"]), [e for e, p in enumerate(it["kept"]) if p]]
                for c, it in sorted(self.at(g).items()) if c in known] or None


TOYS = (Corners,)
