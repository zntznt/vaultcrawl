"""The letterboxes. Each is for one colour. On top lies what is to go, and you can lay it there; into the slot nobody puts anything but the letter carrier.

He does here what he does everywhere (web/folk/post.py): he takes what is nearest to him, and leaves it with the nearest one who has not
had his visit yet, never with the one it lay by. So what lies by one goes to the next, and what lies on the very box that wants it is
certain to go to another. Whom he comes to next is a matter of where they stand. The raised flag only calls him, and says where he
begins. The boxes only measure: when each has had its visit and it is not right, what came in is what is to go.
"""
from __future__ import annotations

from types import SimpleNamespace as N

from web.marks import ELEMENTS
from web.puzzles import Puzzle

gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
LONG = 70                              # turns after which a round counts as over, whatever has kept him


def played(o, tray, flag, at) -> dict:
    """His whole round by his own rule, with nobody else about: this lies on the boxes, that flag is up, he stands at `at`. What has become of it."""
    from web.folk import PEOPLE
    from web.puzzles import PUZZLES
    from web.toys.life import Turn         # these are only there once everything is read
    o = dict(o, tray=[*tray], slot=[None] * len(tray), flag=flag, on=None, done=False, k="post", t=0)
    floor, f = set(o["tiles"]) - set(o["boxes"]) - {o["box"]}, dict(id=1, k="post", at=at, home=at, pose="")
    s = dict(folk=[f], drops=[], floor=floor, dark=frozenset(), busy=frozenset(), held=0, maps={}, run=0, still=0)
    lie = N(crystals={}, plants=(), corpses=(), inventory=lambda g: None)
    g = N(player=N(x=-99, y=-99), loop=None, marks={}, actors=[], holders={}, steps={}, _gates={}, fx=[], _eyes=(), turn=0, seed=0, land="", current_z=0, held=None, system=lambda n: lie,
          level=N(walkable=lambda x, y: (x, y) in floor, bodies={}, toys=dict(puzzles=dict(list=[o]), life=s)), log=lambda *a: None, loads={}, off=lambda a, b: (b[0] - a[0], b[1] - a[1]))
    for n in range(LONG):
        PEOPLE["post"].live(Turn(g, s).begin(), f)
        o["done"] = PUZZLES["post"].turn(g, o)
        if o["done"] or o["flag"] is None and o["on"] is None:
            break
    return dict(right=o["done"], came=o["last"], ran=o["ran"], tray=o["tray"], at=f["at"], turns=n + 1)


class Round(Puzzle):
    name, word, who = "post", "The letterboxes", "post"
    sizes = ((7, 5), (5, 7), (5, 5))

    # ---------------------------------------------------------------- how it is made
    def lay(self, g, rng, at, size, hard):
        """A round that comes out; then two or three things of it change places. Thrown away if raising flags alone would do it."""
        (x, y), (w, h) = at, size
        tiles = [(i, j) for j in range(y - 1, y + h + 1) for i in range(x - 1, x + w + 1)]
        inner = [(i, j) for i, j in tiles if x <= i < x + w and y <= j < y + h]
        ends, k = [tiles[0], tiles[w + 1], tiles[-w - 2], tiles[-1]], 4 + (hard > 2 and w * h > 25)
        for _ in range(150):
            boxes = []
            for c in rng.sample(inner, len(inner)):
                if len(boxes) < k and all(gap(c, b) > 1 + (k < 5) for b in boxes):
                    boxes.append(c)
            if len(boxes) < k:
                continue
            box, cord = rng.sample(ends, 2)
            o = dict(boxes=boxes, box=box, cord=cord, tiles=tiles, wants=[-1] * k, slot=[None] * k, flag=None, on=None, last=[None] * k, ran=[], tries=0, t=0)
            tray, flag = rng.sample(range(6), k), rng.randrange(k)
            o["wants"] = played(o, tray, flag, cord)["came"]
            if None in o["wants"]:             # the last one lay on the only box still waiting: from there it never comes out
                continue
            some = rng.sample(range(k), 2 + (hard > 1))
            had = [tray[i] for i in some]
            for i, e in zip(some, had[1:] + had[:1]):
                tray[i] = e
            if not self.falls(o, tray, cord):
                break
        else:
            return None
        if f := self.him(g):                   # where there are letterboxes he is not far, and on this side of any threshold
            w, far, q = self.look(g), {cord}, [cord]
            for c in q:
                q += [n for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)) if n not in far and len(q) < 900 and g.level.walkable(*n) and n not in g.steps and not far.add(n)]
            if out := [c for c in q if c not in tiles and w.bare(c)]:
                f["at"] = f["home"] = min(out, key=lambda c: (abs(gap(c, cord) - 10), c))
        return {**o, "start": [*tray], "tray": tray}

    @staticmethod
    def falls(o, tray, at, deep=4) -> bool:
        """Does it come out by raising flags and nothing else, so many times one after the other?"""
        had = [[*tray]]
        for _ in range(deep):
            for lie in [*had]:
                for flag in range(len(lie)):
                    if (r := played(o, lie, flag, at))["right"]:
                        return True
                    if r["tray"] not in had:
                        had.append(r["tray"])
        return False

    @staticmethod
    def look(g):
        from web.toys.life import Turn
        return Turn(g, g.level.toys["life"]).begin()

    @staticmethod
    def him(g):
        return next((f for f in g.level.__dict__.get("toys", {}).get("life", {}).get("folk", ()) if f["k"] == "post"), None)

    # ---------------------------------------------------------------- once a turn
    def solid(self, g, o):
        return set(o["boxes"])

    def turn(self, g, o):
        f = self.him(g)
        if o["on"] is None:
            if o["flag"] is not None and f and f["pose"] != "walk":
                self.called(g, o, f)
            return False
        o["t"] += 1
        if len(o["on"]) < len(o["boxes"]) and o["t"] < LONG and f:
            return False
        o.update(last=[*o["slot"]], on=None, t=0, tries=o["tries"] + 1)
        if o["slot"] == o["wants"]:
            return True
        for i, e in enumerate(o["slot"]):
            if e is not None and o["tray"][i] is None:
                o["slot"][i], o["tray"][i] = None, e
            elif e is not None and (c := (w := self.look(g)).spot(o["boxes"][i]) or w.spot(o["boxes"][i], 2)) and w.lay(c, e):
                o["slot"][i] = None
        n = self.right(o)
        g.fx.append(dict(t="puzzle", what="back", at=[*o["cord"]], k="post"))
        g.log(f"Every box has had its visit, and {n or 'none'} of {len(o['boxes'])} {'was' if n < 2 else 'were'} right. What came in lies on top now, to go again.")
        return False

    def called(self, g, o, f):
        """From far off, or from behind a threshold, he comes to a flag quicker than he goes his round, as long as nobody sees him run."""
        from web.folk.post import way
        w = self.look(g)
        for _ in range(3):
            c = w.ways().get(f["at"], (0, f["at"]))[1]
            if gap(f["at"], w.me) <= 14 and f["at"] in way(w, o["cord"], f["at"]) or c in w.full or c in w.g.marks:
                return
            w.put(f, c)
            if w.sees(c):
                return

    @staticmethod
    def right(o) -> int:
        return sum(a == b for a, b in zip(o["last"], o["wants"]))

    # ---------------------------------------------------------------- your hands
    def beside(self, g, o) -> list:
        from web.toys.life import KEYS
        return [(i, KEYS[d]) for i, c in enumerate(o["boxes"]) for d in [(c[0] - g.player.x, c[1] - g.player.y)] if d in KEYS]

    def bump(self, g, o, c, way):
        """Take what lies on it, lay on it what you have, or both at once."""
        if c not in o["boxes"]:
            return False
        i = o["boxes"].index(c)
        if g.held is None and o["tray"][i] is None:
            g.log("Nothing lies on it.")
            return False
        o["tray"][i], g.held = g.held, o["tray"][i]
        g.fx.append(dict(t="puzzle", what="tray", at=[*c], k="post"))
        g.pass_turn()
        return True

    def do(self, g, o, arg):
        if o["on"] is not None or not self.him(g) or type(arg) is not int or arg not in [i for i, _ in self.beside(g, o)] or arg == o["flag"]:
            return g.log("That flag cannot be raised now.")
        o["flag"] = arg
        g.fx.append(dict(t="puzzle", what="flag", at=[*o["boxes"][arg]], k="post"))
        g.pass_turn()

    def can(self, g, o):
        out = []
        for i, k in self.beside(g, o):
            lies, box = o["tray"][i], f"the letterbox for {ELEMENTS[o['wants'][i]]}"
            if g.held is not None or lies is not None:
                out.append([k, "move", k, (f"Lay your crystal of {ELEMENTS[g.held]} on {box}" + (f", and take the {ELEMENTS[lies]} off it" if lies is not None else "")) if g.held is not None else f"Take the crystal of {ELEMENTS[lies]} off {box}", False])
            if o["on"] is None and i != o["flag"] and self.him(g):
                out.append(["e", "use", ["puzzles", i], f"Raise the flag of {box}: the letter carrier comes, and begins at this one", False])
        return out

    def moved(self, g, o):
        return o["flag"] is not None or o["on"] is not None or o["tray"] != o["start"] or any(e is not None for e in o["slot"])

    def undo(self, g, o):
        """What is out of its place is looked for on the boxes, in his bag, in your hand and on the ground here; what cannot be found is new. More than there was of it is yours."""
        want, bag, shards, over = [*o["start"]], g.__dict__.get("folk_post") or {}, g.system("structures").crystals, []
        for e in [e for e in (*o["tray"], *o["slot"], g.held) if e is not None]:
            want.remove(e) if e in want else over.append(e)
        if o["on"] is not None and bag.get("e") in want:
            want.remove(bag["e"])
            bag.update(e=None, by=None, to=None)
        for c in o["tiles"]:
            if c in shards and g.loads[c] in want:
                want.remove(g.loads[c])
                g.level.bodies.pop(c, None)
                del shards[c]
        g.held = over.pop() if over else None
        for e in over:                         # one in your hand, the rest beside you
            (c := (w := self.look(g)).spot(o["cord"], 3)) and w.lay(c, e)
        o.update(tray=[*o["start"]], slot=[None] * len(o["boxes"]), flag=None, on=None, t=0)

    # ---------------------------------------------------------------- what is said of it
    def says(self, g, o):
        k, f = len(o["boxes"]), self.him(g)
        now = "There is no letter carrier in this world now." if not f else "He is walking with you, and does not go his round." if f["pose"] == "walk" \
            else f"He is on his round: {len(o['on'])} of {k} have had their visit." if o["on"] is not None else "A flag is up, and he is on his way." if o["flag"] is not None \
            else f"In his last round {self.right(o)} came right." if o["tries"] else "No flag is up."
        return f"{k} letterboxes, each for one colour. On top lies what is to go, and only the letter carrier puts anything in. All {k} have to come right in one round. {now}"

    def shows(self, g, o):
        nm = lambda e: None if e is None else ELEMENTS[e]
        return dict(boxes=[[*c, nm(o["wants"][i]), nm(o["tray"][i]), nm(o["slot"][i]), nm(o["last"][i])] for i, c in enumerate(o["boxes"])], flag=o["flag"], round=o["on"], ran=[*o["ran"]], tries=o["tries"])
