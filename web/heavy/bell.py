"""Tolling. Every 9th turn its whole room goes off at once."""
from __future__ import annotations

from web.heavy import Burden


class Bell(Burden):
    name, word = "bell", "Tolling"
    rule = "Every 9th turn its whole room goes off at once."
    sign = "A low hum comes through the floor by the door, and stops, and comes again."
