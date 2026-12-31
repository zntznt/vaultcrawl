"""Things to work out, standing in the open. Each lives in a file of its own and plugs in here; one that lays nothing is not there.

A puzzle is a piece of clear ground with a question on it and a shut box beside it. Nothing here is made for the puzzle alone: it is solved
with what you can do anywhere (shoving, pulling, throwing, what you brew, how creatures step, what the ten people are like), and whatever
else is about may walk in, help, or spoil it. So it reads the ground as it is (`g.loads`, `g.marks`, `g.actors`), never its own idea of it.

`o` is a plain dict and belongs to the level: k, box (where the prize is), cord (where one stands to put everything back), tiles (its
ground), hard (1 to 3), done, taken, and whatever you keep there, as numbers, strings, tuples, lists and dicts.
Same moves, same end: no order of a set, no `id()`, no clock, only the die you are given. Nobody is ever shut in, and nothing here may hurt
anybody unannounced: marks only through `g._sow`, `g._fit` or a check of `g.fair()`.
"""
from __future__ import annotations


class Puzzle:
    name = ""                          # as the file
    word = ""                          # what the page calls it: "The two scales"
    who = ""                           # one of the ten who has to be about for it, or ""
    sizes = ((7, 5), (5, 7), (5, 5))   # how much clear ground it wants, wide and high, the best first; there is one more step of it all round. Little worlds have no room for big ones

    def lay(self, g, rng, at, size, hard) -> dict | None:
        """The ground is there: `size` of it from `at`, its top left corner, and a step all round, open to the lane by a way three wide. Set it down and return {box: tile, ...}, or None if it does not come out. Work it out backwards from its
        end, play it through with the game's own arithmetic, and throw it away if it cannot be done, or is done by the first thing one tries.
        Change nothing on the ground before you are sure. `box` and `cord` lie inside, or on the step round it."""
        return None

    def solid(self, g, o) -> set:
        """Tiles of it that nobody walks onto. Walking into one calls `bump`."""
        return set()

    def bump(self, g, o, c, way) -> bool:
        """You walked into it. True if that took your turn; you have then spent it (`g.pass_turn()`)."""
        return False

    def turn(self, g, o) -> bool:
        """Once a turn, after what goes off has gone off and before anybody moves. True once it is solved: from then on it is left alone."""
        return False

    def settled(self, g, o):
        """Once a turn, when everybody has moved. Only to take note."""

    def blown(self, g, o, gone):
        """This went off: {tile: (damage, elements as bits, link of the chain, is it steam)}."""

    def aims(self, g, o, a):
        """The tile this creature is after in place of you because of it, or None."""
        return None

    def can(self, g, o) -> list:
        """What to offer while you stand on it: [[key, verb, argument, words, hot]]. ["use", ["puzzles", arg]] comes back to `do`."""
        return []

    def do(self, g, o, arg):
        """You chose that. `arg` is whatever a page could send."""

    def moved(self, g, o) -> bool:
        """Is it any different from how it was laid? Then the cord puts it back."""
        return False

    def undo(self, g, o):
        """The cord: as it was laid. What you brought yourself stays yours. If somebody carried a part of it off, there is a new one."""

    def solved(self, g, o):
        """It has just come out. The box is open; is there anything else to see?"""

    def says(self, g, o) -> str:
        """What it wants, in one sentence, and how it stands right now, with the numbers. Never how it is done."""
        return ""

    def shows(self, g, o) -> dict:
        """What the page needs to draw it: small and plain."""
        return {}


from web.puzzles.cook import Pot  # noqa: E402
from web.puzzles.post import Round  # noqa: E402
from web.puzzles.scarf import Tail  # noqa: E402
from web.puzzles.shove import Heave  # noqa: E402
from web.puzzles.steps import Dance  # noqa: E402
from web.puzzles.brews import Bench  # noqa: E402
from web.puzzles.tailor import Seam  # noqa: E402
from web.puzzles.twins import Scales  # noqa: E402

PUZZLES = {p.name: p for p in (Heave(), Bench(), Dance(), Round(), Scales(), Pot(), Seam(), Tail())}
