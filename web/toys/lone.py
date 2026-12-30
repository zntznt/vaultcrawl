"""The discovery: a note nothing links to is found from the one place that comes nearest to it. What it does in play; its ground is laid in web/patterns/lone.py."""
from __future__ import annotations

from web.toys import Toy


class Lone(Toy):
    name = "lone"


TOYS = [Lone]
