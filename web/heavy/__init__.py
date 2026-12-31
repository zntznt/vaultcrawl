"""Keepers that are too much for you as you are. Each carries ONE burden: a rule that is always true of it, and against which stepping aside and striking when it is
open is as good as hopeless. The rule is the whole of it: whatever gets round it, gets round it, and nobody has to have thought of that beforehand.

A burden lives in its own file and plugs in here. It sits on top of what the kind is known for (web/trades). `a` is the creature; what you keep about it goes on it as plain
attributes, what you keep about its room in `self.at(g, a)`. Nothing may depend on the order of a set, on `id()`, on the clock or on the hash seed. Whatever you lay on the ground goes
through `g._lay`, `g._fit`, `g._sow` or a check of `g.fair()`: hopeless means that you do not win, never that you cannot get out.
"""
from __future__ import annotations


class Burden:
    name = ""                         # the file, and what a.burden says
    word = ""                         # goes before its name: "the Rooted Echo of ..."
    rule = ""                         # said once you know it: what is always true of it, in one plain sentence, with its numbers. Not what to do about it
    sign = ""                         # seen from outside, before you know: what there is to see on the ground by its room, in one plain sentence

    def at(self, g, a) -> dict:
        """What this burden has standing on this ground for this one."""
        return g.level.__dict__.setdefault("burdens", {}).setdefault(f"{a.source}", {})

    def fits(self, g, a, room: set) -> bool:
        """Could it live there? Say no where the room or the country would make it empty."""
        return True

    def arm(self, g, a):
        """It has just been given its life and its attacks, or been given them again because the dark thickened: the place to change them."""

    def place(self, g, a, room: set):
        """Once, on fresh ground: what stands about in its room, and outside it for whoever looks. Keep off `g._busy()`, `g.steps`, `g._gates`."""

    def world(self, g, a):
        """Once a turn, asleep or awake, after the marks have gone off and before the creatures move."""

    def leads(self, g, a) -> bool:
        """It is awake, free to act and has seen you. True if this was its turn."""
        return False

    def aims(self, g, a):
        """The tile it is after in place of you, or None."""
        return None

    def takes(self, g, a, n, how, wait) -> int:
        """How much of `n` it would feel. "blow" is your own hand, "blast" all the rest. Asked beforehand for every promise on the page: it must change nothing."""
        return n

    def hurt(self, g, a, n, how):
        """It has just lost `n` life."""

    def blown(self, g, a, gone: dict):
        """This has just gone off, anywhere: {tile: (damage, elements, link, steam)}. `g.went` says whose, `g.strays` what was nobody's you know, `g.last` what was in it."""

    def over(self, g, a):
        """Its attack has gone off and it stands open."""

    def tells(self, g, a, wounds) -> str:
        """What to add to words that promise these wounds, [(who, how much)], because of this one. It must be true."""
        return ""

    def gains(self, g, a) -> bool:
        """An attack of its is over and it has lost no more life than before. Is the player getting somewhere with it all the same?"""
        return False

    def says(self, g, a) -> str:
        """On its card, beside the rule: how things stand with it right now, with the number."""
        return ""

    def shows(self, g, a) -> dict:
        """What the page needs to draw it, plain and small. Sent while it is in sight, or once you know the rule."""
        return {}

    def outside(self, g, a) -> dict:
        """What the page needs to draw its sign by the room. Tiles must be ones you could have seen from outside."""
        return {}


from web.heavy.bell import Bell  # noqa: E402
from web.heavy.court import Court  # noqa: E402
from web.heavy.deaf import Deaf  # noqa: E402
from web.heavy.gloam import Gloam  # noqa: E402
from web.heavy.hunger import Hunger  # noqa: E402
from web.heavy.plate import Plate  # noqa: E402
from web.heavy.root import Root  # noqa: E402
from web.heavy.scale import Scale  # noqa: E402

BURDENS = {b.name: b for b in (Bell(), Court(), Deaf(), Gloam(), Hunger(), Plate(), Root(), Scale())}
