"""What the fallen leave, one file for each. A piece plugs in here and touches no other rule: it says where it goes, whom it comes from, what it does, and
fills in only the questions it has an answer to. How pieces are left, put on, worn out and lost is in web/toys/pieces.py; how they are drawn, in web/toys_pieces.js.

A piece on somebody, or on the floor, is a plain dict: `k` which, `e` its element, `torn`, and once it is on, `how` and the hits `left`. Whatever else it needs to know it
keeps in there, and that stays with it wherever it goes. It has to be of use to you and to a creature. Nothing may depend on the order of a set, on `id()`, on the clock or on the
hash seed. Whatever it lays goes through a check of `g.fair()`: seen before it goes off, and there is always a way out.
"""
from __future__ import annotations

from web.marks import add, forecast, moved, survivable

SLOTS = ("head", "arms", "torso", "legs")
# What each kind has room for beside its own: as its drawing has it. The Swarm is seven of them and has room for nothing. A kind that is not here is not known, and has none either
ROOM = dict(echo=dict(torso=1), drifter=dict(head=1, legs=1), colossus=dict(torso=1, legs=1), wisp=dict(head=1), beast=dict(arms=2, torso=1, legs=1), hound=dict(torso=1, legs=1),
            myriad=dict(head=1, torso=1), golem=dict(head=1, legs=1), gloom=dict(head=1), construct=dict(head=1, torso=1, legs=1), revenant=dict(head=1, torso=1, legs=1),
            sentinel=dict(torso=1), scribe=dict(arms=1), chorus=dict(torso=1, legs=1), shade=dict(torso=1), warden=dict(arms=1, legs=1), seraph=dict(head=1, legs=1))


class Piece:
    name = slot = kind = ""           # what it is called, where it goes, and whom it comes from
    words = ""                        # what it does, for you, in one sentence
    theirs = ""                       # and for a creature that has it on, for whoever points at it
    many = False                      # is it "them"?

    def left(self, p):
        """Its owner has just fallen, and this is what lies there: what else is there to know about it?"""

    def holds(self, p):
        """The element it holds, or None."""
        return None

    # ---------------------------------------------------------------- on a creature
    def shut(self, a, wait=0) -> bool:
        """Is this creature shut up in it now, or for certain `wait` turns from now? Then a hit on it is not felt."""
        return False

    def full(self, a) -> int:
        """How much is in it on this creature, for the page."""
        return 0

    def wider(self, g, a, p, tiles) -> dict:
        """The squares {tile: how much later} this creature is about to mark, as this changes them."""
        return tiles

    def lends(self, g, a, p, element):
        """An element that goes into its attack beside its own, or None."""
        return None

    def leads(self, g, a, p) -> bool:
        """It is free to act. True if this was its turn."""
        return False

    def over(self, g, a, p):
        """Its attack has just gone off, and it stands open."""

    def treads(self, g, a, p, c, way) -> bool:
        """It is about to walk onto this marked square, which none of them does. True if it can now."""
        return False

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

    sends = 0                         # how far your blow sends what it hits, with no run behind it

    def after(self, g, foe):
        """The square your blow at this one takes you to, or None. Asked before it lands."""
        return None

    def told(self, g, foe) -> str:
        """What the page adds to a blow at this one."""
        return ""

    def steps(self, g, p):
        """You are where you wanted to be, and nothing has gone off yet."""

    def spare(self, p) -> bool:
        """Your hands are full. Has it room for what is in them?"""
        return False

    def stows(self, g, p, element):
        """It had, and this is what it gets."""

    def adds(self, g, p) -> list:
        """The elements that go along with what you throw."""
        return []

    def strike(self, g, p) -> list:
        """What to offer in a fight: ["e", "use", ["pieces", [name, ...]], words, hot]."""
        return []

    def do(self, g, p, arg):
        """You chose it. `arg` is anything a page could send."""
        g.log("There is nothing here to do with that.")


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


def wearers(g, k) -> list:
    """[(creature, piece)] of whoever has this one on."""
    return [(a, p) for a in g.actors for p in on(a) if p["k"] == k]


def free(g, c) -> bool:
    return g.level.walkable(*c) and c not in g.steps and c not in g._gates


def carried(g, to: dict, now=False) -> bool:
    """The marks go from square to square as `to` says, and whose they are goes with them. Not if that leaves you no way out; `now`: the turn is about to end, and you do not move again."""
    go = lambda t: to.get(t, t)
    marks, me = moved(g.marks, go), spot(g.player)
    if now:
        ahead, full = forecast(marks, g.wet(), g.law), {spot(a) for a in g.actors}
        if ahead and (ahead[0].get(me, (0,))[0] or not survivable(me, ahead[1:], lambda c: g.level.walkable(*c) and c not in full)):
            return False
    elif not g.fair(marks):
        return False
    g.marks, g.signed, g.yours = marks, {go(c): a for c, a in g.signed.items()}, {go(c) for c in g.yours}
    for a in g.actors:
        if getattr(a, "wind", None):
            a.wind = [go(c) for c in a.wind]
    return True


def ringed(g, c, element, power, a=None) -> bool:
    """A ring goes out from this square: beside it with the next turn, two squares off a turn later. The creature's `a`, or else yours."""
    from web.relight import tag
    me, rings = spot(g.player), {(c[0] + i, c[1] + j): max(abs(i), abs(j)) for i in range(-2, 3) for j in range(-2, 3) if i or j}
    tiles = {t: r for t, r in rings.items() if free(g, t) and g._sees(c, t)}

    def lay(marks, far=2):
        for t, r in tiles.items():
            if r <= far:
                add(marks, t, element, power, r)
    if a is None:
        marks = g._fit(g.marks, g.wet(), me, lay)
    else:
        for far in (2, 1):
            lay(marks := dict(g.marks), far)
            if g.fair(marks):
                break
        else:
            return False
    if marks is None:
        return False
    new = [t for t in tiles if marks.get(t) != g.marks.get(t)]
    g.marks = marks
    if a is None:
        g.yours.update(new)
    else:
        g.signed.update(dict.fromkeys(new, a))
    g.fx.append(dict(t="lay", a=tag(a) if a else 0, what=element, tiles=[[*t, tiles[t] - 1] for t in new]))
    return True


from web.pieces.blade import Blade  # noqa: E402
from web.pieces.feet import Feet  # noqa: E402
from web.pieces.fists import Fists  # noqa: E402
from web.pieces.hand import Hand  # noqa: E402
from web.pieces.horns import Horns  # noqa: E402
from web.pieces.tail import Tail  # noqa: E402
from web.pieces.wings import Wings  # noqa: E402

PIECES = {p.name: p for p in (Wings(), Blade(), Hand(), Horns(), Fists(), Tail(), Feet())}
