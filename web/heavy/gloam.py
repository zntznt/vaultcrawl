"""Unlit. In the dark nothing hurts it, and nothing it marks has a time: a mark lies there until somebody stands on it, and goes off the turn after.

Every turn it marks the ground you stand on, and that goes off as the next one ends. What you step off is spent, all the rest stays, and it never stands open, because its attack is never
over. It is as true of everybody else: a loose line, a hen, a dog, and itself, if something puts it there.

Light is whatever burns, sparks or shines, going off where it stands: GLOW turns of it, from the turn after. Or a lit room. Then all it has marked begins to run at once and is an attack like
any other: it stands open after it, and everything hurts it as it would hurt anybody. It has no such thing itself, and nothing of the kind lies in its room.
A waiting mark is a mark like any other (web/marks.py), so all that sets off, moves or undoes a mark does it here too. It is told from the rest by the last of its three numbers, how often
ice has kept it waiting: HELD, which no ice reaches.
"""
from __future__ import annotations

from web.heavy import Burden
from web.ills import UNSEEN
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER
from web.places import KIND, spare

ROUND = 5                              # turns in the dark that count as one attack of its that left it no worse off
HOLD, HELD, GLOW = 4, 50, 8           # the fuse of a mark that waits, wound up again every turn, and what tells it from others; how many turns light stays on it

BRIGHT = FIRE, CHARGE, LIGHT            # what burns, sparks or shines


class Gloam(Burden):
    name, word = "gloam", "Unlit"
    rule = "Until something that burns, sparks or shines goes off where it stands, neither harm nor kindness reaches it, and its marks do not count down: each waits until somebody stands on it."
    sign = "A lantern, put out. Whatever burned, sparked or shone in there has been carried off, a few steps from here."

    def arm(self, g, a):
        """It has no fire, no spark and no light of its own."""
        a.glow, a.beat, a.shone = 0, 0, False
        dull = [e for e in dict.fromkeys((*a.kinds, WATER, ICE, ACID)) if e not in BRIGHT]
        a.kinds = dull[:len(a.kinds)]
        a.score = [(shape, a.kinds[k % len(a.kinds)]) for k, (shape, _) in enumerate(a.score)]

    def place(self, g, a, room):
        """Nothing in its room burns, sparks or shines, nor near enough to reach in there. What did lies outside, by the door: whoever comes that way can use it."""
        from web.toys.heavy import Heavy           # it is what loads this file
        door, shards, bodies = Heavy.door(g, room), g.system("structures").crystals, g.level.__dict__.setdefault("bodies", {})
        near = lambda c: any(max(map(abs, g.off(c, t))) <= 3 for t in room)
        for c in [c for c, (kind, _) in g.rigs.items() if KIND.get(kind) in BRIGHT and near(c)]:
            del g.rigs[c]
        out = [(e, bodies.pop(c, 0), shards.pop(c, 0))[0] for c, e in sorted(g.loads.items()) if e in BRIGHT and near(c)]
        busy, far = g._busy() | set(g.steps) | room, g._reach(door) if door else {}
        free = [c for c in sorted(far, key=lambda c: (far[c], c)) if far[c] < 12 and c not in busy and all(max(map(abs, g.off(c, t))) > 3 for t in room) and g.level.walkable(*c) and spare(c, g.level.walkable)]
        self.at(g, a)["out"] = free[:max(1, len(out))]
        for c, e in zip(self.at(g, a)["out"], out or [LIGHT]):
            shards[c], bodies[c] = 0, e

    # ---------------------------------------------------------------- is there light on it
    @staticmethod
    def lit(g, a, wait=0) -> bool:
        return a.glow > wait or (a.x, a.y) in g._town_tiles

    def takes(self, g, a, n, how, wait):
        return n if self.lit(g, a, wait) else 0

    def gains(self, g, a):
        return self.lit(g, a)

    def over(self, g, a):
        if not self.lit(g, a):
            a.open = 0

    def blown(self, g, a, gone):
        n, has, *_ = gone.get((a.x, a.y), (0, 0))
        if any(has >> e & 1 for e in BRIGHT):
            a.shone = True
        waits = len(self.held(g, a))
        if a.awake and not self.lit(g, a) and (a.x, a.y) in g._eyes and (n or waits > 1 and any(by is a for by in g.went.values())):
            self.seen(g, a)                        # a blast that did nothing to it, or one mark that went off while the others lay there

    @staticmethod
    def seen(g, a):
        from web.toys.heavy import know
        know(g, a)

    @staticmethod
    def held(g, a) -> list:
        """Its marks that wait."""
        return sorted(c for c, by in g.signed.items() if by is a and c in g.marks and g.marks[c][1] > 1 and g.marks[c][2] == HELD)

    # ---------------------------------------------------------------- the marks
    @staticmethod
    def _run(g, tiles, least=1):
        """These begin to count: at once, or as many turns later as it takes to leave you a way through."""
        was = g.marks
        for n in range(least, 7):
            g.marks = {c: (m[0], n, HELD + 1) if c in tiles else m for c, m in was.items()}
            if g.fair():
                return
        g.marks = {c: (m[0], least, HELD + 1) if c in tiles else m for c, m in was.items()}      # no way through as it is: it is not this that shuts it

    def _wait(self, g, a, tiles):
        """All of it waits, but what somebody stands on."""
        g.marks = {c: (m[0], HOLD, HELD) if c in tiles else m for c, m in g.marks.items()}
        if on := {(o.x, o.y) for o in (g.player, *g.actors)}.intersection(tiles):
            self._run(g, on)

    def world(self, g, a):
        way, p = g.struck_way, g.player
        if way and a.awake and not self.lit(g, a) and g.lap((p.x + way[0], p.y + way[1])) == (a.x, a.y):
            self.seen(g, a)                        # you struck it, for nothing
        a.glow, a.shone = GLOW if a.shone else max(0, a.glow - 1), False
        for o in g.actors:                         # nor have the loose lines that come with it
            if getattr(o, "lord", None) is a and o.score[0][1] in BRIGHT:
                o.score = [(o.score[0][0], a.kinds[0])]
                o.kinds = [a.kinds[0]]
        if not self.lit(g, a):
            a.open = a.won = 0
            a.dim = getattr(a, "dim", 0) + 1 if a.awake and not g.loses(a) else 0
            if a.dim and a.dim % ROUND == 0:       # in the dark no attack of its is ever over: so many turns of it are one
                from web.toys import TOYS
                next(t for t in TOYS if t.name == "heavy").count(g, a)
                if not a.awake:
                    return g._sweep(set(self.held(g, a)))
        if not (tiles := self.held(g, a)):
            return
        if not a.awake or g.loses(a):              # it has let you go, and its marks with you
            return g._sweep(set(tiles))
        if not self.lit(g, a):
            return self._wait(g, a, tiles)
        self._run(g, set(tiles), 2)                # light on it: all that lies there is one attack now, and it stands open after it
        a.wind, a.commit, a.tying, a.open, a.blow = tiles, max(g.marks[c][1] for c in tiles), True, 0, ""

    def leads(self, g, a) -> bool:
        if self.lit(g, a):
            return False
        done = (t := g.trade(a)) and t.plan(g, a)
        a.open = 0                                 # a Wisp says it is, when its wings are
        if done:
            return True
        for k in range(len(a.score)):              # one figure a turn, and never the same colour twice on one square
            n = (a.beat + k) % len(a.score)
            shape, e = a.score[n]
            if (new := g._inked(a, (shape, e), HOLD)) and any(not g.marks.get(c, ((0,) * 6,))[0][e] for c in g.inked) and g._lay(a, n, HOLD):
                a.beat, a.wind, a.commit = n + 1, None, 0
                self._wait(g, a, {*self.held(g, a), *(c for c in g.inked if g.marks[c][1] >= HOLD)})
                return True
        if max(map(abs, g.off((a.x, a.y), me := g.prey(a)))) > 1:      # nothing hurts it in the dark, its own marks neither: it comes right across them, and sets them off as it comes
            was, mine = g.marks, set(self.held(g, a))
            g.marks = {c: m for c, m in was.items() if c not in mine}
            if not g._walk(a, me) and (home := getattr(a, "post", None) or getattr(a, "_home", None)):
                g._retire(a, home)                 # no way to you
            g.marks = was
        return True

    # ---------------------------------------------------------------- what the page is told
    def says(self, g, a) -> str:
        n = len(self.held(g, a))
        if a.glow or self.lit(g, a):
            return f"There is light on it for {a.glow} more turn{'s' * (a.glow != 1)}." if a.glow else "There is light on it."
        return "It stands in the dark." + (f" {n} of its marks wait{'s' * (n == 1)}." if n else "")

    def shows(self, g, a) -> dict:
        from web.relight import BODY
        mask = lambda c: sum(1 << e for e, p in enumerate(g.marks[c][0]) if p) if BODY.whole(g, c)[1] else UNSEEN
        return dict(light=a.glow or int(self.lit(g, a)), waits=[[*c, mask(c)] for c in self.held(g, a)], most=GLOW)
