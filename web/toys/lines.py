"""One colour to a line. Whatever lies loaded, a crystal or a body, closes its own square and four each way along its row and column, until
something solid, to its own colour: no attack is drawn in that colour there, nobody's. Marks that are there already stay, and what is
thrown or struck back is no drawing: it lands all the same.

    shut out    a creature with no colour left for the square it is after throws what closes it, if it lies beside it, or else pulls at the
                line and sets it off where it lies. That was its turn, and it can do it once for each thing that lies there
    the clash   what comes to rest in line with another of its colour, up to six apart and nothing solid between, goes off with it, and so
                does every square between. How it came there does not matter: shoved, pulled, sent flying, set down, or fallen dead

Everything that goes off here is a burst like any other (`goes` in web/relight.py), and is seen for a turn first.
"""
from __future__ import annotations

from web.marks import ELEMENTS, ORTH, forecast, step
from web.toys import Toy

FAR, MEET = 4, 6                      # how far it closes a line, and how far apart two of a colour still find each other
WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1)}


class Lines(Toy):
    name = "lines"

    @staticmethod
    def _along(g, c, way, n) -> list:
        """The squares that way, until something solid."""
        out = []
        for _ in range(n):
            c = g.lap((c[0] + way[0], c[1] + way[1]))
            if not g.level.walkable(*c):
                break
            out.append(c)
        return out

    def _line(self, g, c) -> list:
        return [c, *(t for way in ORTH for t in self._along(g, c, way, FAR))]

    def closes(self, g, element):
        return {t for c, e in g.loads.items() if e == element for t in self._line(g, c)}

    # ---------------------------------------------------------------- shut out
    def _pulls(self, g, a):
        """What this one would throw or set off, as you stand: the nearest thing that keeps it from drawing on you. None if it can draw,
        cannot reach you anyway, or is not free to act."""
        if a.allegiance != "monster" or a.wind or a.open > 0 or any(getattr(a, k, 0) for k in ("rest", "lull", "down", "_staggered")):
            return None
        me, loads = g.prey(a), g.loads
        by = {e: [c for c in sorted(loads) if loads[c] == e and me in self._line(g, c)] for _, e in a.score}
        if not all(by.values()) or not g._drawn(a, a.score[0][0]):
            return None
        return min(by[a.score[0][1]], key=lambda c: (max(map(abs, g.off((a.x, a.y), c))), c))

    def leads(self, g, a):
        if (c := self._pulls(g, a)) is None:
            return False
        if g.prey(a) == (g.player.x, g.player.y) and g._hurl(a):
            return True
        g.log(f"{a.name} is shut out, and pulls at the line.")
        g.fx.append(dict(t="tug", at=[a.x, a.y], to=[*c], what=g.loads[c]))
        self._off(g, g.goes(c, g.loads[c], c, ride=False), c)
        return True

    @staticmethod
    def _off(g, would, *own):
        """It goes off now, and what it lays is on the floor before your next turn, as when you do it."""
        kept, g.sown = g.sown, []
        g._let_go(would, *own)
        g._reap()
        g.sown = kept + g.sown

    # ---------------------------------------------------------------- the clash
    def _meets(self, g, c, e, own=None):
        """The nearest thing of this colour that something of it would find, resting here: (where, the squares between)."""
        loads = {t for t, v in g.loads.items() if v == e and t != own and t != c}
        found = [(i, t, line[:i]) for way in ORTH for line in [self._along(g, c, way, MEET)] for i, t in enumerate(line) if t in loads]
        return min(found)[1:] if found else None

    def _clash(self, g, c, e, own=None) -> dict | None:
        """What happens if something of this colour comes to rest here: as `goes`, both of them and what is between, and `mate`, the other one."""
        if not (met := self._meets(g, c, e, own)):
            return None
        (o, mid), w = met, g.goes(c, e, own, ride=False)
        if all(t != o for t, _ in w["lit"]):       # charge has leapt there by itself
            with g.as_if([(a, w["stand"][id(a)]) for a in g.actors]):
                v = g.goes(o, e, o, ride=False)
            w = dict(w, lit=w["lit"] + v["lit"], seeds=w["seeds"] + v["seeds"], stand=v["stand"], froze=w["froze"] | v["froze"])
        full = {t for t, *_ in w["seeds"]}
        return dict(w, seeds=w["seeds"] + [(t, e, g.force()) for t in mid if t not in full], mate=o)

    @staticmethod
    def _harm(g, w) -> list:
        """[(creature, what that would add to its next turn)], reckoned as `goes` does."""
        me, stand = (g.player.x, g.player.y), w["stand"]
        left, damp, _ = step(g.marks, g.wet(), g.law)
        laid = g._fit(left, damp, me, g._seeds(w["seeds"]), {*stand.values()})
        was, now = ((forecast(m, damp, g.law) or [{}])[0] for m in (left, left if laid is None else laid))
        foes = [a for a in g.actors if g.hostile(g.player, a) and getattr(a, "awake", False)]
        with g.as_if([(a, stand[id(a)]) for a in foes]):
            due = lambda gone, a: g.feels(a, gone.get((a.x, a.y), (0,))[0], wait=1)
            return [(a, n) for a in foes if (n := due(now, a) - due(was, a)) > 0]

    def turn(self, g):
        at, now = self.at(g), g.loads
        was = at.get("was", now)                   # what lay about when you came has long been at rest
        for c in sorted(now):
            if was.get(c) != now[c] and g.loads.get(c) == now[c] and (w := self._clash(g, c, now[c], c)):
                g.fx.append(dict(t="clash", at=[*c], to=[*w["mate"]], what=now[c]))
                self._off(g, w, c, w["mate"])
        at["was"] = g.loads

    def rests(self, g, c, element, own=None) -> str:
        """What the page adds to anything that would leave a loaded thing lying here."""
        return f", in line with other {ELEMENTS[element]}: both go off" if "was" in self.at(g) and self._meets(g, c, element, own) else ""

    # ---------------------------------------------------------------- what you can do about it
    def _room(self, g, c) -> bool:
        return g.held is not None and c not in g.loads and c not in g.steps and c not in g._gates and c not in g.system("sacrifice").shrines

    def strike(self, g):
        me, out, foes = (g.player.x, g.player.y), [], [a for a in g.actors if g.hostile(g.player, a) and getattr(a, "awake", False) and hasattr(a, "score")]
        theirs = {e for a in foes for _, e in a.score}
        puts = [(["p " + k, "shove", k], f"Shove the {g.lying(w['at'])} into line with other", w["to"], w["element"], w["at"]) for k, d in WAYS.items()
                if (w := g.heft(*d)) and w["kind"] == "body" and w["foe"] is None]
        if self._room(g, me):
            puts.append((["e", "use", [self.name, "set"]], "Set your crystal down in line with other", me, g.held, None))
        for do, words, c, e, own in puts:
            w = self._clash(g, c, e, own) if "was" in self.at(g) else None
            if w and (hurt := self._harm(g, w)):
                out.append([*do, f"{words} {ELEMENTS[e]}: both go off, {sum(n for _, n in hurt)} next turn to " + " and ".join(a.name.split(" of ")[0] for a, _ in hurt), True])
            elif w is None and e in theirs and me in self._line(g, c) and me not in self.closes(g, e):
                out.append([*do, (f"Shove the {g.lying(own)} there" if own else "Set your crystal down") + f": no attack in {ELEMENTS[e]} is drawn on you here", False])
        return out

    def do(self, g, arg):
        me = g.player.x, g.player.y
        if arg != "set" or not self._room(g, me):
            return g.log("You cannot set a crystal down here now.")
        g.system("structures").crystals[me] = 0
        g.level.__dict__.setdefault("bodies", {})[me], g.held = g.held, None
        g.log(f"You set down the crystal of {ELEMENTS[g.loads[me]]}.")
        g.pass_turn()

    def show(self, g, known):
        """Only the colours of whoever is awake: [what closes it, colour, squares], where an attack has a hole for it, and who pulls next."""
        foes = [a for a in g.actors if getattr(a, "awake", False) and hasattr(a, "score") and g.hostile(g.player, a) and (a.x, a.y) in g._eyes]
        use, loads = {e for a in foes for _, e in a.score}, g.loads
        lines = [[[*c], loads[c], [[*t] for t in self._line(g, c) if t in known]] for c in sorted(loads) if loads[c] in use and c in known]
        holes = sorted({(*t, e) for _, e, line in lines for x, y in line for t in [(x, y)]
                        if not g.marks.get(t, ((0,) * 6,))[0][e] and any(g.marks.get((x + i, y + j), ((0,) * 6,))[0][e] for i, j in ORTH)})
        return dict(lines=lines, holes=[[*h] for h in holes], tug=[[a.x, a.y, *c] for a in foes if (c := self._pulls(g, a)) and c in known]) if lines else None


TOYS = (Lines,)
