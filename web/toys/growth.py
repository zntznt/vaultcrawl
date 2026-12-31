"""What grows in a country and stands in your way: shelves, trees, whatever it has. The page draws it on every tile of `level.wild`."""
from __future__ import annotations

from web.places import spare
from web.toys import Toy


class Growth(Toy):
    name = "growth"

    def place(self, g, rooms):
        """A clump at a time, on open ground only, and wherever that cuts nobody off."""
        level, land = g.level, g.lands.get(g.land) or {}
        if not g._on_surface() or land.get("form") in ("maze", None):
            return
        rng, toys = self.rng(g), level.toys
        keep = [*g._busy(), *g.steps, *g.steps.values(), *level.fronts.values(), *level.spots.values(), *([g.gift] if g.gift else ())]
        near = {(x + i, y + j) for x, y in keep for i in range(-2, 3) for j in range(-2, 3)}.union(*rooms.values(), *(p.cells for p, _ in g._places))
        free = [(x, y) for y in range(2, min(level.h, level.below) - 2) for x in range(2, level.w - 2) if level.tiles[y][x] == "." and (x, y) not in near]
        bare, grown = set(free), set()
        for _ in range(len(free) // 28):
            x, y = rng.choice(free)
            for i in range(-2, 3):
                for j in range(-1, 2):
                    c = x + i, y + j
                    if c in bare and rng.random() < .55 and spare(c, level.walkable):
                        level.tiles[c[1]][c[0]] = "#"
                        bare.discard(c)
                        grown.add(c)
        level.wild |= grown
        if "open" in toys.get("country", {}):      # nobody is to be thrown into a tree
            toys["country"]["open"] -= grown


TOYS = (Growth,)
