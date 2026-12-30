"""A lining for one part of you, against one element: the thing to do BEFORE a fight.

At a workbench, with a crystal in your hands, you sew what it holds into your head, your arms, your torso or your legs. The crystal is used up, and some matter.
From then on, of any marked ground that goes off on that part, the lining takes the share of its element: all of it if there is nothing else in it, half if there are
two, a third if there are three. It lasts for three such hits. And it rustles: every part you have lined makes your steps heard one square further off.

What you do in a turn says which part is hit (web/toys/body.py). So where you are lined is where you choose to be hit: standing still, stepping, using your hands or an art.
Which element to bring is on the keepers themselves, from danger 3 on (web/toys/home.py). The page never calls a square safe because of a lining: it only counts it in.
"""
from __future__ import annotations

from web.marks import ELEMENTS
from web.toys import Toy

HITS, COST = 3, 3                     # hits a lining takes a share of, and what it costs in matter besides the crystal
PARTS = ("head", "arms", "torso", "legs")
WHEN = dict(head="when you use an art", arms="when you use your hands", torso="when you stand still", legs="when you step")


def linings(g) -> dict:
    """{part: [element, hits left]}"""
    return (g.__dict__.get("flesh") or {}).get("lined", {})


def lined(g, n, what, part) -> int:
    """What is left of a wound of `n` with these elements in it (as bits) that finds this part."""
    had = linings(g).get(part)
    if not n or not had or not what >> had[0] & 1:
        return n
    kinds = bin(what).count("1")
    return int(n) * (kinds - 1) // kinds


def wears(g, n, what, part):
    """A wound has found this part. If the lining had a share of it, it is one hit thinner."""
    had = linings(g).get(part)
    if n and had and what >> had[0] & 1:
        had[1] -= 1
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
        return dict(parts=out) if out else None


TOYS = (Lining,)
