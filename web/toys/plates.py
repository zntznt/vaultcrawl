"""A plate feels any weight. In one dark room of three, at most, a square of the floor is a folded card with a colour in it. Whatever comes to rest on it or slides
over it presses it: a creature that walks, runs, is shoved, struck or washed over it, a body, a crystal thrown onto it, a beast, whoever lives here, one of yours, you.

Pressed, it unfolds: its colour is marked on its square and on the four beside it, and goes off with the turn after next. Marks like any others, laid only if you
keep a way out; if you have none it stays down until you do. Then it is gone. So it hurts nobody who goes on walking. It hurts whoever has to stay where he is.

It never lies by a bed, a door or a machine, nor in the room of one with a burden (web/heavy/), who had it cleared or would be beaten by it, nor on the ground of a puzzle.
The engine's own plates (runtime/structures.py), with their spikes and gas, which none of this knew about, are taken up.
"""
from __future__ import annotations

from web.marks import ELEMENTS, add, beside, forecast, step
from web.toys import Toy
from web.toys.shy import toy

FUSE = 2                              # turns until it goes off
FAR = 2                               # squares from where anybody sleeps
WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}


class Plates(Toy):
    name = "plates"

    def lie(self, g) -> dict:
        """{square: colour}"""
        return {c: e for c, e in self.at(g).items() if isinstance(c, tuple)}

    def place(self, g, rooms):
        from web.toys.heavy import burden
        have, rng = self.at(g), self.rng(g)
        have.clear()
        g.system("structures").traps.clear()
        them = [a for a in g.actors if a.allegiance == "monster"]
        beds, busy = [getattr(a, "_home", None) or (a.x, a.y) for a in them], g._busy() | {*g.steps}
        near = lambda a, b: max(map(abs, g.off(a, b)))
        for n in rng.sample(sorted(rooms, key=str), len(rooms) // 3):
            keeper = g.holders.get(n)
            free = [c for c in sorted(rooms[n]) if c not in busy and all(g.level.walkable(*t) and t not in g.steps and t not in g._gates for t in beside(c)) and all(near(c, b) > FAR for b in beds)]
            if free and not burden(keeper):
                have[rng.choice(free)] = rng.choice([e for e in range(6) if e != getattr(keeper, "home", None)])

    # ---------------------------------------------------------------- what presses it
    @staticmethod
    def path(g, c, to) -> list:
        """The squares from here to there, both of them too."""
        from web.relight import FOLDS
        for m, (_, way, o) in sorted(FOLDS.open(g).items()):
            if FOLDS.by(g, c, way, to) == m:       # it went through a fold: up to the one mouth, and on from the other
                return Plates.path(g, c, m) + Plates.path(g, o, to)
        i, j = g.off(c, to)
        n = max(abs(i), abs(j), 1)
        return [g.lap((c[0] + round(i * k / n), c[1] + round(j * k / n))) for k in range(n + 1)]

    def passed(self, g, c, to):
        have = self.lie(g)
        self.at(g).setdefault("down", []).extend(t for t in self.path(g, c, to) if t in have) if have else None

    def pressed(self, g, tiles) -> dict:
        """The marks as they are once the plates on these squares have unfolded, and those that are down already."""
        have, marks, me = self.lie(g), g.marks, (g.player.x, g.player.y)
        for c in sorted({*tiles, *self.at(g).get("down", ())} & have.keys()):
            marks = self._unfold(g, marks, c, have[c], me) or marks
        return marks

    @staticmethod
    def _unfold(g, marks, c, e, me):
        def lay(m):
            for t in (c, *beside(c)):
                if g.level.walkable(*t):
                    add(m, t, e, g.force(), FUSE)
        new = dict(marks)
        lay(new)
        return new if g.fair(new) else g._fit(marks, g.wet(), me, lay)

    def turn(self, g):
        """Asked twice a turn, before the creatures move and after."""
        at = self.at(g)
        for c in self.lie(g).keys() & g._town_tiles:      # its room is lit, and the floor there is safe
            del at[c]
        if not (have := self.lie(g)):
            return
        me, folk = (g.player.x, g.player.y), {tuple(f["at"]) for f in g.level.toys.get("life", {}).get("folk") or ()}
        down = {*at.pop("down", ()), *(c for c in have if c == me or c in folk or g.actor_at(*c))} & have.keys()
        for c in sorted(down):
            new = self._unfold(g, g.marks, c, have[c], me)
            if new is None:                        # it stays down, and unfolds when you have a way out
                at.setdefault("down", []).append(c)
                continue
            tiles = [t for t in new if new[t] != g.marks.get(t)]
            g.marks = new
            del at[c]
            g.fx += [dict(t="click", at=[*c], what=have[c]), dict(t="lay", a=0, what=have[c], tiles=[[*t, 0] for t in tiles])]

    settled = turn

    def skirt(self, g):
        return self.lie(g)

    # ---------------------------------------------------------------- saying so
    def word(self, g, c, to) -> str:
        """What the page adds to words that send something from here to there."""
        have = self.lie(g)
        at = next((t for t in self.path(g, c, to) if t in have), None) if have else None
        if at is None:
            return ""
        shut = self._unfold(g, step(g.marks, g.wet(), g.law)[0], at, have[at], (g.player.x, g.player.y)) is None
        return ", over the plate, which waits until you have a way out" if shut else f", over the plate: {ELEMENTS[have[at]]} there in {FUSE} turns"

    def rests(self, g, c, element, own=None):
        return self.word(g, own or c, c)

    def strike(self, g):
        """The best use of one from here: a shove over it, or a step onto it."""
        have, me, best = self.lie(g), (g.player.x, g.player.y), None
        if not any(max(map(abs, g.off(me, c))) < 8 for c in have):
            return []
        foes = [a for a in g.actors if g.hostile(g.player, a) and getattr(a, "awake", False) and hasattr(a, "open")]
        left, wet, _ = step(g.marks, g.wet(), g.law)
        for k, d in WAYS.items():
            c, does = g.lap((me[0] + d[0], me[1] + d[1])), []
            if c in have and g.haven(c):
                does.append(([k, "move", k], "Step onto the plate", [c], None, c))
            if (w := g.heft(*d)) and w["kind"] in ("along", "body") and (on := [t for t in self.path(g, c, w["to"]) if t in have]):
                foe = w["foe"] if w["kind"] == "along" else None
                does.append((["p " + k, "shove", k], f"Shove {foe.name.split(' of ')[0] if foe else 'the ' + g.lying(c)} over the plate", on, (foe, w["to"]) if foe else None, me))
            for do, words, on, moved, you in does:
                was = g.marks, g.damp
                with g.as_if([moved] if moved else [], you):
                    try:
                        g.marks, g.damp = left, wet
                        then, had = (forecast(m, wet, g.law)[FUSE - 1:FUSE] or [{}] for m in (self.pressed(g, on), left))
                    finally:
                        g.marks, g.damp = was
                    hits = [(toy("ground")._sits(g, a, FUSE), n, -i, a) for i, a in enumerate(foes)
                            if (n := g.feels(a, then[0].get((a.x, a.y), (0,))[0], wait=FUSE)) > g.feels(a, had[0].get((a.x, a.y), (0,))[0], wait=FUSE)]
                if hits and (best is None or max(hits)[:2] > best[0]):
                    sits, n, _, a = max(hits, key=lambda h: h[:3])
                    best = (sits, n), [*do, f"{words}: {n} under {a.name.split(' of ')[0]} in {FUSE} turns" + ("" if sits else " if it stays"), sits]
        return [best[1]] if best else []

    def show(self, g, known):
        """[x, y, colour, is it down and waiting, how much it lays on each square]"""
        return [[*c, ELEMENTS[e], c in self.at(g).get("down", ()), g.force()] for c, e in sorted(self.lie(g).items()) if c in known] or None


TOYS = (Plates,)
