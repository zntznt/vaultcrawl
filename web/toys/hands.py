"""Each creature holds three colours and uses each once before they come back.

An attack takes as many as it has shapes, in the order of its hand. When they are gone it takes all three again: what it had left to
the last comes first the next time, so the end of its hand is not the same twice running. It wakes with two of them. If the last one
would do nothing where you stand when it comes to it, it is stuck: that colour does not get to you, alone or on top of the others. It
goes off under the creature itself, a turn later, and it stands open a turn longer than it would. Nobody wrote down what undoes a colour. It is laid under you by the arithmetic of
`web/marks.py`, with whatever is there already, with anything loaded beside you and with what you hold, and looked at. So water, a crystal, a body,
somebody else's marks, a sigil and a square that is closed to it all count. Whatever undid it is used up.
"""
from __future__ import annotations

from web.marks import ELEMENTS, add, forecast, step
from web.toys import Toy

HAND = 3
WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}


class Hands(Toy):
    name = "hands"

    # ---------------------------------------------------------------- the hand itself
    @staticmethod
    def plays(a) -> bool:
        """The loose lines have none: one blow fells them, so there is nothing to plan."""
        return len(getattr(a, "kinds", ())) == HAND and not getattr(a, "small", False)

    @staticmethod
    def left(a) -> list:
        """What it still holds, the next first. Whoever has been given other attacks since has just woken, or as good as."""
        return a.hand if getattr(a, "dealt", None) == a.score else a.kinds[:max(HAND - 1, len(a.score))]

    def _spend(self, a, n=1):
        """It has used the first `n`. One that lays the whole hand at once has it back at once."""
        shapes, left = a.shapes if getattr(a, "dealt", None) == a.score else [w for w, _ in a.score], self.left(a)
        if len(shapes) >= HAND:
            return
        if not left[n:]:
            a.kinds = [left[-1], *(e for e in a.kinds if e != left[-1])]
        a.shapes, a.hand = shapes, left[n:] or a.kinds
        a.score = [*zip(shapes, a.hand)]
        a.dealt = [*a.score]

    def ends(self, a) -> bool:
        """Does it come to the last of its hand as soon as you have moved: on top of what it has laid, or as an attack of its own?"""
        if not self.plays(a) or not getattr(a, "awake", False) or any(getattr(a, k, 0) for k in ("_staggered", "rest", "lull", "down")):
            return False
        n = len(self.left(a))
        return n == len(a.score) > 1 and a.commit == 2 and not getattr(a, "tying", False) if a.wind else n == 1 and a.open < 1

    # ---------------------------------------------------------------- and its end
    def undone(self, g, a, at, soon=False) -> tuple:
        """What would undo its last colour for whoever stands there, and where that lies: "closed", "ground", "beside", "held", or nothing.
        `soon` asks before the turn is over: what goes off in it will not be there any more, nor what it sets off."""
        e, wet, marks, gone = self.left(a)[-1], g.wet(), g.marks, {}
        if soon:
            marks, wet, gone = step(marks, wet, g.law)
        if any(at in t.closes(g, e) for t in self._toys()):
            return "closed", at
        lies = {c: m for c, m in marks.items() if g.signed.get(c) is not a}       # its own do not count: it would trip over itself

        def does(*what):
            there = dict(lies)
            for k in what:
                add(there, at, k, HAND * 2, 1)
            return sum(due.get(at, (0,))[0] for due in forecast(there, wet, g.law))
        was, help = does(), [("beside", c, k) for c, k in sorted(g.loads.items()) if max(map(abs, g.off(at, c))) < 2 and not any(max(map(abs, g.off(c, t))) < 2 for t in gone)]
        if g.held is not None and a.allegiance == "monster" and at == (g.player.x, g.player.y):
            help.append(("held", at, g.held))
        return ("ground", at) if does(e) <= was else next(((why, c) for why, c, k in help if does(e, k) <= was), ())

    @staticmethod
    def _toys():
        from web.toys import TOYS
        return TOYS

    def _stuck(self, g, a, soon=False) -> tuple:
        """Does it come to its last now, near enough to use it, and is that nothing there?"""
        at = g.prey(a)
        return self.undone(g, a, at, soon) if self.ends(a) and (a.wind or at in g._drawn(a, a.score[0][0])) else ()

    def _pay(self, g, a, why):
        """What undid it is used up, unless it is part of your way out of something else, and it is left with the colour in it."""
        (why, at), was = why, g.fair()
        if why == "held" and was:
            g.held = None
        elif why == "beside" and was:
            for lies in (g.system("structures").crystals, g.system("decay").corpses, getattr(g.level, "bodies", {})):
                lies.pop(at, None)
        elif why == "ground" and at in g.wet():
            fire, pools = g.system("reactions"), getattr(g.level, "pools", set())
            wet, pool = "wet" in fire.props.get(at, ()), at in pools
            fire.clear_prop(*at, "wet")
            pools.discard(at)
            if was and not g.fair():
                if wet:
                    fire.add_prop(*at, "wet")
                if pool:
                    pools.add(at)
        from web.relight import tag
        c, e, marks = (a.x, a.y), self.left(a)[-1], dict(g.marks)
        add(marks, c, e, max(2, a.atk), 1)         # nobody's mark: it may meet whatever else lies there
        if g.fair(marks):
            g.marks = marks
            g.fx.append(dict(t="lay", a=tag(a), what=e, tiles=[[*c, 0]]))
        g.fx.append(dict(t="stuck", b=tag(a), at=[a.x, a.y], what=ELEMENTS[e], to=list(at), why=why))
        g.log(f"{a.name.split(' of ')[0]} cannot use its {ELEMENTS[e]} there. It is stuck with it.")

    @staticmethod
    def _opens(g, a):
        """As long as it takes you to reach it, and two blows then."""
        a.open = max(a.open, min(5, max(map(abs, g.off((a.x, a.y), (g.player.x, g.player.y))))) + 1)

    def leads(self, g, a) -> bool:
        if a.allegiance != "monster" or not (why := self._stuck(g, a)):
            return False
        self._pay(g, a, why)
        self._spend(a)
        self._opens(g, a)
        return True

    def turn(self, g):
        """Whoever is about to lay the last of its hand on top of the others."""
        for a in g.actors:
            if a.allegiance == "monster" and getattr(a, "wind", None) and (why := self._stuck(g, a)):
                self._pay(g, a, why)
                a.tying = a.choked = True          # nothing more is laid in this attack

    def settled(self, g):
        for a in g.actors:
            if not self.plays(a):
                continue
            tiles, laid = getattr(a, "laid", (0, 0))
            if a.wind:                             # one more of them is down, if there was room for it. A knot is no part of its hand
                a.laid = len(a.wind), laid + (len(a.wind) > tiles and not getattr(a, "tying", False))
            elif tiles:
                a.laid = 0, 0
                if laid:
                    self._spend(a, laid + getattr(a, "choked", False))
                if getattr(a, "choked", False):
                    a.choked = False
                    if a.awake:
                        self._opens(g, a)
            elif a.allegiance == "companion" and g.prey(a) != (g.player.x, g.player.y) and self._stuck(g, a):
                self._spend(a)                     # yours never stands open: it takes its colours again

    # ---------------------------------------------------------------- what the page is told
    def strike(self, g):
        me, out = (g.player.x, g.player.y), []
        for a in g.actors:
            if a.allegiance != "monster" or (a.x, a.y) not in g._eyes or not self.ends(a) or g.prey(a) != me:
                continue
            it, e = a.name.split(" of ")[0], ELEMENTS[self.left(a)[-1]]
            if g.haven(me) and self._stuck(g, a, True):
                out.append(["Space", "wait", None, f"Stay: {it} ends its hand with {e} now, and that is nothing here", True])
                continue
            for k, w in WAYS.items():
                c = g.lap((me[0] + w[0], me[1] + w[1]))
                if g.actor_at(*c) or not g.level.walkable(*c) or c in g.steps or c in g._gates or not g.haven(c) or g.glide(c, w) != c:
                    continue
                with g.as_if([], c):
                    good = self._stuck(g, a, True)
                if good:
                    out.append([k, "move", k, f"Step here: {it} ends its hand with {e} now, and that is nothing there", True])
                    break
        return out[:1]

    def show(self, g, known):
        from web.relight import tag
        yet = lambda a: len(self.left(a)) == len(a.score) and (not a.wind or a.commit > 1 and not getattr(a, "tying", False))      # is its last still to come in this attack?
        return [[tag(a), [ELEMENTS[e] for e in self.left(a)], yet(a), (*(self.undone(g, a, g.prey(a), True) if yet(a) else ()), "")[0]]
                for a in g.actors if a.allegiance != "npc" and self.plays(a) and getattr(a, "awake", False) and (a.x, a.y) in g._eyes]


TOYS = (Hands,)
