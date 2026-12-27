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

    def turn(self, g):
        """Once a turn, after the marks have gone off and before the creatures move. It cannot close your last way out."""

    def act(self, g) -> bool:
        """You pressed `a` here. True if that did something; you must then have spent the turn."""
        return False

    def can(self, g) -> list:
        """What to offer right now: [key, verb, argument, words, is it pressing]. Every line of it must work when chosen."""
        return []

    def show(self, g, known: set):
        """What the page needs to draw it: plain lists and dicts, only of tiles you have seen. None for nothing."""
        return None


from web.toys.country import TOYS as COUNTRY  # noqa: E402
from web.toys.growth import TOYS as GROWTH  # noqa: E402
from web.toys.life import TOYS as LIFE  # noqa: E402
from web.toys.locks import TOYS as LOCKS  # noqa: E402

TOYS = [t() for t in (*COUNTRY, *LOCKS, *GROWTH, *LIFE)]
