"""Keepers that are too much for you as you are, and what you can know about them beforehand. What makes each one so is in web/heavy/.

In every world one room in four or so is held by one, never the first ones you come to, and never so many that you could not open the way down without them.
You see a sign by the room from outside, and that is a hint. The rule itself you know once you have seen it at work, or somebody has told you (`know`).
Whoever lights such a room gets what is in it twice.

And it does not go on for ever. Every attack on you after which it is no worse off than it ever was in this fight counts: it rests less, it strikes wider, and after ENOUGH
of them it throws you out of its room. That never kills you, but a part of you is injured by it: your legs, or if nothing is left in them, the next. Hurt it more than you had so far and the count begins again; walk out of its reach and it is forgotten. All of it is said beforehand.
"""
from __future__ import annotations

import re
import zlib

from web.heavy import BURDENS
from web.toys import Toy

LEAST = 3                             # how hard such a one is at the very least
ENOUGH = 6                            # after how many attacks that found it no worse off it throws you out


def burden(a):
    return BURDENS.get(getattr(a, "burden", ""))


def know(g, a) -> bool:
    """Somebody told you, or you saw it for yourself: from now on its rule is on the page, wherever you meet that burden. True if it was news."""
    known = g.__dict__.setdefault("heavy_known", [])
    if not burden(a) or a.burden in known:
        return False
    known.append(a.burden)
    g.fx.append(dict(t="heavy", what="known", at=[a.x, a.y], say=f"{a.name[0].upper()}{a.name.split(' of ')[0][1:]}. {burden(a).rule}"))
    return True


def told(g, text) -> list:
    """The burdens whose rule stands in this text and was news to you. From now on you know them."""
    new = untold(g, text)
    g.__dict__.setdefault("heavy_known", []).extend(new)
    return new


def untold(g, text) -> list:
    return [k for k, b in BURDENS.items() if f"{b.word}: {b.rule}" in text and k not in g.__dict__.get("heavy_known", ())]


class Heavy(Toy):
    name = "heavy"

    def those(self, g) -> list:
        return [a for a in g.actors if burden(a) and a.hp > 0 and a.allegiance == "monster"]

    # ---------------------------------------------------------------- who, and where
    def place(self, g, rooms):
        s = self.at(g)
        s["doors"] = {}
        far = g._reach((g.player.x, g.player.y))
        order = sorted((n for n in rooms if n in g.holders and not g.holders[n].is_boss and n not in g.lands.get(g.land, {}).get("court", ())), key=lambda n: (min((far.get(c, 9999) for c in rooms[n]), default=9999), n))
        want = min(len(order) // 4 + (len(order) > 2), len(order) - 4 if len(order) > 6 else 1 if len(order) > 2 else 0)
        used = []
        for n in sorted(order[len(order) // 3:], key=lambda n: zlib.crc32(f"{g.seed}:heavy:{n}".encode())):
            if len(used) >= want:
                break
            a, room = g.holders[n], set(rooms[n])
            fit = sorted((k for k, b in BURDENS.items() if k not in used and b.fits(g, a, room)), key=lambda k: (k in g.__dict__.get("heavy_met", ()), zlib.crc32(f"{n}:{k}".encode())))
            if fit:
                self.load(g, a, fit[0], room)
                used.append(fit[0])
        g.__dict__.setdefault("heavy_met", []).extend(k for k in used if k not in g.__dict__.get("heavy_met", ()))

    def load(self, g, a, k, room):
        """Give this one that burden."""
        a.burden = k
        g.__dict__.setdefault("burdened", set()).add(a.source)      # the way down never asks for this room: see `lamps`
        a.name = re.sub(r"^((?:the )?)", lambda m: m[1] + BURDENS[k].word + " ", a.name, count=1)
        g._arm(a, max(LEAST, a.danger))
        BURDENS[k].place(g, a, room)
        out = self.door(g, room)
        if out:
            self.at(g)["doors"][a.source] = [*out]

    @staticmethod
    def door(g, room):
        """The tile outside where one stands before going in: before the threshold, or the first one on the walk from where you came in."""
        way = [p for p, to in sorted(g.sills.items()) if to in room]
        if way:
            near = [(way[0][0] + i, way[0][1] + j) for i, j in ((0, 1), (1, 0), (-1, 0), (0, -1))]
            return next((c for c in near if g.level.walkable(*c) and c not in g.steps and c not in room), None)
        far = g._reach((g.player.x, g.player.y))
        edge = [(x + i, y + j) for x, y in room for i, j in ((0, 1), (1, 0), (-1, 0), (0, -1)) if (x + i, y + j) not in room and (x + i, y + j) in far and (x + i, y + j) not in g._gates]
        return min(edge, key=lambda c: (far[c], c), default=None)

    # ---------------------------------------------------------------- the hooks, handed on
    def arms(self, g, a):
        if b := burden(a):
            b.arm(g, a)

    def turn(self, g):
        for a in self.those(g):
            if not a.awake:
                a.stir, a.low = 0, a.hp
            burden(a).world(g, a)

    def leads(self, g, a):
        return bool((b := burden(a)) and a.allegiance == "monster" and b.leads(g, a))

    def aims(self, g, a):
        return b.aims(g, a) if (b := burden(a)) and a.allegiance == "monster" else None

    def felt(self, g, a, n, how, wait):
        return b.takes(g, a, n, how, wait) if n > 0 and (b := burden(a)) else n

    def hurt(self, g, a, n, how):
        if b := burden(a):
            b.hurt(g, a, n, how)

    def tells(self, g, wounds):
        return "".join(burden(a).tells(g, a, wounds) for a in self.those(g) if a.awake and a.allegiance == "monster")

    def blown(self, g, gone):
        for a in self.those(g):
            burden(a).blown(g, a, gone)

    def over(self, g, a):
        if not (b := burden(a)) or a.allegiance != "monster":
            return
        b.over(g, a)
        self.count(g, a)

    def count(self, g, a):
        """An attack of its is over. Is it any worse off?"""
        b = burden(a)
        if g.prey(a) != (g.player.x, g.player.y) or a.hp <= 0:
            return                             # it was after somebody else
        a.stir = 0 if self.worse(a) or b.gains(g, a) else getattr(a, "stir", 0) + 1
        a.open = max(1, a.open - a.stir // 2) if a.open else 0
        if a.stir == ENOUGH // 2:
            know(g, a)                         # so much you have seen by now
        if a.stir >= ENOUGH:
            self.throw(g, a)

    @staticmethod
    def worse(a) -> bool:
        """Has it less life than it ever had in this fight?"""
        was, a.low = getattr(a, "low", a.max_hp), min(getattr(a, "low", a.max_hp), a.hp)
        return a.low < was

    def throw(self, g, a):
        """It has had enough of you. You lie before its room, and it is back in its bed, whole."""
        from web.relight import BODY
        p, door, name = g.player, self.at(g).get("doors", {}).get(a.source), a.name.split(" of ")[0]
        if g.firm():
            a.stir = 0
            return g.stops(a, f"{name} would throw you out, and you do not budge. It has to begin again.")
        g.fx.append(dict(t="heavy", what="out", at=[p.x, p.y], say=f"{name} throws you out. Nothing you did to it has held: get something ready, or leave it be."))
        BODY.lame(g, a)
        if door and g.holders.get(a.source) is a and (a.x, a.y) in (room := set(g._room(a.source))):
            far = g._reach(tuple(door))
            to = min((c for c in far if g.level.walkable(*c) and c not in room and c not in g.marks and c not in g.steps and c not in g._gates and g.actor_at(*c) is None), key=lambda c: (far[c], c), default=None)
            if to:
                p.x, p.y = to
                g._arrive()
                if not g.fair():               # the fight is over, and what it left on the ground must not shut you in where you were put
                    g.marks = {}
        for o in [a, *(o for o in g.actors if getattr(o, "lord", None) is a)]:
            o.awake, o.wind, o.commit, o.open = False, None, 0, 0
        a.hp, a.stir, a.low = a.max_hp, 0, a.max_hp
        g._go_home(a)

    def wider(self, g, a, tiles):
        """One square further out all round for every two attacks that came to nothing, as long as you are in its room: it wants you out, and you are going."""
        on = getattr(a, "stir", 0) and burden(a) and a.allegiance == "monster" and (g.player.x, g.player.y) in g._room(a.source)
        for _ in range(a.stir // 2 if on else 0):
            tiles = {**{(x + i, y + j): late for (x, y), late in sorted(tiles.items()) for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0))
                        if g.level.walkable(x + i, y + j) and (x + i, y + j) != (a.x, a.y) and (x + i, y + j) not in g.steps}, **tiles}
        return tiles

    # ---------------------------------------------------------------- what the page gets
    @staticmethod
    def warn(g, n) -> str:
        if n < 2:
            return ""
        from web.relight import BODY
        left, (part, life) = ENOUGH - n, BODY.yields(g)
        firm = ". But not if you stand still" * any(i.firm(g) for i in BODY.has(g))
        cost = "your Stand-in is gone" if g.standins else f"your {part} give{'s' * (part[-1] != 's')} way, for {life}"
        return f"{n} attacks, and it is no worse off." + (f" {'One more' if left == 1 else f'{left} more'} and it throws you out: {cost}{firm}." if left < 4 else " It strikes wider and rests less.")

    def show(self, g, known):
        from web.relight import tag           # it is what loads this file
        told, out = g.__dict__.get("heavy_known", []), []
        doors = self.at(g).get("doors", {})
        for a in self.those(g):
            b, sure, seen, door = burden(a), a.burden in told, (a.x, a.y) in g._eyes, doors.get(a.source)
            by = door and tuple(door) in known and g.holders.get(a.source) is a
            if not (seen or by or sure and a.awake):
                continue
            stir = getattr(a, "stir", 0) if a.awake else 0
            o = dict(stir=stir, warn=self.warn(g, stir), id=tag(a), note=a.source, kind=a.burden, word=b.word, knows=sure, asleep=not a.awake)
            if by:
                o.update(door=door, sign=b.sign, **{"out": b.outside(g, a)})
            if seen or sure and a.awake:
                o.update(at=[a.x, a.y], more=b.shows(g, a))
            if sure:
                o.update(rule=b.rule, says=b.says(g, a))
            out.append(o)
        return dict(list=out) if out else None


TOYS = (Heavy,)
