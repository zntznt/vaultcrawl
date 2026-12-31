"""The houses: what they hold against you, whom they send, and what they owe.

Every creature belongs to a house. A world is one house's, but a few rooms on its border, whose notes link into another world, are
held by one of theirs. Fell enough of a house and it sends ONE hunter: of its own kind and colours, with what that kind is known for. It comes in by the
door you came by and walks in your footsteps, tile for tile, looking at nothing else, until it sees you. It has learned the way of
fighting that did its house the most harm, and has an answer to that one:

    blows       it carries a board, and turns it to whatever side you last struck from. It takes four blows, and then it is in pieces
    shoves      it has dug its feet in: it does not move, and you can push off from it and fly
    crystals    with nothing else to do it treads out every mark under it and beside it, and that is its turn

Creatures of two houses at odds hate each other more than you: when they see each other they go for each other, however near you stand, but for
the one you struck last. What they do to each other is never on you. Fell the hunter and you hold its house to one strike of the
kind it had. The same for a good turn: a room talked round, or somebody of that country who got what they wanted.

What a house holds against you is one number. Felling one of it is one more, felling one of a house it is at odds with where it can hear of it is
one less, a good turn two less. At three below nothing the house stands with you: its creatures leave you be, and whoever of them sees you
hurt by somebody they are at odds with goes for that one. Hurt one of them yourself and that is over.
"""
from __future__ import annotations

from collections import Counter
from itertools import takewhile
from zlib import crc32

from web.figures import OWN, REACH, SMALL
from web.marks import ORTH, add, forecast, survivable
from web.toys import Toy
from web.toys.beings import NOWHERE

KEYS = {(1, 0): "l", (-1, 0): "h", (0, 1): "j", (0, -1): "k", (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
WAYS = {k: d for d, k in KEYS.items()}
LEARNS = ("blow", "shove", "burst")
NEED = 3                               # rooms of one house you can take before it sends somebody; in a small world, and the first time of all, one less
LEAD, CLOSE = 12, 6                    # turns from the news to the door, and how many steps from you it is let in
DOORS = 2                              # how many doors it follows you through
SEE = 7                                # from how far two houses at odds go for each other
GRUDGE = 3                             # turns for which one you struck is yours, whoever else is about
STAND = 3                              # how far below nothing a house stands with you: as many of its rivals felled, less what it held against you
AID, STAY = 3, 20                      # turns until whoever a friendly house sends is with you, and how long it stays at most
EYES = 9                               # from how far one of a house that stands with you sees you hurt
HOLD = 7                               # and how far off it waits while you are busy with one of its own
PATIENCE = 120                         # turns without a scratch on it, and it goes home
FLY = 3
BOARD = 4                              # the blows a board takes before it is in pieces


def far(g, a, b) -> int:
    return max(map(abs, g.off(a, b)))


def spot(a) -> tuple:
    return a.x, a.y


class Hunters(Toy):
    name = "hunters"

    # ================================================================ what is known about the houses
    @staticmethod
    def mind(g) -> dict:
        """What walks with you from world to world."""
        return g.__dict__.setdefault("hunt", dict(hurts=Counter(), harm={}, taught={}, felled=Counter(), lost=Counter(), sent=0, owes={}, out=None, met=0))

    @staticmethod
    def title(g, house) -> str:
        names = {f["id"]: f["name"] for f in g.m["bible"].get("factions", ())}
        name = names.get(house, "Nobody's house")
        return name if [*names.values()].count(name) < 2 else f"{name} of {next((r['name'] for r in g.m['regions'] if r['factionId'] == house), 'nowhere')}"

    @staticmethod
    def land(g, house) -> dict:
        return next((r for r in g.m["regions"] if r["factionId"] == house), {})

    @staticmethod
    def house(a):
        lord = getattr(a, "lord", None)
        return getattr(lord or a, "faction", "") or None

    @staticmethod
    def at_odds(g, a, b) -> bool:
        """Strangers are at odds, unless one house serves the other or stands with it."""
        if not a or not b or a == b:
            return False
        ties = next((f.get("relations", ()) for f in g.m["bible"].get("factions", ()) if f["id"] == a), ())
        return next((r.get("stance") for r in ties if r["factionId"] == b), "") not in ("ally", "vassal")

    def need(self, g, house) -> int:
        s = self.mind(g)
        return max(2, NEED - (len(self.land(g, house).get("notes", ())) < 6 or not s["sent"]) + s["felled"][house] - s["lost"][house])

    def place(self, g, rooms):
        """On the border, one of another world's house may hold the room: first where a note has any link into the world of a house at odds with this
        one, then where a quarter of its links and more go into one other world. The nearest few, and where no note knows a rival there is none."""
        home = g.lands.get(g.land, {}).get("factionId")
        nodes, lean = g.m["graph"]["nodes"], []
        for n in g.holders:
            to = Counter(nodes.get(b, {}).get("community", -1) for b in nodes.get(n, {}).get("neighbors", ()))
            own = nodes.get(n, {}).get("community", -1)
            odds = {c: self.at_odds(g, home, f"faction_{c}") for c in to if c != own and not self.land(g, f"faction_{c}").get("still", True)}
            c = max(odds, key=lambda c: (odds[c], to[c], -c), default=None)
            if c is not None and (odds[c] or 4 * to[c] >= to.total()):
                lean.append((not odds[c], -to[c] / to.total(), n, c))
        for *_, n, c in sorted(lean)[:max(len(g.holders) // 4, len(g.holders) > 2)]:
            g.holders[n].faction = f"faction_{c}"
        self.at(g).update(held=dict(g.holders), way={}, last=None, door=None)

    # ================================================================ once a turn
    def turn(self, g):
        self._walked(g)
        self._count(g)
        self._news(g)
        self._aid(g)
        self._quarrel(g)

    def entered(self, g, c):
        self._walked(g)

    def _walked(self, g):
        """Write down where you went, and see to it that a door does not shake the hunter off."""
        s, at, me = self.mind(g), self.at(g), spot(g.player)
        h = s["out"]
        if s.get("ground") is not g.level:
            s["ground"], at["last"], at["door"] = g.level, None, me
            at.setdefault("way", {})
            if h:
                self._away(g, h["who"])
                h["here"] = False
            if h and h["on"] and self._open(g):
                h.update(doors=h["doors"] + 1, on=False, left=max(5, min(LEAD, h["back"])))
                if h["doors"] > DOORS:
                    self._lost(g, h)
                    h = None
        if at["last"] not in (None, me):
            at["way"][at["last"]] = me
        at["last"] = me
        if h and h["here"] and not h["who"].awake and h["who"].hp == h["who"].max_hp:
            h["who"].hp = h["hp"]                  # a door of a house makes everybody whole. Not this one

    @staticmethod
    def _open(g) -> bool:
        """Is this somewhere a hunter goes? Not the hall, not the quiet worlds, not below."""
        return g._on_surface() and not g.lands.get(g.land, {}).get("still", True)

    @staticmethod
    def _away(g, a):
        for them in (g.actors, *(snap["actors"] for snap in g._realms.values())):
            them[:] = [o for o in them if o is not a]
        a.wind, a.open, a.commit = None, 0, 0

    def _count(self, g):
        """Who was hurt, and how; who fell, and who was talked round."""
        s, at = self.mind(g), self.at(g)
        new = g.fx[s["n"]:] if s.get("fx") is g.fx else g.fx[:]
        s.update(fx=g.fx, n=len(g.fx))
        way, shoved, you, theirs, acted = "blow", None, getattr(g.player, "_tag", 0), {}, False
        for f in new:
            acted = f["t"] != "boom" and (acted or f["t"] == "shove" or f["t"] == "hit" and f["a"] == you)       # until the ground goes off it is your doing
            if f["t"] == "hit" and f["b"] == you and "link" in f and (foe := g.went.get(tuple(f["at"]))):
                if o := self.steps_in(g, foe):
                    o.sworn = foe
                    g.fx.append(dict(t="stand", how="in", house=self.title(g, self.house(o)), at=[*spot(o)], to=[*spot(foe)]))
                elif g.player.hp * 2 <= g.player.max_hp:
                    self._ask(g, foe)
            if f["t"] in ("shove", "throw"):
                way = "shove" if f["t"] == "shove" and f["what"] in ("along", "wall", "pair") else "burst"
                shoved = f.get("to") if way == "shove" else None
            elif f["t"] == "hit" and (a := next((a for a in [*g.actors, *at.get("held", {}).values(), *([s["out"]["who"]] if s["out"] else [])] if getattr(a, "_tag", 0) == f["b"]), None)) and self.house(a):
                how = way if f["a"] == you and you else "shove" if f["at"] == shoved else "burst"
                # what goes off under it is on whoever marked that square, wherever you happen to stand
                by = g.went.get(tuple(f["at"])) if f["a"] == 0 and "link" in f else None
                stray = f["a"] == 0 and "link" in f and tuple(f["at"]) in g.strays      # a machine's, or somebody's who lives here
                theirs[f["b"]] = stray or f["a"] == 0 and (bool(getattr(a, "quarrel", None)) or by is not None and by.allegiance == "monster" and self.at_odds(g, self.house(by), self.house(a)))
                if f["n"] and (f["a"] == you or f["at"] == shoved or acted and "link" not in f or by is None and not theirs[f["b"]]):
                    a.sore, a.sworn = GRUDGE, None
                    if self.spares(g, a):
                        self._sway(g, self.house(a), 1)
                if f["a"] in (you, 0) and not theirs[f["b"]]:
                    s["harm"].setdefault(self.house(a), Counter())[how] += f["n"]
                if how == "blow" and "blow" in getattr(a, "learned", ()):
                    past = getattr(a, "flap", 1) == 0 or getattr(a, "down", 0) or any(o["t"] == "past" and o["b"] == f["b"] for o in new)
                    if not f["n"] and self._shut(g, a) and not past:      # what its kind does comes first, and the board after that
                        a.board -= 1
                        g.fx.append(dict(t="board", at=f["at"], b=f["b"], left=a.board))
                    a.side = self._from(g, a)
        s["n"] = len(g.fx)
        for note, a in list(at.get("held", {}).items()):
            if g.holders.get(note) is not a or a.allegiance != "monster":      # won over this very turn: before anybody is sent
                if a.allegiance == "monster" and getattr(a, "bears", None) and a in g.actors:      # put out of its bed (web/toys/way_bed.py), but not felled yet
                    continue
                del at["held"][note]
                if g.opened_by.get(note) and not getattr(a, "bears", None) and a.allegiance != "companion":          # it let go of its room (web/toys/ways.py): nobody was felled, and nobody won over
                    continue
                if a.allegiance != "monster":
                    self._good(g, self.house(a))
                elif not theirs.get(getattr(a, "_tag", 0), getattr(a, "quarrel", None)):       # one that fell to another house is not on you
                    self._sway(g, self.house(a), 1)
                    self._please(g, self.house(a))
        met = g.__dict__.get("life_met", ())
        for _, land in met[s["met"]:]:
            self._good(g, g.lands.get(land, {}).get("factionId"))
        s["met"] = len(met)

    def _good(self, g, house):
        """You did this house a good turn. It calls off whoever it has sent, or else it owes you one."""
        s = self.mind(g)
        if not house:
            return
        if s["out"] and s["out"]["house"] == house:
            self._end(g, "called off")
        elif house not in s["owes"]:
            kind, element = self._kind(g, house)[1:]
            self._owe(g, house, OWN.get(kind, "cross"), element)
        self._sway(g, house, -2)

    def _sway(self, g, house, n):
        """It holds this much more against you, or less. The page is told when it comes to stand with you, and when that is over."""
        s = self.mind(g)
        was, s["hurts"][house] = s["hurts"][house], max(-STAND, s["hurts"][house] + n)
        if (was <= -STAND) != (s["hurts"][house] <= -STAND):
            g.fx.append(dict(t="stand", how="with" if n < 0 else "over", house=self.title(g, house)))
            g.log(f"{self.title(g, house)} {'stands with you' if n < 0 else 'no longer stands with you'}.")
            if n < 0 and s["out"] and s["out"]["house"] == house:
                self._end(g, "called off")

    def _please(self, g, house):
        """You felled one of this house. Whoever is at odds with it and has somebody on this ground hears of it."""
        for f in sorted({self.house(o) or "" for o in g.actors if o.allegiance == "monster"}):
            if self.at_odds(g, house, f):
                self._sway(g, f, -1)

    def _owe(self, g, house, shape, element):
        self.mind(g)["owes"][house] = [shape, element]
        g.fx.append(dict(t="owed", house=self.title(g, house), what=element))
        g.log(f"You take the word of {self.title(g, house)}: one strike, when you call for it.")

    def _end(self, g, how):
        s = self.mind(g)
        h, s["out"] = s["out"], None
        if h["who"].allegiance == "monster":
            self._away(g, h["who"])
        g.fx.append(dict(t="hunt", how=how, house=self.title(g, h["house"])))
        return h

    def _lost(self, g, h):
        """Three doors, and it is gone. But now they know how you fight."""
        s = self.mind(g)
        s["lost"][h["house"]] += 1
        s["taught"][h["house"]] = h["who"].learned
        self._end(g, "lost")

    # ================================================================ the hunter
    def _kind(self, g, house) -> tuple:
        """Whose turn it is to go: a note of theirs, what kind holds it, and the element of their country."""
        from web.relight import HOME
        from web.trades import TRADES
        r = self.land(g, house)
        them = sorted((e["sourceNoteId"], e["archetype"]) for e in g.m["enemies"] if e["regionId"] == r.get("id"))
        them = [e for e in them if e[1] in TRADES] or them or [(r.get("sourceNoteId", ""), "warden")]
        n = self.mind(g)["felled"][house] + self.mind(g)["lost"][house]
        return *them[(crc32(f"{g.seed}:{house}".encode()) + n) % len(them)], HOME.get(r.get("element"), 0)

    @staticmethod
    def fit(g, a, danger, element):
        """It is given its life and its attacks: half as much life again as whoever holds a room, and the colour of its own country."""
        g._arm(a, danger)
        a.hp = a.max_hp = a.max_hp * 3 // 2
        a.kinds = [element, *[e for e in a.kinds if e != element][:2]]
        a.score = [(shape, e) for (shape, _), e in zip(a.score, a.kinds)]

    def _send(self, g, house):
        from runtime.entities import Actor
        s = self.mind(g)
        note, kind, element = self._kind(g, house)
        a = Actor(x=-1, y=-1, glyph="H", name="", hp=1, max_hp=1, atk=1, source=note, faction=house)
        self.fit(g, a, min(5, 2 + g.relit // 6), element)
        harm = s["harm"].pop(house, Counter())
        a.learned = list(dict.fromkeys([max(LEARNS, key=lambda w: harm[w]), *s["taught"].pop(house, ())]))[:2]
        a.name, a.braced, a.side, a.board, a.guarded = f"the {kind} hunter of {self.title(g, house)}", "shove" in a.learned, None, BOARD, True
        s["hurts"][house], s["sent"] = 0, s["sent"] + 1
        s["out"] = dict(house=house, who=a, left=LEAD, here=False, on=False, doors=0, back=LEAD, hp=a.hp, idle=0)
        g.fx.append(dict(t="hunt", how="sent", house=self.title(g, house)))
        g.log(f"{self.title(g, house)} sends a hunter after you.")

    @staticmethod
    def busy(g, but=None) -> list:
        """Who has you in a fight already."""
        return [o for o in g.actors if o is not but and o.allegiance == "monster" and getattr(o, "awake", False) and far(g, spot(o), spot(g.player)) <= 9]

    def _news(self, g):
        s = self.mind(g)
        h = s["out"]
        if h is None:
            if self._open(g) and not g.marks and not self.busy(g):
                worst = min((f for f in sorted(s["hurts"]) if s["hurts"][f] >= self.need(g, f)), key=lambda f: -s["hurts"][f], default=None)
                if worst:
                    self._send(g, worst)
            return
        a = h["who"]
        if a.allegiance != "monster":
            return self._end(g, "talked round")
        if h["here"] and a.hp <= 0:
            house = h["house"]
            s["felled"][house] += 1
            self._please(g, house)
            self._end(g, "felled")
            return self._owe(g, house, a.score[0][0], a.score[0][1])
        if h["here"] and not any(o is a for o in g.actors):      # it would have closed your last way: it comes in again later
            h.update(here=False, left=2)
        if h["here"]:
            h["idle"] = h["idle"] + 1 if a.hp == h["hp"] else 0
            if h["idle"] > PATIENCE:
                return self._lost(g, h)
            self._follow(g, a, h)
            h["hp"], h["back"] = a.hp, len(self.path(g, a))
        elif self._open(g) and not g.marks and not self.busy(g) and g.player.hp * 2 >= g.player.max_hp:
            h["left"] -= 1
            if h["left"] < 1:
                self._come(g, h)

    def _follow(self, g, a, h):
        """On your trail it has not seen you: it is as good as asleep, and looks at nothing but the footsteps. In sight of you it wakes."""
        a.stood, a.kept, a.post = spot(a), True, g.prey(a) if g.hostile(a, g.player) else None       # as one called away from its room: it walks on lit ground too
        near = far(g, spot(a), spot(g.player)) <= REACH and g._sees(spot(a), spot(g.player))
        if a.awake and not near and not getattr(a, "quarrel", None) and not a.wind and a.open < 1 and getattr(a, "_staggered", 0) < 1:
            a.awake = False
        if a.awake or self._waits(g, a, h):
            return
        if near:
            a.awake = g.hostile(a, g.player)
            return
        way = self.path(g, a)
        other = way and g.actor_at(*way[0])
        if way and way[0] != spot(g.player) and (not other or other.allegiance in ("npc", "wild")):
            if other:
                other.x, other.y = spot(a)
            a.x, a.y = a.stood = way[0]

    def _waits(self, g, a, h) -> bool:
        """It leaves you to its own kin until that is over, unless you have hurt it."""
        return a.hp >= h["calm"] and far(g, spot(a), spot(g.player)) <= HOLD and any(not self.at_odds(g, self.house(a), self.house(o)) for o in self.busy(g, a))

    def _come(self, g, h):
        a, me, at = h["who"], spot(g.player), self.at(g)
        steps, door = g._reach(me), g._reach(at["door"] or me)
        free = [c for c in door if c in steps and g.actor_at(*c) is None and c != me and c not in g.steps and c not in g._gates]
        if not free:
            return
        a.x, a.y = min(free, key=lambda c: (steps[c] < CLOSE, -steps[c] if steps[c] < CLOSE else door[c], c))
        g.actors.append(a)
        h.update(here=True, on=True, calm=a.hp, idle=0)
        a.awake = False
        g.fx.append(dict(t="hunt", how="here", house=self.title(g, h["house"]), at=[a.x, a.y]))

    def path(self, g, a) -> list:
        """The tiles it will walk on its way to you, if you stay where you are."""
        out, c, me, reach = [], spot(a), spot(g.player), None
        while c != me and len(out) < 400:
            n = self._after(g, c)
            if n is None or n in out or not g.level.walkable(*n):      # you may have raised something there since
                reach = reach or g._reach(me)
                n = min((t for i, j in ORTH for t in [g.steps.get((c[0] + i, c[1] + j), (c[0] + i, c[1] + j))] if reach.get(t, 9999) < reach.get(c, 9999)),
                        key=lambda t: (reach[t], t), default=None)
                if n is None:
                    break
            out.append(n)
            c = n
        return out

    def _after(self, g, c):
        """Where you went from this tile, the last time you left it."""
        way, n = self.at(g)["way"], None
        n = way.get(c)
        if n in g.steps:                           # you did not stop on the threshold, and it does not
            return way.get(n)
        return n if n and far(g, c, n) == 1 else None

    def leads(self, g, a) -> bool:
        h = self.mind(g)["out"]
        if not h or a is not h["who"]:
            return False
        if "burst" in a.learned and self._tread(g, a):
            return True
        if getattr(a, "quarrel", None):
            return False
        return self._waits(g, a, h)

    # ---------------------------------------------------------------- what it has learned
    @staticmethod
    def _from(g, a) -> tuple:
        from web.relight import octant
        return octant(*g.off(spot(a), spot(g.player)))

    def _shut(self, g, a) -> bool:
        """Do you stand on the side its board is on?"""
        return a.board > 0 and bool(a.side) and sum(i * j for i, j in zip(a.side, self._from(g, a))) > 0

    def felt(self, g, a, n, how, wait) -> int:
        learned = getattr(a, "learned", ())
        if how == "blow" and "blow" in learned and self._shut(g, a):
            return 0
        if how == "blast" and wait and "burst" in learned and a.awake and not a.wind and a.open < 1 and getattr(a, "_staggered", 0) < 1:
            return 0                               # it will have trodden it out by then
        return n

    @staticmethod
    def _tread(g, a) -> bool:
        tiles = {c for c in (spot(a), *((a.x + i, a.y + j) for i, j in ORTH)) if c in g.marks and g.signed.get(c) is not a}
        if not tiles:
            return False
        was = g.marks
        g._sweep(tiles)
        if not (g.fair() or g.knotted()):
            g.marks = was
            return False
        g.fx.append(dict(t="tread", at=[a.x, a.y], tiles=[[*c] for c in sorted(tiles)]))
        return True

    # ================================================================ help
    def helper(self, g, foe):
        """The house that would send somebody if this one hurt you badly: it stands with you, and is at odds with it."""
        s = self.mind(g)
        if s.get("aid") or not self._open(g) or foe.allegiance != "monster":
            return None
        return min((f for f in s["hurts"] if s["hurts"][f] <= -STAND and self.land(g, f) and self.at_odds(g, f, self.house(foe))), default=None)

    def _ask(self, g, foe):
        """You are half dead: a house that stands with you sends somebody. Where it will stand is settled now, and you are told."""
        me, house = spot(g.player), self.helper(g, foe)
        if not house:
            return
        steps, door = g._reach(me), g._reach(self.at(g)["door"] or me)
        free = [c for c in door if 2 <= steps.get(c, 0) <= CLOSE and far(g, c, spot(foe)) <= SEE and g.actor_at(*c) is None and c not in g.steps and c not in g._gates]
        if not free:
            return
        self.mind(g)["aid"] = dict(house=house, foe=foe, at=min(free, key=lambda c: (door[c], c)), left=AID + 1, who=None, stay=STAY, ground=g.level)
        g.fx.append(dict(t="stand", how="sends", house=self.title(g, house)))
        g.log(f"{self.title(g, house)} sends somebody to stand by you.")

    def _aid(self, g):
        from runtime.entities import Actor
        s = self.mind(g)
        if not (h := s.get("aid")):
            return
        a, foe = h["who"], h["foe"]
        over = h["ground"] is not g.level or s["hurts"][h["house"]] > -STAND or foe.hp <= 0 or not any(o is foe for o in g.actors)
        if a is None:
            h["left"] = max(0, h["left"] - 1)
            if over:
                s["aid"] = None                    # nobody has to come any more, and nothing is spent
            elif not h["left"] and g.actor_at(*h["at"]) is None and h["at"] != spot(g.player):
                note, kind, element = self._kind(g, h["house"])
                h["who"] = a = Actor(x=h["at"][0], y=h["at"][1], glyph="H", name="", hp=1, max_hp=1, atk=1, source=note, faction=h["house"])
                self.fit(g, a, min(5, 2 + g.relit // 6), element)
                a.name, a.guarded, a.awake, a.sworn = f"the {kind} of {self.title(g, h['house'])}", True, True, foe
                g.actors.append(a)
                g.fx.append(dict(t="stand", how="here", house=self.title(g, h["house"]), at=[*h["at"]]))
            return
        h["stay"] -= 1
        if a.hp > 0 and not any(o is a for o in g.actors):      # it would have closed your last way: it tries again
            h.update(who=None, left=1)
        elif a.hp <= 0 or over or h["stay"] < 1 or not a.awake or a.allegiance != "monster":
            s["aid"] = None
            if a.hp > 0 and a.allegiance == "monster":
                g._sweep({c for c, by in g.signed.items() if by is a})
                self._away(g, a)
            if s["hurts"][h["house"]] <= -STAND:   # the favour is spent
                s["hurts"][h["house"]] = 0
            g.fx.append(dict(t="stand", how="done", house=self.title(g, h["house"])))

    # ================================================================ two houses at odds
    def spares(self, g, a) -> bool:
        """Does this one leave you be? A warden never does: it holds the way out, whoever its house stands with."""
        out = self.mind(g)["out"]
        return a.allegiance == "monster" and not a.is_boss and self.mind(g)["hurts"][self.house(a)] <= -STAND and not (out and a is out["who"])

    @staticmethod
    def _bodies(g) -> list:
        return [a for a in g.actors if a.allegiance == "monster" and hasattr(a, "awake") and a.hp > 0]

    def rival(self, g, a, up=False):
        """Whom this one goes for in place of you. One that sleeps goes for nobody, but `up`, or if it has seen you hurt."""
        out, them = self.mind(g)["out"], self._bodies(g)
        if getattr(a, "sore", 0) > 0:
            return None
        o = getattr(a, "sworn", None)
        if o and any(q is o for q in them) and far(g, spot(a), spot(o)) <= EYES:
            return o
        if not (up or a.awake or out and a is out["who"]):
            return None
        return min((o for o in them if self.at_odds(g, self.house(a), self.house(o)) and far(g, spot(a), spot(o)) <= SEE and g._sees(spot(a), spot(o))),
                   key=lambda o: (far(g, spot(a), spot(o)), o.x, o.y), default=None)

    def feuds(self, g) -> list:
        """[(who, for whom)] next turn, unless you strike one or somebody is moved. The page shows it, and `_quarrel` does it."""
        them = self._bodies(g)
        goes = [(a, o) for a in them if (o := self.rival(g, a))]
        return goes + [(a, o) for a in them if not any(a is q for q, _ in goes) and any(a is o for _, o in goes) and (o := self.rival(g, a, True))]      # who is set upon in its sleep

    def steps_in(self, g, foe):
        """Who would go for this one if it hurt you where you stand: the nearest of a house that stands with you and is at odds with it."""
        me = spot(g.player)
        return min((o for o in self._bodies(g) if self.spares(g, o) and self.at_odds(g, self.house(o), self.house(foe)) and not getattr(o, "sore", 0) and self.rival(g, o) is None
                    and far(g, spot(o), me) <= EYES >= far(g, spot(o), spot(foe)) and g._sees(spot(o), me)), key=lambda o: (far(g, spot(o), me), o.x, o.y), default=None) if foe.allegiance == "monster" else None

    def _quarrel(self, g):
        goes = self.feuds(g)                       # all at once, as the page has shown it
        for a in self._bodies(g):
            was, a.quarrel, a.sore = getattr(a, "quarrel", None), next((o for q, o in goes if q is a), None), max(0, getattr(a, "sore", 0) - 1)
            if o := a.quarrel:
                if g.holders.get(a.source) is a:
                    g._rouse(a)
                a.awake = True
                if o is getattr(a, "bound", None):         # it called, and somebody came who hates it: nothing ties these two
                    had = getattr(a, "called", None)
                    g._unbind(a)
                    a.called = had
                if was is None:
                    g.fx.append(dict(t="quarrel", at=[a.x, a.y], to=[o.x, o.y]))

    def aims(self, g, a):
        o = getattr(a, "quarrel", None)
        return spot(o) if o and o.hp > 0 and any(q is o for q in g.actors) else NOWHERE if self.spares(g, a) else None

    def tells(self, g, wounds) -> str:
        """The page says so beforehand when a wound of yours would cost you a house."""
        lost = sorted({self.title(g, self.house(a)) for a, n in wounds if n and self.spares(g, a)})
        return "".join(f", and {h} no longer stands with you" for h in lost)

    # ================================================================ what you can do about it
    def _off(self, g, d):
        """Where pushing off from a hunter with its feet dug in would land you, `d` being the way to it. None if nowhere good."""
        a, c = g.actor_at(g.player.x + d[0], g.player.y + d[1]), spot(g.player)
        if a is None or not getattr(a, "braced", False) or a.allegiance != "monster":
            return None
        for _ in range(FLY):
            n = g.lap((c[0] - d[0], c[1] - d[1]))
            if not g.level.walkable(*n) or g.actor_at(*n) or n in g.steps or n in g._gates:
                break
            c = n
        return c if far(g, c, spot(g.player)) > 1 and c not in g.system("structures").traps and g.haven(c) else None

    def called(self, g, house) -> dict | None:
        """What the strike this house owes you would do from where you stand. It goes off this very turn, and whatever is marked under it goes too."""
        shape, element = self.mind(g)["owes"][house]
        me, now, best = spot(g.player), (g.ahead() or [{}])[0], None
        foes = [a for a in g.actors if g.hostile(g.player, a)]
        does = lambda gone: sum(g.feels(a, gone.get(spot(a), (0,))[0]) for a in foes)
        full = {spot(a) for a in g.actors}
        for t in foes:
            if not getattr(t, "awake", False) or far(g, me, spot(t)) > REACH or not g._sees(me, spot(t)):
                continue
            tiles = sorted(c for c in SMALL[shape](me, spot(t), g.trail) if c != me and g.level.walkable(*c) and (g._sees(me, c) or g._sees(spot(t), c)))
            marks = dict(g.marks)
            for c in tiles:
                add(marks, c, element, 2 * g.force(), 1)
            ahead = forecast(marks, g.wet(), g.law) or [{}]
            if ahead[0].get(me, (0,))[0] or not survivable(me, ahead[1:], lambda c: g.level.walkable(*c) and c not in full):
                continue
            n = does(ahead[0])
            if n > does(now) and (best is None or n > best["n"]):
                best = dict(n=n, marks=marks, tiles=tiles, what=element, fells=sum(g.feels(a, ahead[0].get(spot(a), (0,))[0]) >= a.hp for a in foes))
        return best

    def strike(self, g) -> list:
        out = []
        due = bool((g.ahead() or [{}])[0].get(spot(g.player), (0,))[0])
        for d, k in KEYS.items():
            if c := self._off(g, d):
                out.append(["e", "use", [self.name, ["off", k]], f"Push off from {g.actor_at(g.player.x + d[0], g.player.y + d[1]).name.split(' of ')[0]}: you fly {far(g, c, spot(g.player))} back", due])
        calls = [(w, h) for h in sorted(self.mind(g)["owes"]) if (w := self.called(g, h))]
        if calls:
            w, h = max(calls, key=lambda c: c[0]["n"])
            out.append(["e", "use", [self.name, ["call", h]], f"Call in what {self.title(g, h)} owes you: does {w['n']}" + (", enough to fell it" if w["fells"] else ""), bool(w["fells"])])
        return out

    def do(self, g, arg):
        if not (isinstance(arg, list) and len(arg) == 2 and all(isinstance(v, str) for v in arg)):
            return
        what, which = arg
        p = g.player
        if what == "off" and which in WAYS and (c := self._off(g, WAYS[which])):
            g.fx.append(dict(t="flew", at=[p.x, p.y], to=[*c]))
            p.x, p.y = c
        elif what == "call" and which in self.mind(g)["owes"] and (w := self.called(g, which)):
            del self.mind(g)["owes"][which]
            g.marks = w["marks"]
            g.fx.append(dict(t="called", at=[p.x, p.y], what=w["what"], tiles=[[*c] for c in w["tiles"]]))
        else:
            return g.log("Nobody owes you that here.")
        g.phased = True                            # it was not your own two feet
        g.pass_turn()

    # ================================================================ what the page is told
    def says(self, g, a) -> str:
        lines = dict(blow="Its board is in pieces" if a.board < 1 else f"Its board is on this side. Strike from another, or break it: {a.board} more" if self._shut(g, a)
                     else "Its board goes to the side you last struck from",
                     shove="It will not budge, but you can push off from it",
                     burst="When free it spends a turn treading out the marks beside it")
        return ". ".join(lines[w] for w in a.learned)

    def show(self, g, known):
        from web.relight import tag           # it is what loads this file
        s, home = self.mind(g), g.lands.get(g.land, {}).get("factionId")
        houses = [dict(name=self.title(g, f), hurts=max(0, min(s["hurts"][f], self.need(g, f))), stands=s["hurts"][f] <= -STAND, need=self.need(g, f), owes=f in s["owes"], here=f == home)
                  for f in sorted({*(f for f, n in s["hurts"].items() if n), *s["owes"], *([home] if home and self._open(g) else [])}, key=lambda f: (f != home, f))]
        seen = [a for a in g.actors if a.allegiance == "monster" and spot(a) in known and self.house(a)]
        foes = [a for a in seen if hasattr(a, "awake")]
        goes, helps = [p for p in self.feuds(g) if any(a is p[0] for a in foes)], [(a, o) for a in foes if a.awake and (o := self.steps_in(g, a))]
        says = lambda a, pairs: next((o.name.split(" of ")[0] for q, o in pairs if q is a), "")
        # of whom, are they at odds with this house, do they stand with you, for whom it goes in place of you, and who steps in if it hurts you where you stand
        out = dict(houses=houses, strangers=[[a._tag, self.title(g, self.house(a)) if self.house(a) != home or self.spares(g, a) else "", self.at_odds(g, home, self.house(a)), self.spares(g, a), says(a, goes), says(a, helps)]
                                             for a in seen if hasattr(a, "_tag") and (home and self.house(a) != home or self.spares(g, a) or says(a, goes) or says(a, helps))],
                   feuds=[[*spot(a), *spot(o)] for a, o in goes], hated=[tag(a) for a in foes if getattr(a, "calling", 0) and self.at_odds(g, self.house(a), self.house(a.called))], ready=[tag(a) for a in {id(o): o for _, o in helps}.values()], hunter=None)
        h = s.get("aid")
        out["aid"] = [*h["at"], max(1, h["left"]), self.title(g, h["house"]), h["who"] is not None] if h else None
        out["sends"] = [[tag(a), self.title(g, f)] for a in foes if a.awake and not self.spares(g, a) and (f := self.helper(g, a))]
        from web.relight import BODY
        if (h := s["out"]) and (h["here"] or not BODY.deaf(g)):
            a, at = h["who"], self.at(g)
            out["hunter"] = dict(house=self.title(g, h["house"]), kind=a.kind, here=h["here"], doors=DOORS - h["doors"], open=self._open(g), left=h["left"], door=list(at.get("door") or ()),
                                 learned=a.learned, says=self.says(g, a))
            if h["here"]:
                way = self.path(g, a)
                out["hunter"].update(id=getattr(a, "_tag", 0), at=[a.x, a.y], steps=len(way), way=[[*c] for c in takewhile(known.__contains__, way)], side=list(a.side or ()) if a.board else [], board=a.board)
        return out


TOYS = (Hunters,)
