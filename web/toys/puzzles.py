"""Things to work out, in the open. What each asks is in web/puzzles/; here is where they stand, the box, and the cord that puts them back."""
from __future__ import annotations

import os

from web.puzzles import PUZZLES
from web.toys import Toy
from web.toys.locks import Ground, Locks

GOODS = ("matter", "sparks", "life", "window")
APART = 12
far = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def here(g) -> set:
    """Who of the ten is about in this world."""
    return {f["k"] for f in g.level.__dict__.get("toys", {}).get("life", {}).get("folk", ())}


class Puzzles(Toy):
    name = "puzzles"

    def those(self, g) -> list:
        return self.at(g).get("list", [])

    def place(self, g, rooms):
        have = self.at(g)
        have["list"] = []
        if not g._on_surface() or not g.lands.get(g.land, {}).get("notes"):
            return
        rng, only = self.rng(g), os.environ.get("PUZZLE")           # PUZZLE=twins: only that one, for looking at it and for the bench
        about, notes = here(g), len(g.lands[g.land]["notes"])
        kinds = [k for k in PUZZLES if k in only.split(",")] if only else sorted(PUZZLES)
        for k in kinds if only else ():
            if (who := PUZZLES[k].who) and who not in about:
                from web.toys import life
                life.add(g.level.toys["life"], who, min(g.level.toys["life"]["floor"] - g._busy(), key=lambda c: (abs(far(c, g.level.player_start) - 5), c)), want=None)
                about.add(who)
        rng.shuffle(kinds)
        kinds.sort(key=lambda k: not PUZZLES[k].who)                 # who is about comes first: they are not everywhere
        for k in kinds:
            p = PUZZLES[k]
            if len(have["list"]) >= 1 + (notes > 4) + (notes > 12):
                break
            if p.who and p.who not in about:
                continue
            hard, ground = 1 + min(2, (g.relit + 2 * len(have["list"])) // 5), Ground(g)
            for size in p.sizes:
                for at, cut in self.sites(g, ground, rng, size):
                    x, y, w, h = *at, *size
                    was = {c: g.level.tiles[c[1]][c[0]] for c in cut}
                    self.pave(g, dict.fromkeys(cut, "."))
                    if o := p.lay(g, rng, at, size, hard):
                        break
                    self.pave(g, was)
                else:
                    continue
                o = {**o, "k": k, "hard": hard, "done": False, "taken": False, "good": rng.choice(GOODS), "tiles": [(i, j) for j in range(y - 1, y + h + 1) for i in range(x - 1, x + w + 1)]}
                have["list"].append(o)
                have.update(dict.fromkeys([*o["tiles"], *cut], 1))
                getattr(g.level, "wild", set()).difference_update([(a + i, b + j) for a, b in cut for i in (-1, 0, 1) for j in (-1, 0, 1)])      # nothing grows on it, or up in front of it
                if (floor := g.level.toys.get("life", {}).get("floor")) is not None:
                    floor |= set(cut) - self.solid(g)              # and whoever lives here may walk in
                break

    @staticmethod
    def pave(g, tiles):
        for (x, y), t in tiles.items():
            g.level.tiles[y][x] = t

    def sites(self, g, ground, rng, size, most=10) -> list:
        """Where a clearing could be cut out of the rock beside a lane: [(its top left corner, all that has to be cut)]. The nearer to where you come in, the sooner."""
        if not ground.rock:
            return []
        (w, h), out, start, tiles = size, [], g.level.player_start, g.level.tiles
        mine = [o["tiles"][0] for o in self.those(g)]
        for y in range(2, ground.h - 2):
            for x in range(2, ground.w - 2):
                if tiles[y][x] == "#" or (x, y) in ground.no:
                    continue
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    side = [(x + j * n, y + i * n) for n in (-1, 0, 1)]
                    if any(tiles[b][a] == "#" or (a, b) in ground.no or tiles[b + j][a + i] != "#" for a, b in side):
                        continue
                    for deep in (1, 2, 3):
                        cut = [(a + i * n, b + j * n) for a, b in side for n in range(1, deep + 1)]
                        for shift in range(-(h if i else w), 1, 2):
                            x0 = x + i * (deep + 1) - (w + 1 if i < 0 else 0) if i else x + shift
                            y0 = y + j * (deep + 1) - (h + 1 if j < 0 else 0) if j else y + shift
                            if not ((shift <= -1) and (shift + (h if i else w) >= 0)):
                                continue                           # the way in opens onto it with all its three tiles
                            if not ground.clear(ground.rock, x0 - (i <= 0), y0 - (j <= 0), x0 + w + 1 + (i >= 0), y0 + h + 1 + (j >= 0)):
                                continue
                            if any(far((x0, y0), c) < APART for c in mine):
                                continue
                            out.append(((x0 + 1, y0 + 1), sorted({*cut, *((a, b) for a in range(x0, x0 + w + 2) for b in range(y0, y0 + h + 2))})))
        rng.shuffle(out)
        out.sort(key=lambda q: far(q[0], start) // 12)
        return out[:most]

    def on(self, g):
        """The one you stand on."""
        me = (g.player.x, g.player.y)
        return next((o for o in self.those(g) if me in o["tiles"]), None)

    # ---------------------------------------------------------------- the hooks, handed on
    def solid(self, g):
        return set().union(*(PUZZLES[o["k"]].solid(g, o) | (set() if o["done"] else {o["box"]}) for o in self.those(g)))

    def stops(self, g, c):
        return c in self.at(g) and c in self.solid(g)      # nothing of a puzzle stands off its own tiles

    def bump(self, g, c, way):
        o = next(o for o in self.those(g) if c in o["tiles"])
        if c == o["box"] and not o["done"]:
            g.log("The box is shut. " + PUZZLES[o["k"]].says(g, o))
            return False
        return not o["done"] and PUZZLES[o["k"]].bump(g, o, c, way)

    def turn(self, g):
        for o in self.those(g):
            if not o["done"] and PUZZLES[o["k"]].turn(g, o):
                o["done"] = True
                g.fx.append(dict(t="puzzle", what="open", at=list(o["box"]), k=o["k"]))
                g.log("Something clicks. The box is open.")
                PUZZLES[o["k"]].solved(g, o)

    def settled(self, g):
        for o in self.those(g):
            if not o["done"]:
                PUZZLES[o["k"]].settled(g, o)

    def blown(self, g, gone):
        for o in self.those(g):
            if not o["done"]:
                PUZZLES[o["k"]].blown(g, o, gone)

    def aims(self, g, a):
        return next((to for o in self.those(g) if not o["done"] and (to := PUZZLES[o["k"]].aims(g, o, a))), None)

    def entered(self, g, c):
        o = next((o for o in self.those(g) if o["done"] and not o["taken"] and c == o["box"]), None)
        if not o:
            return
        o["taken"], good = True, o["good"]
        n = {"matter": 3 + 2 * o["hard"], "sparks": g.most(), "life": 6 + 3 * o["hard"], "window": 0}[good]
        out = dict(t="puzzle", what="find", at=list(c), good=good, n=n)
        if good == "matter":
            g.system("salvage").inventory(g).add({"scrap": n})
            g.log(f"You find {n} matter in the box.")
        elif good == "sparks":
            g.sparks = g.most()
            g.log("You find a box of matches, and all your sparks are back.")
        elif good == "life":
            g._mend(n)
            g.log(f"You find something warm to drink. It mends you {n}.")
        else:
            out["tiles"] = Locks().window(g)
            g.log("You find a window. It looks out on a dark room you have not seen.")
        g.fx.append(out)

    # ---------------------------------------------------------------- your hands
    def corded(self, g):
        o = self.on(g)
        return o if o and not o["done"] and (g.player.x, g.player.y) == o.get("cord") and PUZZLES[o["k"]].moved(g, o) else None

    def act(self, g):
        if not (o := self.corded(g)):
            return False
        PUZZLES[o["k"]].undo(g, o)
        g.fx.append(dict(t="puzzle", what="cord", at=list(o["cord"])))
        g.pass_turn()
        return True

    def do(self, g, arg):
        if (o := self.on(g)) and not o["done"]:
            PUZZLES[o["k"]].do(g, o, arg)

    def can(self, g):
        if not (o := self.on(g)) or o["done"]:
            return []
        return PUZZLES[o["k"]].can(g, o) + ([["a", "act", None, "Pull the cord: all of this goes back to how it was", False]] if self.corded(g) else [])

    # ---------------------------------------------------------------- the picture
    def show(self, g, known):
        out = [dict(k=o["k"], word=PUZZLES[o["k"]].word, box=[*o["box"]], cord=[*o["cord"]] if o.get("cord") else None, hard=o["hard"], done=o["done"], taken=o["taken"],
                    good=o["good"] if o["done"] else "", says="" if o["done"] else PUZZLES[o["k"]].says(g, o), on=self.on(g) is o, moved=not o["done"] and PUZZLES[o["k"]].moved(g, o),
                    **PUZZLES[o["k"]].shows(g, o)) for o in self.those(g) if known.intersection(o["tiles"])]
        return dict(list=out) if out else None


TOYS = [Puzzles]
