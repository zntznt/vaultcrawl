"""The six ways of being, as something you put on in a fight.

Putting one on takes your turn and lasts a few. There is no taking it off, but a blow of yours ends it at once, and then none of
them comes for a while. Strike from another square than the one you changed on, and whoever that blow finds is wide open. Walking about you may wear any of them for as long as you like: it begins to run out when something wakes.

    umbrella   marks pass under you and the wind takes you one more step the way you last went. Charge and light reach you up there
    long ears  the nearest one stops where it is. What it has marked still goes off
    small      they go for where you were when you shrank. A hound follows its nose and finds you all the same
    horn       whoever is awake near you goes the way you go, so you get no nearer and no further

The lamp and the eye are for looking round and do nothing in a fight. Two of the four lie in every dark world until you have them all:
one on the way to the nearest dark room, and one inside it.
"""
from __future__ import annotations

import random

from web.marks import CHARGE, LIGHT, ORTH
from web.toys import Toy

LASTS = {"drift": 4, "hush": 4, "small": 5, "echo": 5}     # turns, the one in which you put it on among them: enough to walk three squares and strike
LOOKS = ("lantern", "eyeless")
NAMES = {"drift": "Umbrella", "hush": "Long ears", "small": "Small", "echo": "Horn", "lantern": "Lamp", "eyeless": "Eye"}
REST = 8                              # turns before you can be anything else again
OPENS = 2                             # and those in which whoever you caught off guard stands open
NEAR, HEARD = 8, 5                    # how close somebody awake must be for it to be a fight, and to go the way you go
UP = 1 << CHARGE | 1 << LIGHT         # what reaches you under the umbrella
NOWHERE = (-99, -99)
WAY = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north", (1, 1): "southeast", (-1, 1): "southwest", (1, -1): "northeast", (-1, -1): "northwest"}


def turns(n) -> str:
    return f"{n} turn{'' if n == 1 else 's'}"


class Beings(Toy):
    name = "beings"

    @staticmethod
    def me(g) -> dict:
        """What walks with you: the way you are, the turns left of it, and the turns until the next."""
        return g.__dict__.setdefault("being", dict(way=None, left=0, now=False, rest=0, blows=0, spot=None, whom=None, was=None, seen=-1, used=[], laid=[]))

    def on(self, g, way) -> bool:
        """Are you this, right now, with its time running? Your own blow has ended it even before the marks go off."""
        s = self.me(g)
        return s["left"] > 0 and s["way"] == way and s["blows"] == g.blows

    # ---------------------------------------------------------------- where they lie
    def place(self, g, rooms):
        own, land, laid = g.system("effects").collected, g.lands.get(g.land, {}), self.me(g)["laid"]
        order = random.Random(f"{g.seed}:beings").sample(sorted(LASTS), len(LASTS))
        want = sorted((w for w in order if w not in own), key=lambda w: w in laid)
        if land.get("still"):                      # an empty world has one of the two for looking round, while there are any
            land["gift"] = next((w for w in (*LOOKS, *want) if w not in own and w not in laid), land.get("gift"))
            laid.append(land["gift"])
        elif g._on_surface() and g.holders and want:
            for c, way in zip(self._spots(g), want):
                self.at(g)[c] = way
                laid.append(way)

    def _spots(self, g) -> list:
        """One tile on the walk to the nearest dark room, as Seek would walk it, and one inside."""
        from web.worlds import HALL
        p, was, level = g.player, (g.player.x, g.player.y), g.level
        start = level.spots.get(HALL, level.player_start)
        far = g._reach(start)
        lord = min((a for a in g.holders.values() if (a.x, a.y) in far), key=lambda a: (far[a.x, a.y], (a.x, a.y)), default=None)
        if lord is None:
            return []
        busy = {*g._busy(), *g.steps, *g.steps.values(), *getattr(level, "fronts", {}).values(), *level.spots.values()}
        walk, (p.x, p.y) = [], start
        while (d := g.route((lord.x, lord.y), g.ways.keys())) and d != (0, 0) and len(walk) < 9:
            c = p.x + d[0], p.y + d[1]
            walk.append(c)
            p.x, p.y = g.steps.get(c, c)
        p.x, p.y = was
        back, room = g._reach((lord.x, lord.y)), {*g._room(lord.source)}
        first = next((c for c in walk[2:] if c not in busy), None)
        second = max((c for c in room if c in far and c not in busy and c != first and back.get(c, 0) > 1), key=lambda c: (min(back[c], 5), c), default=None)
        return [c for c in (first, second) if c]

    def lying(self, g) -> dict:
        return {c: w for c, w in self.at(g).items() if w not in g.system("effects").collected}

    def entered(self, g, c):
        if way := self.lying(g).get(c):
            del self.at(g)[c]
            g.system("effects").collected[way] = g.lands[g.land]["sourceNoteId"]
            g.fx.append(dict(t="way", what=way, at=list(c)))
            g.log(f"You find another way to be. {NAMES[way]}: {self.words(g, way, plain=True)}. Press E.")

    def can(self, g):
        me = (g.player.x, g.player.y)
        near = {c: w for c, w in self.lying(g).items() if c in g._eyes and max(map(abs, g.off(me, c))) <= NEAR}
        far = g._reach(me) if near else {}
        at = min((c for c in near if 0 < far.get(c, 99) < 13), key=lambda c: (far[c], c), default=None)
        return [["g", "goto", list(at), "Pick up what lies there: another way to be", True]] if at else []

    # ---------------------------------------------------------------- putting one on
    def foes(self, g, near=NEAR) -> list:
        """Whoever is awake this close, the nearest first."""
        off = lambda a: [abs(d) for d in g.off((g.player.x, g.player.y), (a.x, a.y))]
        return sorted((a for a in g.actors if a.allegiance == "monster" and getattr(a, "awake", False) and max(off(a)) <= near),
                      key=lambda a: (max(off(a)), sum(off(a)), a.x, a.y))

    def herd(self, g) -> list:
        """Who goes the way you go: nobody that stands its ground when you pull, either."""
        return [a for a in self.foes(g, HEARD) if not a.is_boss and not getattr(a, "braced", False)]

    def words(self, g, way, plain=False) -> str:
        n, who = turns(LASTS.get(way, 0)), "the nearest one" if plain else self.foes(g)[0].name.split(" of ")[0]
        wind = f", and the wind takes you {'on' if plain else WAY[g.heading]}" if plain or g.heading and not g.firm() else ""
        return {"drift": f"marks pass under you for {n}{wind}", "hush": f"{who} stops where it is for {n}",
                "small": f"for {n} they go for where you {'were' if plain else 'stand now'}", "echo": f"for {n} whoever is awake near you goes the way you go",
                "lantern": "you see much further", "eyeless": "you see the whole of wherever you are"}[way]

    def worth(self, g, way) -> int:
        """0: it would do nothing for you now. 1: it would do something. 2: now is the time."""
        near, ahead, me = self.foes(g), g.ahead(), (g.player.x, g.player.y)
        due = ahead[0].get(me, (0, 0)) if ahead else (0, 0)
        if not near or due[0] and (way != "drift" or due[1] & UP):      # it takes the turn, and you would be standing in it
            return 0
        if way == "drift":
            soon = [gone[me] for gone in ahead[:LASTS[way]] if gone.get(me, (0,))[0]]
            return 1 + bool(due[0]) if soon and not any(n[1] & UP for n in soon) else 0
        if way == "hush":
            return 1 + any(gone.get((near[0].x, near[0].y), (0,))[0] for gone in ahead[:LASTS[way]])
        if way == "small":
            return int(any(not a.wind and a.open < 1 and a.kind != "hound" and not getattr(a, "down", 0) for a in near))
        then = ahead[2] if len(ahead) > 2 else {}  # you put it on, you take a step, and there it stands when that goes off
        near = self.herd(g)
        return bool(near) + any(then.get(g.lap((a.x + i, a.y + j)), (0,))[0] for a in near for i, j in ORTH)

    def strike(self, g):
        s, own = self.me(g), g.system("effects").collected
        if s["left"] or s["rest"]:
            return []
        good = sorted((-n, s["used"].index(w) if w in s["used"] else -1, w) for w in LASTS if w in own and (n := self.worth(g, w)))
        return [["e", "use", [self.name, w], f"{NAMES[w]}: {self.words(g, w)}", n < -1] for n, _, w in good[:2]]

    def press(self, g, arg=None):
        """The key for it. In a fight with one way to be, you are it. Otherwise it asks."""
        s, own, fight = self.me(g), g.system("effects"), self.foes(g)
        if not own.collected:
            return g.log("You are only yourself. Other ways to be lie about in the dark worlds.")
        if s["left"]:
            return g.log(f"You are this for {turns(s['left'])} more. A blow of yours ends it.")
        if s["rest"]:
            return g.log(f"You can be nothing else for {turns(s['rest'])} yet.")
        ways = [w for w in (*LASTS, *(() if fight else LOOKS)) if w in own.collected]
        if not ways:
            return g.log("What you have found is for looking round. It does nothing here.")
        if not fight and own.worn:
            ways = [None, *(w for w in ways if w != own.worn)]
        if len(ways) == 1:
            return self.do(g, ways[0])
        if type(arg) is int and 0 <= arg < len(ways):
            return self.do(g, ways[arg])
        if arg is None:
            say = lambda w: "Yourself again" if w is None else f"{NAMES[w]}: {self.words(g, w, plain=not fight)}"
            line = "It takes this turn. A blow of yours ends it: from another square than this one, it leaves them wide open. Then you are nothing else for a while." if fight else "For as long as you like. When something wakes, it begins to run out."
            return dict(menu=dict(do="effect", title="Be something else", options=[say(w) for w in ways], lines=[line]))

    def do(self, g, arg):
        s, own, fight = self.me(g), g.system("effects"), self.foes(g)
        if s["left"] or s["rest"] or arg is not None and not (isinstance(arg, str) and arg in own.collected and arg in NAMES):
            return None
        if not fight:                              # walking about, it is only a change of clothes
            own.worn = arg
            g.show("become", what=arg)
        elif arg in LASTS:
            self._start(g, arg, fight)
            g.show("become", what=arg)
            g.deed = "arms"                        # you change: that is not standing still
            g.wait(False)

    def _start(self, g, way, foes):
        s, me = self.me(g), (g.player.x, g.player.y)
        s.update(way=way, left=LASTS[way], now=True, blows=g.blows, spot=me, was=me, whom=foes[0] if way == "hush" else None)
        s["used"] = [w for w in s["used"] if w != way] + [way]
        g.system("effects").worn = way
        if way == "hush":
            foes[0]._staggered = max(1, getattr(foes[0], "_staggered", 0))

    def _end(self, g):
        s, own = self.me(g), g.system("effects")
        s.update(left=0, rest=REST)
        if own.worn in LASTS:
            own.worn = None
        g.show("become", what=None)

    # ---------------------------------------------------------------- what it does
    def bears(self, g, n):
        if not self.on(g, "drift"):
            return n
        me = (g.player.x, g.player.y)
        if self.me(g)["seen"] == g.turn:           # asked beforehand, what the ground will do. Else it is doing it now
            what = (g.ahead() or [{}])[0].get(me, (0, 0))[1]
        else:
            what = next((t[3] for f in reversed(g.fx) if f["t"] == "boom" for t in f["tiles"] if (t[0], t[1]) == me), 0)
        return 0 if what and not what & UP else n

    def aims(self, g, a):
        if a.allegiance != "monster" or getattr(a, "kind", "") == "hound":
            return None
        s = self.me(g)
        if getattr(a, "awake", False):
            return s["spot"] if s["now"] and s["way"] == "small" else None
        # walking about, nothing notices you until you are beside it
        small = g.system("effects").worn == "small" and max(map(abs, g.off((a.x, a.y), (g.player.x, g.player.y)))) > 1
        return NOWHERE if small else None

    def turn(self, g):
        s, foes, own = self.me(g), self.foes(g), g.system("effects")
        struck, me = s["blows"] != g.blows, (g.player.x, g.player.y)
        s.update(seen=g.turn, blows=g.blows, rest=max(0, s["rest"] - 1))
        if struck and (s["left"] or own.worn in LASTS):      # and you are yourself again
            if s["left"] and s["whom"] in g.actors:
                s["whom"]._staggered = 0
            if not s["left"] or me != s["spot"]:
                self._caught(g)
            s["now"] = False
            return self._end(g)
        if not s["left"]:
            s["now"] = False
            if not foes or own.worn not in LASTS:
                return
            self._start(g, own.worn, foes)         # you were this already when it woke
        s["left"] -= 1
        if s["way"] == "drift":
            self._wind(g, me)
        elif s["way"] == "hush" and s["whom"] in g.actors:   # one more than it uses up, so that it stands still in your turn, too
            s["whom"]._staggered = 1 + (s["left"] > 0)
        elif s["way"] == "echo":
            self._lead(g, *g.off(s["was"], me))
        s["was"] = me
        if not s["left"]:
            self._end(g)

    def _caught(self, g):
        """It was looking somewhere else. Not one your blow went past, or into: that has to be felt."""
        mine = self._tag(g.player)
        hit = next((f for f in reversed(g.fx) if f["t"] == "hit" and f["a"] == mine), None)
        a = hit and hit["n"] > 0 and next((a for a in g.actors if a.allegiance == "monster" and self._tag(a) == hit["b"]), None)
        if a and a.hp > 0 and not getattr(a, "down", 0):
            a.wind, a.commit, a.tying, a.open = None, 0, False, max(a.open, OPENS + 1)      # this turn does not count
            g.fx.append(dict(t="caught", b=hit["b"], at=[a.x, a.y]))

    @staticmethod
    def _free(g, c) -> bool:
        return g.level.walkable(*c) and g.actor_at(*c) is None and c != (g.player.x, g.player.y) and c not in g.steps and c not in g._gates

    def next(self, g):
        """Where the wind would take you from here, or None."""
        if not g.heading or g.firm():
            return None
        to = g.lap((g.player.x + g.heading[0], g.player.y + g.heading[1]))
        return to if self._free(g, to) and to not in g.system("structures").traps else None

    def _wind(self, g, me):
        g.phased = True                            # no feet on the ground: an Echo has nothing to go by
        if to := self.next(g):
            stood = g.fair()
            g.player.x, g.player.y = to
            if stood and not g.fair():
                g.player.x, g.player.y = me
            else:
                g.fx.append(dict(t="wind", at=list(me), to=list(to)))

    def _lead(self, g, i, j):
        if g.phased or max(abs(i), abs(j)) != 1:
            return
        for a in sorted(self.herd(g), key=lambda a: (-a.x * i - a.y * j, a.x, a.y)):    # the furthest along goes first
            was, to, stood = (a.x, a.y), g.lap((a.x + i, a.y + j)), g.fair()
            if ok := self._free(g, to) and (to not in g._town_tiles or bool(getattr(a, "post", None))):
                a.x, a.y = to
                if stood and not g.fair():
                    (a.x, a.y), ok = was, False
            g.fx.append(dict(t="led", b=self._tag(a), at=list(was), to=list(to), ok=ok))

    @staticmethod
    def _tag(a) -> int:
        from web.relight import tag
        return tag(a)

    def show(self, g, known):
        s = self.me(g)
        way = s["way"] if s["left"] else None
        return dict(way=way, left=s["left"], rest=s["rest"], names=NAMES, says={w: self.words(g, w, plain=True) for w in NAMES},
                    lie=[[*c, w] for c, w in sorted(self.lying(g).items()) if c in known], spot=s["spot"] if way == "small" else None,
                    to=self.next(g) if way == "drift" else None, whom=self._tag(s["whom"]) if way == "hush" and s["whom"] in g.actors else 0,
                    fooled=[self._tag(a) for a in self.foes(g) if a.kind != "hound"] if way == "small" else [],
                    led=[self._tag(a) for a in self.herd(g)] if way == "echo" else [], hot=any(o[4] for o in self.strike(g)))


TOYS = (Beings,)
