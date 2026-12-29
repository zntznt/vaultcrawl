"""Dark rooms open in more than one way. Felling a keeper, or winning it over, pays everything: light, lamp, power and life. Each of these pays something else:

    ring   every room its note links to in this land was lit by felling or winning: it lets go. Light and lamp, and what it knew of its neighbours.
    word   its house stands with you: it gives the room up for one thing its temper asks. Light and lamp, and a neighbour. It costs you favour. (What becomes of the keeper is for its own file to say.)
    gift   the power is lifted from under a sleeper. The room stays dark and its keeper wakes looking (no light: `Relit._hand`).
    bed    you stand where it sleeps while it is out after you elsewhere. Light and lamp. The keeper keeps the power and has no home.

This is only the door they share. Each has a file of its own. Hearts and wardens open in none of these ways."""
from __future__ import annotations


def ajar(g, note) -> bool:
    """May this room open without its keeper being felled or won? It is dark, somebody holds it, and it is no region's heart."""
    a = g.holders.get(note)
    return a is not None and a.allegiance == "monster" and not a.is_boss and note not in g.hearts and note not in g.lit


def by_hand(g, note) -> bool:
    """Was this room lit by felling or winning its keeper? Only such a room counts towards another, so nothing runs on by itself."""
    return g.opened_by.get(note) == ""


def give_up(g, note, how):
    """Its keeper lets go of this room and walks off. Whoever loses its "bed" stays, still after you: it keeps the power and has no home."""
    a = g.holders[note]
    if how == "bed":
        a.bears = note
        return g._relight(note, (g.player.x, g.player.y), how)
    g._sweep({c for c, by in g.signed.items() if by is a})
    g._relight(note, (a.x, a.y), how)
    if a in g.actors:
        g.actors.remove(a)
