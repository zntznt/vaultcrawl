"""What the fallen leave, one file for each. A piece plugs in here and touches no other rule: it says where it goes, whom it comes from, what it does, and
fills in only the questions it has an answer to. How pieces are left, put on, worn out and lost is in web/toys/pieces.py; how they are drawn, in web/toys_pieces.js.

A piece on somebody, or on the floor, is a plain dict: `k` which, `e` its element, `torn`, and once it is on, `how` and the hits `left`. Whatever else it needs to know it
keeps in there, and that stays with it wherever it goes. It has to be of use to you and to a creature. Nothing may depend on the order of a set, on `id()`, on the clock or on the
hash seed. Whatever it lays goes through a check of `g.fair()`: seen before it goes off, and there is always a way out.
"""
from __future__ import annotations

SLOTS = ("head", "arms", "torso", "legs")
# what each kind has room for beside its own: as its drawing has it. A kind that is not here has room for nothing
ROOM = dict(beast=dict(arms=2, torso=1, legs=1), wisp=dict(head=1), revenant=dict(head=1, torso=1, legs=1))


class Piece:
    name = slot = kind = ""           # what it is called, where it goes, and whom it comes from
    words = ""                        # what it does, for you, in one sentence
    many = False                      # is it "them"?

    # ---------------------------------------------------------------- on whoever has it on
    def shut(self, a, wait=0) -> bool:
        """Is this creature shut up in it now, or for certain `wait` turns from now? Then a hit on it is not felt."""
        return False

    def full(self, a) -> int:
        """How much is in it on this creature, for the page."""
        return 0

    def wider(self, g, a, p, tiles) -> dict:
        """The squares {tile: how much later} this creature is about to mark, as this changes them."""
        return tiles

    def turn(self, g):
        """Once a turn, after the marks have gone off and before the creatures move."""

    def settled(self, g):
        """Once a turn, when the creatures have moved as well."""

    # ---------------------------------------------------------------- on you
    def keeps(self, g, n) -> int:
        """What is left of a wound of `n` on the part it is on. Asked beforehand as well, so it must change nothing."""
        return n

    def found(self, g, p, n, what):
        """A wound of `n` with these elements in it has found that part."""

    def sweeps(self, g, foe) -> list:
        """Whoever else your blow at this one finds."""
        return []


def on(who) -> list:
    """The pieces this creature has put on."""
    return getattr(who, "pieces", [])


def yours(g) -> dict:
    """{slot: piece}"""
    return (g.__dict__.get("flesh") or {}).get("pieces", {})


def has(who, k) -> bool:
    return any(p["k"] == k for p in on(who))


def worn(g, k):
    """Yours, if you have this one on."""
    return next((p for p in yours(g).values() if p["k"] == k), None)


def quiet(a) -> bool:
    """Awake, and nothing keeps it from using what it has on."""
    return bool(getattr(a, "awake", False)) and getattr(a, "open", 0) < 1 and getattr(a, "_staggered", 0) < 1


def spot(a) -> tuple:
    return a.x, a.y


from web.pieces.blade import Blade  # noqa: E402
from web.pieces.wings import Wings  # noqa: E402

PIECES = {p.name: p for p in (Wings(), Blade())}
