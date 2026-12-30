"""The discovery: a note that hardly hangs on anything is found from the one place that comes nearest to it. Its ground is laid in web/patterns/lone.py.

The leaf is ground like any other, with a sheet of paper hung across it: whoever walks at it is through, and so is a blast, and a thing shoved or thrown. Whatever
goes through tears it for good. While it is whole nobody sees through it, but the light in there does come out. Tearing it is heard as far as something thrown.
Nobody held this room and it never went dark: it is lit ground, and what stands in it still has its power. There is nobody to take it from.
"""
from __future__ import annotations

from web.toys import Toy
from web.toys.senses import LOUD

ORTH = ((0, -1), (-1, 0), (1, 0), (0, 1))
LOUD["tear"] = ("at", 5)
OPEN = 6                              # so far before it nothing grows


class Lone(Toy):
    name = "lone"

    def those(self, g) -> dict:
        """{note: its leaf, where its thing stands, whether the leaf is torn}"""
        return self.at(g).get("those", {})

    def place(self, g, rooms):
        have, level, know = self.at(g), g.level, g.system("knowledge")
        level.leaves, level.nook, level.unfound = set(), set(), set()      # shut leaves; every tile of such a room; those that the page may not tell of
        for note in sorted(g.lands.get(g.land, {}).get("lone", ())) if g._on_surface() else ():
            room = set(g._room(note))
            leaf = next((c for x, y in sorted(room) for i, j in ORTH for c in [(x + i, y + j)] if c not in room and level.tiles[c[1]][c[0]] != "#"), None)
            if leaf is None:
                continue
            xs, ys = zip(*room)
            have.setdefault("those", {})[note] = dict(leaf=leaf, at=(sorted(xs)[len(xs) // 2], sorted(ys)[len(ys) // 2]), torn=False)
            level.leaves.add(leaf)
            level.unfound.add(note)
            level.nook |= room | {leaf}
            g._town_tiles.add(leaf)
            i, j = next((leaf[0] - x, leaf[1] - y) for x, y in room if abs(leaf[0] - x) + abs(leaf[1] - y) == 1)
            have.update({(leaf[0] + i * d, leaf[1] + j * d): note for d in range(3)})      # the page puts no furniture there
            for d in range(1, OPEN + 1):           # nothing grows in its light, or one would walk by a hedge
                for q in range(-1 - d // 2, 2 + d // 2):
                    g._overlay.pop((leaf[0] + i * d + j * q, leaf[1] + j * d + i * q), None)
        if know is not None and not hasattr(know, "_leaf"):
            know._leaf = know._occludes
            know._occludes = lambda g, x, y: bool(leaves := getattr(g.level, "leaves", None)) and g.lap((x, y)) in leaves or know._leaf(g, x, y)

    # ---------------------------------------------------------------- what tears it
    def tear(self, g, note):
        o = self.those(g)[note]
        if not o["torn"]:
            o["torn"] = True
            g.level.leaves.discard(o["leaf"])
            g.level.unfound.discard(note)
            g.fx.append(dict(t="tear", at=[*o["leaf"]], note=note))
            g._look()

    def entered(self, g, c):
        for n, o in self.those(g).items():
            if o["leaf"] == c:
                self.tear(g, n)

    def blown(self, g, gone):
        for n, o in self.those(g).items():
            if gone.get(o["leaf"], (0,))[0]:
                self.tear(g, n)

    def settled(self, g):
        """Somebody else is standing in it, or something went through."""
        for n, o in self.those(g).items():
            if not o["torn"] and (g.actor_at(*o["leaf"]) or o["leaf"] in g.loads or any(self.through(f, o["leaf"]) for f in g.fx)):
                self.tear(g, n)

    @staticmethod
    def through(f, c) -> bool:
        if f["t"] not in ("shove", "throw", "fly") or not f.get("at") or not (f.get("to") or f.get("into")):
            return False
        (x, y), (u, v) = f["at"], f.get("to") or f["into"]
        return (c[0] - x) * (v - y) == (c[1] - y) * (u - x) and min(x, u) <= c[0] <= max(x, u) and min(y, v) <= c[1] <= max(y, v) and c != (x, y)

    # ---------------------------------------------------------------- what is in there
    def reached(self, g):
        me = g.player.x, g.player.y
        return next((n for n, o in self.those(g).items() if o["torn"] and me in g.level.nook and max(map(abs, g.off(me, o["at"]))) < 2 and g._full(n, None)), None)

    def hand(self, arg):
        return "take"

    def can(self, g):
        from web.relight import BOONS, boon_line
        if not (n := self.reached(g)):
            return []
        k = g.subject(n)
        k = g.last_boon or "sword" if k == "bench" else k
        return [["e", "use", [self.name, n], f"Take {BOONS[k][0]}: {boon_line(k)}", False]]

    strike = can

    def do(self, g, arg):
        if arg is not None and arg == self.reached(g):
            g._hand(arg, self.those(g)[arg]["at"], 1)
            g.pass_turn()

    def show(self, g, known):
        out = []
        for n, o in self.those(g).items():
            (x, y), room = o["leaf"], g._room(n)
            side = next(k for k, (i, j) in enumerate(ORTH) if (x + i, y + j) in room)
            i, j = ORTH[side]
            if (x, y) in known or (x - i, y - j) in known:
                out.append(dict(note=n, title=g._title(n), at=[x, y], side=side, stand=[*o["at"]], torn=o["torn"], full=g._full(n, None) > 0))
        return out or None


TOYS = [Lone]
