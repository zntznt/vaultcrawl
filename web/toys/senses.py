"""What a keeper knows of you. It goes by what it perceives, in its own way, and by nothing else.

It carries one square, `pin`: where it believes you are. While it senses you there is no pin, for the square is yours. When it does not, it goes to the pin, strikes
there, looks round, follows a trail or a noise if that is its way, and after a while goes home. Whoever makes it believe wrong has made it miss.

Who senses how is the first game's (runtime/senses.py, runtime/creatures.py), and so are the noises and the trail of your steps (`SenseField`). What is added here:
    asleep, or on its way home, it senses half as far; asleep while another is after you, a quarter
    a noise is heard as many steps along the ground as it is loud, and further or less far by better or worse ears than ordinary ones
    your steps are as loud as you have taken in a row, up to four. Stand still, and there is nothing to hear
    wet ground holds no trail, unless something ails you that does (`inked`)
    they know the sound of one another's attacks, and of whatever goes off by itself all day, and do not go and look
Nothing here is decided by dice, and the page draws the pin, what a noise would reach, and what each of them goes by.
"""
from __future__ import annotations

from functools import lru_cache
from types import SimpleNamespace

import runtime.creatures  # noqa: F401  who senses how
from runtime import senses as first
from runtime.entities import ARCH_GLYPH
from runtime.senses import LIFE, MIND, SIGHT, SMELL, SOUND
from web.figures import CLOCK, REACH
from web.toys import Toy
from web.toys.lining import linings

LOOK, MEMORY = 3, 14                  # turns it looks round where it thought you were, and turns without any sign after which it goes home
NEAR = 9                              # life and thought are felt through walls, but no further than a keeper follows
WAKES = 4                             # from how far, at the most, you wake one by being there
ORDINARY = 12                         # ears as good as this hear a noise exactly as many steps off as it is loud
RUN = 4                               # and this is as loud as steps get
FRESH = 11                            # how strong your trail is where you stood a turn ago: it loses one a turn
# what the page is told of and everybody can hear: where it was, and how loud
LOUD = {"burst": ("at", 8), "rig": ("at", 7), "bell": ("at", 10), "build": ("at", 4), "throw": ("to", 5), "shove": ("to", 4), "fly": ("into", 5)}
BLOW, BLAST = 4, 6                    # a blow of yours, and marks going off
FOOTSTEP = 3                          # what the engine says of every step. Here it depends on how you walk
GOES = {"sight": "Sees {n} squares, but not through steam or walls. Hears you run {m} squares off", "hear": "Blind: hears a step at {n} squares, a run at {m}, and nothing when you stand still",
        "smell": "Sees {e} squares, smells you at {s}, and follows your trail up to {n} turns old. None on wet ground", "life": "Feels life at {n} squares, through walls and steam", "mind": "Feels thought at {n} squares, through walls and steam"}
HAS = {"sight": "It sees you", "hear": "It hears you", "smell": "It smells you", "life": "It feels you", "mind": "It feels you think", "touch": "You are beside it"}


def ails(g, what) -> bool:
    from web.relight import BODY              # it is what loads this file
    return BODY.ails(g, what)


def shines(g) -> int:
    """How much further off you are seen, with light on you."""
    from web.relight import BODY
    return BODY.lit(g)


def eyed(g):
    """The squares from which you can be seen."""
    return g._eyes if g._open is None else g._open


def loud_of(g, way) -> int:
    """How far a step this way is heard: a run is louder, and so is every part you have lined."""
    return min(RUN, max(1, g.paced(way)) + len(linings(g)))


def ash(g) -> set:
    from web.relight import BODY
    return BODY.ash(g)


def spot(a) -> tuple:
    return a.x, a.y


def wits(a) -> dict:
    """What it believes. `pin`: the square it thinks you are on, or None while it senses you. `how`: what tells it. `since`: turns without a sign. `look`: turns spent looking
    round. `lost`: it has given you up. `tried`: the pin it has struck at for nothing. `blank`: turns in which nothing of you reaches it. `stir`: the noise that wakes it."""
    return a.__dict__.setdefault("wits", dict(pin=None, how="", since=0, look=0, lost=False, tried=None, blank=0, stir=None))


@lru_cache(None)
def _of(kind):
    return first.profile(SimpleNamespace(glyph=ARCH_GLYPH.get(kind, ""), allegiance="monster"))


def profile(a):
    """By the kind the page shows."""
    return _of(getattr(a, "kind", ""))


def way(a) -> str:
    """What it goes by, when you are not beside it."""
    r = profile(a).ranges
    return "life" if LIFE in r else "mind" if MIND in r else "hear" if SIGHT not in r else "smell" if r.get(SMELL, 0) > r[SIGHT] else "sight"


def ears(a, loud, part=1) -> int:
    """How many steps off it hears something this loud."""
    own = profile(a).rng(SOUND)
    return max(0, loud + own - ORDINARY) // part if own else 0


class Senses(Toy):
    name = "senses"

    @staticmethod
    def minds(g, a) -> bool:
        """Does it go by this? Not a hunter, which has your footsteps, nor the Listening one, which has a stricter rule of its own (web/heavy/deaf.py)."""
        return a.allegiance == "monster" and hasattr(a, "awake") and not hasattr(a, "learned") and getattr(a, "burden", "") != "deaf"

    def knows(self, g, a) -> bool:
        return not self.minds(g, a) or wits(a)["pin"] is None and not wits(a)["lost"]

    # ---------------------------------------------------------------- what reaches it
    @staticmethod
    def far(g, a, b) -> int:
        return max(map(abs, g.off(a, b)))

    def seen(self, g, a, c, r) -> bool:
        """Could it see somebody on this square? Only from where you could see it, too, and never into steam."""
        here = spot(a)
        return self.far(g, here, c) <= r and here in eyed(g) and c not in g.steam and g._sees(here, c)

    def senses(self, g, a, part=1) -> str:
        """What tells it where you are, without a sound of yours, or nothing."""
        r, me, here = profile(a).ranges, (g.player.x, g.player.y), spot(a)
        d, lit = self.far(g, here, me), shines(g)
        if self.hidden(g):
            return ""
        if d < 2:
            return "touch"
        for k, m in (("life", LIFE), ("mind", MIND)):
            if m in r and d <= min(NEAR, r[m]) // part:
                return k
        if SIGHT in r and d <= (r[SIGHT] + lit) // part and self.seen(g, a, me, r[SIGHT] + lit):
            return "sight"
        return "smell" if way(a) == "smell" and d <= r[SMELL] // (2 * part) and not self.masked(g) else ""

    @staticmethod
    def way(g, was) -> tuple | None:
        """Which way you came from that square."""
        return was and tuple((d > 0) - (d < 0) for d in g.off(was, spot(g.player)))

    def steps(self, g) -> int:
        """How loud you were this turn, on your own feet."""
        field = None if ails(g, "hushed") or self.hidden(g) else g.system("senses")
        return loud_of(g, self.way(g, g.at)) if field and not g.phased and any(v == FOOTSTEP and left > 1 and (x, y) == (g.player.x, g.player.y) for x, y, v, left in field.sounds) else 0

    @staticmethod
    def carry(g, c, r) -> dict:
        """{square: steps} as a sound goes from here: over the ground and round corners. Only rock stops it. The page counts the same way to draw the ring (web/toys_senses.js)."""
        tiles, lap, w, h = g.level.tiles, g.lap if g.loop else None, g.level.w, g.level.h
        far, edge = {c: 0}, [c]
        for n in range(1, r + 1):
            out = []
            for x, y in edge:
                for i, j in CLOCK:
                    t = (x + i, y + j)
                    if lap:
                        t = lap(t)
                    if t not in far and 0 <= t[0] < w and 0 <= t[1] < h and tiles[t[1]][t[0]] != "#":
                        far[t] = n
                        out.append(t)
            edge = out
        return far

    def noises(self, g) -> list:
        """What has made a noise since it was last asked: [(where, how loud, whose)]."""
        at, me, field = self.at(g), (g.player.x, g.player.y), g.system("senses")
        out = [((x, y), v, None) for x, y, v, *_ in at.pop("late", ())]
        fresh = [(x, y, v) for x, y, v, left in field.sounds if left > 1] if field else []
        out += [((x, y), v, None) for x, y, v in fresh if v != FOOTSTEP]
        at["had"] = len(fresh)
        theirs = False                             # what an attack of theirs has sent flying is part of the attack
        for f in g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx:
            theirs |= f["t"] == "boom" and not g.cause
            if f["t"] in LOUD and not (theirs and f["t"] == "fly"):
                at_, loud = LOUD[f["t"]]
                out.append((tuple(f[at_]), loud, f.get("by")))
            elif f["t"] == "hit" and f["a"] and f["a"] == getattr(g.player, "_tag", 0) and not ails(g, "hushed"):
                out.append((tuple(f["at"]), BLOW, None))
            elif f["t"] == "boom":                 # what you had a hand in, heard from the middle of it
                tiles = sorted((x, y) for x, y, n, *_ in f["tiles"] if n and (x, y) not in g.strays and (x, y) not in g.went)
                if tiles:
                    out.append((tiles[len(tiles) // 2], BLAST, None))
        return out

    def trail(self, g, a):
        """The next square of your trail for a nose that is on it or beside it, or None."""
        r, field = profile(a).rng(SMELL), g.system("senses")
        if not r or field is None or self.masked(g) or self.hidden(g):
            return None
        own, best, bn, ink = id(g.player), None, 0, self.inked(g)
        here = field.scent.get(spot(a))
        base = here[0] if here and here[1] == own else 0
        for i, j in CLOCK:
            c = g.lap((a.x + i, a.y + j))
            s = field.scent.get(c)
            if s and s[1] == own and s[0] > max(base, bn, 0 if ink else FRESH - r) and g.level.walkable(*c):
                best, bn = c, s[0]
        return best if best and (ink or best not in g.wet()) and best not in ash(g) else None

    @staticmethod
    def hidden(g) -> bool:
        """Does nothing of you reach them, whatever they go by?"""
        from web.relight import BODY              # it is what loads this file
        return any(i.hidden(g) for i in BODY.has(g))

    @staticmethod
    def inked(g) -> bool:
        """Is your trail one that every nose follows to its end?"""
        from web.relight import BODY              # it is what loads this file
        return any(i.tracked(g) for i in BODY.has(g))

    @staticmethod
    def masked(g) -> bool:
        return g.turn < g.__dict__.get("masked", 0)

    # ---------------------------------------------------------------- once a turn
    def turn(self, g):
        at, me, field = self.at(g), (g.player.x, g.player.y), g.system("senses")
        if at.get("turn") != g.turn - 1:           # you have been elsewhere, and what lay in the air there is not here
            at.update(me=me, n=0, fx=None)
            if field:
                field.scent.clear()
        if field and self.masked(g):
            for c in [c for c, s in field.scent.items() if s[1] == id(g.player)]:
                del field.scent[c]
        them = [a for a in g.actors if self.minds(g, a)]
        noises, loud, was = self.noises(g), self.steps(g), at["me"]
        busy = any(a.awake and g.holders.get(a.source) is a for a in them)
        part = lambda a: (1 if a.awake and not wits(a)["lost"] else 2 if a.awake or not busy else 4)
        wants = [a for a in them if not (a.awake and self.senses(g, a, part(a)))]      # who has to go by its ears, if by anything
        heard = {}
        from web.toys import TOYS                  # it is what loads this file
        every, fold = [*noises, *([(me, loud, "you")] if loud else [])], next(t for t in TOYS if t.name == "folds")
        every += [(o, left, None if by == "you" else by) for c, v, by in every for o, left in fold.echo(g, c, v)]      # out of a fold comes a noise, and not you
        for k, (c, v, by) in enumerate(every):
            who = [(a, r) for a in wants if (by is None or by != getattr(a, "_tag", -1)) and self.far(g, spot(a), c) <= (r := ears(a, v, part(a)))]
            if who:
                far = self.carry(g, c, max(r for _, r in who))
                for a, r in who:
                    if (d := far.get(spot(a), 99)) <= r:
                        heard[id(a)] = max(heard.get(id(a), (-1,)), (r - d, k, c, by == "you"))      # the loudest where it stands, and the last of these
        for a in them:
            self.think(g, a, was, heard.get(id(a)), part(a))
        at.update(me=me, turn=g.turn, fx=g.fx, n=len(g.fx), views={})

    def think(self, g, a, was, noise, part):
        w = wits(a)
        if not a.awake:
            w["stir"] = noise
            return
        if w["blank"]:
            w["blank"] -= 1
            return
        how, had = self.senses(g, a, part), w["pin"] is None and not w["lost"]
        if not how and noise and noise[3]:
            how = "hear"
        if how:
            return self.finds(g, a, how)
        w["since"] += 1
        cue = noise and noise[2] or self.trail(g, a)
        if had and not cue:                        # the last square on which it had you
            w.update(pin=was, how="", look=0, tried=None)
            self.fx(g, a, "loses")
        elif cue:
            if had or w["lost"] or noise:
                self.fx(g, a, "hears" if noise else "trails")
            w.update(pin=cue, how="noise" if noise else "trail", since=0, look=0, lost=False)
        elif not w["lost"]:
            w["look"] += spot(a) == w["pin"] or self.far(g, spot(a), w["pin"]) < 2 and g.actor_at(*w["pin"]) is not None
            if w["look"] > LOOK or w["since"] > MEMORY:
                self.gives_up(g, a)

    def finds(self, g, a, how):
        w = wits(a)
        if w["pin"] is not None or w["lost"]:
            self.fx(g, a, "finds")
        w.update(pin=None, how=how, since=0, look=0, lost=False, tried=None)

    def gives_up(self, g, a):
        wits(a).update(lost=True, how="", look=0)
        self.fx(g, a, "gives up")

    @staticmethod
    def fx(g, a, what):
        from web.relight import tag                # it is what loads this file
        w = wits(a)
        g.fx.append(dict(t="wits", what=what, b=tag(a), at=[a.x, a.y], pin=[*w["pin"]] if w["pin"] else None))

    def forget(self, g, a, turns):
        """It does not know why it is here."""
        wits(a).update(pin=spot(a), how="", since=0, look=0, lost=True, blank=turns)
        self.fx(g, a, "forgets")

    def settled(self, g):
        """They have moved. Whoever has you before it now knows it; nobody loses you by its own step. One that has only just woken looks about it first."""
        at, field = self.at(g), g.system("senses")
        if g.steam:
            g._look()
        for a in g.actors:
            if self.minds(g, a) and a.awake and wits(a)["pin"] is not None and not wits(a)["blank"] and wits(a).get("up") != g.turn and (how := self.senses(g, a, 2 if wits(a)["lost"] else 1)):
                self.finds(g, a, how)
        fresh = [s for s in field.sounds if s[3] > 1] if field else []
        at["late"] = [s for s in fresh[at.get("had", 0):] if s[2] != FOOTSTEP]

    # ---------------------------------------------------------------- asleep
    def wakes(self, g, a, busy) -> bool:
        """Does it wake, of you or of a noise? Of a noise it wakes looking, and knows no more than where that was."""
        w, part, noise = wits(a), 4 if busy else 2, wits(a)["stir"]
        w["stir"] = None
        if w["blank"]:
            w["blank"] -= 1
            return False
        near = spot(a) in eyed(g) and self.far(g, spot(a), (g.player.x, g.player.y)) <= WAKES // (part // 2) + shines(g)
        if near and g.prey(a) == (g.player.x, g.player.y) and (how := self.senses(g, a, part) or noise and noise[3] and "hear"):
            self.woke(g, a, None, how)
        elif noise and not noise[3]:
            self.woke(g, a, noise[2], "noise")
            self.fx(g, a, "hears")
        else:
            return False
        return True

    def woke(self, g, a, pin=None, how=""):
        a.wits = dict(wits(a), pin=pin, how=how, since=0, look=0, lost=False, tried=None, blank=0, stir=None, up=g.turn)

    # ---------------------------------------------------------------- what it does about it
    def aims(self, g, a):
        """Its pin. Asked beforehand, with you on a square where you do not stand yet, it is what it would believe if you ended this turn there."""
        if not self.minds(g, a) or not a.awake:
            return None
        w, at, me = wits(a), self.at(g), (g.player.x, g.player.y)
        was = at.get("me", me)
        if me == was or me[0] < 0 or w["lost"] or w["blank"]:
            return w["pin"]
        loud = 0 if self.hidden(g) else ears(a, loud_of(g, self.way(g, was)))
        if self.would(g, a) or loud and self.far(g, spot(a), me) <= loud and spot(a) in self.carry(g, me, loud):
            return None
        return w["pin"] or was

    def would(self, g, a) -> str:
        """`senses`, with you where you are only thought to stand."""
        me, views = (g.player.x, g.player.y), self.at(g).setdefault("views", {})
        if me not in views:
            know = g.system("knowledge")
            views[me] = know._whole(g, *me, know._sight(g))
        was, g._open = g._open, views[me]
        try:
            return self.senses(g, a)
        finally:
            g._open = was

    def sure(self, g, a) -> bool:
        """Will it have you if you end this turn here, whatever else makes a noise? Of nobody else is it said what it will do."""
        return not self.minds(g, a) or g.player.x >= 0 and bool(self.would(g, a))

    def empty(self, g, a, c) -> bool:
        """Can it tell from here that nobody is on this square? What it would sense if you were."""
        r, d = profile(a).ranges, self.far(g, spot(a), c)
        return d < 2 or any(m in r and d <= min(NEAR, r[m]) for m in (LIFE, MIND)) or SIGHT in r and self.seen(g, a, c, r[SIGHT] + shines(g))

    def leads(self, g, a) -> bool:
        """It has no more than a square to go by. It strikes there if you might be, once. Else it goes and looks."""
        w = wits(a) if self.minds(g, a) else None
        if not w or w["pin"] is None or g.prey(a) != w["pin"]:
            return False
        c = w["pin"]
        if w["tried"] != c and self.far(g, spot(a), c) <= REACH and (c == (g.player.x, g.player.y) or not self.empty(g, a, c)) and spot(a) != c:
            return False
        if spot(a) != c and not g._walk(a, c):
            w["look"] += 1                         # it cannot get there: it looks from where it is
        return True

    def over(self, g, a):
        if self.minds(g, a) and wits(a)["pin"] is not None:
            wits(a)["tried"] = getattr(a, "goal", None)

    # ---------------------------------------------------------------- before you make a noise
    def heard(self, g, c, loud) -> tuple:
        """Whom you can see that would wake of this noise, made here, and who would go there to look."""
        far, wakes, comes = self.carry(g, c, loud + 4), [], []
        busy = any(a.awake for a in g.holders.values())
        for a in g.actors:
            if self.minds(g, a) and spot(a) in g._eyes:
                part = 1 if a.awake and not wits(a)["lost"] else 2 if a.awake or not busy else 4
                if 0 < far.get(spot(a), 99) <= ears(a, loud, part) and not (a.awake and self.senses(g, a, part)) and not wits(a)["blank"]:
                    (comes if a.awake else wakes).append(a)
        return wakes, comes

    # ---------------------------------------------------------------- what the page is told
    def says(self, g, a) -> dict | None:
        """How things stand between it and you: [after you, looking or lost, its pin, turns left of looking round, what tells it, what it goes by]."""
        if not self.minds(g, a) or a.is_boss and not a.awake:
            return None
        w, k, r = wits(a), way(a), profile(a).ranges
        sees = r.get(SIGHT, 0) + shines(g)
        n = dict(sight=sees, hear=ears(a, 1), smell=r.get(SMELL, 0)).get(k, NEAR)
        goes = GOES[k].format(n=n, m=ears(a, RUN), e=sees, s=n // 2)
        if self.inked(g) and r.get(SMELL):
            goes = f"{goes.split(', and follows')[0]}. Follows your ink up to {FRESH} turns old, over wet ground too"
        if not a.awake:
            return dict(mood="asleep", by=k, goes=goes)
        if w["lost"]:
            return dict(mood="lost", by=k, goes=goes, now="It has forgotten you" if w["blank"] else "It has lost you, and goes home")
        if w["pin"] is None:
            return dict(mood="after", by=k, goes=goes, now=HAS.get(w["how"], "It is after you"))
        left, not_ = max(1, LOOK + 1 - w["look"]), dict(sight="It cannot see you", hear="It cannot hear you", smell="It cannot smell you").get(k, "It cannot feel you")
        does = dict(noise="It heard something there", trail="It is on your trail", gift="Its power is gone from there", bed="It feels somebody in its bed, and comes home").get(w["how"], "It looks where it had you last")
        return dict(mood="looking", by=k, goes=goes, pin=[*w["pin"]], left=left, now=f"{not_}. {does}" + (f", for {left} more turn{'s' * (left > 1)}" if w["look"] else ""))

    def show(self, g, known):
        """The pins, also of those you cannot see: somebody is on the way to that square."""
        from web.relight import tag
        me = g.player.x, g.player.y
        return dict(pins=[[tag(a), *w["pin"], int(spot(a) in g._eyes)] for a in g.actors if self.minds(g, a) and a.awake and (w := wits(a))["pin"] is not None and not w["lost"]
                          and (w["pin"] in known and self.far(g, me, w["pin"]) < 20)], loud=min(RUN, g.paced() + len(linings(g))), masked=max(0, g.__dict__.get("masked", 0) - g.turn))


TOYS = (Senses,)
