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

from web.marks import CHARGE, ELEMENTS, ORTH, beside, pair, step
from web.toys import Toy
from web.toys.shy import toy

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

    # ---------------------------------------------------------------- what the marks of this turn leave of it
    @staticmethod
    def _without(g, loads, first) -> tuple:
        """(what still lies there, what went off with them) once these have gone off: a charge takes along whatever is loaded in sight."""
        from web.relight import THROW
        left, went = dict(loads), [*first]
        for c in went:
            if left.pop(c, None) == CHARGE:
                went += [n for n in sorted(left) if n not in went and max(abs(n[0] - c[0]), abs(n[1] - c[1])) <= THROW and g._sees(c, n)]
        return left, went

    def _after(self, g, loads) -> tuple:
        """The same for this turn's marks: they go off before anybody moves, and before anything is looked at here."""
        now = (g.ahead() or [{}])[0]
        return self._without(g, loads, [c for c in sorted(loads) if any(now.get(t, (0,))[0] for t in (c, *beside(c)))])

    # ---------------------------------------------------------------- shut out
    def _pulls(self, g, a, loads=None):
        """What this one would throw or set off, as you stand: the nearest thing that keeps it from drawing on you. None if it can draw,
        cannot reach you anyway, or is not free to act."""
        if a.allegiance != "monster" or a.wind or a.open > 0 or any(getattr(a, k, 0) for k in ("rest", "lull", "down", "_staggered")):
            return None
        me, loads = g.prey(a), g.loads if loads is None else loads
        by = {e: [c for c in sorted(loads) if loads[c] == e and me in self._line(g, c)] for _, e in a.score}
        if not all(by.values()) or not g._drawn(a, a.score[0][0]):
            return None
        return min(by[a.score[0][1]], key=lambda c: (max(map(abs, g.off((a.x, a.y), c))), c))

    def _next(self, g) -> list:
        """[(who, what it sets off)] at the end of this turn if you stay, one after the other as they will act. Nobody the marks of this
        turn catch, or what they set off sweeps along or freezes. Whoever falls to them lies there, and may go off with something in line."""
        now, loads = (g.ahead() or [{}])[0], g.loads
        (left, went), out, was = self._after(g, loads), [], self.at(g).get("was", loads)
        blasts = [g.goes(c, loads[c], c, ride=False) for c in went]
        left.update({(a.x, a.y): a.score[0][1] for a in g.actors if a.allegiance == "monster" and hasattr(a, "score")
                     and (n := now.get((a.x, a.y), (0,))[0]) and g.takes(a, n) >= a.hp})
        for c in sorted(left):
            if c in left and was.get(c) != left[c] and (w := self._clash(g, c, left[c], c, left)):
                blasts.append(w)
                left, _ = self._without(g, left, [c, w["mate"]])
        for a in g.actors:
            if not getattr(a, "awake", False) or not hasattr(a, "score") or now.get((a.x, a.y), (0,))[0]:
                continue
            if any(id(a) in w["froze"] or w["stand"][id(a)] != (a.x, a.y) for w in blasts) or (c := self._pulls(g, a, left)) is None:
                continue
            out.append((a, c))
            left, _ = self._without(g, left, [c])
        return out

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
    def _stays(self, g, c, e, own=None) -> dict | None:
        """What will lie about when the lines are looked at, with this come to rest here. None if this is gone by then."""
        left, _ = self._after(g, {**{t: v for t, v in g.loads.items() if t != own}, c: e})
        return left if c in left and not self._taken(g, c, e) else None

    @staticmethod
    def _taken(g, c, e) -> bool:
        """May somebody use it up first? One about to lay the last colour of its attack does (web/toys/hands.py), if what lies beside
        the one it is after undoes that colour. All of it can be seen on the page, and rather no word than a false one."""
        return any(getattr(a, "wind", None) and a.commit == 2 and len(a.score) > 1 and pair(a.score[-1][1]) == e
                   and max(map(abs, g.off(g.prey(a), c))) < 2 for a in g.actors if a.allegiance == "monster")

    def _meets(self, g, c, e, own=None, loads=None):
        """The nearest thing of this colour that something of it would find, resting here: (where, the squares between)."""
        loads = {t for t, v in (g.loads if loads is None else loads).items() if v == e and t != own and t != c}
        found = [(i, t, line[:i]) for way in ORTH for line in [self._along(g, c, way, MEET)] for i, t in enumerate(line) if t in loads]
        return min(found)[1:] if found else None

    def _clash(self, g, c, e, own=None, loads=None) -> dict | None:
        """What happens if something of this colour comes to rest here: as `goes`, both of them and what is between, and `mate`, the other one."""
        if not (met := self._meets(g, c, e, own, loads)):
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
        left, damp, gone = step(g.marks, g.wet(), g.law)
        laid = g._fit(left, damp, me, g._seeds(w["seeds"]), {*stand.values()})
        shy = toy("shy")
        foes = [a for a in g.actors if g.hostile(g.player, a) and getattr(a, "awake", False)]
        with g.as_if([(a, stand[id(a)]) for a in foes]):
            def due(marks, froze):
                off, then = shy.after(g, marks, damp, froze | shy.frozen(gone, stand))
                with g.as_if([(w["who"], w["to"]) for w in off]):
                    return [g.feels(a, then.get((a.x, a.y), (0,))[0], wait=1) for a in foes]
            return [(a, n - o) for a, n, o in zip(foes, due(left if laid is None else laid, w["froze"]), due(left, set())) if n > o]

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
        if "was" not in self.at(g) or (left := self._stays(g, c, element, own)) is None or not (met := self._meets(g, c, element, own, left)):
            return ""
        return "" if self._taken(g, met[0], element) else f", in line with other {ELEMENTS[element]}: both go off"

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
            if (left := self._stays(g, c, e, own)) is None:
                continue                           # it would be gone before it did anything
            w = self._clash(g, c, e, own, left) if "was" in self.at(g) else None
            if w and not self._taken(g, w["mate"], e) and (hurt := self._harm(g, w)):
                out.append([*do, f"{words} {ELEMENTS[e]}: both go off, {sum(n for _, n in hurt)} next turn to " + " and ".join(a.name.split(" of ")[0] for a, _ in hurt), True])
            elif w is None and e in theirs and me in self._line(g, c) and me not in self.closes(g, e):
                out.append([*do, (f"Shove the {g.lying(own)} there" if own else "Set your crystal down") + f": no attack in {ELEMENTS[e]} is drawn on you here", False])
        return out

    def hand(self, arg):
        return "lay"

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
        from web.relight import BODY
        foes = [a for a in g.actors if getattr(a, "awake", False) and hasattr(a, "score") and g.hostile(g.player, a) and (a.x, a.y) in g._eyes]
        use, loads = {e for a in foes for _, e in a.score}, g.loads
        lines = [[[*c], loads[c], [[*t] for t in self._line(g, c) if t in known]] for c in sorted(loads) if loads[c] in use and c in known]
        holes = sorted({(*t, e) for _, e, line in lines for x, y in line for t in [(x, y)]
                        if BODY.whole(g, t)[1] and not g.marks.get(t, ((0,) * 6,))[0][e] and any(g.marks.get((x + i, y + j), ((0,) * 6,))[0][e] for i, j in ORTH)})
        return dict(lines=lines, holes=[[*h] for h in holes], tug=[[a.x, a.y, *c] for a, c in self._next(g) if a in foes and c in known]) if lines else None


TOYS = (Lines,)
