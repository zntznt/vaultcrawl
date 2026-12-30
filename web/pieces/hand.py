"""The Beast's hand, with what its owner held in it: a crystal of its colour. You carry one more with it, and a throw takes both, onto one square.
A creature puts what the hand holds into its next attack. Then the hand is empty, and closes on a crystal beside it, whatever that is."""
from __future__ import annotations

from web.marks import ELEMENTS
from web.pieces import Piece, spot, worn


class Hand(Piece):
    name, slot, kind = "hand", "arms", "beast"
    words = "Holds one crystal more. A throw takes both, onto one square"
    theirs = "What the hand holds goes into its next attack. Empty, it closes on a crystal beside it"

    def left(self, p):
        p["in"] = p["e"]

    def holds(self, p):
        return p.get("in")

    def spare(self, p):
        return p.get("in") is None

    def stows(self, g, p, element):
        p["in"] = element

    def adds(self, g, p):
        return [] if p.get("in") is None else [p["in"]]

    def settled(self, g):
        """Your own hands come first."""
        p = worn(g, "hand")
        if p and g.held is None and p.get("in") is not None:
            g.held, p["in"] = p["in"], None

    # ---------------------------------------------------------------- on a creature
    def lends(self, g, a, p, element):
        return None if p.get("in") == element else p.get("in")

    def over(self, g, a, p):
        p["in"] = None

    def leads(self, g, a, p):
        from web.relight import tag
        shards = g.system("structures").crystals
        c = next((c for c in sorted(shards) if max(map(abs, g.off(spot(a), c))) < 2 and c not in g.system("sacrifice").shrines), None)
        if p.get("in") is not None or c is None or g.marks and not g.fair():      # it may be your way out
            return False
        p["in"] = g.loads[c]
        del shards[c]
        g.level.bodies.pop(c, None)
        g.system("decay").corpses.pop(c, None)
        g.fx.append(dict(t="piece", what="takes", at=[*c], b=tag(a), k="hand", e=ELEMENTS[p["in"]]))
        g.log(f"{a.name} closes its hand on the crystal of {ELEMENTS[p['in']]}.")
        return True
