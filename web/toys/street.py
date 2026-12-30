"""The promenade: what most ways lead through becomes the street. What it does in play; its ground is laid in web/patterns/street.py."""
from __future__ import annotations

from web.toys import Toy


class Street(Toy):
    name = "street"


TOYS = [Street]
