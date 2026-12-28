"""An attack ends in a step, and its last shape says which.

    a line (lance, tread, beam, piston, jab)    it runs two squares down it, the way it was aimed
    a wall across                               it is thrown one square back
    a leap                                      it lands where you stood (as it always has: `_spent` in web/relight.py)
    anything else                               it stays

The way is settled when the last shape is laid, and goes with the creature if you move it. What it meets on the way decides the rest,
exactly as when a run of yours sends it flying (`Relit._send`): a wall, somebody, a machine, something loaded. You only stop it, and it
never comes to rest on a square it has marked itself, nor on lit ground. After that it stands open for as many turns as it now is squares away.
A foot on the floor shows where, for the whole turn in which you can still do something about it.
"""
from __future__ import annotations

from web.figures import LEAPS
from web.marks import ICE, step
from web.toys import Toy

LINE, ACROSS = {"lance", "tread", "beam", "piston", "jab"}, {"wall"}
NOWHERE = (-99, -99)                                  # where you are when you do not count
WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}
sign = lambda n: (n > 0) - (n < 0)
short = lambda a: a.name.split(" of ")[0]


class Feet(Toy):
    name = "feet"

    # ---------------------------------------------------------------- which way
    @staticmethod
    def _way(g, a, shape, goal) -> tuple:
        """(which way, how many squares) this shape sends it off, aimed at that square."""
        i, j = g.off((a.x, a.y), goal)
        if shape in ACROSS or shape == "tread":       # these two go by the longer side, as their figures do
            i, j = (i, 0) if abs(i) >= abs(j) else (0, j)
        i, j = sign(i), sign(j)
        return ((-i, -j), 1) if shape in ACROSS else ((i, j), 2 * (shape in LINE and (i, j) != (0, 0)))

    @staticmethod
    def _still(a) -> bool:
        """The Echo is left out: it goes where you went, that is promised already, and it cannot do both."""
        return hasattr(a, "copying")

    def settled(self, g):
        """Once the last shape of an attack is on the ground, the step after it is settled."""
        for a in g.actors:
            if not getattr(a, "wind", None):
                a.foot = None
            elif getattr(a, "foot", None) is None and not self._still(a) and (a.commit < 2 or len(a.score) < 2):
                a.foot = self._way(g, a, a.blow, a.goal)

    @staticmethod
    def _goes(g, a, foot, you=None) -> dict | None:
        """Where it ends up from where it stands: `Relit.flight`, or None if it stays. It does if it would shut you in, from the square `you` are on."""
        for n in range(foot[1], 0, -1):
            w = g.flight((a.x, a.y), foot[0], n)
            to = w["to"]
            if to in g.marks and g.signed.get(to) is a or to in g._town_tiles and a.allegiance == "monster":
                continue                              # it would stand on a mark of its own, or on lit ground: a square less, then
            if not w["far"] and w["stop"] in ("", "wall"):      # with no way to go it hurts nobody: back against a wall it just stands there
                return None
            if you != NOWHERE and g.fair():
                with g.as_if([(a, to)]):
                    if not g.fair():
                        return None
            return dict(w, way=foot[0], n=n)
        return None

    @staticmethod
    def _last(g, a) -> bool:
        """Is its attack over with this turn's marks?"""
        return a.commit < 2 or not any(c in g.marks for c in a.wind)

    def turn(self, g):
        """The marks have gone off and nobody has moved yet: now they step, one after the other. Then it stands open for as long as it takes you to reach it."""
        from web.relight import tag
        for a in list(g.actors):
            if a not in g.actors or not getattr(a, "foot", None) or not a.wind or getattr(a, "_staggered", 0) > 0 or not self._last(g, a):
                continue
            w, a.foot = self._goes(g, a, a.foot), ()        # once to an attack
            if w and w["stop"]:
                g._send((a.x, a.y), w["way"], w["n"])
            elif w:
                g.fx.append(dict(t="ran", b=tag(a), at=[a.x, a.y], to=[*w["to"]]))
                a.x, a.y = w["to"]

    # ---------------------------------------------------------------- what is coming
    def coming(self, g, me=None) -> list:
        """Every step that is settled, if you end this turn on `me`: `_goes`, who, and in how many turns."""
        if not any(getattr(a, "foot", None) and a.wind for a in g.actors):
            return []
        bodies, rot, ally, out = g.level.__dict__.setdefault("bodies", {}), g.system("decay").corpses, getattr(g, "ally", None), []
        was = g.marks, g.damp, g.actors, dict(bodies), dict(rot)
        left, wet, now = step(g.marks, g.wet(), g.law)
        you = me or (g.player.x, g.player.y)
        you = NOWHERE if now.get(you, (0,))[0] else you       # that square goes off: nobody plans on your staying there
        lost = {id(a): g.feels(a, now[a.x, a.y][0]) if now.get((a.x, a.y), (0,))[0] else 0 for a in g.actors}      # the life each has lost by then
        gone = [a for a in g.actors if lost[id(a)] >= a.hp and a.allegiance == "monster" and not (getattr(g.trade(a), "name", "") == "revenant" and not a.rose)]
        with g.as_if([(a, (a.x, a.y)) for a in g.actors], you):      # it puts everybody back
            g.marks, g.damp, g.actors = left, wet, [a for a in g.actors if not any(a is o for o in gone)]
            for a in gone:                            # what is left of it lies there, loaded
                bodies[a.x, a.y], rot[a.x, a.y] = a.score[0][1] if hasattr(a, "score") else 0, 1
            try:
                for a in g.actors:
                    n, has, *_ = now.get((a.x, a.y), (0, 0))
                    if not getattr(a, "foot", None) or not a.wind or lost[id(a)] >= a.hp or n and ally and g.signed.get((a.x, a.y)) is ally:
                        continue                      # felled, or caught by your ally, it goes nowhere
                    turns = (1 if self._last(g, a) else a.commit) + (getattr(a, "_staggered", 0) or int(bool(n and has >> ICE & 1)))
                    if a.blow in LEAPS:
                        t = a.goal
                        ok = t not in (you, (a.x, a.y)) and t not in left and g.level.walkable(*t) and t not in g._town_tiles and g.actor_at(*t) is None
                        w = dict(to=t, at=t, far=1, stop="", way=(0, 0)) if ok else None
                    else:
                        w = self._goes(g, a, a.foot, you)
                    if w:
                        out.append(dict(w, who=a, was=(a.x, a.y), turns=turns, hurt=g._crash(w["stop"])))
                        a.x, a.y = w["to"]
                        for o in (a, w.get("other")) if out[-1]["hurt"] else ():
                            if o:
                                lost[id(o)] += g.feels(o, out[-1]["hurt"], wait=1)
            finally:
                g.marks, g.damp, g.actors = was[:3]
                for d, had in ((bodies, was[3]), (rot, was[4])):
                    d.clear()
                    d.update(had)
        return out

    def led(self, g, me) -> list:
        """Whose last shape is still to come: where it would step if you ended this turn on `me` and it aimed there. The turn in which you steer it."""
        who = [a for a in g.actors if getattr(a, "wind", None) and getattr(a, "foot", None) is None and a.commit == 2 and len(a.score) > 1 and not self._still(a)
               and not getattr(a, "tying", False) and not getattr(a, "_staggered", 0) and g.hostile(g.player, a)]
        if not who:
            return []
        (left, wet, _), was, out = step(g.marks, g.wet(), g.law), (g.marks, g.damp), []
        with g.as_if([], me):
            try:
                for a in who:
                    g.marks, g.damp = left, wet
                    marks = g._inked(a, a.score[-1], 1) if any(c in left for c in a.wind) else None
                    if marks and g.fair(marks):
                        g.marks, g.damp, _ = step(marks, wet, g.law)
                        if w := self._goes(g, a, self._way(g, a, a.score[-1][0], g.prey(a)), NOWHERE):
                            out.append(dict(w, who=a, turns=2, hurt=g._crash(w["stop"])))
            finally:
                g.marks, g.damp = was
        return out

    @staticmethod
    def harm(g, w, due=0) -> int:
        """What such a step costs them, less what it costs yours."""
        a, o = w["who"], w.get("other")
        return g.feels(a, w["hurt"] + due, wait=1) + g.force() * (w["stop"] in ("load", "rig")) + (g.feels(o, w["hurt"], wait=1) * (1 if g.hostile(g.player, o) else -2) if o else 0)

    def strike(self, g):
        """Where to step, so that it ends beside you or runs into something: with the foot there already, or in the turn before, when it has yet to aim."""
        from web.relight import gap
        me, best = (g.player.x, g.player.y), None
        if not any(getattr(a, "wind", None) and getattr(a, "foot", None) != () for a in g.actors):
            return []
        walk, shut, then, flee = g.level.walkable, {c for t in _toys() for c in (*t.solid(g), *t.slick(g))}, (g.ahead()[1:2] or [{}])[0], not g.haven(me)
        for k, (i, j) in WAYS.items():
            c = g.lap((me[0] + i, me[1] + j))
            if not g.haven(c) or c in g.rigs or c in shut or c in g.steps or c in g._gates or i and j and not (walk(me[0] + i, me[1]) or walk(me[0], me[1] + j)):
                continue
            for w in (*(self.coming(g, c) if flee else ()), *self.led(g, c)):
                a, soon = w["who"], w["turns"] > 1
                due = 0 if soon else then.get(w["to"], (0,))[0]
                harm = self.harm(g, w, due)
                if a.blow in LEAPS or not g.hostile(g.player, a) or harm < 0 or (soon or gap(w["to"], c) > 1) and not harm:
                    continue
                if best is None or (not soon, harm, not i or not j) > best[0]:
                    met = {"who": lambda: f"into {short(w['other'])}: {w['hurt']} to each", "wall": lambda: f"into the wall: {g.feels(a, w['hurt'], wait=1)}, and it loses a turn",
                           "rig": lambda: "into the machine", "load": lambda: "into what lies there: it goes off"}.get(w["stop"], str)()
                    best = (not soon, harm, not i or not j), [k, "move", k, f"From there you could lead {short(a)} {met}" if soon else
                                                              f"Step clear: {short(a)} " + (f"runs {met}" if met else "comes to rest beside you" + (f", on the {due}" if due else "")), not soon]
        return [best[1]] if best else []

    def show(self, g, known):
        from web.relight import tag
        out = [dict(b=tag(w["who"]), at=[*w["was"]], to=[*w["to"]], into=[*w["at"]], stop=w["stop"], turns=w["turns"], way=[*w["way"]], line=w["who"].blow in LINE, foe=w["who"].allegiance == "monster")
               for w in self.coming(g) if w["was"] in known and w["to"] in known]
        return out or None


def _toys():
    from web.toys import TOYS as every                # it is what loads this file
    return every


TOYS = (Feet,)
