"""A dark room's own words: what somebody wrote there tells you how to win over whoever holds the room, before you wake it.

In two dark rooms of a land a line of the room's note lies on the floor, as near to its keeper as one can come at a walk without waking it. It lies there only
while that one sleeps: awake it has its words about it, and once it has lost you and sleeps again, so do they. Step on them, and you know its temper, and the rule
of its burden if it has one. Once, right beside it, you can say them back (`Allies.woo`): one step towards winning it, never the last.

The words come through `g._weave_note`, as every line of a note does, so what the vault hides is not in them. Which rooms, the first game says (runtime/marginalia.py).
"""
from __future__ import annotations

from runtime.senses import LIFE, MIND, SIGHT, SMELL
from web.marks import ORTH
from web.toys import Toy
from web.toys.allies import TEMPERS, near, need, tag
from web.toys.heavy import burden
from web.toys.senses import NEAR, WAKES, ears, profile

MOST = 2                              # in how many rooms of a land some lie
SEEN = 6                              # from no further off than this one sees the tag that comes to hang over it


class Words(Toy):
    name = "words"

    # ---------------------------------------------------------------- where they lie
    def place(self, g, rooms):
        old, lie = g.system("marginalia").ground, self.at(g)
        first, busy = [*old.values()], g._busy() | set(g.sills.values()) | set(g.system("history").ground)
        old.clear()                                # which only ever said a line, and that was all
        some = sorted(n for n in rooms if n in g.holders and getattr(g.holders[n], "temper", "") and getattr(g.holders[n], "burden", "") != "deaf")
        self.rng(g).shuffle(some)
        for n in sorted(some, key=lambda n: n not in first):
            if len(lie) < MOST and (c := self.spot(g, g.holders[n], set(rooms[n]), busy)):
                lie[c] = n
        lie["had"] = {}                            # {note: [its words, have you said them back]}

    @staticmethod
    def stirs(g, a, c) -> bool:
        """Would it wake of somebody who comes to this square at a walk? As `Senses.wakes` has it."""
        d, r, know = near(g, a, c), profile(a).ranges, g.system("knowledge")
        return d < 2 or d <= WAKES and (a.x, a.y) in know._whole(g, *c, know._sight(g)) and (d <= ears(a, 1, 2) or d <= r.get(SIGHT, 0) // 2 or d <= r.get(SMELL, 0) // 4 or any(d <= min(NEAR, r[m]) // 2 for m in (LIFE, MIND) if m in r))

    def spot(self, g, a, room, busy):
        """The square nearest to it that one comes to from outside without waking it, if it can be one from which one sees it, and none on a way in. None if there is no such square."""
        # ponytail: goes by the bed it is laid in. A keeper that has been moved in its sleep may be nearer to its words, or further off
        quiet = {c for c in room if g.level.walkable(*c) and not self.stirs(g, a, c)}
        far = {c: 0 for c in quiet if c in g.sills.values() or any((n := (c[0] + i, c[1] + j)) not in room and g.level.walkable(*n) for i, j in ORTH)}
        edge = sorted(far)
        for c in edge:
            for i, j in ORTH:
                if (n := (c[0] + i, c[1] + j)) in quiet and n not in far:
                    far[n] = far[c] + 1
                    edge.append(n)
        know, him = g.system("knowledge"), (a.x, a.y)
        out = lambda c: near(g, a, c) > SEEN or him not in know._whole(g, *c, know._sight(g))      # what it tells is seen on the one asleep
        return min((c for c in far if far[c] > 1 and c not in busy), key=lambda c: (out(c), near(g, a, c), -far[c], c), default=None)

    def here(self, g, c):
        """Whose words can be read on this square now?"""
        a = g.holders.get(self.at(g).get(c))
        return a if a and a.allegiance == "monster" and not a.awake else None

    # ---------------------------------------------------------------- reading them, and saying them back
    def entered(self, g, c):
        if a := self.here(g, c):
            n = self.at(g).pop(c)
            self.at(g)["had"][n] = [g._weave_note(n, salt="words") or g._title(n), False]
            known = g.__dict__.setdefault("heavy_known", [])
            if burden(a) and a.burden not in known:      # without the sentence `know` says
                known.append(a.burden)
            g.fx.append(dict(t="words", what="read", at=[*c], b=tag(a)))

    def lies(self, g, c):
        return "read its own words" if self.here(g, c) else ""

    def ready(self, g, a) -> bool:
        """Can you say them back to it now? Not if that alone would win it."""
        had = self.at(g).get("had", {}).get(a.source)
        return bool(had) and not had[1] and near(g, a, (g.player.x, g.player.y)) == 1 and need(a) - a.won > 1

    def said(self, g, a):
        self.at(g)["had"][a.source][1] = True
        g.fx.append(dict(t="words", what="said", at=[a.x, a.y], b=tag(a)))

    # ---------------------------------------------------------------- what the page gets
    def show(self, g, known):
        """Where some lie, and whose you have: [who, its temper, the words, what wins it, can they still be said, its rule]."""
        s, him = self.at(g), {a.source: a for a in g.actors if a.allegiance == "monster" and (a.x, a.y) in known}
        lie = [[*c, g.holders[n].score[0][1]] for c, n in s.items() if c in known and self.here(g, c)]
        have = [[tag(a), a.temper, line, TEMPERS[a.temper][1], not said and need(a) - a.won > 1, burden(a).rule if burden(a) else ""]
                for n, (line, said) in s.get("had", {}).items() if (a := him.get(n)) and g.holders.get(n) is a]
        return dict(lie=lie, have=have) if lie or have else None


TOYS = (Words,)
