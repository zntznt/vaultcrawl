"""The Echo: the way you went last turn, it goes this turn, from where it stands, and strikes whatever is in its way. A blow is a way you
went, too: strike it westward and it goes west. Shove or throw, and it does that. While it has somewhere to go nothing touches it.

So it is hurt when you have stood still, or when it wants to go where it cannot: up against a wall, a crystal, a friend of its own, or you.
From danger 3 it is two turns late. At danger 5 whoever stands near it strikes when it goes.
Its own attack goes on beside this, and does not leave it open: only you can. After a turn in which you went nowhere it has nothing to
copy: it does what any other would, and comes for you, unless it is resting. A step of yours comes back at the end of its turn. A blow comes back as a mark, laid a turn before, that goes off with your next.
"""
from __future__ import annotations

from web.marks import add
from web.trades import Trade

NEAR = 2                              # how close to it a creature must stand to strike along with it, at danger 5
REST = 2                              # turns before it attacks again: time to come back and strike, even for somebody who only knows how to dodge
WAY = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north", (1, 1): "southeast", (-1, 1): "southwest", (1, -1): "northeast", (-1, -1): "northwest"}


class Echo(Trade):
    name = "echo"

    def arm(self, g, a):
        a.copying, a.struck, a.rest = False, False, 0
        if "_blow" not in g.__dict__:              # which way you struck is written down nowhere else
            blow = g._blow

            def heard(foe):
                self.at(g)["blow"] = self._way(g, (g.player.x, g.player.y), (foe.x, foe.y))
                if isinstance(g.trade(foe), Echo) and self.slips(g, foe):
                    g.fx.append(dict(t="past", b=self._tag(foe), at=[foe.x, foe.y]))
                blow(foe)
            g._blow = heard

    @staticmethod
    def _way(g, a, b):
        from web.relight import octant
        return octant(*g.off(a, b))

    def slips(self, g, a, n=0) -> bool:
        """Is it about to go somewhere, `n` turns from now, with the way there free? Then nothing touches it. Not one just woken, or open."""
        next = self._next(g, a) if a.awake and a.open < 1 and getattr(a, "heard", -9) >= g.turn - 1 and self._heeds(g, a) else []
        return n < len(next) and bool(next[n]) and next[n][0] == "step" and next[n][5]

    def takes(self, g, a, n, how, wait) -> int:
        return 0 if self.slips(g, a, wait) else n

    @staticmethod
    def late(a) -> int:
        return 2 if Trade.rank(a) else 1

    def world(self, g):
        """Write down what you did this turn: [what, which way], or None if it was nothing a creature could do after you."""
        at, me = self.at(g), (g.player.x, g.player.y)
        blow, was = at.pop("blow", None), at.get("me", me)
        thing = next((f for f in reversed(g.fx) if f["t"] in ("shove", "throw") and "by" not in f), None)
        if at.get("turn") != g.turn - 1:
            at["did"], was = [], me
        did = None
        if blow:
            did = ["go", *blow]
        elif thing is not None and thing is not at.get("thing"):
            did = [thing["t"], *(thing["way"] if thing["t"] == "shove" else self._way(g, thing["at"], thing["to"]))]
        elif me != was and not g.phased and max(map(abs, g.off(was, me))) == 1:
            did = ["go", *g.off(was, me)]
        at.update(me=me, turn=g.turn, thing=thing, did=[did, *at["did"]][:3])

    def _did(self, g, n):
        did = self.at(g).get("did", ())
        return did[n] if n < len(did) else None

    def _heeds(self, g, a) -> bool:
        """Does it copy you now? Not when it has lost its turn, cannot see you for steam, or has let you go and is on its way home."""
        from web.relight import LEASH, gap
        me, home = (g.player.x, g.player.y), getattr(a, "post", None) or getattr(a, "_home", None)
        if home and gap(me, home) > LEASH and (gap(me, (a.x, a.y)) > 2 or g.loop):
            return False
        return getattr(a, "_staggered", 0) < 1 and g.hostile(a, g.player) and me not in g.steam

    def _free(self, g, a, to) -> bool:
        return g.level.walkable(*to) and to != (g.player.x, g.player.y) and g.actor_at(*to) in (None, a) and to not in g.steps and to not in g._gates \
            and (to not in g._town_tiles or bool(getattr(a, "post", None)))

    def _meets(self, g, a, at, what, way):
        """The tile where it would strike somebody or something: right beside it, or the first on the line for a throw. None if nobody is there."""
        from web.relight import THROW
        for k in range(1, THROW + 1 if what == "throw" else 2):
            c = g.lap((at[0] + way[0] * k, at[1] + way[1] * k))
            if not g.level.walkable(*c):
                return None
            if c == (g.player.x, g.player.y) or g.actor_at(*c) not in (None, a) or c in g.loads:
                return c
        return None

    def turn(self, g, a):
        a.copying, struck, a.struck, a.heard = False, a.struck, False, g.turn
        if a.wind and getattr(a, "_staggered", 0) < 1 and (a.commit < 2 or not any(c in g.marks for c in a.wind)):
            # its attack is over. It rests two turns, and does not stand open for it, unless what you hold makes it
            a.wind, a.commit, a.tying, a.open, a.rest = None, 0, False, g.boons["hourglass"], REST
        if not self._heeds(g, a):
            return
        now, soon = self._did(g, self.late(a)), self._did(g, self.late(a) - 1)
        a.copying = bool(now)
        if now and now[0] == "go" and not struck:
            self._move(g, a, a, now[1:])
        elif now and now[0] == "shove" and (o := g.actor_at(*g.lap((a.x + now[1], a.y + now[2])))) and o.allegiance == "monster":
            self._move(g, a, o, now[1:])
        if soon and soon[0] != "shove":
            self._strike(g, a, soon[0], soon[1:])

    def _move(self, g, a, o, way):
        """One step for it, or for whoever it shoves. Never into the only way you have left: then it holds back, and that is seen."""
        was, walk = (o.x, o.y), g.fair()
        to = g.lap((o.x + way[0], o.y + way[1]))
        if ok := self._free(g, o, to):
            o.x, o.y = to
            if walk and not g.fair():
                o.x, o.y = was
                ok = False
        g.fx.append(dict(t="echoed", b=self._tag(o), by=self._tag(a), at=list(was), to=list(to), ok=ok))

    @staticmethod
    def _tag(a):
        from web.relight import tag
        return tag(a)

    def _strike(self, g, a, what, way):
        from web.relight import SCRAP, gap
        who = [a]
        if self.rank(a) > 1:
            who += [o for o in g.actors if o is not a and o.allegiance == "monster" and getattr(o, "awake", False)
                    and gap((o.x, o.y), (a.x, a.y)) <= NEAR and not isinstance(g.trade(o), Echo)]
        for o in who:
            c = self._meets(g, o, (o.x, o.y), what, way)
            if c:
                marks = dict(g.marks)
                add(marks, c, a.score[0][1], SCRAP if what == "throw" else g.might(), 1)
                if g.fair(marks):
                    g.marks = marks
                    a.struck = a.struck or o is a
                    g.fx.append(dict(t="lay", a=self._tag(o), what=a.score[0][1], tiles=[[*c, 0]]))

    def plan(self, g, a) -> bool:
        """While it copies you it goes nowhere else, but its attack is not held up."""
        if a.rest:
            a.rest -= 1
            return True
        if not a.copying:
            return False
        n = len(a.score) + (g.boons["signal"] if not getattr(a, "signalled", False) else 0)
        return not any((m := g._inked(a, a.score[0], k)) and g.fair(m) for k in range(n, max(7, n + 1)))

    def _next(self, g, a) -> list:
        """What it will do at the end of each coming turn as far as is settled: [what, i, j, x, y, will it come off]."""
        out, x, y = [], a.x, a.y
        for n in range(self.late(a) - 1, -1, -1):
            did = self._did(g, n)
            if not did:
                out.append(None)
                continue
            what, i, j = did
            to = g.lap((x + i, y + j))
            hit = to if what == "go" and a.struck and not out else self._meets(g, a, (x, y), what, (i, j)) if what != "shove" else None
            if what == "go" and not hit:
                what, ok = "step", self._free(g, a, to)
                x, y = to if ok else (x, y)
            elif what == "shove":
                ok = (o := g.actor_at(*to)) is not None and o is not a and self._free(g, o, g.lap((to[0] + i, to[1] + j)))
            else:
                what, ok, to = "throw" if what == "throw" else "strike", hit is not None, hit or to
                if what == "strike" and not a.struck and not out:       # no mark could be laid there without closing your way: it only stops
                    what, ok = "step", False
            out.append([what, i, j, *to, ok])
        return out

    def show(self, g, a):
        return dict(next=self._next(g, a), slips=self.slips(g, a)) if self._heeds(g, a) else None

    def says(self, g, a) -> str:
        if not self._heeds(g, a):
            return "It cannot copy you now: a hit does all it can"
        did, *then = self._next(g, a)
        verb = dict(step="goes", strike="strikes", shove="shoves", throw="throws")
        said = lambda n: f"{verb[n[0]]} {WAY[n[1], n[2]]}"
        late = f". After that it {said(then[0])}" if then and then[0] else ""
        if a.open > 0 and did:
            return f"Next it {said(did)}, as you did" + late
        if did is None:
            return "You went nowhere, and it copies nothing: a hit does all it can" + late
        if self.slips(g, a):
            return f"Next it {said(did)}, as you did: nothing touches it" + late
        if did[0] == "step" and not did[5]:
            return f"Caught: it cannot go {WAY[did[1], did[2]]}, as you did. Hit it now" + late
        return f"Next it {said(did)}, as you did: a hit does all it can" + late
