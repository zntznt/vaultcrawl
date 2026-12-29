"""The ten who live here and want something. Each lives in a file of their own and plugs in here; one with an empty file stands and waves.

A person is ONE somebody, wherever you meet them: what they think of you and of each other goes with them from world to world
(`g.folk_mind`), and one who has fallen is gone from all of them (`g.folk_gone`). Where they stand and what they are at belongs to the
world they are in: that is `f`, a plain dict (id, k, at, home, pose, want, hurt, and whatever you keep there yourself, as numbers,
strings, tuples and lists). They are not actors: they block nobody and cannot be struck. What goes off under them hurts them.

`w` is one look at the ground (`Turn` in web/toys/life.py): `w.g`, `w.me`, `w.folk`, `w.rng` (the only die you may throw), `w.free`,
`w.to(f, goal, steps)`, `w.flee`, `w.wander`, `w.crystal`, `w.lay`, `w.lift`, `w.drop`, `w.mark`, `w.spot`, `w.person(k)`, `w.did`, `w.news`.
Nothing may depend on the order of a set, on `id()`, on the clock or on the hash seed: a run is kept as its moves and played back.
Nobody here may close your last way out or hurt you unannounced: marks only through `w.mark`, which asks first.
"""
from __future__ import annotations

from collections import Counter

FAR = 9                                # from how far they see what happens


def mind(g, k) -> Counter:
    """What this one feels, from -3 to 3: for "you", for another by name, for a house by its id."""
    minds = g.__dict__.setdefault("folk_mind", {})
    if k not in minds:
        minds[k] = Counter(PEOPLE[k].likes)
    return minds[k]


def sway(g, k, whom, n):
    m = mind(g, k)
    m[whom] = max(-3, min(3, m[whom] + n))


class Person:
    name = ""                         # diver, cage, post ...
    likes: dict = {}                  # {"tailor": 2, "you": 1}: what they feel to begin with
    steps = 1                         # how many steps they run in a turn

    # ---------------------------------------------------------------- your three questions
    def live(self, w, f) -> bool:
        """A turn of peace, within 16 steps of you, whether you look or not. What are they about? True if this was their turn; else they stand and wave.
        Not called while they walk with you to a door, or once they have settled (`f["pose"] == "glad"`): then `settled` is."""
        return False

    def danger(self, w, f, foes) -> bool:
        """Something is marked, or somebody of `foes` (awake creatures) is near. What does this one do that nobody else would?
        True if this was their turn; else they get off a mark, or away from whoever is within two steps."""
        return False

    def caught(self, w, f, by, yours) -> bool:
        """It went off under them. `by` is whose mark it was, or None. True if they have dealt with it; else it is a wound, and the second is the last."""
        return False

    # ---------------------------------------------------------------- the rest, if you need it
    def settled(self, w, f):
        """A turn of peace after they got what they wanted."""

    def moved(self, w, f):
        """They have walked here from somewhere far off, while you were not looking. Forget whatever tied you to that other place; `home` is here already."""

    def offers(self, w, f, fight) -> list:
        """[(how much it matters 1 to 9, "Words that say exactly what will happen", what to call)] while you are within two steps. `fight`: is something going on?"""
        return []

    def heard(self, w, f, n):
        """They saw this happen: n = dict(what, by, to, at). Common sense: whoever hurts one they do not hate is worse for it, whoever helps one is better."""
        whom, to, by = f["k"], n.get("to"), n.get("by")
        if not by or by == whom:
            return
        close = 2 if to == whom else 1 if mind(w.g, whom)[to] >= 0 else -1
        if n["what"] in ("hurt", "fell"):
            sway(w.g, whom, by, -close * (1 + (n["what"] == "fell")))
        elif n["what"] in ("glad", "helped"):
            sway(w.g, whom, by, close)

    def says(self, w, f) -> str:
        """What the page says when you point at them, beside what they want: what they are at now, in plain words."""
        return ""

    def show(self, w, f) -> dict:
        """What the page needs to draw what you do with them: small and plain."""
        return {}


from web.folk.cage import Cage  # noqa: E402
from web.folk.chart import Chart  # noqa: E402
from web.folk.cook import Cook  # noqa: E402
from web.folk.diver import Diver  # noqa: E402
from web.folk.horn import Horn  # noqa: E402
from web.folk.moon import Moon  # noqa: E402
from web.folk.post import Post  # noqa: E402
from web.folk.scarf import Scarf  # noqa: E402
from web.folk.tailor import Tailor  # noqa: E402
from web.folk.twins import Twins  # noqa: E402

PEOPLE = {p.name: p for p in (Cage(), Chart(), Cook(), Diver(), Horn(), Moon(), Post(), Scarf(), Tailor(), Twins())}
