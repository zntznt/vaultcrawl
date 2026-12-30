"""What can become of a part of you, one class to an injury and one file to a part. web/toys/body.py keeps the parts and asks these.

The law: the key you press does what it says. An injury never moves you, never takes your turn, never uses what you carry and never shows you anything that is
not so. It puts a price on something, or shows you less; and it always lets you do something you could not do before.

To add one, write a class here and put it in the `ILLS` of its file. `by` says which elements bring it to its part. What comes to nothing by a blow, a throw or
an element nobody has claimed gets the first of its part, in web/toys/body.py. Whatever an injury keeps goes in `self.its(g)`: plain values, for a run is kept
as its moves and played back.
"""
from __future__ import annotations


class Ill:
    key = part = name = takes = gives = ends = ""       # `ends` completes "It ends with ..."
    by = ()                               # the elements that bring it

    def its(self, g) -> dict:
        """What this one keeps while you have it."""
        i = next((i for i in g.flesh["ill"].values() if i["what"] == self.key), None)
        return {} if i is None else i.setdefault("its", {})

    def begins(self, g):
        """You have just got it."""

    def over(self, g):
        """It is just about to end: put back whatever you changed."""

    def settled(self, g) -> str:
        """The end of every turn. Say why, in a sentence, if it is cured now."""
        return ""

    def price(self, g, does) -> int:
        """What this deed costs you in life more than it would: "strike", "lay", "take", "step" or "still". Asked beforehand, and the page says it. It changes nothing."""
        return 0

    def might(self, g, n) -> int:
        """What a plain blow of yours does."""
        return n

    def feels(self, g, n, what) -> int:
        """A wound of `n` that is on its way to you, `what` the elements in it as bits. Asked beforehand as well, so it changes nothing. If it comes: `felt`."""
        return n

    def felt(self, g, n, what):
        """That wound has come, and this is what was left of it."""

    def turns(self, g):
        """The end of every turn, however bad it is and before `settled`: to count something down."""

    def holds(self, g, n) -> int:
        """How many sparks you can hold."""
        return n

    def tracked(self, g) -> bool:
        """Does every nose follow your trail for as long as there is any of it, over wet ground too?"""
        return False

    def hidden(self, g) -> bool:
        """Does nothing of you reach any eye, ear or nose now?"""
        return False

    def clings(self, g, what) -> int:
        """Which of these elements (as bits) the ground can leave on you. Asked beforehand as well, so it changes nothing."""
        return what

    def mends(self, g) -> bool:
        """Does rest give you anything back?"""
        return True

    def offers(self, g, fight: bool) -> list:
        """What you can do now that you could not before: [argument, words, is it pressing]. The argument is a list of strings, sent back to `do`."""
        return []

    def hand(self, arg) -> str:
        """What choosing it comes to, as `Toy.hand`."""
        return ""

    def do(self, g, arg):
        """You chose it. Spend the turn yourself (`g.pass_turn()`), if it takes one. `arg` is anything a page could send."""

    def show(self, g, known) -> dict:
        """What the page needs to draw it."""
        return {}


from web.ills.arms import ILLS as ARMS  # noqa: E402
from web.ills.head import ILLS as HEAD  # noqa: E402
from web.ills.legs import ILLS as LEGS  # noqa: E402
from web.ills.torso import ILLS as TORSO  # noqa: E402

ILLS = {i.key: i for i in (c() for c in (*HEAD, *ARMS, *TORSO, *LEGS))}
