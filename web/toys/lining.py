"""A lining for one part of you, against one element: the thing to do BEFORE a fight, and a reason to be hit in it.

At a workbench, with a crystal in your hands, you sew what it holds into your head, your arms, your torso or your legs. The crystal is used up, and some matter.
From then on the lining swallows any marked ground with its element in it that goes off on that part, whatever else is in it: three times. What it swallowed stays in it
until you strike: that blow lays the element under what it hits. Two linings of two elements can both be full, and then the blow lays both, and two kinds on one tile multiply.
And it rustles: every part you have lined makes your steps heard one square further off.

What you do in a turn says which part is hit (web/toys/body.py). So where you are lined is where you choose to be hit: standing still, stepping, using your hands or an art.
Which element to bring is on the keepers themselves, from danger 3 on (web/toys/home.py). The page never calls such a square safe: it says what the lining would do there.

It took only a share at first. Robots who lined themselves lit 4 rooms fewer in 24 worlds and were never once hit where they were lined (look/damage/lined_runs_*.txt):
whoever plays well is seldom hit at all, so what only keeps harm off is worth nothing. Hence this.
"""
from __future__ import annotations

from web.ills.torso import due, me
from web.marks import ELEMENTS, survivable
from web.toys import Toy
from web.toys.body import WAYS

HITS, COST = 3, 3                     # hits a lining swallows, and what it costs in matter besides the crystal
FULL = 6                              # the most that a blow gives back of one element
PARTS = ("head", "arms", "torso", "legs")
WHEN = dict(head="when you use an art", arms="when you use your hands", torso="when you stand still", legs="when you step")


def linings(g) -> dict:
    """{part: [element, hits left]}"""
    return (g.__dict__.get("flesh") or {}).get("lined", {})


def lined(g, n, what, part) -> int:
    """What is left of a wound of `n` with these elements in it (as bits) that finds this part."""
    had = linings(g).get(part)
    return 0 if n and had and what >> had[0] & 1 else n


def fed(g) -> dict:
    """{element: how much of it your next blow lays}"""
    return (g.__dict__.get("flesh") or {}).get("fed", {})


def wears(g, n, what, part):
    """A wound has found this part. If the lining swallows it, it is one hit thinner, and full."""
    had = linings(g).get(part)
    if n and had and what >> had[0] & 1:
        had[1] -= 1
        full = g.flesh.setdefault("fed", {})
        full[had[0]] = max(full.get(had[0], 0), min(FULL, int(n)))
        g.fx.append(dict(t="body", what="lining", part=part, e=ELEMENTS[had[0]], n=had[1]))
        if not had[1]:
            del linings(g)[part]
            g.log(f"The lining against {ELEMENTS[had[0]]} is worn through.")


class Lining(Toy):
    name = "lining"

    def ready(self, g) -> bool:
        from web.relight import BODY
        return g.held is not None and BODY.benches(g) and g.system("salvage").inventory(g).total() >= g.costs(COST)

    def can(self, g) -> list:
        return [["e", "line", None, f"Line a part of you against {ELEMENTS[g.held]}, for the crystal you hold and {g.costs(COST)} matter", False]] if self.ready(g) else []

    def _takes(self, g, c, part, ahead):
        """What goes off on this square next, if the lining there swallows it and there is a walk through whatever comes after."""
        n = due(ahead, c)
        what, had = getattr(n, "mask", 0), linings(g).get(part)
        full = {(a.x, a.y) for a in g.actors}
        return int(n) if n and had and what >> had[0] & 1 and all(t.bears(g, 1) for t in _toys()) and survivable(c, ahead[1:], lambda q: g.level.walkable(*q) and q not in full) else 0

    def _step(self, g, ahead):
        """(harm, way): the step onto what your legs would swallow most of."""
        x, y = g.player.x, g.player.y
        free = lambda c: g.level.walkable(*c) and g.actor_at(*c) is None and c not in g.steps and c not in g._gates and c not in g.rigs and c not in g.system("structures").traps
        return max(((n, k) for k, (i, j) in WAYS.items() for c in [g.lap((x + i, y + j))] if free(c) and g.glide(c, (i, j)) == c and (n := self._takes(g, c, "legs", ahead))), default=None)

    def strike(self, g) -> list:
        if not linings(g) or not (ahead := g.ahead()):
            return []
        if n := self._takes(g, me(g), "torso", ahead):
            return [["e", "use", [self.name, ["stay"]], f"Stay: your lining swallows the {n} under you, and your next blow gives {ELEMENTS[linings(g)['torso'][0]]} back", True]]
        if to := self._step(g, ahead):
            return [["e", "use", [self.name, ["step", to[1]]], f"Walk into the {to[0]} beside you: your lining swallows it, and your next blow gives {ELEMENTS[linings(g)['legs'][0]]} back", False]]
        return []

    def do(self, g, arg):
        ahead = g.ahead()
        if arg == ["stay"] and ahead and self._takes(g, me(g), "torso", ahead):
            return g.wait(False)
        if isinstance(arg, list) and len(arg) == 2 and arg[0] == "step" and isinstance(arg[1], str) and arg[1] in WAYS and ahead:
            i, j = WAYS[arg[1]]
            if self._takes(g, g.lap((g.player.x + i, g.player.y + j)), "legs", ahead):
                return g.try_move(i, j)
        g.log("Your lining has nothing to swallow there.")

    def sew(self, g, part):
        from runtime.game import _spend_matter

        from web.relight import BODY
        _spend_matter(g.system("salvage").inventory(g), g.costs(COST))
        BODY.of(g).setdefault("lined", {})[part] = [g.held, HITS]
        g.log(f"You sew {ELEMENTS[g.held]} into your {part}. It rustles.")
        g.fx.append(dict(t="body", what="lined", part=part, e=ELEMENTS[g.held], n=HITS))
        g.held, g.deed = None, "arms"
        g.wait()

    def show(self, g, known):
        out = {q: [ELEMENTS[e], n] for q, (e, n) in linings(g).items()}
        full = {ELEMENTS[e]: n for e, n in fed(g).items()}
        return dict(parts=out, full=full) if out or full else None


def _toys():
    from web.toys import TOYS
    return TOYS


TOYS = (Lining,)
