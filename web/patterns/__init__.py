"""What the notes make of the ground. Each file is one pattern: a thing that is true of a note or a link, and the shape a place takes from it.

They come in here one after the other, when a world is laid out (`web/ground.py`) and before it is put on a grid. `g` is the
`Ground`: `open`, `wall`, `paved` (sets of tiles), `rooms` {note: (tiles, middle)}, `fronts` {note: the threshold of its house},
`apart` [(tiles, mat)] the insides of houses, `exits` (the way home, then one for each of `world["to"]`), `near` {note: those of
this world it links to}. A pattern that has nothing to say leaves the ground alone. What it does in play is a toy (`web/toys/`)
under the same name, and what it looks like a page script (`web/toys_NAME.js`).
Same notes, same ground: no order of a set, only the die you are given. All of it has to stay one piece; `settle` sees to that
in the end by cutting ways, so check that yours did not need it.
"""
from __future__ import annotations


class Pattern:
    name = ""

    def asks(self, g, world: dict, nodes: dict):
        """Before anything is laid: what the ground should leave room for."""

    def lay(self, g, world: dict, nodes: dict, rng):
        """Change the ground."""


def all_of() -> list:
    from web.patterns.court import Court
    from web.patterns.lone import Lone
    from web.patterns.street import Street
    from web.patterns.void import Void
    from web.patterns.within import Within
    return [Within(), Court(), Street(), Lone(), Void()]
