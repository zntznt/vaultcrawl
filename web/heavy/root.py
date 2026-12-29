"""Rooted. In its own room it mends 6 life every turn."""
from __future__ import annotations

from web.heavy import Burden


class Root(Burden):
    name, word = "root", "Rooted"
    rule = "In its own room it mends 6 life every turn."
    sign = "Roots have come out under the door."
