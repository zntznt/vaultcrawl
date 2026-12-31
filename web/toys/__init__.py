"""Things to do that are not a fight. Each kind lives in its own file and plugs in here.

A toy keeps everything it knows on the level (`self.at(g)`), so a world you come back to is as you left it. Nothing in it may
depend on the order of a set, on `id()`, on the clock or on the hash seed: a run is kept as its moves and played back.
"""
from __future__ import annotations

import random


class Toy:
    name = ""

    def at(self, g) -> dict:
        """What this toy has standing on this ground. Yours to fill: {tile: anything}, and whatever else you need."""
        return g.level.__dict__.setdefault("toys", {}).setdefault(self.name, {})

    def rng(self, g, salt="") -> random.Random:
        return random.Random(f"{g.seed}:{g.land}:{g.current_z}:{self.name}:{salt}")

    def place(self, g, rooms: dict):
        """Stand it on fresh ground. `rooms` is {note: tiles} of the dark rooms. Keep off `g._busy()` and `g.steps`, and let
        nothing solid cut anybody's way through (`places.spare`)."""

    def solid(self, g) -> set:
        """The tiles nobody can walk onto. Walking into one calls `bump`."""
        return set()

    def stops(self, g, c) -> bool:
        """Is this one of them? Asked thousands of times a turn: say it without drawing up the whole list, if there is a quicker way."""
        return c in self.solid(g)

    def skirt(self, g) -> set:
        """The tiles that carry you off when you step on them. A walk to somewhere else goes round them if it can."""
        return set()

    def slick(self, g) -> set:
        """The tiles on which whatever is shoved goes on sliding."""
        return set()

    def strike(self, g) -> list:
        """As `can`, but in a fight: only what would do somebody else harm right now."""
        return []

    def bump(self, g, c, way) -> bool:
        """You walked into it, going `way`. True if that took your turn; you must then have spent it (`g.pass_turn()`)."""
        return False

    def entered(self, g, c):
        """You have just stepped onto this tile. The turn is already spent."""

    def lies(self, g, c) -> str:
        """What lies on this tile that stepping onto it would give you, in a few words, if a hand could bring it to you as well. It must change nothing."""
        return ""

    def passed(self, g, c, to):
        """Something has gone over the floor from this tile to that one, or come down here if they are the same: anybody, or anything with a weight."""

    def brings(self, g, c):
        """A hand of yours has closed on it, from wherever you stand."""
        self.entered(g, c)

    def turn(self, g):
        """Once a turn, after the marks have gone off and before the creatures move. It cannot close your last way out."""

    def settled(self, g):
        """Once a turn, when the creatures have moved as well. Only to take note of where they are."""

    def act(self, g) -> bool:
        """You pressed `a` here. True if that did something; you must then have spent the turn."""
        return False

    def can(self, g) -> list:
        """What to offer right now: [key, verb, argument, words, is it pressing]. Every line of it must work when chosen."""
        return []

    # ---- the four that reach into a fight. What they offer there goes in `strike`, as ["e", "use", [self.name, anything], words, hot]
    def hand(self, arg) -> str:
        """What choosing this comes to, for what an element on you may ask for it (web/toys/body.py): "lay" to lay or make something, "throw", "take" to
        pick something up, lift it or shove it, "step", or "still". Nothing for anything else. `arg` is anything a page could send."""
        return ""

    def do(self, g, arg):
        """You chose what you offered: the page sent ["use", [name, arg]], where `arg` is anything a page could send. Spend the
        turn if it takes one (`g.wait()`), or do nothing and say why."""

    def leads(self, g, a) -> bool:
        """`a` is about to take its turn. A creature: it is awake, free to act and has seen you. A companion or a beast: always.
        True if this was its turn."""
        return False

    def aims(self, g, a):
        """The tile this creature is after in place of you, or None. Its walk and the marks of its attack go there."""
        return None

    def bears(self, g, n) -> int:
        """How much of a wound of `n` you would feel. Asked beforehand as well, so it must change nothing."""
        return n

    def law(self, g, law):
        """The law of the ground (`Law` in web/marks.py), as this bends it. Asked at the end of every turn; if you change something in the
        middle of one, call `g._legislate()`. Everything that looks ahead goes by it, so what the page shows is what happens."""
        return law

    def blown(self, g, gone: dict):
        """This has just gone off: {tile: (damage, elements, link of the chain, is it steam)}."""

    def spares(self, g, a) -> bool:
        """Does this creature leave you be? Then no walk of the page's own choosing ends in striking it. It must change nothing."""
        return False

    def felt(self, g, a, n, how, wait) -> int:
        """How much of a wound of `n` this creature would feel: as `takes` in web/trades, asked after it, and it must change nothing."""
        return n

    def closes(self, g, element: int) -> set:
        """The tiles on which no creature can mark this element. Its attack is laid with holes there, or not at all if nothing is left."""
        return set()

    def arms(self, g, a):
        """This creature has just been given its life and its attacks, or given them again: the place to change them."""

    def wider(self, g, a, tiles: dict) -> dict:
        """The squares {tile: how much later} this creature is about to mark, as this changes them. It must change nothing else."""
        return tiles

    def rests(self, g, c, element, own=None) -> str:
        """What the page should add to words that would leave something loaded lying on this tile, brought from `own`. It must change nothing."""
        return ""

    def over(self, g, a):
        """The attack of this creature has just gone off and it stands open (`a.open`). `a.blow` is the last shape, `a.goal` whom it was after."""

    def hurt(self, g, a, n, how):
        """This creature has just lost `n` life, by a "blow" of yours or by anything else ("blast"). It may be down; it has not been taken away yet."""

    def fell(self, g, a):
        """This creature is done for, and will not get up. It still stands where it was."""

    def tells(self, g, wounds: list) -> str:
        """What else to say, on the page, of something that deals these wounds one after the other: [(creature, how much it feels), ...]."""
        return ""

    def show(self, g, known: set):
        """What the page needs to draw it: plain lists and dicts, only of tiles you have seen. None for nothing."""
        return None


from web.toys.allies import TOYS as ALLIES  # noqa: E402
from web.toys.beings import TOYS as BEINGS  # noqa: E402
from web.toys.body import TOYS as FLESH  # noqa: E402
from web.toys.brews import TOYS as BREWS  # noqa: E402
from web.toys.country import TOYS as COUNTRY  # noqa: E402
from web.toys.ground import TOYS as GROUND  # noqa: E402
from web.toys.corners import TOYS as CORNERS  # noqa: E402
from web.toys.errands import TOYS as ERRANDS  # noqa: E402
from web.toys.fates import TOYS as FATES  # noqa: E402
from web.toys.feet import TOYS as FEET  # noqa: E402
from web.toys.folds import TOYS as FOLDS  # noqa: E402
from web.toys.within import TOYS as WITHIN  # noqa: E402
from web.toys.court import TOYS as COURT  # noqa: E402
from web.toys.street import TOYS as STREET  # noqa: E402
from web.toys.lone import TOYS as LONE  # noqa: E402
from web.toys.growth import TOYS as GROWTH  # noqa: E402
from web.toys.hands import TOYS as HAND  # noqa: E402
from web.toys.heavy import TOYS as HEAVY  # noqa: E402
from web.toys.home import TOYS as HOMES  # noqa: E402
from web.toys.hunters import TOYS as HUNTERS  # noqa: E402
from web.toys.life import TOYS as LIFE  # noqa: E402
from web.toys.lines import TOYS as LINES  # noqa: E402
from web.toys.lining import TOYS as LINING  # noqa: E402
from web.toys.locks import TOYS as LOCKS  # noqa: E402
from web.toys.pieces import TOYS as PIECES  # noqa: E402
from web.toys.plates import TOYS as PLATE  # noqa: E402
from web.toys.puzzles import TOYS as PUZZLE  # noqa: E402
from web.toys.senses import TOYS as SENSES  # noqa: E402
from web.toys.shy import TOYS as SHIES  # noqa: E402
from web.toys.sigils import TOYS as SIGILS  # noqa: E402
from web.toys.signs import TOYS as SIGNS  # noqa: E402
from web.toys.race import TOYS as RACE  # noqa: E402
from web.toys.vault import TOYS as VAULT  # noqa: E402
from web.toys.way_bed import TOYS as WAY_BED  # noqa: E402
from web.toys.way_gift import TOYS as GIFT  # noqa: E402
from web.toys.way_ring import TOYS as RING  # noqa: E402
from web.toys.way_word import TOYS as WORD  # noqa: E402

TOYS = [t() for t in (*FOLDS, *WITHIN, *COURT, *STREET, *LONE, *COUNTRY, *LOCKS, *GROWTH, *LIFE, *BEINGS, *SIGILS, *ALLIES, *HUNTERS, *BREWS, *GROUND, *HAND, *LINES, *FEET, *CORNERS, *FATES, *HOMES, *LINING, *PIECES, *RACE, *SHIES, *HEAVY, *SIGNS, *PUZZLE, *ERRANDS, *WORD, *SENSES, *GIFT, *WAY_BED, *RING, *FLESH, *PLATE, *VAULT)]
