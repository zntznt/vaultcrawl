"""Plated. One element alone does nothing to it, and neither does your hand."""
from __future__ import annotations

from web.heavy import Burden


class Plate(Burden):
    name, word = "plate", "Plated"
    rule = "One element alone does nothing to it, and neither does your hand."
    sign = "The walls by the door are scored, and nothing went in."
