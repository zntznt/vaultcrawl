"""The horn player. Round, red in the face, a coil of brass about his middle, and deaf from it.

Somebody answered him once. So he goes where there is most to hear him, plays the only three calls he knows, always in the same order, and listens.
Come: whoever hears it comes nearer, a step for each breath; what holds a dark room comes walking in its sleep. Up: whoever sleeps is awake, and
whoever was catching their breath has got it back. Go: they all go, and the keepers go home. He has never noticed that this is his doing.
Then he empties the horn, and the floor is wet there.

He does not stop for a fight. What goes off within earshot he takes for the answer, and plays on without drawing breath.
"""
from __future__ import annotations

from web import folk
from web.folk import Person, mind, sway
from web.marks import ELEMENTS

COME, UP, GO = range(3)
NAMES, LONG = ("Come", "Up", "Go"), (3, 1, 4)      # turns each call lasts. In a fight Go is as short as Come
CARRIES = (9, 4, 9)                   # steps on foot, round corners and into held rooms
BREATH, HUSHED = 2, 25                # turns between two calls, and turns he is quiet when somebody stops the horn
LISTENS = 3                           # turns after a call in which a blast is an answer
SPENT = 30                            # turns he has no breath after playing Go for you
OPEN, FUSE = 2, 2                     # turns somebody woken stands there blinking, and turns until what was in the horn goes off
OWN = 3                               # wet places he leaves behind, the newest
STAYS = ("fin", "camel", "bearers", "horn", "diver", "twins")      # under the sand, passing through, or with their hands over their ears


class Horn(Person):
    name = "horn"
    steps = 2                         # light on his feet, for somebody that shape
    likes = {"scarf": 1, "diver": 1}  # he thinks she dances, and that the diver is hurrying off to tell somebody

    # ---------------------------------------------------------------- who hears it
    def ears(self, w, f, r) -> dict:
        """{tile: steps} as the sound goes: along the floor, through doorways, into the dark."""
        g, far, edge = w.g, {f["at"]: 0}, [f["at"]]
        for n in range(1, r + 1):
            edge = [c for x, y in edge for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) for c in [g.lap((x + i, y + j))] if c not in far and g.level.walkable(*c) and far.setdefault(c, n)]
        return far

    def beasts(self, w, far, asleep=None) -> list:
        """The creatures that hear it. Not a warden of the depths, and not an Echo, which only ever does what you do."""
        g = w.g
        return [a for a in g.actors if a.allegiance == "monster" and hasattr(a, "awake") and (a.x, a.y) in far and not a.is_boss and getattr(g.trade(a), "name", "") != "echo"
                and (asleep is None or a.awake != asleep)]

    def crowd(self, w, f, far) -> list:
        """Animals and people. Who walks with you, has settled, or is up to something with their hands stays where they are."""
        return [o for o in w.folk if o is not f and o["at"] in far and o["k"] not in STAYS and not o.get("cold") and not o.get("with") and (o["pose"] == "" or o["k"] not in folk.PEOPLE and o["pose"] in ("peck", "lit", "sit", "fish"))]

    def loud(self, w, f, call) -> int:
        return CARRIES[COME] if call == UP and mind(w.g, "horn")["you"] < 0 else CARRIES[call]

    # ---------------------------------------------------------------- the three calls
    def blow(self, w, f, call):
        g, r = w.g, self.loud(w, f, call)
        far, at = self.ears(w, f, r), f["at"]
        crowd, beasts, n = self.crowd(w, f, far), self.beasts(w, far), 0
        if call == UP:
            for a in beasts:
                if not a.awake:
                    g._rouse(a)
                    a.open, n = OPEN + 1, n + 1        # one of them is gone before this turn is over
                elif not a.wind and (a.open or getattr(a, "_staggered", 0)):
                    a.open, a._staggered, n = 0, 0, n + 1
            for o in crowd:
                o["rest"], n = 0, n + (o.get("rest", 0) > 0)
            w.startle(at, r)
        else:
            field = w.field(at)
            for o in crowd:
                for _ in range(1 if o["k"] in folk.PEOPLE or o.get("hurt") else 2):
                    if call == GO or w.gap(o["at"], at) > 1:
                        n += w.step(o, field, call == COME)
            for a in beasts:
                home = getattr(a, "post", None) or getattr(a, "_home", None)
                if a.wind or a.open > 0 or getattr(a, "_staggered", 0) or call == GO and not home or call == COME and w.gap((a.x, a.y), at) <= 1:
                    continue
                was = a.x, a.y
                g._walk(a, at if call == COME else home)
                n += (a.x, a.y) != was
                a._staggered = 1               # that was its turn
        if f.get("e") is not None:
            self.shoot(w, f, far)
        f.update(blew=g.turn, on=call)
        w.did(f, "call", n=call, r=r, cry=NAMES[call].lower() if not f["n"] else "", heard=n)

    def under(self, w, f, far) -> list:
        """Who stands on what comes out of the horn. Who likes you takes care whom it hits."""
        mine = [] if mind(w.g, "horn")["you"] >= 2 else [o["at"] for o in w.folk if o is not f and o["at"] in far and o["k"] not in ("birds", "fin") and o["pose"] != "perch"]
        return [c for c in dict.fromkeys([(a.x, a.y) for a in self.beasts(w, far)] + mine) if c not in (w.me, f["at"])]

    def shoot(self, w, f, far):
        tiles = self.under(w, f, far)
        if tiles and w.mark(tiles, f["e"], w.g.force(), FUSE):
            w.did(f, "shot", e=f.pop("e"), cry="blat")
            f["n"] = 99                        # and that is the end of this call

    # ---------------------------------------------------------------- his turn
    def answered(self, w, f):
        """Did something go off within earshot since he looked? Then he is not alone. If it was yours, that was you."""
        g, was = w.g, f.pop("near", None)
        now = [(t[0], t[1]) for x in g.fx if x["t"] == "boom" for t in x["tiles"]]
        tiles = now or [tuple(c) for c in (was or [()])[0] if tuple(c) not in g.marks]      # after the last mark of all nobody has a turn for two turns
        tiles = [c for c in tiles if w.gap(c, f["at"]) <= CARRIES[COME]]
        theirs = {*g.went, *g.strays, *map(tuple, was[1] if was else ())}
        if tiles and g.turn - f.get("blew", -99) <= LISTENS + 2 * (not now) and not f.get("hush"):
            f["breath"] = 0
            if not any(c in theirs for c in tiles) and g.turn > f.get("thanked", -99) + 20 and mind(g, "horn")["you"] < 2:
                f["thanked"] = g.turn
                sway(g, "horn", "you", 1)
                w.did(f, "answer", cry="you heard")
        if g.marks:
            f["near"] = [[c for c in g.marks if w.gap(c, f["at"]) <= CARRIES[COME]], [c for c in g.marks if c in g.signed or c not in g.yours]]

    def play(self, w, f, fight=False, home=False) -> bool:
        """One turn of the tune. True when it has come to its end."""
        f.setdefault("n", 0)
        if f.get("hush"):
            f["hush"] -= 1
            if not f["hush"]:
                f.pop("spent", None)
            return False
        if f.setdefault("breath", BREATH) > 0:
            f["breath"] -= 1
            return False
        call = f.setdefault("call", COME)
        self.blow(w, f, call)
        f["n"] += 1
        if f["n"] < (min(LONG[call], LONG[COME]) if fight else LONG[call]):
            return False
        f.update(n=0, breath=BREATH, call=(call + (2 if home and call == COME else 1)) % 3)
        if call == GO and f.pop("asked", 0):
            f.update(hush=SPENT, spent=1)
        return call == GO

    def place(self, w, f):
        """Where most would hear him. Best of all by a door that a keeper sleeps behind, as far in as he can wake it."""
        g, been = w.g, [tuple(b) for b in f.get("been", [])]
        who = [(o["at"], -8 if o["k"] == "twins" else 1) for o in w.folk if o is not f and o["k"] not in ("fin", "camel")]
        who = [(c, n) for c, n in who if w.gap(c, f["at"]) <= 22]
        doors, best = {}, None                 # from where a sleeper would come as far as he can wake it
        for a in g.holders.values():
            if not getattr(a, "awake", True) and w.gap((a.x, a.y), f["at"]) <= 22:
                for c in self.ears(w, dict(at=(a.x, a.y)), CARRIES[UP] + LONG[COME]):
                    doors[c] = doors.get(c, 0) + 6
        for c, far in w.field(f["at"], 700).items():
            if w.free(c) and c not in w.shards and w.gap(c, f["at"]) > 3:
                much = doors.get(c, 0) + sum(n for o, n in who if w.gap(o, c) <= 6) - far / 8 - sum(12 for b in been if w.gap(b, c) <= 5) + sum(n in w.s["floor"] for n in w.about(c)) / 4
                best = max(best or (much, c), (much, c))
        return best and best[1]

    def squeeze(self, w, f) -> bool:
        """He is wide and the lanes are narrow: whoever stands in his way changes places with him."""
        field = w.field(tuple(f["spot"]))
        o = min((o for o in w.folk if w.gap(o["at"], f["at"]) == 1 and field.get(o["at"], 9999) < field.get(f["at"], 0) and o["pose"] not in ("walk", "glad", "perch")), key=lambda o: (field[o["at"]], o["id"]), default=None)
        if o:
            f["at"], o["at"] = o["at"], f["at"]
        return bool(o)

    def drain(self, w, f):
        """The horn is full of water by now."""
        g, at = w.g, f["at"]
        if at not in g.wet() and at not in getattr(g.level, "ice", {}):
            pools = g.level.__dict__.setdefault("pools", set())
            pools.add(at)
            f["wet"] = [*map(tuple, f.get("wet", [])), at]
            for old in f["wet"][:-OWN]:
                pools.discard(old)
            f["wet"] = f["wet"][-OWN:]
        f["been"], f["spot"] = [*f.get("been", []), at][-3:], None
        w.did(f, "drain", cry="drip")

    def live(self, w, f):
        self.answered(w, f)
        twins = w.person("twins")
        if twins and w.gap(twins["at"], f["at"]) <= 3 and not f.get("hush") and w.g._sees(twins["at"], f["at"]):
            sway(w.g, "horn", "twins", -1)     # one of the two has a hand on the bell
            f.update(hush=HUSHED // 2, spot=None, been=[*f.get("been", []), f["at"]][-3:])
            w.did(f, "hush", cry="stop that")
        if not f.get("spot"):
            f["spot"], f["t"] = self.place(w, f) or f["at"], 0
            w.field(f["spot"], 1400)
        if f["at"] != tuple(f["spot"]):
            if f.get("n") or not (w.to(f, tuple(f["spot"])) or self.squeeze(w, f)):
                f["t"] += 1
                if f["t"] > 2 or f.get("n"):
                    f["spot"] = f["at"]        # here will do
            return True
        if self.play(w, f):
            self.drain(w, f)
        return True

    def danger(self, w, f, foes):
        self.answered(w, f)
        if f["at"] in w.g.marks or f.get("hurt"):
            return False                       # that much he does see. And once it has hurt, he tucks the horn under his arm and minds the ground
        self.play(w, f, fight=True)
        return True

    def settled(self, w, f):
        """At home he leaves out the one that wakes people."""
        self.play(w, f, home=True)

    def heard(self, w, f, n):
        super().heard(w, f, n)
        if n["what"] == "fell":                # for the dead he plays Go
            f.update(call=GO, n=0, breath=0, spot=f["at"])

    # ---------------------------------------------------------------- you
    def offers(self, w, f, fight):
        g, you, out = w.g, mind(w.g, "horn")["you"], []
        if f["pose"] in ("walk", "glad") or f.get("hush"):
            return out
        call = f.get("call", COME)
        if g.held is not None and f.get("e") is None and you >= 0 and not (fight and f.get("hurt")):
            e, name = g.held, ELEMENTS[g.held]

            def load():
                g.held = None
                f["e"] = e
                w.did(f, "load", e=e)
            whom = "under every creature that hears it, and nobody else" if you >= 2 else "under everybody that hears it but you two, animals and people as well"
            out.append((8, f"Put your crystal of {name} into the horn: {NAMES[call]}, his next call, lays {g.force()} {name} {whom}. It goes off {FUSE} turns later", load))
        if you >= 2 and not (fight and f.get("hurt")) and call != GO and not f.get("n"):
            def ask():
                f.update(call=GO, breath=0, spot=f["at"], asked=1)
                w.did(f, "nod", cry="go")
            out.append((7, f"Ask him for Go, now: for {LONG[COME] if fight else LONG[GO]} turns every creature within {CARRIES[GO]} steps of him that is not in the middle of an attack goes home, a step a turn. Then he has no breath for {SPENT}", ask))
        elif not f.get("asked") and (not fight or call == UP):
            def stop():
                f.update(hush=HUSHED, n=0, breath=BREATH)
                sway(g, "horn", "you", -1)
                w.did(f, "hush", cry="mf")
            out.append((1, f"Put your hand in the horn: no call for {HUSHED} turns, and he thinks less of you", stop))
        return out

    def says(self, w, f):
        if f.get("hush"):
            return f"Out of breath for {f['hush']} more turns." if f.get("spent") else f"Somebody stopped his horn. He sulks for {f['hush']} more turns."
        if w.fight and f.get("hurt"):
            return "Has the horn under his arm, and minds the ground."
        call = f.get("call", COME)
        does = ("whoever hears it comes to him, keepers in their sleep", f"whatever sleeps within {self.loud(w, f, UP)} steps wakes up", "whoever hears it goes away, keepers home")[call]
        load = f" There is a crystal of {ELEMENTS[f['e']]} in the horn." if f.get("e") is not None else ""
        if f.get("spot") and f["at"] != tuple(f["spot"]) and not w.fight:
            return f"On his way to where more can hear him. First he plays {NAMES[call]}: {does}.{load}"
        return f"{'Plays' if f.get('n') else 'Draws breath. Next is'} {NAMES[call]}: {does}.{load}"

    def show(self, w, f):
        out = dict(call=f.get("call", COME), last=f.get("on", COME), r=self.loud(w, f, f.get("on", COME)))
        return out | ({"hush": 1 + bool(f.get("spent"))} if f.get("hush") else {})
