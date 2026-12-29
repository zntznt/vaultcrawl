"""Unlit. Its marks do not say when they go off, unless there is light on them."""
from __future__ import annotations

from web.heavy import Burden


class Gloam(Burden):
    name, word = "gloam", "Unlit"
    rule = "Its marks do not say when they go off, unless there is light on them."
    sign = "No light gets past this door."
