"""Keepers that are too much for you as you are, and what you can know about them beforehand. What makes each one so is in web/heavy/.

In every world one room in four or so is held by one, never the first ones you come to, and never so many that you could not open the way down without them.
You see a sign by the room from outside, and that is a hint. The rule itself you know once you have seen it at work, or somebody has told you (`know`).
Whoever lights such a room gets what is in it twice.
"""
from __future__ import annotations

import re
import zlib

from web.heavy import BURDENS
from web.toys import Toy

LEAST, SEES = 3, 7                    # how hard such a one is at the very least; from how far you make out the sign by its room


def burden(a):
    return BURDENS.get(getattr(a, "burden", ""))


def know(g, a) -> bool:
    """Somebody told you, or you saw it for yourself: from now on its rule is on the page, wherever you meet that burden. True if it was news."""
    known = g.__dict__.setdefault("heavy_known", [])
    if not burden(a) or a.burden in known:
        return False
    known.append(a.burden)
    g.fx.append(dict(t="heavy", what="known", at=[a.x, a.y], say=f"{a.name.split(' of ')[0]}. {burden(a).rule}"))
    return True


class Heavy(Toy):
    name = "heavy"

    def those(self, g) -> list:
        return [a for a in g.actors if burden(a) and a.hp > 0 and a.allegiance == "monster"]

    # ---------------------------------------------------------------- who, and where
    def place(self, g, rooms):
        s = self.at(g)
        s["doors"] = {}
        far = g._reach((g.player.x, g.player.y))
        order = sorted((n for n in rooms if n in g.holders and not g.holders[n].is_boss), key=lambda n: (min((far.get(c, 9999) for c in rooms[n]), default=9999), n))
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
        a.name = re.sub(r"^((?:the )?)", lambda m: m[1] + BURDENS[k].word + " ", a.name, count=1)
        g._arm(a, max(LEAST, a.danger))
        BURDENS[k].place(g, a, room)
        out = self.door(g, room)
        if out:
            self.at(g)["doors"][a.source] = [*out]

    @staticmethod
    def door(g, room):
        """The tile outside where one stands before going in: before the threshold, or the first one on the walk from where you came in."""
        way = [p for p, to in sorted(g.steps.items()) if to in room]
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

    def blown(self, g, gone):
        for a in self.those(g):
            burden(a).blown(g, a, gone)

    def over(self, g, a):
        if b := burden(a):
            b.over(g, a)

    # ---------------------------------------------------------------- what the page gets
    def show(self, g, known):
        from web.relight import tag           # it is what loads this file
        told, out = g.__dict__.get("heavy_known", []), []
        doors = self.at(g).get("doors", {})
        for a in self.those(g):
            b, sure, seen, door = burden(a), a.burden in told, (a.x, a.y) in g._eyes, doors.get(a.source)
            by = door and tuple(door) in known and g.holders.get(a.source) is a
            if not (seen or by):
                continue
            o = dict(id=tag(a), note=a.source, kind=a.burden, word=b.word, knows=sure, asleep=not a.awake)
            if by:
                o.update(door=door, sign=b.sign, **{"out": b.outside(g, a)})
            if seen or sure:
                o.update(at=[a.x, a.y], more=b.shows(g, a))
            if sure:
                o.update(rule=b.rule, says=b.says(g, a))
            out.append(o)
        return dict(list=out) if out else None


TOYS = (Heavy,)
