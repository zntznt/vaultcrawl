"""The shared court: a note that belongs to two worlds is a room that belongs to two worlds. What it does in play; its ground is laid in web/patterns/court.py."""
from __future__ import annotations

from web.toys import Toy


class Court(Toy):
    name = "court"


TOYS = [Court]
