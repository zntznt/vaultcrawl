"""Winning a creature over in the middle of a fight, and having it fight in its own way for you.

Every creature that holds a room can be won, and what wins it is something you do on the squares. Which, is in the notes: the one with
the fewest links in its world is lonely, the one with the most is proud, and the others lie between. Its room lights as if you had felled it.
Then it walks with you, through doors too, with the life it has left and the plain form of what its kind is known for. It attacks when you
send it, and sending it takes your turn: its own figure is laid from where it stands, on whoever you are fighting, with the same warning and
the same harm to anybody in it, and whoever it hits stands open to your next blow. Three times, and it goes its own way. A creature goes for whichever of you is nearer. One at a time.
"""
from __future__ import annotations

from collections import deque
from zlib import crc32

from web.figures import CLOCK, ORTH, REACH
from web.marks import ELEMENTS, step
from web.toys import Toy

#          fewest links first: how often at danger 1 to 5, and what it is
TEMPERS = {"lonely": ((2, 2, 3, 3, 4), "Lonely: step onto the square it last left"),
           "shy": ((2, 2, 3, 3, 4), "Shy: hold your square right beside it while its attack goes off, unhurt"),
           "curious": ((3, 3, 3, 3, 4), "Curious: let something go off near it, in a colour it does not use"),
           "hungry": ((2, 2, 3, 3, 4), "Hungry: feed it a crystal or a piece of matter from right beside it"),
           "proud": ((1,) * 5, "Proud: bring it down to its last blow, then hold your square right beside it while its attack goes off, unhurt")}
MIND = {"lonely", "shy", "hungry"}     # a blow, and with these you start over
SENDS = 3                             # how often it attacks for you
DASH = 3                              # how far it runs to where it can reach them
FORCE = 3                             # how many times harder it hits for you than it hit you
OPENS = 2                             # and for how many turns whoever its attack hits stands open to you
SHOWN = 3                             # how near something must go off to be shown to it


def near(g, a, c) -> int:
    return max(map(abs, g.off((a.x, a.y), c)))


def tag(a) -> int:
    from web.relight import tag            # it is what loads this file
    return tag(a)


def every():
    from web.toys import TOYS             # and this one is in it
    return TOYS


def need(a) -> int:
    return TEMPERS[a.temper][0][min(a.danger, 5) - 1]


def short(a) -> str:
    return a.name.split(" of ")[0]


class Allies(Toy):
    name = "allies"

    def place(self, g, rooms):
        links = lambda a: len(g.m["graph"]["nodes"].get(a.source, {}).get("neighbors") or ())
        foes = sorted((a for a in g.actors if a.allegiance == "monster" and not a.is_boss and not getattr(a, "small", False)),
                      key=lambda a: (links(a), crc32(str(a.source).encode()), a.x, a.y))
        for i, a in enumerate(foes):
            a.temper, a.won, a.saw, a.spot, a.trace = [*TEMPERS][i * 5 // len(foes)], 0, [], (a.x, a.y), None

    # ---------------------------------------------------------------- who is who
    @staticmethod
    def ally(g):
        a = getattr(g, "ally", None)
        return a if a in g.actors else None

    def foe(self, g):
        """Whoever you are fighting: the nearest that is awake, where you or yours can see it."""
        me, ally = (g.player.x, g.player.y), self.ally(g)
        seen = lambda a: (a.x, a.y) in g._eyes or ally and near(g, ally, (a.x, a.y)) <= REACH and g._sees((ally.x, ally.y), (a.x, a.y))
        return min((a for a in g.actors if getattr(a, "awake", False) and g.hostile(g.player, a) and near(g, a, me) <= 8 and seen(a)),
                   key=lambda a: (near(g, a, me), a.x, a.y), default=None)

    @staticmethod
    def own(g, a) -> set:
        return {c for c, by in g.signed.items() if by is a}

    def aims(self, g, a):
        """Yours goes for whoever you are fighting, and they go for whichever of you is nearer."""
        ally = self.ally(g)
        if a is ally:
            return (foe.x, foe.y) if (foe := self.foe(g)) else None
        if ally and a.allegiance == "monster" and getattr(a, "awake", False) and near(g, a, (ally.x, ally.y)) < near(g, a, (g.player.x, g.player.y)) \
                and g._sees((a.x, a.y), (ally.x, ally.y)):
            return ally.x, ally.y
        return None

    # ---------------------------------------------------------------- winning one
    def turn(self, g):
        self.keep_up(g)
        at, me = self.at(g), (g.player.x, g.player.y)
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx[:]
        moved = at.get("me", me) != me
        at.update(fx=g.fx, n=len(g.fx), me=me)
        struck = {f["b"] for f in new if f["t"] == "hit" and f["a"] == tag(g.player)}
        gone = [t for f in new if f["t"] == "boom" for t in f["tiles"]]
        whose = getattr(g, "went", {}) if gone else {}      # what a creature marked is not your doing, nor what ran on from it
        unhurt = not any(t[2] and (t[0], t[1]) == me for t in gone)
        if (ally := self.ally(g)):                 # whoever its attack hits is yours to strike
            hit = {(t[0], t[1]) for t in gone if t[2] and whose.get((t[0], t[1])) is ally}
            for a in [a for a in g.actors if (a.x, a.y) in hit and a.allegiance == "monster" and a.hp > 0 and not getattr(a, "down", 0) and hasattr(a, "open")]:
                a.wind, a.commit, a.tying, a.open = None, 0, False, max(a.open, OPENS + 1)      # this turn does not count
                g.fx.append(dict(t="caught", b=tag(a), at=[a.x, a.y]))
        for a in [a for a in g.actors if a.allegiance == "monster" and getattr(a, "temper", "") and a.awake and a.hp > 0 and not getattr(a, "down", 0)]:
            if tag(a) in struck:
                a.won = 0 if a.temper in MIND else a.won
            elif a.temper == "lonely" and moved and me == a.trace:
                a.trace = None
                self.warm(g, a)
            elif unhurt and not moved and self.stands(g, a) and any(by is a for by in whose.values()):
                self.warm(g, a)
            if a.temper == "curious":
                for x, y, _, has, link, *_ in gone:
                    for e in range(6):
                        if has >> e & 1 and (x, y) not in whose and not (link and whose) and self.strange(a, e) and near(g, a, (x, y)) <= SHOWN:
                            a.saw.append(e)
                            self.warm(g, a)
            if a.won >= need(a):
                self.join(g, a)
        self.settled(g)                            # you may have moved one yourself

    def settled(self, g):
        """Where each of them was before it was where it is."""
        for a in g.actors:
            if getattr(a, "temper", "") and (a.x, a.y) != a.spot:
                a.trace, a.spot = a.spot if a.spot != (g.player.x, g.player.y) else None, (a.x, a.y)

    def stands(self, g, a) -> bool:
        """Are you where this one wants you when its attack goes off?"""
        return near(g, a, (g.player.x, g.player.y)) == 1 and (a.temper == "shy" or a.temper == "proud" and g.takes(a, g.might(), "blow") >= a.hp)

    @staticmethod
    def strange(a, e) -> bool:
        return e not in a.saw and all(e != k for _, k in a.score)

    @staticmethod
    def warm(g, a):
        a.won += 1
        g.fx.append(dict(t="ally", what="warm", b=tag(a), at=[a.x, a.y], n=a.won, of=need(a)))

    def join(self, g, a):
        if old := self.ally(g):
            self.leave(g, old)
        g._sweep(self.own(g, a))                   # what it had marked goes out
        a.allegiance, a.wind, a.commit, a.open, a.tying, a.calling, a._staggered = "companion", None, 0, 0, False, 0, 0
        a._home, a.post, a.danger, a.sends, g.ally = None, None, min(a.danger, 2), SENDS, a
        a.life, a.atk = a.hp, a.atk * FORCE        # three times only, so each has to be worth your turn
        g.fx.append(dict(t="ally", what="joins", b=tag(a), at=[a.x, a.y]))
        if a.source:
            g.system("knowledge")._reveal(g, a.source)      # and it tells you of itself
        g.log(f"{short(a)} is on your side.")

    def leave(self, g, a):
        g._sweep(self.own(g, a))
        g.actors.remove(a)
        g.ally = None
        g.fx.append(dict(t="ally", what="leaves", b=tag(a), at=[a.x, a.y]))
        g.log(f"{short(a)} goes its own way.")

    # ---------------------------------------------------------------- having one
    def keep_up(self, g):
        """It comes through doors behind you, and what is left of it when it falls is loaded like any other body."""
        a, me = getattr(g, "ally", None), (g.player.x, g.player.y)
        if a is None:
            return
        if a not in g.actors and (a.hp <= 0 or getattr(a, "broken", False)):      # a Revenant goes off with one life left in it, and is gone all the same
            c, g.ally = (a.x, a.y), None
            if c in g.system("decay").corpses and c not in g.loads:
                g.level.__dict__.setdefault("bodies", {})[c] = a.score[0][1]
            return
        a.hp = min(a.hp, a.life)                   # a door gives everybody else their life back
        side = lambda y: (y >= getattr(g.level, "below", 1 << 30)) == g.indoors
        here = a in g.actors and side(a.y) and not g.crossed
        if here and near(g, a, me) <= 3 or here and g._reach(me).get((a.x, a.y), 99) <= 12:
            return
        far = g._reach(me)
        for snap in g._realms.values():
            snap["actors"][:] = [o for o in snap["actors"] if o is not a]
        if a in g.actors:
            g.actors.remove(a)
        for c in sorted(far, key=lambda c: (far[c], c)):
            if c != me and side(c[1]) and c not in g.steps and c not in g._gates and c not in g.marks and g.actor_at(*c) is None:
                a.x, a.y, a.wind, a.awake = *c, None, False
                g.actors.append(a)
                if g.fair():
                    break
                g.actors.remove(a)

    def leads(self, g, a):
        if a is not getattr(g, "ally", None):
            return False
        foe, t, me = self.foe(g), g.trade(a), (g.player.x, g.player.y)
        a.life = a.hp
        a.awake = foe is not None                  # so that nobody takes a quiet walk with it for a fight
        if not foe:
            g._sweep(self.own(g, a))
        elif t:
            t.turn(g, a)
        if getattr(a, "_staggered", 0) > 0:
            a._staggered -= 1
        elif a.wind:
            a.commit -= 1
            if a.commit < 1 or not any(c in g.marks for c in a.wind):
                g._spent(a)
            elif foe and a.commit < len(a.score):
                self.lay(g, a, len(a.score) - a.commit, a.commit)
        elif foe:
            if not (t and t.plan(g, a)) and not getattr(a, "copying", False) and not self.drawn(g, a, a.score[0][0]):
                self.walk(g, a, (foe.x, foe.y))
        elif near(g, a, me) > 2:
            self.walk(g, a, me)
        a.open = 0
        if a.sends < 1 and not a.wind:
            self.leave(g, a)
        return True

    @staticmethod
    def walk(g, a, to):
        a.post = to                                # lit ground is no bar to it
        g._walk(a, to)
        a.post = None

    def trailed(self, g, go):
        """The figure that follows somebody's steps must follow theirs, and not yours."""
        was, foe = g.trail, self.foe(g)
        g.trail = deque([(foe.x, foe.y)] if foe else [])
        try:
            return go()
        finally:
            g.trail = was

    def drawn(self, g, a, shape):
        return self.trailed(g, lambda: g._drawn(a, shape))

    def lay(self, g, a, beat, fuse):
        return self.trailed(g, lambda: g._lay(a, beat, fuse))

    # ---------------------------------------------------------------- what you can do about it
    def deals(self, g) -> list:
        """Everything on offer now: [what, words, pressing, how]. Only where you come to no harm by it this turn."""
        me = (g.player.x, g.player.y)
        if not g.haven(me):
            return []
        return [d for d in (self.send(g), self.save(g), self.woo(g)) if d]

    def send(self, g):
        """It runs to where its figure does most to whoever you are fighting, and marks the ground from there."""
        a, foe = self.ally(g), self.foe(g)
        if not (a and foe and a.sends > 0) or a.wind or any(getattr(a, k, 0) for k in ("_staggered", "rest", "lull", "down")):
            return None
        was, best = (a.x, a.y), None
        plain = [v.get((foe.x, foe.y), (0,))[0] for v in g.ahead()]
        for far, c in self.near_by(g, a):
            a.x, a.y = c
            hits = self.would(g, a, foe) if self.drawn(g, a, a.score[0][0]) else ()
            gain, when = max(((n - (plain[t] if t < len(plain) else 0), -t) for t, n in enumerate(hits)), default=(0, 0))
            if gain > 0 and (best is None or (-gain, far, c) < best[0]):
                best = (-gain, far, c), c, hits[-when], -when
        a.x, a.y = was
        if best is None:
            return None
        _, spot, does, when = best
        who = short(foe).replace("the ", "the other ", 1) if short(foe) == short(a) else short(foe)

        def go():
            a.sends -= 1
            a.x, a.y = spot
            self.lay(g, a, 0, len(a.score) + 1)
            a.commit = len(a.score) + 1
            g.pass_turn()
        return "send", f"Send {short(a)} at {who}: {does} under it {f'in {when} turn' + 's' * (when > 1) if when else 'now'}, if it stays, and then it is open", \
            bool(foe.wind) or foe.open >= when or getattr(foe, "_staggered", 0) > 0, go

    @staticmethod
    def near_by(g, a) -> list:
        """The squares it could run to, itself first."""
        me, far, edge = (g.player.x, g.player.y), {(a.x, a.y): 0}, [(a.x, a.y)]
        for c in edge:
            for i, j in ORTH if far[c] < DASH else ():
                n = (c[0] + i, c[1] + j)
                if n not in far and n != me and g.level.walkable(*n) and g.actor_at(*n) is None and n not in g.marks and n not in g.steps and n not in g._gates:
                    far[n] = far[c] + 1
                    edge.append(n)
        return [(far[c], c) for c in edge]

    def would(self, g, a, foe) -> list:
        """What goes off under them, turn by turn, if it attacks from where it stands and nobody moves. Nothing, if you would come to harm."""
        n, was, wet, hits = len(a.score), g.marks, g.wet(), []
        inked = lambda beat, fuse: self.trailed(g, lambda: g._inked(a, a.score[beat], fuse))
        try:
            g.marks = inked(0, n + 1)
            if g.marks is None or not g.haven((g.player.x, g.player.y)):
                return []
            for t in range(n + 2):
                g.marks, wet, gone = step(g.marks, wet, g.law)
                hits.append(gone.get((foe.x, foe.y), (0,))[0])
                if 0 < t < n and (more := inked(t, n - t)):
                    g.marks = more
        finally:
            g.marks = was
        return hits

    def save(self, g):
        """Push it off a square that is about to go off."""
        a, p, now = self.ally(g), g.player, (g.ahead() or [{}])[0]
        n = a and now.get((a.x, a.y), (0,))[0]
        if not n or near(g, a, (p.x, p.y)) != 1 or not (n := g.takes(a, n)):
            return None
        way, was = g.off((p.x, p.y), (a.x, a.y)), (a.x, a.y)
        to = g.thrown(a, *way)
        if not to or now.get(to, (0,))[0]:
            return None
        a.x, a.y = to
        ok = g.haven((p.x, p.y))
        a.x, a.y = was

        def go():
            a.x, a.y = to
            g.fx.append(dict(t="shove", what="along", at=[*was], way=[*way], to=[*to]))
            g.pass_turn()
        return ("save", f"Push {short(a)} out of the way: it would take {n}", True, go) if ok else None

    def woo(self, g):
        """The next thing that would bring one of them round."""
        p, now = g.player, (g.ahead() or [{}])[0]
        old = f", in place of {short(self.ally(g))}" if self.ally(g) else ""
        for a in sorted((a for a in g.actors if a.allegiance == "monster" and getattr(a, "temper", "") and a.awake and g.hostile(p, a) and not getattr(a, "down", 0)
                         and near(g, a, (p.x, p.y)) <= 8), key=lambda a: (near(g, a, (p.x, p.y)), a.x, a.y)):
            if g.feels(a, now.get((a.x, a.y), (0,))[0]) >= a.hp:
                continue
            left = need(a) - a.won - 1
            then = f"{left} more and it is yours" if left > 0 else "it is yours" + old
            still = self.stands(g, a) and any(g.signed.get(c) is a for c in now)
            if (own := next(t for t in every() if t.name == "words")).ready(g, a):      # said on the turn its attack goes off beside you, both count
                def back(a=a):
                    own.said(g, a)
                    self.warm(g, a)
                    g.pass_turn()
                left -= still
                return "back", f"Say its own words back to {short(a)}: {f'{left} more and it is yours' if left > 0 else 'it is yours' + old}", left < 1, back
            if still:
                return "still", f"Stay right here as its attack goes off: {then}", left < 1, g.pass_turn
            if a.temper == "lonely" and a.trace and near(g, p, a.trace) == 1 and a.trace not in {*g.steps, *g._gates, *g.rigs} and g.haven(a.trace) \
                    and not any(a.trace in t.solid(g) for t in every()) and g.glide(a.trace, way := g.off((p.x, p.y), a.trace)) == a.trace:
                return "step", f"Step where {short(a)} just stood: {then}", left < 1, lambda: g.try_move(*way)
            bag = g.system("salvage").inventory(g)
            if a.temper == "hungry" and near(g, a, (p.x, p.y)) == 1 and (g.held is not None or bag.total()):
                def feed(a=a, held=g.held):
                    from runtime.game import _spend_matter
                    if held is None:
                        _spend_matter(bag, 1)
                    g.held = None
                    self.warm(g, a)
                    g.pass_turn()
                return "feed", f"Feed {short(a)} {'1 matter' if g.held is None else f'your crystal of {ELEMENTS[g.held]}'}: {then}", left < 1, feed
            if a.temper == "curious":
                for d in CLOCK:
                    w = g.flung(*d)
                    if w and w["kind"] in ("held", "load") and self.strange(a, w["element"]) and near(g, a, w["at"]) <= SHOWN and w["me"] == (p.x, p.y):
                        def show(d=d):
                            if g.toss(*d):
                                g.pass_turn()
                        return "show", f"Throw {'your' if w['kind'] == 'held' else 'scrap at the'} {'crystal' if w['kind'] == 'held' else w['what']}, for {short(a)} to see {ELEMENTS[w['element']]}: {then}", left < 1, show
        return None

    def strike(self, g):
        return [["e" if i == 0 else "", "use", [self.name, what], words, hot] for i, (what, words, hot, _) in enumerate(self.deals(g))]

    def hand(self, arg):
        return {"save": "take", "show": "throw", "still": "still", "back": "still", "step": "step"}.get(arg, "") if isinstance(arg, str) else ""

    def do(self, g, arg):
        go = next((go for what, _, _, go in self.deals(g) if what == arg), None) if isinstance(arg, str) and g.alive else None
        return go() if go else g.log("Not now.")

    def show(self, g, known):
        """Who can be won, how, and how far you are; who is yours; and who is going for it."""
        a = self.ally(g)
        woo = [[tag(o), TEMPERS[o.temper][1] + (". Strike it and it starts over" if o.temper in MIND else ""), o.won, need(o), o.temper, list(o.trace) if o.temper == "lonely" and o.trace in known else None]
               for o in g.actors if o.allegiance == "monster" and getattr(o, "temper", "") and o.awake and (o.x, o.y) in known]
        mine = [tag(a), a.sends, SENDS, self.gives(g, a), [tag(o) for o in g.actors if o.allegiance == "monster" and self.aims(g, o)]] if a else None
        return dict(woo=woo, mine=mine) if woo or mine else None

    @staticmethod
    def gives(g, a) -> str:
        """What its kind is known for, now that it is yours."""
        if getattr(a, "down", 0):
            return f"Down, but not done: it gets up in {a.down} turn{'s' * (a.down > 1)}"
        return dict(echo="It goes the way you go, and strikes what is in its way", wisp="What hits its shut wings comes out round it, on them and on you",
                    revenant="Struck down, it goes" if getattr(a, "rose", False) else "Struck down, it gets up once").get(getattr(a, "kind", ""), "They go for whichever of you is nearer")


TOYS = (Allies,)
