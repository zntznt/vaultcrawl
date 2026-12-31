"""Levels of scale: a note with parts is a room with parts. What it does in play; its ground is laid in web/patterns/within.py."""
from __future__ import annotations

from web.toys import Toy


class Within(Toy):
    name = "within"


TOYS = [Within]
