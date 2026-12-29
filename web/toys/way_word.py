"""A house that stands with you gives up its rooms, one for each good turn, and whoever held one lives on there.

What a house thinks of you is the living book (`hurts` in web/toys/hunters.py). Three steps below nothing it stands with you, and then every keeper of it
gives you its room for ONE thing, which its temper decides (`TEMPERS` in web/toys/allies.py):

    hungry    a crystal or a piece of matter, from right beside it
    curious   something going off near it, not on it, in a colour it does not use
    lonely    three turns of you right beside it, with nothing marked
    shy       three turns in which it cannot tell where you are. What tells it is its own sense (web/toys/senses.py)
    proud     somebody of a house at odds with its own has fallen in this land. Where there is no such house, matter

The room gives its light and its lamp, not its power and no life, and it costs one step of favour, so the next one takes another good turn. None of it
happens by accident: what takes time begins when you ask. Hearts, wardens and whoever carries a burden keep what they have.

It lives on there. It keeps to its room and sleeps. While you are in there nobody of its house, or of a house that is a friend of it, touches you, but for
one you struck just now. Whoever is of a house at odds with it goes for it, and it for them, with its own figure, which hurts you too. Hurt it yourself,
and its house holds that against you.

And the Keeper of a land speaks for its house. An errand done for it counts as two good turns. It takes matter as well, a piece more each time: to call
off whoever was sent, for a room that is held against you, or for a good word. From nothing that is twelve, so an errand is the short way: but there is
a way to be on good terms in any world, also where no rival of that house lives.
"""
from __future__ import annotations

from collections import deque

from web.figures import CLOCK, ORTH, REACH
from web.marks import ELEMENTS
from web.toys import Toy, ways
from web.toys.allies import Allies, near, short, tag
from web.toys.beings import NOWHERE
from web.toys.hunters import SEE, STAND, Hunters
from web.toys.life import _spend
from web.toys.senses import HAS, Senses, ears, wits

PRICE = 3                             # what the first good word costs, in matter. Every one after it costs one more
TURNS = 3                             # how long the lonely want you beside them, and the shy want to be left alone
SHOWN = 3                             # how near something has to go off to be shown to it
TRIBUTE = 4                           # what a proud one takes when it has no rival in this land
ABOUT = 30                            # from how far off you are told that somebody would give up a room
CARD = 8                              # and from how near its card says what it wants
NEIGHBOUR = "neighbour"
ASKS = {"hungry": "Hungry: a crystal or 1 matter, from right beside it",
        "curious": f"Curious: something going off within {SHOWN} squares of it, not on it, in a colour it does not use",
        "lonely": f"Lonely: {TURNS} turns of you right beside it, with nothing marked",
        "shy": f"Shy: {TURNS} turns in which it cannot tell where you are",
        "proud": "Proud: somebody of a house at odds with its own has to have fallen in this land"}
BRIEF = {"curious": "it wants to be shown something", "lonely": f"it wants you beside it for {TURNS} turns", "shy": f"it wants to be left alone for {TURNS} turns"}
ALONE = f"Proud, and no rival of its house is here: {TRIBUTE} matter, from right beside it"


def spot(a) -> tuple:
    return a.x, a.y


def toy(name):
    from web.toys import TOYS             # this one is in it
    return next(t for t in TOYS if t.name == name)


def matter(g) -> int:
    return g.system("salvage").inventory(g).total()


class Word(Toy):
    name = "word"

    @property
    def houses(self) -> Hunters:
        return toy("hunters")

    # ================================================================ who would give up its room, and for what
    def place(self, g, rooms):
        self.at(g).update(held={n: Hunters.house(a) for n, a in g.holders.items()}, fell=[], homes=[], ask=None)

    def yields(self, g, a) -> bool:
        """Would this one give you its room now, if you did what it asks?"""
        return ways.ajar(g, a.source) and g.holders[a.source] is a and a in g.actors and self.open(a) and self.houses.spares(g, a)

    @staticmethod
    def open(a) -> bool:
        """Can it let go at all? One that carries a burden cannot."""
        return bool(getattr(a, "temper", "")) and not getattr(a, "burden", "")

    def fallen(self, g, a) -> bool:
        """Has somebody fallen here whom its house is glad to be rid of?"""
        return any(Hunters.at_odds(g, Hunters.house(a), f) for f in self.at(g).get("fell", ()))

    def rivals(self, g, a) -> bool:
        """Is there one in this land whom you could fell for it?"""
        return any(Hunters.at_odds(g, Hunters.house(a), Hunters.house(o)) and not getattr(o, "burden", "") for n, o in g.holders.items() if n not in g.hearts)

    def asks(self, g, a) -> str:
        return ALONE if a.temper == "proud" and not self.fallen(g, a) and not self.rivals(g, a) else ASKS[a.temper]

    def tells_it(self, g, a) -> str:
        """What tells it where you are right now, or nothing."""
        sense, me = toy("senses"), (g.player.x, g.player.y)
        part = 1 if a.awake and not wits(a)["lost"] else 2
        if how := sense.senses(g, a, part):
            return how
        loud = ears(a, n, part) if (n := sense.steps(g)) else 0
        return "hear" if loud and Senses.far(g, spot(a), me) <= loud and spot(a) in sense.carry(g, me, loud) else ""

    # ---------------------------------------------------------------- once a turn
    def turn(self, g):
        at = self.at(g)
        for n in [n for n in at.get("held", ()) if n not in g.holders]:
            if ways.by_hand(g, n):
                at["fell"].append(at["held"][n])
            del at["held"][n]
        self._homes(g, at)
        sure = at.pop("sure", False)
        if not (ask := at.get("ask")):
            return
        a = g.holders.get(ask["note"])
        if a is None or not self.yields(g, a):
            at["ask"] = None
            if a is not None:
                g.fx.append(dict(t="word", what="off", at=[*spot(a)], say=f"{short(a)[0].upper()}{short(a)[1:]} takes back its word: its house no longer stands with you."))
            return
        if a.temper == "lonely":
            ask["n"] = ask["n"] + 1 if near(g, a, (g.player.x, g.player.y)) == 1 and not g.marks else 0
        elif a.temper == "shy":
            ask["how"] = self.tells_it(g, a)
            ask["n"] = 0 if ask["how"] else ask["n"] + 1
        if sure or ask["n"] >= TURNS:
            self.give(g, a)

    def blown(self, g, gone):
        """Something has gone off. Was that what the curious one wanted to see?"""
        at = self.at(g)
        a = g.holders.get(at["ask"]["note"]) if at.get("ask") else None
        if a is not None and a.temper == "curious" and not gone.get(spot(a), (0,))[0]:
            at["sure"] = any(self.strange(a, has) and near(g, a, c) <= SHOWN for c, (_, has, *_) in gone.items())

    @staticmethod
    def strange(a, has) -> bool:
        """Is one of these colours new to it?"""
        return any(has >> e & 1 and all(e != k for _, k in a.score) for e in range(len(ELEMENTS)))

    def give(self, g, a):
        """It lets go of its room, and lives on there. That is one step of favour spent."""
        house, at = Hunters.house(a), self.at(g)
        at["ask"] = None
        at.setdefault("held", {}).pop(a.source, None)
        ways.give_up(g, a.source, "word")
        a.allegiance, a.awake, a.wind, a.open, a.commit, a.tying, a.quarrel, a.sworn, a.sore, a.post = NEIGHBOUR, False, None, 0, 0, False, None, None, 0, None
        a._home = getattr(a, "_home", None) or spot(a)
        g.actors.append(a)
        at.setdefault("homes", []).append(a)
        g.fx.append(dict(t="word", what="gives", b=tag(a), at=[*spot(a)], say=f"{short(a)[0].upper()}{short(a)[1:]} gives you its room, and lives on there."))
        self.houses._sway(g, house, 1)

    # ================================================================ the neighbour
    def _homes(self, g, at):
        """Who still lives here, who has just been hurt by you, and who gets up."""
        new = g.fx[at["n"]:] if at.get("fx") is g.fx else g.fx[:]
        at.update(fx=g.fx, n=len(g.fx))
        you = getattr(g.player, "_tag", 0)
        for a in list(at.get("homes", ())):
            if any(f["t"] == "hit" and f["b"] == getattr(a, "_tag", -1) and f["n"] and (f["a"] == you and you or f["a"] == 0 and self.yours(g, tuple(f["at"]))) for f in new) and not getattr(a, "cross", False):
                a.cross = True                     # once, until its wounds have healed
                house = Hunters.house(a)
                g.fx.append(dict(t="word", what="cross", at=[*spot(a)], say=f"You hurt your neighbour. {self.houses.title(g, house)} holds it against you."))
                self.houses._sway(g, house, 1)
            if a.hp <= 0 or getattr(a, "broken", False) or a not in g.actors:
                at["homes"].remove(a)
                g.fx.append(dict(t="word", what="gone", at=[*spot(a)], say=f"Your neighbour {short(a)} has fallen. Its room stays lit."))
            elif not a.awake and (foe := self.foe(g, a)):
                a.awake = True
                g.fx.append(dict(t="word", what="up", b=tag(a), at=[*spot(a)], to=[*spot(foe)]))

    @staticmethod
    def yours(g, c) -> bool:
        """Did what has just gone off on this square go off because of you, or of whoever walks with you?"""
        by = g.went.get(c)
        return by is None and c not in g.strays or by is not None and by is getattr(g, "ally", None)

    @staticmethod
    def odds(g, a, o) -> bool:
        """Is this creature none of its friends?"""
        return not Hunters.house(o) or Hunters.at_odds(g, Hunters.house(a), Hunters.house(o))

    def foe(self, g, a):
        """Whom it goes for: the nearest it can see that is awake and of a house at odds with its own."""
        return min((o for o in g.actors if o.allegiance == "monster" and getattr(o, "awake", False) and o.hp > 0 and near(g, o, spot(a)) <= SEE and self.odds(g, a, o) and g._sees(spot(a), spot(o))),
                   key=lambda o: (near(g, o, spot(a)), o.x, o.y), default=None)

    def shelter(self, g, a):
        """The neighbour in whose room you stand, if this creature would leave you be in there."""
        out, me = self.houses.mind(g)["out"], (g.player.x, g.player.y)
        if a.allegiance != "monster" or a.is_boss or getattr(a, "sore", 0) or not hasattr(a, "awake") or out and a is out["who"]:
            return None
        return next((n for n in self.at(g).get("homes", ()) if n.hp > 0 and not self.odds(g, n, a) and me in g._room(n.source)), None)

    def aims(self, g, a):
        homes = self.at(g).get("homes")
        if not homes:
            return None
        if a.allegiance == NEIGHBOUR:
            return spot(o) if (o := self.foe(g, a)) else None
        if self.shelter(g, a):                     # asleep as well: it does not wake for you
            return NOWHERE
        if a.allegiance != "monster" or not getattr(a, "awake", False) or getattr(a, "sore", 0):      # one you have just struck is after you
            return None
        return next((spot(n) for n in homes if n.hp > 0 and near(g, n, spot(a)) <= SEE and self.odds(g, n, a) and g._sees(spot(a), spot(n))), None)

    def spares(self, g, a):
        return bool(self.at(g).get("homes")) and self.shelter(g, a) is not None

    def leads(self, g, a):
        if a.allegiance != NEIGHBOUR:
            return False
        foe, t = self.foe(g, a), g.trade(a)
        if foe and t:
            t.turn(g, a)
        if getattr(a, "_staggered", 0) > 0:
            a._staggered -= 1
        elif a.wind:
            a.commit -= 1
            if a.commit < 1 or not any(c in g.marks for c in a.wind):
                g._spent(a)
            elif foe and a.commit < len(a.score):
                self._lay(g, a, foe, len(a.score) - a.commit, a.commit)
        elif a.open > 0:
            a.open -= 1
        elif foe:
            if not (t and t.plan(g, a)) and not self._strikes(g, a, foe):
                self._nearer(g, a, foe)
        else:
            self._rests(g, a)
        return True

    def _strikes(self, g, a, foe) -> bool:
        n = len(a.score)
        a.commit = next((k for k in range(n, max(7, n + 1)) if self._lay(g, a, foe, 0, k)), 0)
        return bool(a.commit)

    @staticmethod
    def _lay(g, a, foe, beat, fuse) -> bool:
        """The figure that follows somebody's steps follows theirs, and not yours."""
        was, g.trail = g.trail, deque([spot(foe)])
        try:
            return g._lay(a, beat, fuse)
        finally:
            g.trail = was

    @staticmethod
    def _nearer(g, a, foe):
        """It goes up to them, as far as its own floor goes."""
        room = g._room(a.source)
        c = min((c for i, j in ORTH for c in [(a.x + i, a.y + j)] if c in room and c not in g.marks and c not in g.steps and g.level.walkable(*c) and g.actor_at(*c) is None and c != (g.player.x, g.player.y)),
                key=lambda c: (near(g, foe, c), c), default=None)
        if c and (near(g, foe, c) < near(g, foe, spot(a)) or spot(a) not in room):
            a.x, a.y = c

    @staticmethod
    def _rests(g, a):
        """Home, and to bed. There it mends."""
        home, was = a._home, spot(a)
        if was != home and not (near(g, a, home) == 1 and (g.actor_at(*home) or home == (g.player.x, g.player.y))):
            Allies.walk(g, a, home)
            if spot(a) == was and was not in g._eyes:
                g._go_home(a)
            return
        a.awake, a.hp = False, min(a.max_hp, a.hp + 1)
        a.cross = getattr(a, "cross", False) and a.hp < a.max_hp

    # ================================================================ what the Keeper says for its house
    @staticmethod
    def home(g):
        """The house of the land you are in."""
        return g.lands.get(g.land, {}).get("factionId") if not g.lands.get(g.land, {}).get("still", True) else None

    def price(self, g) -> int:
        return PRICE + g.__dict__.get("words_bought", 0)

    def dear(self, g) -> int:
        """What it costs in all from here until that house stands with you."""
        n = self.houses.mind(g)["hurts"][self.home(g)] + STAND
        return n * self.price(g) + n * (n - 1) // 2

    def buys(self, g) -> str:
        """What matter would buy from the Keeper here: "off" (its hunter), "forgets" (one room), "word" (one step more), or nothing."""
        s, house = self.houses.mind(g), self.home(g)
        if not house or toy("errands").keeper(g) is None:
            return ""
        if s["out"] and s["out"]["house"] == house:
            return "off"
        return "forgets" if s["hurts"][house] > 0 else "word" if s["hurts"][house] > -STAND else ""

    def bought(self, g, what) -> str:
        """In words."""
        house = self.home(g)
        name, have = self.houses.title(g, house), 1 - self.houses.mind(g)["hurts"][house]
        return {"off": f"{name} calls its hunter off", "forgets": f"{name} forgets one room", "word": f"{name} stands with you" if have >= STAND else f"{name} thinks better of you, {have} of {STAND}"}[what]

    def pay(self, g):
        what, house = self.buys(g), self.home(g)
        _spend(g, self.price(g))
        g.words_bought = g.__dict__.get("words_bought", 0) + 1
        who = toy("errands").keeper(g)
        g.fx.append(dict(t="word", what="paid", at=[*spot(who)], say=f"{self.bought(g, what)}."))
        if what == "off":
            self.houses._end(g, "called off")
        else:
            self.houses._sway(g, house, -1)
        g.pass_turn()

    # ================================================================ what you can do about it
    def deals(self, g) -> list:
        """What can be had from right beside you: [what, words, what it does]."""
        me, out, asked = (g.player.x, g.player.y), [], self.at(g).get("ask")
        who = toy("errands").keeper(g)
        if who is not None and near(g, who, me) == 1 and (what := self.buys(g)) and matter(g) >= self.price(g):
            out.append(("pay", f"Give the Keeper {self.price(g)} matter: {self.bought(g, what)}. Next time {self.price(g) + 1}", lambda: self.pay(g)))
        for a in sorted((a for a in g.holders.values() if near(g, a, me) == 1 and self.yields(g, a)), key=lambda a: (a.x, a.y)):
            name, tail = short(a), "it gives you its room"      # what that pays and costs is on its card
            proud = a.temper == "proud"
            if proud and self.fallen(g, a):
                out.append(("give", f"Tell {name} who has fallen: {tail}", lambda a=a: self.now(g, a)))
            elif proud and not self.rivals(g, a) and matter(g) >= TRIBUTE:
                out.append(("give", f"Lay {TRIBUTE} matter before {name}: {tail}", lambda a=a: (_spend(g, TRIBUTE), self.now(g, a))))
            elif a.temper == "hungry" and (g.held is not None or matter(g)):
                def feed(a=a):
                    if g.held is None:
                        _spend(g, 1)
                    g.held = None
                    self.now(g, a)
                out.append(("give", f"Feed {name} {'1 matter' if g.held is None else f'your crystal of {ELEMENTS[g.held]}'}: {tail}", feed))
            elif not proud and a.temper != "hungry" and not (asked and asked["note"] == a.source):
                out.append(("ask", f"Ask {name} for its room: {BRIEF[a.temper]}", lambda a=a: self.ask(g, a)))
        return out

    def now(self, g, a):
        self.give(g, a)
        g.pass_turn()

    def ask(self, g, a):
        self.at(g)["ask"] = dict(note=a.source, n=0, how="")
        g.fx.append(dict(t="word", what="asked", at=[*spot(a)]))
        g.pass_turn()

    def shows(self, g, a) -> list:
        """The throws that would let the curious one see something new, and do it no harm: [way, words]."""
        out, me = [], (g.player.x, g.player.y)
        for k, d in {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}.items():
            w = g.flung(*d)
            if w and "seeds" in w and w["me"] == me and w["stand"].get(id(a)) == spot(a) and all(t != spot(a) for t, *_ in w["seeds"]) \
                    and any(self.strange(a, 1 << e) and near(g, a, t) <= SHOWN for t, e, _ in w["seeds"]):
                out.append((k, f"Throw {'your crystal' if w['kind'] == 'held' else 'scrap at the ' + w['what']}, for {short(a)} to see {ELEMENTS[w['element']]}: the room is yours"))
        return out

    def goal(self, g):
        """Where to go next about it: (tile, words, steps), or None."""
        far, s, house, at = g._reach((g.player.x, g.player.y)), self.houses.mind(g), self.home(g), self.at(g)
        known = g.system("knowledge").seen.get(g.floor, ())
        beside = lambda a: min((c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if c in far and c not in g._gates and c not in g.steps and g.actor_at(*c) is None), key=lambda c: (far[c], c), default=None)
        want = []
        for a in g.holders.values():
            if self.yields(g, a) and not (at["ask"] and at["ask"]["note"] == a.source) and (spot(a) in known or spot(a) in g._eyes) and (a.temper != "hungry" or g.held is not None or matter(g)) \
                    and (a.temper != "proud" or self.fallen(g, a) or not self.rivals(g, a) and matter(g) >= TRIBUTE):
                want.append((a, f"Go to {short(a)}: it would give up its room"))
        who = toy("errands").keeper(g)
        if not want and who is not None and (spot(who) in known or spot(who) in g._eyes) and (what := self.buys(g)):
            if what == "off" and matter(g) >= self.price(g):
                want.append((who, f"Go to the Keeper: for {self.price(g)} matter {self.bought(g, what)}"))
            elif what != "off" and matter(g) >= self.dear(g):
                want.append((who, f"Go to the Keeper: for {self.dear(g)} matter in all {self.houses.title(g, house)} stands with you"))
        to = min(((far[c], c, words) for a, words in want if (c := beside(a))), default=None)
        return (to[1], to[2], to[0]) if to and 0 < to[0] <= ABOUT else None

    def can(self, g):
        ask = self.at(g).get("ask")
        a = g.holders.get(ask["note"]) if ask else None
        out = [["e" if i == 0 else "", "use", [self.name, what], words, False] for i, (what, words, _) in enumerate(self.deals(g)[:1])]
        if a is not None and self.yields(g, a):
            if a.temper == "lonely" and near(g, a, (g.player.x, g.player.y)) == 1:
                left = TURNS - ask["n"]
                out.append(["Space", "wait", None, f"Stay beside {short(a)}: {left} more turn{'s' * (left > 1)}, and the room is yours", False])
            elif a.temper == "curious":
                out += [["z " + k, "toss", k, words, False] for k, words in self.shows(g, a)[:1]]
        if not out and (to := self.goal(g)):
            out.append(["g", "goto", [*to[0]], f"{to[1]}, {to[2]} step{'s' * (to[2] != 1)}", False])
        return out

    def do(self, g, arg):
        calm = g.alive and not g.marks and not any(getattr(a, "awake", False) and g.hostile(g.player, a) and near(g, a, (g.player.x, g.player.y)) <= 8 for a in g.actors)
        go = next((go for what, _, go in self.deals(g)[:1] if what == arg), None) if isinstance(arg, str) and calm else None
        return go() if go else g.log("Not now.")

    # ================================================================ what the page is told
    def card(self, g, a) -> dict:
        """One keeper, and how things stand between you: what it would take, and what that pays."""
        house, ask = Hunters.house(a), self.at(g).get("ask")
        have, on = min(STAND, max(0, -self.houses.mind(g)["hurts"][house])), ask and ask["note"] == a.source
        out = dict(id=tag(a), at=[*spot(a)], temper=a.temper, house=self.houses.title(g, house), have=have, of=STAND, gives=self.yields(g, a), can=self.open(a), asks=self.asks(g, a), asked=bool(on),
                   pays="Pays: light, a lamp, and a neighbour. Not its power, and no life", costs=f"Costs: {self.houses.title(g, house)} no longer stands with you, until your next good turn")
        if on and a.temper in ("lonely", "shy"):
            out.update(n=ask["n"], turns=TURNS, now=HAS.get(ask["how"], "") if ask["how"] else "")
        return out

    def show(self, g, known):
        at, s, house = self.at(g), self.houses.mind(g), self.home(g)
        me, ask = (g.player.x, g.player.y), at.get("ask")
        them = [a for n, a in g.holders.items() if n not in g.hearts and a in g.actors and spot(a) in known and Hunters.house(a) and getattr(a, "temper", "")]
        close = min((a for a in them if not a.awake and near(g, a, me) <= CARD and (spot(a) in g._eyes)), key=lambda a: (not self.yields(g, a), near(g, a, me), a.x, a.y), default=None)
        a = next((a for a in them if ask and a.source == ask["note"]), None) or close
        homes = [a for a in at.get("homes", ()) if spot(a) in known]
        out = dict(rooms=[[tag(o), *spot(o)] for o in them if self.yields(g, o)], card=self.card(g, a) if a is not None else None,
                   homes=[dict(id=tag(o), at=[*spot(o)], bed=[*o._home], name=short(o), house=self.houses.title(g, Hunters.house(o)), foe=[*spot(f)] if (f := self.foe(g, o)) else None,
                               after=[tag(q) for q in g.actors if q.allegiance == "monster" and getattr(q, "awake", False) and spot(q) in g._eyes and g.prey(q) == spot(o)], inside=me in g._room(o.source)) for o in homes])
        if house and toy("errands").keeper(g) is not None:
            out["keeper"] = dict(house=self.houses.title(g, house), have=min(STAND, max(0, -s["hurts"][house])), of=STAND, buys=self.buys(g), price=self.price(g), matter=matter(g))
        return out if out["rooms"] or out["card"] or homes or "keeper" in out else None


TOYS = (Word,)
