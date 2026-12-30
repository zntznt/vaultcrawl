"""Plated. Nothing hurts it through its plate. One element alone stays on the plate; a second one that does not undo it knocks the plate off,
over your head if there is room. Bare, it is a creature like any other. It goes to fetch its plate, and if you or a mark are in the way it goes
for you. It strikes in one element only, so what it lays itself never knocks it off, unless something else is on it already.
"""
from __future__ import annotations

from runtime.play import bfs_step
from web.figures import CLOCK
from web.heavy import Burden
from web.marks import ELEMENTS, FIRE, WATER, pair
from web.places import KIND

FAR = 3                               # how many squares the plate flies, if nothing stops it


def _toys():
    from web.toys import TOYS         # it is what loads this file
    return TOYS


class Plate(Burden):
    name, word = "plate", "Plated"
    rule = "Nothing hurts it through its plate: one element only stays on it, until a second that does not undo it knocks the plate off."
    sign = "A sheet of plate leans here, stained in one colour after another, and torn only where two of them cross."

    def arm(self, g, a):
        a.clad, a.bare, a.kinds = None, False, a.kinds[:1]     # `clad` is the element on its plate
        a.score = [(shape, a.kinds[0]) for shape, _ in a.score]
        a.atk = a.atk * 3 // 2                     # two elements on one square count double, and it has only the one
        self.at(g, a).clear()

    def fits(self, g, a, room):
        """Room for the plate to fly, and no water to stand in: on wet ground whatever it lays is two already."""
        return len(room) > 11 and (a.score[0][1] in (FIRE, WATER) or not room & g.wet())

    def place(self, g, a, room):
        """Whatever lay or stood in its room that is not of its own element went off on its plate long ago."""
        own = a.score[0][1]
        for c in [c for c, e in g.loads.items() if c in room and e != own]:
            for lying in (g.system("structures").crystals, g.system("decay").corpses, g.level.bodies):
                lying.pop(c, None)
        for c in [c for c, r in g.rigs.items() if KIND.get(r[0], own) != own and any((c[0] + i, c[1] + j) in room for i, j in CLOCK)]:
            del g.rigs[c]

    # ---------------------------------------------------------------- what is on it
    @staticmethod
    def join(worn, has) -> tuple:
        """This goes off on it, `has` in bits: (is the plate off, what is left on it)."""
        on = {e for e in range(6) if has >> e & 1 or e == worn}
        on = sorted(e for e in on if pair(e) not in on)
        return len(on) > 1, on[0] if len(on) == 1 else None

    def due(self, g, a, turns) -> tuple:
        """The same, after what goes off under it in the next `turns` turns, if it stays there."""
        off, worn, t = a.bare, a.clad, g.trade(a)
        for k, gone in enumerate(g.ahead()[:turns] if turns and not off else ()):
            n, has = gone.get((a.x, a.y), (0, 0))[:2]
            if n and not off and (not t or t.takes(g, a, n, "blast", k)):
                off, worn = self.join(worn, has)
        return off, worn

    def takes(self, g, a, n, how, wait):
        return n if a.allegiance != "monster" or getattr(a, "down", 0) or self.due(g, a, wait)[0] else 0

    def gains(self, g, a):
        return bool(a.bare)

    def blown(self, g, a, gone):
        """Shut wings, and whoever slips away, keep it off the plate as well. Where the plate lies, it takes what goes off there."""
        c, t = self.at(g, a).get("lies") if a.bare else (a.x, a.y), g.trade(a)
        n, has = gone.get(c, (0, 0))[:2]
        if n and not getattr(a, "down", 0) and (a.bare or not t or t.takes(g, a, n, "blast", 0)):
            self.at(g, a)["met"] = has

    def world(self, g, a):
        s, at = self.at(g, a), (a.x, a.y)
        n, struck = s.pop("met", None), g.struck_way and g.off((g.player.x, g.player.y), at) == g.struck_way and not a.bare
        if not a.awake:
            a.clad, a.bare = None, False
            s.pop("lies", None)
        elif n:
            off, a.clad = self.join(a.clad, n)
            if off and (c := s.get("lies") if a.bare else at):
                a.bare, s["lies"] = True, self.lands(g, c)
                g.fx.append(dict(t="plate", at=[*c], to=[*s["lies"]]))
        self.back(g, a) if not n else None
        if (n or struck) and a.awake and at in g._eyes:
            from web.toys.heavy import know
            know(g, a)

    # ---------------------------------------------------------------- off, and back on
    @staticmethod
    def lands(g, c) -> tuple:
        """The last free square it gets to, over everybody's heads: toward you, or if there is no room, whichever way is nearest to that."""
        way, best = g.off(c, (g.player.x, g.player.y)), c
        full = {(g.player.x, g.player.y), *((o.x, o.y) for o in g.actors), *g.steps, *g._gates, *g._town_tiles, *(t for toy in _toys() for t in toy.solid(g))}
        for i, j in sorted(CLOCK, key=lambda d: (-(d[0] * way[0] + d[1] * way[1]) / (d[0] * d[0] + d[1] * d[1]) ** .5, d)):
            at = c
            for _ in range(FAR):
                at = g.lap((at[0] + i, at[1] + j))
                if not g.level.walkable(*at):
                    break
                best = best if at in full else at
            if best != c:
                break
        return best

    def leads(self, g, a):
        c, at = self.at(g, a).get("lies"), (a.x, a.y)
        if not a.bare or not c or any(getattr(a, k, 0) for k in ("copying", "rest", "lull", "let")):
            return False
        full = {(g.player.x, g.player.y), *g.marks, *g._town_tiles, *((o.x, o.y) for o in g.actors if o is not a)}
        d = None if c in full else bfs_step(g.level, at, c, full)
        if not d or (to := (at[0] + d[0], at[1] + d[1])) in full:
            return False                           # you are in the way, or marks are: then it is you it goes for
        if d != (0, 0):
            a.x, a.y = g.glide(to, d, a)
            a._acted_turn = g.turn
        self.back(g, a)
        return True

    def back(self, g, a):
        """It stands where its plate lies, however it got there: then it has it on."""
        if a.bare and self.at(g, a).get("lies") == (a.x, a.y):
            a.bare = False
            self.at(g, a).pop("lies")
            g.fx.append(dict(t="plated", at=[a.x, a.y]))

    # ---------------------------------------------------------------- what the page is told
    def _soon(self, g, a) -> bool:
        """Does it come off this turn, as far as you can tell?"""
        from web.relight import BODY
        return bool(self.due(g, a, 1)[0]) and all(BODY.whole(g, (a.x, a.y)))

    def says(self, g, a):
        if a.bare:
            lies = self.at(g, a).get("lies")
            return "Its plate is off, and everything hurts it" + (f": the plate lies {max(map(abs, g.off((a.x, a.y), lies)))} squares from it." if lies else ".")
        return f"On the plate now: {'nothing' if a.clad is None else ELEMENTS[a.clad]}." + (" What goes off under it this turn knocks it off." if self._soon(g, a) else "")

    def shows(self, g, a):
        lies = self.at(g, a).get("lies")
        return dict(worn=a.clad, bare=a.bare, lies=[*lies] if lies else None, off=not a.bare and self._soon(g, a))
