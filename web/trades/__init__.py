"""What one kind of creature is known for. Each kind lives in its own file and plugs in here; a kind with no file fights as everyone does.

A trade is one rule, said in one line on its card, seen before it matters, and of some use to you. The shape of the attack stays its own.
It keeps what it knows on the creature (plain attributes) or on the level (`self.at(g)`), so that a world you come back to is as you
left it. Nothing in it may depend on the order of a set, on `id()`, on the clock or on the hash seed: a run is kept as its moves and
played back. Whatever it lays on the ground goes through `g._lay`, `g._fit` or a check of `g.fair()`: there is always a way out.
"""
from __future__ import annotations


class Trade:
    name = ""                         # the archetype it belongs to

    def at(self, g) -> dict:
        """What this trade has standing on this ground, yours to fill."""
        return g.level.__dict__.setdefault("trades", {}).setdefault(self.name, {})

    @staticmethod
    def rank(a) -> int:
        """0: the trade alone. 1, from danger 3: the twist as well. 2, at danger 5: and it works with whoever stands near."""
        return (a.danger >= 3) + (a.danger >= 5)

    def arm(self, g, a):
        """It has just been given its life and its attacks (`a.hp`, `a.max_hp`, `a.score`): the place to change them."""

    def turn(self, g, a):
        """Once a turn while it is awake, before it does anything, even when it cannot act."""

    def plan(self, g, a) -> bool:
        """It is free to act: not winding up, not open, and it knows where you are. True if this was its turn."""
        return False

    def takes(self, g, a, n, how, wait) -> int:
        """How much of `n` it would really feel. `how` is "blow" for your own, "blast" for all the rest. Asked beforehand as well,
        for what the page promises, so it must change nothing. `wait` 0 is this turn: what you do now and the marks that go
        off when it ends, both before the creatures move. 1 is the turn after that."""
        return n

    def falls(self, g, a) -> bool:
        """Its life is gone. True if it is not done yet; you must then have left it, or its place, in good order."""
        return False

    def world(self, g):
        """Once a turn, after the marks have gone off and before the creatures move. It cannot close your last way out."""

    def says(self, g, a) -> str:
        """The line on its card: what its trade means for you right now, in the page's plain words."""
        return ""

    def strike(self, g, a) -> str | None:
        """What a blow of yours would do right now, if "Strike it for 4" would not say it, in five words or so. None: do not offer one."""
        return "" if self.takes(g, a, 1, "blow", 0) else None

    def missed(self, g, a):
        """You struck it, and felt nothing give."""

    def show(self, g, a):
        """What the page needs to draw it: a plain dict, or None. `mood` in it takes the place of "Coming for you" on the card."""
        return None


from web.trades.echo import Echo  # noqa: E402
from web.trades.revenant import Revenant  # noqa: E402
from web.trades.scribe import Scribe  # noqa: E402
from web.trades.wisp import Wisp  # noqa: E402

TRADES = {t.name: t for t in (Echo(), Revenant(), Scribe(), Wisp())}
