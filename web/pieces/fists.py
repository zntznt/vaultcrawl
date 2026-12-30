"""The Golem's fists: a blow sends a ring of their colour out round whoever struck. It goes off beside you with the next turn and two squares off a turn later, and the one square it leaves out is yours.
A creature's goes out when its attack is over. It stands open all the while, but you cannot run up to it at once."""
from __future__ import annotations

from web.marks import ELEMENTS
from web.pieces import Piece, ringed, spot, worn

POWER = 2


class Fists(Piece):
    name, slot, kind, many = "fists", "arms", "golem", True
    words = "Your blow sends a ring of their colour out round you: beside you next turn, two squares off a turn later. Where you stand there is none"
    theirs = "When its attack is over a ring goes out from it: beside it next turn, two squares off a turn later"

    def turn(self, g):
        if g.deed == "strike" and (p := worn(g, "fists")):
            ringed(g, spot(g.player), p["e"], POWER)

    def told(self, g, foe):
        return f", and a ring of {ELEMENTS[worn(g, 'fists')['e']]} goes out round you"

    def over(self, g, a, p):
        ringed(g, spot(a), p["e"], max(POWER, a.atk // 3), a)
