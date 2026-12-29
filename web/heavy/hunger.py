"""Starving. It eats whatever lies loaded near it, and grows by it."""
from __future__ import annotations

from web.heavy import Burden


class Hunger(Burden):
    name, word = "hunger", "Starving"
    rule = "It eats whatever lies loaded near it, and grows by it."
    sign = "Nothing at all lies about near this door."
