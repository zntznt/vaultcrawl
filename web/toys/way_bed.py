"""A dark room opens to whoever stays on its keeper's bed while the keeper is out.

    the bed      the square a keeper sleeps on. Not a warden's, not a heart's, and not a burdened one's: there the rule is what has to be beaten.
    it counts    a turn that you begin and end on the bed while its keeper is off it and does not have you. `STAY` of them in a row, and the room lights.
                 Whoever only steps over it, or flees across it, has begun nothing.
    dust         a turn that begins with dust in its head counts, unless it ends beside you. That is the way with those that no wall hides you from.
    it feels it  from the first of these turns: it believes you are on its bed, comes home, and strikes there if that is as far as it gets. Through its own
                 door too, and then the door counts the turns. What tells it that you are there is its own sense, as ever (web/toys/senses.py).
    it pays      light, lamp and safe ground under you, and the keeper is put outside. No power and no life: those it takes with it.

A keeper without a home is after you like any other, and loses you like any other. Then it moves in with a neighbour: whoever holds the nearest dark room its
note links to, or else the nearest, and sleeps there beside its host. It cannot mend, it calls nobody, and it still has the power of its room (`a.bears`).
When that room lights as well it goes on to the next, and when there is none it lies down outside. So it is never lost, and it never comes looking for you.
Nothing here is decided by dice."""
from __future__ import annotations

from collections import Counter

from runtime.play import bfs_step
from web.marks import ORTH
from web.places import spare
from web.toys import Toy
from web.toys.senses import Senses, spot, way, wits
from web.toys.ways import ajar, give_up

STAY = 3                              # turns on the bed


def short(a) -> str:
    return a.name.split(" of ")[0]


def many(n, what) -> str:
    return f"{n} {what}{'s' * (n != 1)}"


class Bed(Toy):
    name = "bed"

    # ---------------------------------------------------------------- whose bed is where
    @staticmethod
    def of(a) -> tuple | None:
        """Where it sleeps, wherever it is now."""
        return a.stood if getattr(a, "post", None) else getattr(a, "_home", None)

    def beds(self, g) -> dict:
        """{square: (note, keeper)} of every room of this land that can open this way."""
        return {tuple(c): (n, a) for n, a in g.holders.items() if ajar(g, n) and not getattr(a, "burden", "") and not hasattr(a, "learned") and (c := self.of(a))} if g._on_surface() else {}

    @staticmethod
    def out(g, a, bed) -> bool:
        return a in g.actors and spot(a) != bed

    @staticmethod
    def has(g, a) -> bool:
        """Does it have you? Beside you, always."""
        return Senses.far(g, spot(a), (g.player.x, g.player.y)) < 2 or a.awake and g.knows(a)

    @staticmethod
    def will_have(g, a, bed) -> bool:
        """Would it have you if you were on its bed and kept still? A step that was heard is over: the blind lose you when you lie down."""
        with g.as_if([], bed):
            return Senses.far(g, spot(a), bed) < 2 or a.awake and not wits(a)["blank"] and bool(g.sense.would(g, a))

    # ---------------------------------------------------------------- behind a door
    @staticmethod
    def shut_out(g, a, me) -> bool:
        """Is there a door between it and its own room, with you on the inside?"""
        bed, room = Bed.of(a), g._room(a.source)
        return bool(bed) and bed[1] >= getattr(g.level, "below", 1 << 30) and me in room and spot(a) not in room

    def stays_out(self, g, a, to) -> bool:
        """You go in by its door while it is somewhere outside: it is not back in its bed for that. Called by `_cross`, when what was going on is over."""
        if g.holders.get(a.source) is not a or getattr(a, "post", None) or getattr(a, "bound", None) or not Senses.minds(g, a) or not self.shut_out(g, a, to):
            return False
        a.wind, a.open, a.commit = None, 0, 0
        return True

    def comes_home(self, g, a):
        """By the door, in as many turns as it is steps away. The page counts them on the inside of it."""
        inside = next((to for to in g.sills.values() if to in g._room(a.source)), None)
        far = g._reach(spot(a)).get(inside) if inside else None
        if far and not any(b[0] is a for b in g.behind):
            a.of = g._realm
            g.behind.append([a, max(1, far), inside, spot(a)])

    def on_the_way(self, g):
        """Whoever is about to come in by the door is walking up to it, and thinks of nothing else."""
        for b in g.behind:
            a, _, at, _ = b
            if a in g.actors and a.awake and not getattr(a, "outside", False) and self.shut_out(g, a, at):      # one put out through a fold comes back by that
                front = next(p for p, to in g.sills.items() if to == tuple(at))
                wits(a).update(pin=next((c for i, j in ORTH for c in [(front[0] + i, front[1] + j)] if g.level.walkable(*c)), spot(a)), since=0, look=0, lost=False)
                b[3] = spot(a)

    # ---------------------------------------------------------------- once a turn
    def turn(self, g):
        for a in [a for a in g.actors if a.allegiance == "monster" and getattr(a, "bears", None) and not getattr(a, "abroad", False)]:
            if getattr(a, "guest", None) not in g.holders:
                self.moves_on(g, a)
        self.on_the_way(g)

    def settled(self, g):
        s, me = self.at(g), (g.player.x, g.player.y)
        was, s["me"] = s.get("me"), me
        dusty, s["dusty"] = s.get("dusty"), [n for n, a in g.holders.items() if wits(a)["blank"]]
        for n, a in list(g.holders.items()):       # one that has lost you out there and wants its bed does not find it by a miracle while you are in the room
            if a.awake and wits(a)["lost"] and not a.is_boss and a in g.actors and self.shut_out(g, a, me):
                self.comes_home(g, a)
        note, a = self.beds(g).get(me, ("", None))
        had = note and self.has(g, a) and not (note in (dusty or ()) and Senses.far(g, spot(a), me) > 1)      # a turn begun with dust in its head is yours to the end of it
        if not note or was != me or not self.out(g, a, me) or had:
            if s.get("n") and had:
                g.fx.append(dict(t="bed", what="back", at=[*me], say=f"{short(a)} has you. Its bed is its own again."))
            s["n"] = 0
            return
        s["n"] = s.get("n", 0) + 1
        if s["n"] < STAY:
            self.feels(g, a, me, s["n"])
        else:
            s["n"] = 0
            self.lights(g, note, a)

    def feels(self, g, a, bed, n):
        """Somebody is in its bed. Wherever it is, it knows that, and no more than that."""
        w = wits(a)
        if w["blank"]:
            return
        if n < 2:
            g.fx.append(dict(t="bed", what="felt", at=[*bed], say=f"{short(a)} feels somebody in its bed, and comes home."))
        if self.shut_out(g, a, bed):
            a.awake = True
            return self.comes_home(g, a)
        if not a.awake:
            g._rouse(a, dict(pin=bed, how="bed"))
        w = wits(a)
        w.update(pin=bed, how="bed", since=0, look=0, lost=False, tried=w["tried"] if n > 1 else None)

    def lights(self, g, note, a):
        g.behind = [b for b in g.behind if b[0] is not a]
        a.wind, a.commit = None, 0
        g._sweep({c for c, by in g.signed.items() if by is a})
        g.signed = {c: by for c, by in g.signed.items() if by is not a}
        give_up(g, note, "bed")
        if not a.awake:
            g._rouse(a, dict(pin=(g.player.x, g.player.y), how="bed"))
        if spot(a) in g._town_tiles:
            self.put_out(g, a)
        self.moves_in(g, a)
        g.fx.append(dict(t="bed", what="adrift", at=[a.x, a.y], say=f"{short(a)} has no home now. It keeps the power, and when it has lost you it goes to {self.where(g, a)}."))

    # ---------------------------------------------------------------- without a home
    def where(self, g, a) -> str:
        return g._title(a.guest) if a.guest else "sleep outside"

    def moves_in(self, g, a):
        """With whom it will sleep from now on: a room its note links to before any other, one without a guest before one with, then the nearest."""
        links = g.m["graph"]["nodes"].get(a.bears, {}).get("neighbors") or ()
        full, far = Counter(getattr(o, "guest", None) for o in g.actors if o is not a), g._reach(spot(a))
        a.guest = home = None
        for n in sorted((n for n, _ in self.beds(g).values()), key=lambda n: (n not in links, full[n], far.get(self.of(g.holders[n]), 9999), n)):
            if home := self.corner(g, n):
                a.guest = n
                break
        a._home = home
        if getattr(a, "post", None):               # it is out helping somebody, and goes there from here
            a.stood = home or spot(a)

    def corner(self, g, note):
        """Where a guest lies: not on top of its host, and in nobody's way."""
        bed, busy = self.of(g.holders[note]), g._busy() | {tuple(o._home) for o in g.actors if getattr(o, "guest", None)}
        near = lambda c: Senses.far(g, c, bed)
        return min((c for c in g._room(note) if 1 < near(c) < 5 and c not in busy and c not in g.steps and c not in g.marks and g.level.walkable(*c) and spare(c, g.level.walkable)), key=lambda c: (near(c), c), default=None)

    def put_out(self, g, a):
        """Out of a room that is lit: to the nearest ground that is not."""
        far = g._reach(spot(a))
        full = {(o.x, o.y) for o in g.actors} | {(g.player.x, g.player.y)}
        to = min((c for c in far if c not in g._town_tiles and c not in full and c not in g.marks and c not in g.steps and c not in g._gates), key=lambda c: (far[c], c), default=None)
        if to:
            a.x, a.y = to

    def moves_on(self, g, a):
        """The room it was a guest in is lit, or has lost its keeper: the light puts it out, and it goes to the next. Awake and elsewhere, it only knows it has to."""
        was = spot(a)
        self.moves_in(g, a)
        if was not in g._town_tiles:
            return
        g._sweep({c for c, by in g.signed.items() if by is a})
        g._unbind(a)
        a.awake, a.wind, a.open, a.commit = False, None, 0, 0
        if a._home:
            a.x, a.y = a._home
        else:
            self.put_out(g, a)
        g.fx.append(dict(t="bed", what="moves", at=[*was], say=f"The light drives {short(a)} out. It goes to {self.where(g, a)}."))

    # ---------------------------------------------------------------- what is said before you do it
    def soon(self, g, a, bed, left) -> bool:
        """Would it have you before you are done, if it came home from where it is now and nothing held it up?"""
        turns, w = left - 1, wits(a)
        if w["blank"] > turns:
            return False
        if self.shut_out(g, a, bed):
            b = next((b[1] for b in g.behind if b[0] is a), None)
            return (b or self.steps(g, a, bed)) <= turns
        at = spot(a)
        full = {spot(o) for o in g.actors if o is not a and o.allegiance == "monster"} | g._town_tiles
        for k in range(turns + 1):
            with g.as_if([(a, at)], bed):
                if g.sense.would(g, a):
                    return True
            d = bfs_step(g.level, at, bed, full)
            if not d or d == (0, 0):
                return False
            at = g.lap((at[0] + d[0], at[1] + d[1]))
        return False

    @staticmethod
    def steps(g, a, bed) -> int:
        """How far it is from its bed, on foot and through doors."""
        return g._reach(bed).get(spot(a), 99)

    def offer(self, g) -> list:
        me = g.player.x, g.player.y
        note, a = self.beds(g).get(me, ("", None))
        if not note or not self.out(g, a, me) or self.will_have(g, a, me):
            return []
        left = STAY - self.at(g).get("n", 0)
        late, far = self.soon(g, a, me, left), self.steps(g, a, me)
        near = "it would have you before that" if late else f"it feels you and is {many(far, 'step')} off" if far < 99 else "it feels you and finds no way here"
        return [["Space", "wait", None, f"Stay on its bed, {many(left, 'turn')}: {g._title(note)} lights. No power, no life, and {near}", not late]]

    def can(self, g):
        if o := self.offer(g):
            return o
        for bed, (n, a) in sorted(self.beds(g).items()):
            if self.out(g, a, bed) and bed in g._eyes and not self.will_have(g, a, bed) and bed not in g.marks and g.actor_at(*bed) is None and Senses.far(g, bed, (g.player.x, g.player.y)) <= 9 and g.route(bed):
                return [["g", "goto", [*bed], f"Go to the empty bed: stay {STAY} turns, and {g._title(n)} lights", not self.soon(g, a, bed, STAY)]]
        return []

    strike = offer

    def card(self, g, a) -> str:
        """What the page says of it beside its senses."""
        if getattr(a, "bears", None) and a.allegiance == "monster":
            from web.relight import BOONS
            kind = g.subject(a.bears)
            has = f" It still has the {BOONS[kind][0]} of {g._title(a.bears)}." if g._full(a.bears, a) and kind != "bench" else ""
            return f"It has no home, so it cannot mend.{has} It sleeps {'at ' + g._title(a.guest) if a.guest else 'where it loses you'}"
        if (bed := self.of(a)) and self.beds(g).get(tuple(bed), ("", None))[1] is a:
            hard = "Walls do not lose it, but dust does, thrown from its bed while it is open. " if way(a) in ("life", "mind") else ""
            return f"{hard}Lose it and stay {STAY} turns on its bed, and its room lights. That gives no power and no life: it keeps them, and moves in with a neighbour"
        return ""

    def show(self, g, known):
        s, me, out = self.at(g), (g.player.x, g.player.y), []
        for bed, (n, a) in sorted(self.beds(g).items()):
            if bed in known:
                away = self.out(g, a, bed)
                out.append(dict(at=[*bed], title=g._title(n), who=short(a), out=int(away), n=s.get("n", 0) if bed == me else 0, of=STAY,
                                has=int(away and (self.will_have if bed in g._eyes else lambda g, a, _: self.has(g, a))(g, a, bed)), far=self.steps(g, a, bed) if away and bed == me else 0))
        return dict(beds=out) if out else None


TOYS = (Bed,)
