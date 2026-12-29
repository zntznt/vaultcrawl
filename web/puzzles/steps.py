"""A wound-up figure of paper that strikes at whoever comes near, and has to come to rest on its ring without having touched you.

It is one of them: its blows are the figures of `web/figures.py`, laid as theirs are (`Relit._drawn`), and the step after them is theirs
(`Feet._way`, `Feet._goes`, `Relit._send`). Down a line it runs two squares, after a wall it is thrown one back, after a sweep it stays,
and the last blow that is laid decides: if you are on none of its lines when the line is due, that blow does not come, and the one before
counts. What it meets stops it, or goes off, or is hurt. Only two things are its own: the blows are paper, so they do no harm and lie on
no ground but here (`o["paper"]`), and if one touches you it goes back to where it began. It never leaves its mat.
"""
from __future__ import annotations

from collections import deque

from runtime.entities import Actor
from web.figures import CLOCK, ORTH, REACH, SMALL
from web.puzzles import Puzzle

KEY, WAY = "puzzle:steps", {}                          # WAY: which way each blow sends it, by where it was aimed: asked once
FIRST = {1: "wall", 2: "sweep", 3: "wall"}            # the blow before the line, which is always the last
WANT = {1: (2, {"back"}, 0, 12), 2: (3, {"cut"}, 3, 18), 3: (3, {"cut", "back"}, 4, 20)}      # how many attacks it takes, what it cannot be done without, how many screens, the most turns
NOWHERE = (-99, -99)
gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
add = lambda c, d, n=1: (c[0] + d[0] * n, c[1] + d[1] * n)


def feet():
    from web.toys import TOYS                         # it is what loads this file
    return next(t for t in TOYS if t.name == "feet")


class Mat:
    """The same arithmetic on bare squares, to work it out with: what the figure does on this ground, and whether you can bring it about."""
    def __init__(self, g, floor, first):
        self.g, self.floor, self.first, self.had = g, set(floor), first, {}
        self.near = {c: [c, *(t for d in CLOCK if (t := add(c, d)) in self.floor and ((c[0] + d[0], c[1]) in self.floor or (c[0], c[1] + d[1]) in self.floor))] for c in self.floor}

    def way(self, shape, f, goal) -> tuple:
        if (k := (shape, goal[0] - f[0], goal[1] - f[1])) not in WAY:
            WAY[k] = feet()._way(self.g, Actor(0, 0, "&", "", 1, 1, 0), shape, k[1:])
        return WAY[k]

    def goes(self, f, foot, you=None) -> tuple:
        for _ in range(foot[1]):
            t = add(f, foot[0])
            if t not in self.floor or t == you:
                break
            f = t
        return f

    def sees(self, a, b, it) -> bool:
        n = gap(a, b)
        return all((c := (round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n))) in self.floor and c != it for i in range(1, n))

    def blow(self, shape, f, you) -> set:
        """What `Relit._drawn` would mark."""
        if (k := (shape, f, you)) not in self.had:
            out = SMALL[shape](f, you, ()) if gap(f, you) <= REACH and self.sees(f, you, f) else ()
            self.had[k] = {c for c in out if c in self.floor and c != f and (self.sees(f, c, f) or self.sees(you, c, f))} if you in out else set()
        return self.had[k]

    def leads(self, f, no="") -> list:
        """Where one attack can end, whoever stands where. `no`: without being cut short, or without being thrown back."""
        if (f, no) in self.had:
            return self.had[f, no]
        out = set()
        for d in CLOCK:
            t = self.goes(f, (d, 2))
            if gap(f, t) == 2 or gap(f, t) == 1 and no != "cut":
                out.add(t)
        if self.first == "wall" and no != "back":
            out |= {self.goes(f, (d, 1)) for d in ORTH}
        self.had[f, no] = sorted(out - {f})
        return self.had[f, no]

    def depth(self, f, no="", most=99) -> dict:
        """{square: the fewest attacks that bring it there}, as far as `most` of them go."""
        far, edge = {f: 0}, [f]
        for c in edge:
            for t in self.leads(c, no) if far[c] < most else ():
                if t not in far:
                    far[t] = far[c] + 1
                    edge.append(t)
        return far

    def after(self, s) -> list:
        """Every way one turn can go: [(where you step, how it then stands)]. How it stands: (it, you, what it is about, more).
        `o`: open for so many turns; `1`: its first blow is laid, at that square; `2`: so is the last. None where paper touches you."""
        f, me, at, n = s
        out = []
        for y in self.near[me]:
            if y == f:
                continue
            if at == "o":
                out.append((y, (f, y, "o", n - 1) if n else (f, y, "1", y) if self.blow(self.first, f, y) else (f, y, "o", 0)))
            elif at == "1":
                out.append((y, (f, y, "2", (n, y if self.blow("lance", f, y) else None))))
            else:
                one, two = n
                if y in self.blow(self.first, f, one) or two and y in self.blow("lance", f, two):
                    continue
                goal, shape = (two, "lance") if two else (one, self.first)
                t = self.goes(f, self.way(shape, f, goal), y)
                out.append((y, (t, y, "o", min(5, gap(t, y)))))
        return out

    def play(self, s, most=40, to=None) -> dict:
        """Play it: {square: (turns, [where you step])} for wherever it can come to rest, or only as far as `to`."""
        out, seen, edge = {}, {s: None}, deque([(s, 0)])
        while edge and to not in out:
            s, n = edge.popleft()
            for y, q in self.after(s) if n < most else ():
                if q in seen:
                    continue
                seen[q] = s
                edge.append((q, n + 1))
                if s[2] == "2" and q[0] not in out:
                    way, at = [], q
                    while seen[at]:
                        way.append(at[1])
                        at = seen[at]
                    out[q[0]] = n + 1, way[::-1]
        return out


class Dance(Puzzle):
    name = "steps"
    word = "The wound-up figure"

    # ---------------------------------------------------------------- how it is laid
    def lay(self, g, rng, at, size, hard):
        x, y, w, h = *at, *size
        mat = [(i, j) for j in range(y - 1, y + h + 1) for i in range(x - 1, x + w + 1)]
        rim, inner = [c for c in mat if not (x <= c[0] < x + w and y <= c[1] < y + h)], [c for c in mat if x <= c[0] < x + w and y <= c[1] < y + h]
        shut = [c for c in rim if all(not g.level.walkable(*add(c, d)) for d in ORTH if add(c, d) not in mat)]      # away from the way in
        attacks, needs, screens, most = WANT[hard]
        for _ in range(14):
            box, cord = rng.sample(shut, 2)
            walls = rng.sample(inner, screens)
            floor = [c for c in mat if c != box and c not in walls]
            if not self.open(floor):
                continue
            m, some = Mat(g, floor, FIRST[hard]), []
            for start in (c for c in inner if c not in walls and gap(c, cord) > 1):
                far, less = m.depth(start, "", attacks), [m.depth(start, k, attacks + (hard < 3)) for k in needs]
                some += [(start, c) for c in inner if far.get(c) == attacks and not any(c in d for d in less)]
            if not some:
                continue
            start = rng.choice(some)[0]
            can = m.play((start, cord, "o", 0), most)
            if fit := [c for s, c in some if s == start and c in can]:
                stand = rng.choice(fit)
                return dict(box=box, cord=cord, walls=sorted(walls), start=start, stand=stand, first=FIRST[hard], **self.fresh(start))
        return None

    @staticmethod
    def fresh(at) -> dict:
        """It stands there, wound up. commit: turns until its blows go off. foot: the way its step will go, once that is settled."""
        return dict(at=at, commit=0, open=0, stun=0, paper={}, blow="", goal=(), foot=(), torn=False, late=False)

    @staticmethod
    def open(floor) -> bool:
        """Wherever it stands, you can walk round it."""
        for gone in floor:
            left = set(floor) - {gone}
            seen, edge = {min(left)}, [min(left)]
            for c in edge:
                more = {add(c, d) for d in ORTH} & left - seen
                seen |= more
                edge += sorted(more)
            if seen != left:
                return False
        return True

    # ---------------------------------------------------------------- it is one of them
    def it(self, o) -> Actor:
        a = Actor(*o["at"], "&", "the wound-up figure", 999, 999, 0, source=KEY, allegiance="npc")
        a.wind, a.commit, a.blow, a.goal, a.foot, a.kind, a.is_boss = [*o["paper"]] or None, o["commit"], o["blow"], o["goal"], o["foot"], "", False
        return a

    def aims(self, g, o, a):
        return getattr(a, "after", None) if a.source == KEY else None

    def draws(self, g, o, shape) -> tuple:
        """(what this blow marks from here, whom it is after): the nearest of you and of whoever is awake, you first."""
        a = self.it(o)
        for c in sorted([(g.player.x, g.player.y), *((b.x, b.y) for b in g.actors if getattr(b, "awake", False))], key=lambda c: gap(c, o["at"])):
            a.after = c
            if (out := g._drawn(a, shape)):
                return out, c
        return {}, ()

    def step(self, g, o) -> dict | None:
        """Where the step after its attack takes it: as `Feet._goes`, and not off its mat."""
        if not o["foot"]:
            return None
        way, n = o["foot"]
        for k in range(n, 0, -1):
            if (w := feet()._goes(g, self.it(o), (way, k))) and w["to"] in o["tiles"]:
                return w
        return None

    def turn(self, g, o):
        if o["torn"] or o["commit"] != 1 or not o["paper"]:
            return False
        me, w, paper = (g.player.x, g.player.y), self.step(g, o), o["paper"]
        o["paper"], o["foot"], was = {}, (), o["at"]
        g.fx.append(dict(t="puzzle", what="paper", at=list(was), tiles=[list(c) for c in sorted(paper)]))
        if me in paper:
            g.log("Paper brushes you." + " The figure goes back to where it began." * (was != o["start"]))
            self.back(g, o)
            return False
        if w and w["stop"]:                           # what it runs into feels it, as ever
            a = self.it(o)
            g.actors.append(a)
            g._send(was, w["way"], w["n"])
            g.actors.remove(a)
            g.fx = [f for f in g.fx if f.get("b") != getattr(a, "_tag", 0)]      # the page does not know it by that name
            o["at"], o["stun"] = (a.x, a.y), getattr(a, "_staggered", 0)
        elif w:
            o["at"] = w["to"]
        return o["at"] == o["stand"]

    def settled(self, g, o):
        """Its turn, as `Relit._act` has it."""
        if o["late"]:
            self.back(g, o)
        if o["torn"] or o["late"]:
            return
        if o["stun"]:
            o["stun"] -= 1
        elif o["commit"]:
            o["commit"] -= 1
            if not o["commit"]:
                o["open"] = min(5, gap(o["at"], (g.player.x, g.player.y)))
            else:
                self.strike(g, o, "lance")
                o["foot"] = feet()._way(g, self.it(o), o["blow"], o["goal"])
        elif o["open"]:
            o["open"] -= 1
        elif self.strike(g, o, o["first"]):
            o["commit"] = 2

    def strike(self, g, o, shape) -> bool:
        tiles, goal = self.draws(g, o, shape)
        if tiles:
            o["paper"], o["blow"], o["goal"] = {**o["paper"], **dict.fromkeys(tiles, 1)}, shape, goal
        return bool(tiles)

    def blown(self, g, o, gone):
        if not o["torn"] and gone.get(o["at"], (0,))[0]:
            o.update(self.fresh(o["at"]), torn=True)
            g.log("The wound-up figure is torn to pieces. The cord gives you another.")

    # ---------------------------------------------------------------- what stands there, and the cord
    def solid(self, g, o):
        return {*o["walls"], *(() if o["torn"] else (o["at"],))}

    def bump(self, g, o, c, way):
        if c == o["at"]:
            g.log("It is wound too tight to be pushed.")
        return False

    def moved(self, g, o):
        return o["at"] != o["start"] or o["torn"] or o["late"]

    def undo(self, g, o):
        self.back(g, o)

    def back(self, g, o):
        """To where it began; or, while somebody stands there, as soon as they have gone."""
        full = o["start"] == (g.player.x, g.player.y) or g.actor_at(*o["start"]) is not None
        o.update(self.fresh(o["at"] if full else o["start"]), open=2, late=full, torn=full and o["torn"])

    # ---------------------------------------------------------------- what is said and seen
    def says(self, g, o):
        if o["torn"]:
            return "The wound-up figure is in pieces, and has to come to rest on its ring. The cord gives you another."
        dx, dy = o["stand"][0] - o["at"][0], o["stand"][1] - o["at"][1]
        far = " and ".join(f"{abs(n)} {w[n > 0]}" for n, w in ((dx, ("to the left", "to the right")), (dy, ("up", "down"))) if n)
        return f"The wound-up figure has to come to rest on its ring, {far} from where it stands. If its paper touches you, it goes back to where it began."

    def shows(self, g, o):
        me = (g.player.x, g.player.y)
        with g.as_if([], NOWHERE if me in o["paper"] else me):      # nobody plans on your staying on its paper
            w = self.step(g, o) if o["commit"] == 1 else None
        return dict(mat=[*o["tiles"][0], *o["tiles"][-1]], goal=[*o["goal"]] if o["goal"] else None, at=[*o["at"]], stand=[*o["stand"]], start=[*o["start"]], walls=[[*c] for c in o["walls"]], score=[o["first"], "lance"], paper=[[*c] for c in sorted(o["paper"])], due=o["commit"], open=o["open"],
                    torn=o["torn"], laid=o["blow"] if o["commit"] else "", foot=[[*w["to"]], [*w["at"]], w["stop"], [*w["way"]]] if w else None, stays=o["commit"] == 1 and not w)
