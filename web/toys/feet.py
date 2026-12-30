"""An attack ends in a step, and its last shape says which.

    a line (lance, tread, beam, piston, jab)    it runs two squares down it, the way it was aimed
    a wall across                               it is thrown one square back
    a leap                                      it lands where you stood (as it always has: `_spent` in web/relight.py)
    anything else                               it stays

The way is settled when the last shape is laid, and goes with the creature if you move it. What it meets on the way decides the rest,
exactly as when a run of yours sends it flying (`Relit._send`): a wall, somebody, a machine, something loaded. You only stop it, and it
never comes to rest on a square it has marked itself, nor on lit ground. After that it stands open for as many turns as it now is squares away.
A paw on the floor shows where, for the whole turn in which you can still do something about it. There is none for whoever something loaded
is about to carry off or stop, and only the mark of the crash for whoever runs into something that will.
"""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

from web.figures import LEAPS
from web.marks import ICE, beside, step
from web.toys import Toy
from web.toys.shy import toy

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
            if not w["far"] and w["stop"] in ("", "wall") and w["at"] != (g.player.x, g.player.y):      # with no way to go it hurts nobody: back against a wall it just stands there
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
                a.short = w["stop"] == "wall" and w["at"] == (g.player.x, g.player.y)      # it has run into you, and you stood
                g._send((a.x, a.y), w["way"], w["n"])
            elif w:
                g.fx.append(dict(t="ran", b=tag(a), at=[a.x, a.y], to=[*w["to"]]))
                g.passes((a.x, a.y), w["to"])
                a.x, a.y = w["to"]

    def over(self, g, a):
        """Whoever has run into you stands open as long as whoever else has tried to move you, and could not."""
        from web.relight import SHORT
        if getattr(a, "short", False):
            a.open, a.short = max(a.open, SHORT), False

    # ---------------------------------------------------------------- what is coming
    @contextmanager
    def _after(self, g, you):
        """The world as it is when they step, if you end this turn on `you`: the marks have gone off, with what that does to ice, bodies and crystals, and
        nobody has moved. `hit` {who: (where it stood, damage, elements)}, the life each has `lost`, who is `held` for a turn, and who is `stray`:
        something loaded has carried it off or stopped it, so nobody is told where it will step. All of it is put back at the end."""
        lies = [g.level.__dict__.setdefault("bodies", {}), g.system("decay").corpses, g.system("structures").crystals]
        was, had, loads = (g.marks, g.damp, g.actors, g.signed, getattr(g.level, "ice", {})), [dict(d) for d in lies], g.loads      # what falls now is not set off by what felled it
        left, wet, now = step(g.marks, g.wet(), g.law)
        due, firm = lambda c: now.get(c, (0,))[0], you == (g.player.x, g.player.y) and g.firm()      # who cannot be moved may well stay
        hit = {id(a): ((a.x, a.y), *now.get((a.x, a.y), (0, 0))[:2]) for a in g.actors}
        lost = {id(a): g.feels(a, due((a.x, a.y))) if due((a.x, a.y)) else 0 for a in g.actors}
        then = SimpleNamespace(hit=hit, lost=lost, held={k for k, (_, n, has) in hit.items() if n and has >> ICE & 1}, stray=set())
        with g.as_if([(a, (a.x, a.y)) for a in g.actors], NOWHERE if due(you) and not firm else you):      # a square that goes off: nobody plans on your staying there
            try:
                g.marks, g.damp, g.signed, g.level.ice = left, wet, {c: a for c, a in g.signed.items() if c in left}, wet.ice
                self._felled(g, then)
                seeds = [self._bursts(g, c, then) for c in loads if c in g.loads and any(map(due, (c, *beside(c))))]
                for laid in seeds:                    # and what they lay is on the ground before anybody steps
                    g.marks = g._fit(g.marks, wet, (g.player.x, g.player.y), g._seeds(laid)) or g.marks
                # another rule may set off what has just fallen (`rests`, where toys have it): that is still to come, and nobody knows whom it will carry off
                if any(t.rests(g, c, e, c) for c, e in g.loads.items() if loads.get(c) != e for t in _toys() if hasattr(t, "rests")):
                    then.stray |= {id(a) for a in g.actors}
                yield then
            finally:
                g.marks, g.damp, g.actors, g.signed, g.level.ice = was
                for d, old in zip(lies, had):
                    d.clear()
                    d.update(old)

    @staticmethod
    def _felled(g, then):
        """Whoever has lost all it had is gone, and whoever only held on to it. What is left of it lies there, loaded."""
        gone = [a for a in g.actors if then.lost[id(a)] >= a.hp and a.allegiance == "monster" and not (getattr(g.trade(a), "name", "") == "revenant" and not a.rose)]
        g.actors = [a for a in g.actors if not any(o is a or o is getattr(a, "lord", None) for o in gone)]
        for a in gone:
            g.system("decay").corpses[a.x, a.y] = 1
            if (a.x, a.y) not in g.system("structures").crystals:
                g.level.bodies[a.x, a.y] = a.score[0][1] if hasattr(a, "score") else 0

    @staticmethod
    def _bursts(g, c, then) -> list:
        """What lies here goes off, in the world of `_after`: `Relit._let_go`, as far as it moves or holds anybody. What it lays."""
        w = g.goes(c, g.loads[c], c, ride=False)
        for t in (c, *(t for t, _ in w["lit"])):
            for d in (g.level.bodies, g.system("decay").corpses, g.system("structures").crystals):
                d.pop(t, None)
        then.held |= w["froze"]
        then.stray |= w["froze"] | {id(a) for a in g.actors if w["stand"][id(a)] != (a.x, a.y)}
        for a in g.actors:
            a.x, a.y = w["stand"][id(a)]
        return w["seeds"]

    def coming(self, g, me=None) -> list:
        """Every step that is settled, if you end this turn on `me`: `_goes`, who, in how many turns, and if it is `sure` to rest there: what it runs into may carry it off."""
        if not any(getattr(a, "foot", None) and a.wind for a in g.actors):
            return []
        ally, whose, out, lies = getattr(g, "ally", None), g.signed, [], {*g.loads}
        with self._after(g, me or (g.player.x, g.player.y)) as then:
            you, fresh = (g.player.x, g.player.y), {*g.loads} - lies
            turns = {id(a): (1 if self._last(g, a) else a.commit) + (getattr(a, "_staggered", 0) or (id(a) in then.held)) for a in g.actors if getattr(a, "foot", None) and a.wind}
            for a in sorted((a for a in g.actors if id(a) in turns), key=lambda a: (turns[id(a)] > 1, a.blow in LEAPS)):      # leaps come after steps
                was, n, _ = then.hit[id(a)]
                if a not in g.actors or then.lost[id(a)] >= a.hp or n and ally and whose.get(was) is ally:
                    continue                          # felled, or caught by your ally, it goes nowhere
                if a.blow in LEAPS:
                    t = a.goal
                    ok = t not in (you, (a.x, a.y)) and t not in g.marks and g.level.walkable(*t) and t not in g._town_tiles and g.actor_at(*t) is None
                    w = dict(to=t, at=t, far=1, stop="", way=(0, 0)) if ok else None
                else:
                    w = self._goes(g, a, a.foot, you)
                if not w:
                    continue
                w.update(who=a, was=was, turns=turns[id(a)], hurt=g._crash(w["stop"]))
                if id(a) not in then.stray:
                    out.append(w)
                if w["turns"] > 1:                    # by then the others will have moved
                    continue
                a.x, a.y = w["to"]
                if w["stop"] == "load":
                    self._bursts(g, w["at"], then)
                for o in (a, w.get("other")) if w["hurt"] else ():
                    if o:
                        then.lost[id(o)] += g.feels(o, w["hurt"], wait=1)
                if w["hurt"]:
                    self._felled(g, then)
            off = self._shies(g, then)
        out = [w for w in out if w["turns"] < 2 or id(w["who"]) not in off]
        for w in out:
            w["sure"] = id(w["who"]) not in then.stray
        # where two or more are about to fall, nothing is said of whoever would trip over one of them: they may set each other off first
        return [w for w in out if (w["sure"] or w["stop"]) and not (len(fresh) > 1 and w["stop"] == "load" and w["at"] in fresh)]

    @staticmethod
    def _shies(g, then) -> set:
        """Who will let go of its attack as this turn ends (web/toys/shy.py): no step comes of that one."""
        return {id(w["who"]) for w in toy("shy").after(g, g.marks, g.damp, then.held | then.stray)[0]}

    def led(self, g, me) -> list:
        """Whose last shape is still to come: where it would step if you ended this turn on `me` and it aimed there. The turn in which you steer it."""
        who = [a for a in g.actors if getattr(a, "wind", None) and getattr(a, "foot", None) is None and a.commit == 2 and len(a.score) > 1 and not self._still(a)
               and not getattr(a, "tying", False) and not getattr(a, "_staggered", 0) and g.hostile(g.player, a)]
        out = []
        if not who:
            return out
        with self._after(g, me) as then:
            left, off = g.marks, self._shies(g, then)
            for a in who:
                if a not in g.actors or id(a) in off or id(a) in then.stray | then.held or not any(c in left for c in a.wind) or not g.sense.sure(g, a):
                    continue
                marks, way = g._inked(a, a.score[-1], 1), self._way(g, a, a.score[-1][0], g.prey(a))
                if not marks or not g.fair(marks):
                    continue
                g.marks = marks
                with self._after(g, NOWHERE) as last:
                    if a in g.actors and id(a) not in last.stray | last.held and (w := self._goes(g, a, way, NOWHERE)):
                        out.append(dict(w, who=a, turns=2, hurt=g._crash(w["stop"]), sure=True))
                g.marks = left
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
        from web.relight import BODY, tag
        out = [dict(b=tag(w["who"]), at=[*w["was"]], to=[*w["to"]], into=[*w["at"]], stop=w["stop"], turns=w["turns"], way=[*w["way"]], sure=w["sure"], line=w["who"].blow in LINE, foe=w["who"].allegiance == "monster")
               for w in self.coming(g) if w["was"] in known and w["to"] in known and BODY.whole(g, w["was"])[0] and BODY.whole(g, w["to"])[0]]
        return out or None


def _toys():
    from web.toys import TOYS as every                # it is what loads this file
    return every


TOYS = (Feet,)
