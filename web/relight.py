"""The rules of the browser game: the vault went dark, and you light it again.

Every note has a room, and something is holding that room's words. Fell it and the words go home:
the room lights up, becomes safe ground, and what stands in it becomes a power you keep. Light
enough rooms of a region and the way down opens; fell enough of the wardens below and the last
door does. The rest of the engine (sigils, weather, fire, keepers) carries on around this.

Nothing here strikes without showing it first. A foe lays marks on the ground, and the ground goes
off by the arithmetic in `web/marks.py`: whoever is standing there is hurt, whoever laid them. A foe
never does anything that leaves you no way through, so every wound is one you could have avoided.

A foe is a note, and notes have links. Nearly felled, it calls whoever holds one it links to: fell it in time
and nobody comes, or fight the two of them tied together, both whole. Then each lends its element to the other's
marks, the fall of one leaves the other open, and the last to fall gives its power twice over.
"""
from __future__ import annotations

import random
import re
import zlib
from collections import Counter, deque
from contextlib import contextmanager

from runtime.entities import Actor
from runtime.game import Game, _spend_matter
from runtime.play import bfs_step
from runtime.reactions import BURN_DAMAGE
from runtime.systems import System
from web.ground import disc, hall, lap, lay
from web.figures import CLOCK, KNOTS, LEAPS, OWN, REACH, SMALL, WIDE
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, ORTH, WATER, PLAIN, Floor, Law, add, beside, borne, forecast, moved, pair, pile, sent, step, survivable
from web.places import COOL, KIND, PLACES, blown, printed, reach, spare
from web.toys import TOYS, Toy
from web.toys.body import EMBER
from web.toys.home import SETTLED, homely
from web.toys.lining import fed, lined, wears
from web.toys.senses import Senses
from web.trades import TRADES
from web.worlds import HALL

SENSE = next(t for t in TOYS if isinstance(t, Senses))      # what each keeper knows of you
BED = next(t for t in TOYS if t.name == "bed")               # where each of them sleeps
BODY = next(t for t in TOYS if t.name == "body")             # what you are made of
COURT = next(t for t in TOYS if t.name == "court")           # the rooms that lie in two worlds
SHY = next(t for t in TOYS if t.name == "shy")               # what has burnt them, and who steps aside
PLATES = next(t for t in TOYS if t.name == "plates")         # what lies in the floor and feels a weight
FOLDS = next(t for t in TOYS if t.name == "folds")           # rooms that touch
PIECES = next(t for t in TOYS if t.name == "pieces")         # what the fallen leave, and who has it on
FELT = [t for t in TOYS if type(t).felt is not Toy.felt]      # who has a say in how much a wound is felt

HP, ATK = 30, 4                       # the player, before any room is lit
#        danger: 0  1  2   3   4   5   6
LIFE = (0, 12, 18, 26, 38, 52, 70)
BLOW = (0, 4, 6, 8, 10, 13, 15)
LEASH = 9                             # as far as a keeper that knows where you are comes after you. When it wakes, and when it loses you: web/toys/senses.py
BEHIND = 3                            # whoever is after you when you go through a door comes out of it as many turns later as it was steps behind, and never sooner than this
LAMPS = 4                             # rooms that open a region's way down; wardens that open the last
SHORT = 2                             # turns whoever tries to move you is open, when nothing can move you
SNAP = 3                              # turns the one left standing is open, when what it was bound to falls
CHAIN = 2                             # how many more of its power the last to fall can give, one for each tie snapped in the same fight
KNOT, LEAD = 8, 3                     # rooms lit before anything may tie a knot, ground you cannot walk out of, and the turns you get
TIMES = ("", "", " twice", " three times", " four times")
CALL, KNOWN = 3, 1                    # how many of your blows from falling a keeper is when it calls; rooms lit before any of them does
FLY = 4                               # how far a blow with a run behind it can send something
SLIDE = 5                             # how far a body goes when you shove it, if nothing stops it
BLAST = 2                             # how many steps a body or a crystal reaches when it goes off
THROW, SCRAP = 6, 2                   # how far you can throw a piece of matter, and what it does to a creature
SWEPT = 2                             # how many steps water washes someone away, and light draws them in
BUILD = 4                             # what a machine costs to raise, in matter of any kind
CLOSET = 8                            # a room smaller than this has no space for a machine
LAND = "land:"                        # a realm under the open sky, as the engine files it
# what lies about in a world, by the system that put it there: it is left as it stands when you go
LYING = {"caches": ("caches",), "salvage": ("ground", "heaps", "_heap_timers", "_scrapped"), "machines": ("fabricators", "terminals"),
         "sacrifice": ("shrines",), "loci": ("loci", "depleted"), "flora": ("plants",), "structures": ("traps", "crystals"),
         "portals": ("portals",), "history": ("ground",), "marginalia": ("ground",), "decay": ("corpses",), "sigils": ("ground",),
         "reactions": ("props", "fire_life"), "dialogue": ("npcs",)}
# what you can do to the marks: how far it reaches, how many rooms must be lit before it comes to you
ARTS = {"Phase": (6, 0, "change places with a foe; the marks stay where they are"),
        "Rally": (3, 1, "every mark near you goes off now"),
        "Ward": (4, 3, "the mark under you is gone, and the rest near you turn about you, to the far side"),
        "Recall": (4, 5, "every mark near you slides one step, whichever way you point"),
        "Echo": (99, 8, "the last blast is laid again, where it was")}
MEND = 4                              # what a lit room gives back at once
REST, BREATH = 12, 3                  # how much rest there is in a lit room, once and for all, and how much of it you get in a turn
CAP = 4                               # one wound takes at most this part of the life you would have unhurt
SPARKS = 3                            # what the arts below run on: slip a blow on foot, or land a reaction, to earn one
ROOM = 6                              # how far a warden's own figures spread
STEAM = 3                             # turns a cloud hides you

HOME = {"charged": 2, "wet": 1, "flammable": 0, "frozen": 3, "corrosive": 4, "sacred": 5}   # a region's element, as the first one its creatures use
ROLE = {"hub": "orrery", "bridge": "arch", "leaf": "mirror", "orphan": "hourglass", "cluster": "lectern"}

# what each centerpiece gives you: a name, and what it does. {n} grows with each copy held.
# Whatever a power lays is seen on the ground for a turn before it goes off, and never closes your last way out.
WHET, FIT = 4, 2                      # what Edge adds after a turn standing still, and Good fit for an injured part
BOONS = {
    # when you strike
    "sword": ("Edge", "every blow does {k} more, and {n} on top of that if you stood still the turn before", WHET),
    "jar": ("Spark", "your blows leave charge {n} under what they hit", 2),
    "gramophone": ("Rhythm", "a blow straight after a step leaves light {n} under what it hits", 2),
    "drawers": ("Right tool", "a blow on an open foe lays {n} of an element its tile is missing", 3),
    "paints": ("First coat", "your first blow on each foe leaves acid {n} under it, and acid splashes {k} further", 3),
    "railway": ("Momentum", "three steps in a row, and the next blow lays a road of fire {n} through the foe", 3),
    "mast": ("Reception", "a blow on a foe that has not noticed you lays charge {n} all round it", 3),
    "wartable": ("Flanking", "a blow on a foe that is winding up drags {n} of its own marks under it", 1),
    # when you slip a blow, or do not
    "mirror": ("Reflection", "slip a blow, and what was on your tile is laid under whoever threw it, {n} stronger", 1),
    "rocket": ("Lift-off", "slip a blow, and fire {n} lands on the nearest foe", 4),
    "mannequin": ("Good fit", "your blows do {n} more for every part of you that is injured, and slipping a blow mends you {k}", FIT),
    "scales": ("Balance", "whoever wounds you finds acid {n} under it", 5),
    "mech": ("Plating", "every blast does {n} less to you", 1),
    "figure": ("Stand-in", "in each fight, {n} blast lands on a painted copy of you", 1),
    "rack": ("Redundancy", "a killing blow does not end you, {n} left: you get back up, and the marks near you are swept away", 1),
    # what the ground does
    "stove": ("Warm meal", "felling a foe mends you {n}, and fire reaches {k} further", 2),
    "hourglass": ("Sand", "a foe that has struck stays open {n} turn longer, and ice holds a mix as long again", 1),
    "assembler": ("Throughput", "three kinds on one tile count as {n} more", 1),
    "desk": ("Loop", "every third blast goes off {m} times", 1),
    "shatter": ("Shatter", "what you fell bursts, and lays ice {n} all round it", 2),
    "orrery": ("Orbit", "light {n} circles you two steps out, and moves on each turn", 2),
    "signal": ("Red signal", "every foe lays its first mark {n} turn slower", 1),
    "lectern": ("Well read", "a foe of a kind you have felled before lays its marks {n} weaker", 1),
    # what you are
    "board": ("Checked off", "every mark you lay is 1 stronger for each 6 rooms lit", 1),
    "globe": ("Far sight", "you see {n} further, and your arts reach {k} further", 2),
    "arch": ("Keystone", "you can hold {n} more spark, and every wound is closed", 1),
    "groceries": ("Provisions", "{n} more life, and a light injury is gone once you have rested yourself whole in a lit room", 6),
    "bench": ("Prototype", "it copies the last power you took", 1),
}


_tags = iter(range(1, 1 << 60))


# How a dark room can open, and what that way pays beside its light and its lamp. No way pays what another does: "" is felling its keeper
# or winning it over, and only that pays the power, the life and the tie. The rest is with whoever opens it: see web/toys/ways.py
WAYS = {
    "": "",
    "ring": "Its keeper had nothing left to hold on to",
    "word": "Its keeper gave it up to you",
    "bed": "You stood where its keeper sleeps",
}


def tag(actor) -> int:
    """A name for an actor that survives the turn, so the page can follow it."""
    if not hasattr(actor, "_tag"):
        actor._tag = next(_tags)
    return actor._tag


def boon_line(kind: str, copies: int = 1) -> str:
    line = BOONS[kind][1].format(n=BOONS[kind][2] * copies, m=copies + 1, k=copies)
    return line.replace(" 2 times", " twice")


def gap(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def octant(dx, dy) -> tuple:
    """Which of the eight ways something lies. Every tile has exactly one."""
    if 2 * abs(dx) <= abs(dy):
        dx = 0
    elif 2 * abs(dy) <= abs(dx):
        dy = 0
    return (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)


class Round(System):
    """The last word of every turn: whoever wandered onto the rim of a plain is on its far side."""
    name = "round"

    def on_player_act(self, game):
        game._come_round()


class Relit(Game):
    fx: list = []
    shown, at, phased, hauling, _eyes = (), None, False, False, frozenset()
    _open = None                      # from where you can be seen, if that is not what you see (web/ills/)
    stood = False                     # did you stand still the turn before
    deed, deed_rig = "", False        # what you used this turn, if it was not your feet: "head" or "arms". And was it a machine
    earned = 0                        # every spark that has come to you so far
    slid = None                       # the way you went over ice this turn, if you did
    struck_way = None                 # the way of your last blow, until a trade has read it
    dark_rules = False                # the engine builds the world first; then the lights go out

    # ================================================================ the lights go out
    def darken(self, subject):
        """Turn a freshly built sandbox into the relighting game. `subject(note)` names a centerpiece."""
        self.subject, self.dark_rules = subject, True
        p = self.player
        p.hp = p.max_hp = p._base_max_hp = HP
        p.atk, p.defense, p.body = ATK, 0, None
        self.systems = [s for s in self.systems if s.name != "body"] + [Round()]     # one life each, not three limbs
        self.boons, self.beaten, self.lit, self.last_boon = Counter(), set(), set(), None
        self.region_rooms, self.opened_by, self.taken = {}, {}, Counter()     # which way each lit room opened, and how much of a room's power you have had already
        self.relit = self.spare = self.standins = self.run = self.blows = self.blasts = self.loops = 0
        self.stepped, self.rested = False, Counter()      # and how much rest you have had from each light
        self.heading, self.law, self.sown, self.damp, self.held, self.fumes = None, PLAIN, [], None, None, []
        self.marks, self.steam, self.signed, self.sparks, self.ground, self.went, self.behind = {}, {}, {}, 2, None, {}, []
        self.yours, self.strays, self.lain, self.cause = set(), set(), {}, True       # which unsigned marks you brought about, which blasts nobody can blame on you
        self.last, self.looped, self.trail = {}, {}, deque(maxlen=6)
        grade = self.system("quality")             # grades go to sigils only: a foe's strength is where it lives
        if grade is not None:
            grade.on_floor_enter = grade.on_player_act = lambda game: None
        sky = self.system("weather")
        if sky is not None:
            sky._affect_player = lambda g: None                         # the haze took a life now and then, and nothing had said so
            for name in ("_static_storm", "_rising_damp", "_ember_drift", "_cold_snap", "_acrid_haze"):
                def fall(g, r, free, do=getattr(sky, name)):
                    out = [c for c in free if not g.is_weather_suppressed(*c)]
                    if out:
                        do(g, r, out)
                setattr(sky, name, fall)
        errands = next(t for t in TOYS if t.name == "errands")
        self.system("dialogue")._try_quest = errands.ask      # a Keeper asks for something in a real room, not for what the baked world wrote down
        self.system("craft").on_player_act = lambda g: None         # its rituals take notes, the bench or a way of being for wires that nothing here reads
        self.system("dialogue")._try_offering = lambda g, npc: False      # what it took for a word nobody here gives anything for
        know = self.system("knowledge")
        blind = know._occludes                     # you see over a house. It is small, and there is nobody on the roof
        fog = lambda g, c: c in g.steam and max(map(abs, g.off((g.player.x, g.player.y), c))) > 1      # steam hides what is in it and behind it. Out of your own you can look
        know._occludes = lambda g, x, y: (c := g.lap((x, y))) not in getattr(g.level, "low", ()) and blind(g, *c) or fog(g, c)
        look = know._visible                       # and a plain goes on past where it repeats
        know._whole = lambda g, x, y, r: {c for c in map(g.lap, look(g, x, y, r)) if not fog(g, c)}
        know._visible = lambda g, x, y, r: BODY.sees(g, know._whole(g, x, y, r), (x, y))      # an injury may show you less
        for own in (sky, self.system("reactions")):  # the world holds its breath while anything is marked, so that
            if own is not None:                      # what the marks say will happen is what happens
                own.on_player_act = lambda g, go=own.on_player_act: None if self.marks else go(g)
        chem = self.system("reactions")
        if chem is not None:                       # and what lies about after it, charged puddles and embers, takes no life of yours: only what was marked does
            def settle(g, go=chem.on_player_act):
                hp = self.player.hp
                if hp <= BURN_DAMAGE:              # nor by burning on: the engine would call it a death first
                    self.player._burning = 0
                go(g)
                self.player.hp = max(hp, self.player.hp)
            chem.on_player_act = settle
        rot = self.system("decay")
        if rot is not None:                        # nor does a body you stand on gnaw at you: nothing on the page would have told you
            rot._seep = lambda g, x, y, go=rot._seep: None if (x, y) == (g.player.x, g.player.y) else go(g, x, y)
        for own in self.systems:                   # beasts wander and things arrive on their own time, too
            own.on_player_act = lambda g, go=own.on_player_act: self._mind_the_way(go, g)
        self._dim()
        know = self.system("knowledge")
        if know is not None:
            sight = know._sight
            know._sight = lambda g: sight(g) + 2 * self.boons["globe"]

    # ================================================================ worlds, and the doors between them
    def _load_site(self):
        return self._site                          # `web/ground.py` lays every world out; the engine peoples it

    def _apply_area_shapes(self):
        pass

    def _relocate_spawn(self):
        pass

    @property
    def player(self):
        return self._you

    @player.setter
    def player(self, new):
        """The engine makes somebody new for every surface it builds. You are the same one everywhere."""
        if new is not None and getattr(self, "_you", None) is not None:
            self._you.x, self._you.y = new.x, new.y
        else:
            self._you = new

    def _build_sandbox(self):
        self.lands = {r["id"]: r for r in self.m["regions"]}
        self.hearts = {r["sourceNoteId"]: i for i, r in self.lands.items() if not r["still"]}
        self.last_region = next((r for n, r in self.hearts.items() if n == self.final_boss_source), None)
        self.known, self._kept, self.gone, self.came = set(self.m["first"]), {}, 0, None
        self._realm = LAND + HALL
        self._build_land(HALL)

    def _build_land(self, rid):
        """Lay out one world and let the engine people it, as if its notes were the whole vault."""
        m, rng = self.m, random.Random(f"{self.seed}:{rid}")
        if rid == HALL:
            level, spots = hall(sorted(self.lands, key=lambda r: (r not in m["first"], self.lands[r]["deep"], r)), rng)
            rim = sorted((c for c in ((x, y) for y in range(level.h) for x in range(level.w)) if level.walkable(*c) and gap(c, level.player_start) >= 4 and c not in spots.values()),
                         key=lambda c: (round(gap(c, level.player_start)), c))[::7]
            level.graves = dict(zip(rim, reversed(self._graves.values())))    # those who came before you lie about the hall, the last one nearest
            rooms, here = [], dict(id=HALL, name=m["bible"].get("worldName", "The hall"), biome=HALL, element="inert", sourceNoteId=None, factionId="")
        else:
            here = self.lands[rid]
            level, rooms, exits = lay(here, m["graph"]["nodes"], self.seed)
            spots = dict(zip([HALL, *here["to"]], exits))
        self._site, self._places, self._dungeon, self._levels, self._graves = (level, rooms), [], None, {}, getattr(level, "graves", {})
        self._set_level(level)
        both = here.get("court", ())               # and the rooms it shares with another
        self.m = {**m, "regions": [here], "enemies": [e for e in m["enemies"] if (e["regionId"] == rid or e["sourceNoteId"] in both) and COURT.mine(self, e["sourceNoteId"], rid)],
                  "graph": {**m["graph"], "nodes": {n: m["graph"]["nodes"][n] for n in dict.fromkeys([*here.get("notes", ()), *both])}}}
        try:
            super()._build_sandbox()
        finally:
            self.m = m
        self.up.lost_floor = {}                    # what was lost haunts the first place it finds, not all of them
        level.spots = spots
        if rid == HALL:
            self.actors[:] = []
            for name, fields in LYING.items():
                for f in fields:
                    getattr(self.system(name), f, set()).clear()
        elif here["still"]:                        # nothing waits below, and nothing here wants to hurt you
            for at in self._gates:
                level.tiles[at[1]][at[0]] = "."
            self._gates = {}
            self.actors[:] = [a for a in self.actors if a.allegiance != "monster"]
            self.system("structures").traps.clear()
        bare = {*self.steps, *(disc(self.gift, 5) if self.gift else ())}
        for at in self.system("portals").portals:  # a gate that will not last leads somewhere you have not heard of
            if at in bare:
                self._gates.pop(at, None)          # it goes with everything else that landed there
            else:
                self._gates[at] = LAND + rng.choice(sorted(self.lands.keys() - self.known) or [HALL])
        for name, fields in LYING.items():         # nothing is left lying on a threshold, where nobody can stop, or about a gift
            for f in fields:
                have = getattr(self.system(name), f, None)
                for at in bare:
                    if isinstance(have, dict):
                        have.pop(at, None)
                    elif isinstance(have, set):
                        have.discard(at)
        self.items = [i for i in self.items if (i.x, i.y) not in bare]
        self._open_doors()
        if self.dark_rules:
            self._dim()

    def _open_doors(self):
        """Stand a door on every spot whose world you have heard of."""
        for to, at in getattr(self.level, "spots", {}).items():
            if to == HALL or self.land != HALL or to in self.known:
                self._gates[at] = LAND + to

    def is_weather_suppressed(self, x, y) -> bool:
        """No weather gets into a house, or onto lit ground."""
        return (x, y) in self._town_tiles or y >= getattr(self.level, "below", 1 << 30) or super().is_weather_suppressed(x, y)

    # The engine keeps one list of sheltered ground for the whole game; every world has its own here
    _weather_suppressed = property(lambda self: self.level.__dict__.setdefault("dry", {}), lambda self, v: self.level.__dict__.update(dry=v))

    @property
    def land(self) -> str:
        """The world you are in, or under."""
        return self._dungeon["region"]["id"] if self._dungeon else self._realm.removeprefix(LAND)

    @property
    def doors(self) -> dict:
        """The way down from this world, if it has one: {world: tile}."""
        return {to: at for at, to in self._gates.items() if to in self.lands and self._on_surface()}

    @property
    def gift(self):
        """Where the one thing in an empty world lies, until you take it."""
        r = self.lands.get(self.land, {})
        if not self._on_surface() or r.get("gift") in (None, *self.system("effects").collected):
            return None
        return next((p.center for i, (p, _) in enumerate(self._places) if self.room_notes.get(i) == r["sourceNoteId"]), None)

    @property
    def ways(self) -> dict:
        """The doors to other worlds: {tile: world}."""
        return {at: to.removeprefix(LAND) for at, to in self._gates.items() if to.startswith(LAND) and self._on_surface()}

    @property
    def holders(self) -> dict:
        """Who holds each dark room of this world."""
        return self.level.__dict__.setdefault("holders", {})

    def _go(self, to):
        """Step through to another world, or up or down, leaving this one as it stands."""
        here, know = self._realm, self.system("knowledge")
        self._realms[here] = self._snapshot()
        turned = [b for b in self.behind if b[0].__dict__.get("of") == to and not getattr(b[0], "abroad", False)]
        stay = COURT.stay(self, to)                # through the door of a court you are still in the same room
        after = self._after() if to.startswith(LAND) and not self.lands.get(to.removeprefix(LAND), {}).get("still", True) else []
        after = [o for o in after if not any(o[1] is a for a in stay.get("who", ()))]
        for a in [a for a in self.actors if (getattr(a, "abroad", False) and a.allegiance == "monster" or any(a is o for _, o in after)) and not any(a is o for o in stay.get("who", ()))]:
            self._rest(a)                          # it is in its own room until it comes out on the other side
        self._kept[here] = know.seen, {(n, f): getattr(self.system(n), f) for n, fields in LYING.items() for f in fields if hasattr(self.system(n), f)}
        self._realm, know.seen = to, {}
        again = to in self._realms
        if again:
            snap = self._realms[to]
            self._restore(snap, arrive=next((p for p, d in sorted(snap["gates"].items()) if d == here), snap.get("spot")))
            know.seen, kept = self._kept[to]
            for (n, f), v in kept.items():
                setattr(self.system(n), f, v)
            self._open_doors()
            self._graves = getattr(self.level, "graves", {})
        elif to.startswith(LAND):
            self.known.add(to.removeprefix(LAND))
            self._build_land(to.removeprefix(LAND))
            self.player.x, self.player.y = next((p for p, d in sorted(self._gates.items()) if d == here), self.level.player_start)
        else:
            self._graves = {}
            self._generate_depths(to, from_realm=here)
        for s in self.systems:                     # somewhere you have been is as you left it, only the sky has moved on
            if again and s.name in ("weather", "narrator", "knowledge") or not again and not to.startswith(LAND) and s.name != "structures":
                s.on_floor_enter(self)
        for a in [a for a in self.actors if (a.x, a.y) == (self.player.x, self.player.y)]:
            self.actors.remove(a)
        if self.lands.get(self.land, {}).get("form") == "maze":
            self.system("weather").weather = "still air"             # there is no sky in there
        for a in self.holders.values():
            if a not in self.actors:               # it followed you to another world and fell there: its room lights now that you are back
                a.x, a.y = a._home
        self._turn_back(turned)
        self._comes(after)
        self._haunt()
        self._arrive()
        COURT.join(self, stay)
        self.at = (self.player.x, self.player.y)      # and it is here that your next turn begins
        self._legislate()
        return True

    def _haunt(self):
        """Somebody is standing a long way off, in one of the worlds. Go near and nobody is; they are in some other world."""
        here = self.m["haunts"][self.gone % len(self.m["haunts"])]
        if self.land != here or not self._on_surface() or getattr(self.level, "watcher", None):
            return
        me = (self.player.x, self.player.y)
        far = [c for c, n in sorted(self._reach(me).items()) if 9 < max(map(abs, self.off(me, c))) and c not in self.steps and c not in self._gates and c not in self.rigs
               and c[1] < getattr(self.level, "below", 1 << 30) and not any(gap(c, (x, y)) < 5 for x, y in self._gates)]
        if far:
            self.level.watcher = random.Random(f"{self.seed}:{self.gone}:{here}").choice(far)

    def _dim(self):
        """The lights go out in a world: something holds each of its rooms, and none of it has seen you."""
        rooms = {n: i for i, n in self.room_notes.items() if n}
        self.level.room_of = rooms
        self._town_tiles = set()
        keep, wild = [], 0
        for a in self.actors:
            if a.allegiance == "monster":
                if a.source in rooms and a.source not in self.hearts and a.source not in self.holders:
                    self.holders[a.source] = a
                    keep.append(a)
            elif a.allegiance == "wild":           # a little life between the rooms, not a food chain
                wild += 1
                if (wild % 4 == 1 or not self.hearts.keys() & rooms) and "predator" not in a.name.lower():
                    keep.append(a)
            else:
                keep.append(a)
        self.actors[:] = keep
        nodes = self.m["graph"]["nodes"]
        for note, a in self.holders.items():       # called by the note's name, not its file's
            a.name = re.sub(r"'[^']*'$", lambda _: nodes.get(note, {}).get("title", note).strip("_ "), a.name)
        for note, a in self.holders.items():       # it waits well inside, not on the doormat
            mat = next((to for to in self.sills.values() if to in self._room(note)), None)
            if mat and gap((a.x, a.y), mat) < 3:
                far = self._reach(mat)
                a.x, a.y = max((c for c in self._room(note) if c in far), key=lambda c: (min(far[c], 7), c))
        far = self._reach((self.player.x, self.player.y))
        order = sorted(self.holders, key=lambda n: (min((far.get(c, 9999) for c in self._room(n)), default=9999), n))
        for i, n in enumerate(order):              # whichever world you try first is the gentle one
            self._arm(self.holders[n], min(5, 1 + self.relit // 7 + (i + 1) // max(3, len(order) // 2 + 1)))
        self.region_rooms[self.land] = sorted(self.holders)
        for n in rooms:
            if n not in self.holders and n not in self.hearts and not COURT.dark(self, n):
                self._settle(n)
        if self.land == HALL:
            self._town_tiles = {(x, y) for y in range(self.level.h) for x in range(self.level.w) if self.level.walkable(x, y)}
        self.furnish({n: set(self._room(n)) for n in self.holders})
        self._legislate()

    # ================================================================ the places, and what stands in them
    def country(self, at=None) -> str:
        """Which of the eight kinds of country this is, or this tile is: half of a court is of another (web/toys/court.py)."""
        if at is not None and (there := getattr(self.level, "halves", {}).get(at)):
            return there
        return self.lands.get(self.land, {}).get("biome", HALL)

    @property
    def rigs(self) -> dict:
        """The machines on this ground: {tile: [kind, turns until it can be worked again]}."""
        return getattr(self.level, "rigs", {})

    def furnish(self, rooms, most=3):
        """Stand machines in these rooms, never where one would close a way through, and lay the marsh's pools."""
        level = self.level
        rigs = level.rigs = {}
        level.ice, level.grass = {}, frozenset()     # see `marks.Floor`
        level.pools, level.bodies, shards = set(), {}, self.system("structures").crystals
        self.system("structures")._detonate = lambda game, reactions, c: self._burst(c, ride=False) if c in self.loads else None      # the one before may have set it off
        solid = level.walkable
        stand = [t for t in TOYS if type(t).solid is not Toy.solid]      # who has anything to stand there at all
        def shut(c):
            for t in stand:                        # a plain loop: this is asked thousands of times a turn
                if t.stops(self, c):
                    return True
            return False
        level.walkable = lambda x, y: (x, y) not in rigs and solid(x, y) and not (level is self.level and shut((x, y)))
        busy = self._busy()
        for name, room in sorted(rooms.items(), key=lambda r: str(r[0])):
            rng, cells = random.Random(f"{self.seed}:rigs:{name}"), sorted(room)
            what = PLACES.get(self.country())
            if not what or not cells:
                continue
            wet = [c for c in cells if PLACES[self.country(c)][1] == "cask"]
            if wet:                                # two pools to a room, each a blot of water
                for _ in range(2):
                    pool = [rng.choice(wet)]
                    for _ in range(3 + len(cells) // 12):
                        x, y = rng.choice(pool)
                        i, j = rng.choice(ORTH)
                        if (x + i, y + j) in room and level.walkable(x + i, y + j) and self.country((x + i, y + j)) == self.country(pool[0]):
                            pool.append((x + i, y + j))
                    level.pools.update(pool)
            want = 0 if len(cells) < CLOSET else min(most, 1 + len(cells) // 18)
            rng.shuffle(cells)
            for c in cells:
                if want and c not in busy and all(gap(c, r) > 2 for r in rigs) and gap(c, (self.player.x, self.player.y)) > 1 \
                        and spare(c, level.walkable):
                    want -= 1
                    rigs[c] = [PLACES[self.country(c)][2 if want == 1 else 1], 0]
            # and crystals, each with an element in it: there is something to use from the first turn of a fight
            # half of them undo what the one that holds the room is made of
            keys = [pair(e) for e in getattr(self.holders.get(name), "kinds", ()) if pair(e) >= 0]
            want = 0 if len(cells) < CLOSET else min(4, 1 + len(cells) // 12)
            for c in cells:
                if want and c not in busy and level.walkable(*c) and c not in self.steps and all(gap(c, o) > 1 for o in shards) and gap(c, (self.player.x, self.player.y)) > 1:
                    want -= 1
                    shards[c] = 0
                    level.bodies[c] = keys[want % len(keys)] if want % 2 and keys else rng.randrange(len(ELEMENTS))
        for toy in TOYS:
            toy.place(self, rooms)

    def _busy(self, but=()) -> set:
        """Tiles with something on them that a machine must not stand on. `but`: toys whose ground does not count."""
        busy = {(a.x, a.y) for a in [self.player, *self.actors]} | set(self._gates) | set(self._graves)
        busy |= {(i.x, i.y) for i in self.items}
        for name, field in (("caches", "caches"), ("salvage", "heaps"), ("machines", "fabricators"), ("machines", "terminals"),
                            ("sacrifice", "shrines"), ("structures", "crystals"), ("structures", "traps"), ("loci", "loci"),
                            ("sigils", "ground"), ("portals", "portals")):
            busy |= set(getattr(self.system(name), field, ()))
        busy |= {c for name, held in getattr(self.level, "toys", {}).items() if name not in but for c in held if isinstance(c, tuple)} | set(getattr(self.level, "rigs", ()))
        return busy

    def costs(self, n) -> int:
        """What making something out of `n` matter takes of you now."""
        for i in BODY.has(self):
            n = i.costs(self, n)
        return n

    def made(self, what):
        for i in BODY.has(self):
            i.made(self, what)

    def emit(self, etype, **data):
        if etype == "forge_used":
            self.made(data["ability"])
        super().emit(etype, **data)

    def pass_turn(self):
        """What you did took a turn, and was neither a step nor a rest."""
        self.deed = self.deed or "arms"
        super().wait(allow_heal=False)

    def planned(self, dx, dy) -> dict | None:
        """The machine you could raise on the tile that way, and what working it from here would do. None if not there."""
        c, what, have = (c := (self.player.x + dx, self.player.y + dy)), PLACES.get(self.country(c)), self.system("salvage").inventory(self)
        if not what or have.total() < self.costs(BUILD) or not hasattr(self.level, "rigs") or not self.level.walkable(*c) or not spare(c, self.level.walkable) \
                or c in self.steps or c in self.loads or c in self._busy() or c in {*getattr(self.level, "fronts", {}).values(), *getattr(self.level, "spots", {}).values()}:
            return None
        self.rigs[c] = [what[1], 0]
        would, fair = self.tipped(c, (dx, dy)), self.fair()
        del self.rigs[c]
        return dict(kind=what[1], at=c, hurt=would["hurt"] if would and would["way"] and not would["me"] else 0) if fair else None

    def build(self, dx, dy) -> bool:
        """Raise this country's machine beside you, out of matter of any kind. It takes the turn."""
        plan = self.planned(dx, dy)
        if plan is None:
            return False
        _spend_matter(self.system("salvage").inventory(self), self.costs(BUILD))
        self.made(plan["kind"])
        self.rigs[plan["at"]] = [plan["kind"], 0]
        self.fx.append(dict(t="build", what=plan["kind"], at=list(plan["at"])))
        self.log(f"You raise a {plan['kind']}.")
        self.deed = "lay"
        super().wait(allow_heal=False)
        return True

    # ---------------------------------------------------------------- what lies about with power still in it
    @property
    def loads(self) -> dict:
        """{tile: element}. A body keeps its creature's element until it rots, and a crystal keeps its own for good."""
        rot, shards = self.system("decay").corpses, self.system("structures").crystals
        return {**dict.fromkeys(shards, CHARGE), **{c: e for c, e in getattr(self.level, "bodies", {}).items() if c in rot or c in shards}}

    def lying(self, c) -> str:
        return "crystal" if c in self.system("structures").crystals else "body"

    def force(self) -> int:
        """What a machine, a body or a crystal lays on each tile it reaches."""
        return 5 + self.relit // 3

    def goes(self, at, element, own=None, ride=True, more=()) -> dict:
        """Everything a body or a crystal of this element would do, bursting there. Each does to the room what it is:
        fire reaches a step further, water washes everyone back and light draws them in, you with them, charge leaps to
        whatever else is loaded in sight, ice stops whoever is near for a turn, and acid goes on for two more.
        You ride along only on what you burst yourself (`ride`), so nothing moves you unannounced.
        `more`: the elements that burst there along with it.
        Nothing is changed by asking: the page, the proof of a knot and the burst itself all read this."""
        me, loads = (self.player.x, self.player.y), {c: e for c, e in self.loads.items() if c != own}
        stand, todo, lit, seeds, froze = {id(a): (a.x, a.y) for a in self.actors}, [(at, element), *((at, e) for e in more)], [], [], set()
        foes = [a for a in self.actors if a.allegiance == "monster"]
        ride = ride and not any(i.firm(self) for i in BODY.has(self))      # what you set off yourself, you set off standing still
        for c, e in todo:                          # it grows as charge finds more
            tiles = self.spread(c, e)
            lit.append((c, e))
            seeds += [(t, e, self.force()) for t in tiles]
            if e == ICE:
                froze |= {id(a) for a in foes if stand[id(a)] in tiles}
            elif e == CHARGE:
                todo += [(n, loads.pop(n)) for n in sorted(loads) if gap(n, c) <= THROW and self._sees(c, n)]
            elif e in (WATER, LIGHT):
                out, far = 1 if e == WATER else -1, lambda t: abs(t[0] - c[0]) + abs(t[1] - c[1])

                def swept(t, full):
                    for _ in range(SWEPT):
                        i, j = octant(t[0] - c[0], t[1] - c[1])
                        n = (t[0] + i * out, t[1] + j * out)
                        if n == t or n in full or not self.level.walkable(*n) or n in self.steps or n in self._gates:
                            break
                        t = n
                    return t
                for a in sorted((a for a in foes if stand[id(a)] in tiles), key=lambda a: (-out * far(stand[id(a)]), stand[id(a)])):
                    stand[id(a)] = swept(stand[id(a)], {me, *stand.values()} - {stand[id(a)]})
                if ride and me in tiles and (to := swept(me, {*stand.values()})) != me and self._lands(to, {*stand.values()}):
                    me = to
        # what it adds to the turn after this one, once whatever would trap you is left out of it
        left, damp, gone = step(self.marks, self.wet(), self.law)
        laid, now = self._fit(left, damp, me, self._seeds(seeds), {*stand.values()}), {id(a): (a.x, a.y) for a in foes}
        mine = [a for a in foes if self.hostile(self.player, a)]

        over = [(own or at, at), *((now[i], stand[i]) for i in now), ((self.player.x, self.player.y), me)]

        def felt(marks, stand, you, held, over=()):
            with self.as_if([(a, stand[id(a)]) for a in foes], you):
                shy, now = SHY.after(self, marks, damp, held, over)      # who has had enough of that colour will be standing somewhere else
                with self.as_if([(w["who"], w["to"]) for w in shy]):
                    return shy, sum(self.feels(a, now.get((a.x, a.y), (0,))[0], wait=1) for a in mine)
        had, less = felt(left, now, None, SHY.frozen(gone, now))
        shy, gain = felt(left if laid is None else laid, stand, me, froze | SHY.frozen(gone, stand), over)
        gain, had = gain - less, {(id(w["who"]), w["to"]) for w in had}
        return dict(shy=[w for w in shy if (id(w["who"]), w["to"]) not in had], lit=lit, seeds=seeds, stand=stand, me=me, froze=froze, gain=max(0, gain), moved=sum(stand[id(a)] != (a.x, a.y) for a in foes))

    def _lands(self, at, full) -> bool:
        """You are only ever carried where you come to no harm this turn, and can still walk out."""
        left, wet, gone = step(self.marks, self.wet(), self.law)
        return at not in self.system("structures").traps and not gone.get(at, (0,))[0] and survivable(at, forecast(left, wet, self.law), lambda c: self.level.walkable(*c) and c not in full)

    def _burst(self, c, at=None, ride=True):
        self._let_go(self.goes(at or c, self.loads[c], c, ride), c)

    def _let_go(self, would, *own):
        for c in (*own, *(c for c, _ in would["lit"][1:] if c != would["lit"][0][0])):
            self.system("structures").crystals.pop(c, None)
            self.system("decay").corpses.pop(c, None)
            self.level.bodies.pop(c, None)
        self._sow("body", *would["seeds"])
        for a in list(self.actors):                # waking one can bring more
            if (to := would["stand"].get(id(a), (a.x, a.y))) != (a.x, a.y):
                self.passes((a.x, a.y), to)
                a.x, a.y = to
                self._rouse(a)
            if id(a) in would["froze"]:
                a._staggered = max(1, getattr(a, "_staggered", 0))
        if would["me"] != (self.player.x, self.player.y):
            self.passes((self.player.x, self.player.y), would["me"])
            self.player.x, self.player.y = would["me"]
            self.phased = True                     # it carried you: that is not a dodge
        for c, e in would["lit"]:
            self.fx.append(dict(t="burst", at=list(c), what=e))
            if e == ACID:
                self.fumes.append([c, 2, self.cause])

    def _set_off(self, c):
        """Something struck this machine from outside: it goes off every way at once, a turn from now."""
        rig = self.rigs[c]
        rig[1] = COOL
        self._sow("rig", *((t, KIND[rig[0]], self.force()) for t in reach(rig[0], c, None, lambda t: self.level.walkable(*t))))

    def spread(self, c, element=None) -> list:
        """The tiles a body or a crystal reaches when it goes off there."""
        n = BLAST + (element == FIRE)
        return [t for i in range(-n, n + 1) for j in range(-n, n + 1)
                if abs(i) + abs(j) <= n and self.level.walkable(*(t := (c[0] + i, c[1] + j))) and (t == c or self._sees(c, t))]

    def flung(self, dx, dy) -> dict | None:
        """The best throw that way. A crystal you carry comes down where it does most, and with none in hand a piece of matter
        hits anything in sight: a creature, a body, a crystal or a machine."""
        me, best, held, ails = (self.player.x, self.player.y), None, self.held, BODY.has(self)
        if held is None and self.system("salvage").inventory(self).total() < 1:
            return None
        foes, loads = {(a.x, a.y): a for a in self.actors if self.hostile(self.player, a)}, self.loads
        if held is None:
            at = {*foes, *loads, *(c for c, r in self.rigs.items() if r[0] in KIND and not r[1])}
        else:
            at = {*foes, *((me[0] + dx * k, me[1] + dy * k) for k in range(1, THROW - 1))}
        for c in sorted(at, key=lambda c: (gap(c, me), c)):
            i, j = c[0] - me[0], c[1] - me[1]
            if not 0 < gap(c, me) <= THROW or octant(i, j) != (dx, dy):
                continue
            can = self._sees(me, c)
            for ill in ails:
                can = ill.aims(self, c, can)
            if not can:
                continue
            if held is not None:
                if not self.level.walkable(*c):
                    continue
                more = PIECES.adds(self)
                w = dict(self.goes(c, held, more=more), kind="held", at=c, foe=foes.get(c), what="crystal", element=held, more=more)
            elif c in foes:
                w = dict(kind="foe", at=c, foe=foes[c], gain=self.feels(foes[c], SCRAP))
            elif c in loads:
                w = dict(self.goes(c, loads[c], c), kind="load", at=c, what=self.lying(c), element=loads[c])
            else:
                n, tiles = self.force() + self._more(), reach(self.rigs[c][0], c, None, lambda t: self.level.walkable(*t))
                w = dict(kind="rig", at=c, what=self.rigs[c][0], gain=sum(self.feels(foes[t], n) for t in tiles if t in foes), wary=any(SHY.wary(foes[t]) for t in tiles if t in foes))
            # what undoes the mark you stand on, or carries you off it, comes before any harm it could do
            under = self.marks.get(me, ((0,) * 6,))[0]
            w["saves"] = any(under) and "seeds" in w and (w["me"] != me or any(t == me and pair(e) >= 0 and under[pair(e)] for t, e, _ in w["seeds"]))
            if best is None or (w["saves"], w["gain"], bool(w.get("shy"))) > (best["saves"], best["gain"], bool(best.get("shy"))):
                best = w
        return best

    def toss(self, dx, dy):
        if not self.dark_rules:
            return super().toss(dx, dy)
        hit = self.flung(dx, dy)
        if hit is None:
            self.log("There is no room to throw it." if self.held is not None else
                     "Nothing that way to throw at." if self.system("salvage").inventory(self).total() else "You have no matter to throw.")
            return False
        self.fx.append(dict(t="throw", at=[self.player.x, self.player.y], to=list(hit["at"])))
        self.deed = "lay" if self.held is None else "hurl"
        if hit["kind"] == "held":
            self.held = None
            PIECES.thrown(self)
            self.passes(hit["at"], hit["at"])
            self._let_go(hit)
            return True
        _spend_matter(self.system("salvage").inventory(self), 1)
        if hit["kind"] == "foe":
            foe = hit["foe"]
            self.fx.append(dict(t="hit", a=tag(self.player), b=tag(foe), at=[foe.x, foe.y], n=hit["gain"]))
            self._rouse(foe)
            self._ping(foe, SCRAP)
        elif hit["kind"] == "load":
            self._burst(hit["at"])
        else:
            self._set_off(hit["at"])
        return True

    def take(self) -> bool:
        """Pick up the crystal you are standing on."""
        if not self.dark_rules or not self.lift((self.player.x, self.player.y)):
            return False
        self.deed = "take"
        super().wait(allow_heal=False)
        return True

    def lift(self, c) -> bool:
        """The crystal on this tile is in your hand. You carry one: what you had is left in its place."""
        shards = self.system("structures").crystals
        if c not in shards or c in self.system("sacrifice").shrines:
            return False
        had, self.held = self.held, FIRE if BODY.ails(self, "smoulder") else self.loads[c]
        if had is not None and PIECES.stows(self, had):
            had = None
        if had is None:
            del shards[c]
        self.level.bodies.pop(c, None)
        if had is not None:
            self.level.bodies[c] = had
        self.log(f"You pick up a crystal of {ELEMENTS[self.held]}.")
        return True

    def heft(self, dx, dy) -> dict | None:
        """What a shove that way would do. Whatever is beside you goes, and what stops it decides the rest:
        a wall knocks the wind out of a creature, another creature is hurt with it, a machine goes off over it,
        and a body bursts on whoever it slides into."""
        p, c = self.player, (self.player.x + dx, self.player.y + dy)
        foe, now = self.actor_at(*c), (self.ahead() or [{}])[0]
        if foe is None:
            if c not in self.loads:
                return self.hauled(dx, dy)
            to, hit, way = c, None, (dx, dy)
            for _ in range(SLIDE):
                n, way = FOLDS.past(self, to, way) or ((to[0] + way[0], to[1] + way[1]), way)
                if (hit := self.actor_at(*n)) or not self.level.walkable(*n) or n in self.loads or n in self._gates or n in self.steps:
                    break
                to = n
            on = hit is not None and self.hostile(p, hit)
            if not on and to == c:
                return None
            to, e = (hit.x, hit.y) if on else to, self.loads[c]
            return dict(self.goes(to, e, c) if on else dict(gain=0), kind="body", at=c, to=to, foe=hit if on else None, element=e, by=FOLDS.by(self, c, (dx, dy), to))
        if not self.hostile(p, foe) or getattr(foe, "braced", False):      # some have learned to stand
            return None
        due = lambda t: now.get(t, (0,))[0]
        if to := self.thrown(foe, dx, dy):
            spikes = 4 * (self.system("structures").traps.get(to) == "spike")
            with self.as_if([(foe, to)]):
                there = self.feels(foe, due(to) + spikes)
            return dict(kind="along", foe=foe, to=to, by=FOLDS.by(self, c, (dx, dy), to), spikes=spikes, hurt=due(to) + spikes, felt=there, gain=there - self.feels(foe, due(c)))
        n = (c[0] + dx, c[1] + dy)
        if n in self.rigs and not self.rigs[n][1] and (w := self.tipped(n, (-dx, -dy))) and w["way"] and not w["me"]:
            base = sum(self.feels(a, due((a.x, a.y))) for a in self.actors if a.allegiance == "monster")
            if w["hurt"] > base:
                return dict(kind="rig", foe=foe, at=n, what=self.rigs[n][0], gain=w["hurt"] - base)
        other = self.actor_at(*n)
        if other is None and n in self.loads and not self.level.walkable(*n):      # a post with something on it: web/toys/vault.py
            return dict(self.goes(n, self.loads[n], n), kind="body", at=n, to=n, foe=foe, element=self.loads[n], by=None, post=True)
        if other is not None and self.hostile(p, other):
            return dict(kind="pair", foe=foe, other=other, gain=self.feels(foe, self.might()) + self.feels(other, self.might()))
        return dict(kind="wall", foe=foe, gain=self.feels(foe, max(1, self.might() // 2)), winds=not getattr(foe, "slammed", False))

    def hauled(self, dx, dy) -> dict | None:
        """What stepping that way would do if whatever is right behind you came along, into the square you leave. A creature that
        was pulled digs in: not again until its next attack is over. Nothing follows you onto lit ground."""
        p, me = self.player, (self.player.x, self.player.y)
        c, to = (me[0] - dx, me[1] - dy), (me[0] + dx, me[1] + dy)
        if not self.level.walkable(*to) or self.actor_at(*to) or to in self.steps or to in self._gates or me in self.steps or me in self._gates:
            return None
        foe, ahead = self.actor_at(*c), self.ahead()
        now = ahead[0] if ahead else {}
        due = lambda t: now.get(t, (0,))[0]
        if foe is None:
            if c not in self.loads or me in self.loads or to in self.loads:
                return None
            full, more = {(a.x, a.y) for a in self.actors}, dict(at=c, element=self.loads[c], gain=0)
        else:
            if not self.hostile(p, foe) or foe.is_boss or getattr(foe, "kind", "") == "warden" or getattr(foe, "dug", 0) or getattr(foe, "braced", False) or me in self._town_tiles:
                return None
            full = {(a.x, a.y) for a in self.actors if a is not foe} | {me}
            more = dict(hurt=due(me))
        with self.as_if([(foe, me)] if foe else []):
            to = self.glide(to, (dx, dy))          # over ice you go on, and how far depends on where it has got to
        if foe:
            with self.as_if([(foe, me)], to):
                there = self.feels(foe, due(me))
            more.update(felt=there, gain=there - self.feels(foe, due(c)))
        if ahead and not survivable(to, ahead[1:], lambda t: self.level.walkable(*t) and t not in full):
            return None
        return dict(kind="pull", foe=foe, to=me, me=self.felt(due(to), "arms"), **more)

    def _haul(self, would, dx, dy):
        """You step, and it comes. That is no clean dodge, so it earns no spark."""
        foe, (x, y) = would["foe"], would["to"]
        self.fx.append(dict(t="pull", b=tag(foe) if foe else 0, at=[x - dx, y - dy], to=[x, y], way=[dx, dy]))
        if foe:
            foe.x, foe.y, foe.dug = x, y, 1 + bool(foe.wind)
            self.log(f"You pull {foe.name} along.")
        else:
            self._slide(would["at"], (x, y))
        self.hauling = True
        self.try_move(dx, dy)
        self.hauling = False

    def _slide(self, c, to):
        """What lies there comes to rest somewhere else, as loaded as it was."""
        for lying in (self.system("structures").crystals, self.system("decay").corpses, getattr(self.level, "bodies", {}), getattr(self, "fell", {})):
            if c in lying:
                lying[to] = lying.pop(c)
        self.passes(c, to)

    def passes(self, c, to):
        """Something has gone over the floor from here to there, or come down where it is: whatever feels a weight is told."""
        for toy in TOYS:
            toy.passed(self, c, to)

    def tipped(self, c, way, kick=0) -> dict | None:
        """What working this machine would do: the marks it leaves, and where everyone ends up. Kicked, what it holds goes at least so many tiles that way, and none of it the other."""
        kind, me = self.rigs[c][0], (self.player.x, self.player.y)
        free = lambda t: self.level.walkable(*t)
        marks, stand = dict(self.marks), {id(a): (a.x, a.y) for a in self.actors}
        if kind == "press":
            marks = printed(marks, c, way, free) if way else marks
        elif kind == "bellows":
            if way:
                marks = moved(marks, lambda t: blown(t, c, way, free))
                full = {me, *stand.values()}
                for a in sorted(self.actors, key=lambda a: -(a.x * way[0] + a.y * way[1])):    # the furthest along goes first
                    if a.allegiance == "monster":
                        full.discard((a.x, a.y))
                        stand[id(a)] = blown((a.x, a.y), c, way, lambda t: free(t) and t not in full)
                        full.add(stand[id(a)])
        else:
            tiles = reach(kind, c, way, free)
            if kick:                               # and nothing of it goes your way
                tiles = [t for t in tiles if (t[0] - c[0]) * way[0] + (t[1] - c[1]) * way[1] > 0]
            for n in range(1, kick + 1):
                if not free(t := (c[0] + way[0] * n, c[1] + way[1] * n)):
                    break
                tiles += [t] * (t not in tiles)
            for t in tiles:
                if t != me:
                    add(marks, t, KIND[kind], self.force(), 1)
        if marks == self.marks and all(stand[id(a)] == (a.x, a.y) for a in self.actors):
            return None
        burns = lambda marks: sum(gone.get(me, (0,))[0] for gone in forecast(marks, self.wet(), self.law))
        if burns(marks) > burns(self.marks):       # whoever sets one off is not hurt by it: what would reach you is left out
            marks = self._fit(self.marks, self.wet(), me, lambda new, all=marks: (new.clear(), new.update(all)), set(stand.values())) or marks
        ahead, foes = forecast(marks, self.wet(), self.law), [a for a in self.actors if a.allegiance == "monster"]
        now, full = ahead[0] if ahead else {}, set(stand.values())
        with self.as_if([(a, stand[id(a)]) for a in foes]):
            hurt = sum(self.feels(a, now.get((a.x, a.y), (0,))[0]) for a in foes)
        return dict(put=marks, stand=stand, ahead=ahead, at=me, hurt=hurt,
                    me=now.get(me, (0,))[0], way=survivable(me, ahead[1:], lambda t: free(t) and t not in full))

    def work(self, c, way, kick=0) -> bool:
        """Work a machine by walking into it. It takes the turn, and what it lays goes off with everything else."""
        self._arrive()
        kind, cool = self.rigs[c]
        would = None if cool else self.tipped(c, way, kick)
        if would is None:
            self.log(f"The {kind} needs {cool} more turn{'' if cool == 1 else 's'}." if cool else f"The {kind} has nothing to work on.")
            return False
        self.marks = would["put"]
        for a in list(self.actors):                # waking one can bring more
            if (a.x, a.y) != would["stand"].get(id(a), (a.x, a.y)):
                self.passes((a.x, a.y), would["stand"][id(a)])
                a.x, a.y = would["stand"][id(a)]
                self._rouse(a)
        self.rigs[c][1] = COOL + 1
        self.phased, self.deed, self.deed_rig = True, self.deed or "arms", True      # a machine moved the ground: that is not a dodge
        self.fx.append(dict(t="rig", what=kind, at=list(c), way=list(way)))
        super().wait(allow_heal=False)
        return True

    def flight(self, c, way, n, sent=False) -> dict:
        """Where whatever is on this square ends up if it is sent `n` squares that way, and what stops it. Not a list of kinds: a creature,
        a body and a crystal all go, and a wall, somebody, a machine or something loaded is what they meet. Nothing is changed by asking.
        Whatever is `sent`, and does not go on its own feet, goes through a fold as well."""
        slick, shut = ({t for toy in TOYS for t in f(toy)} for f in (lambda toy: toy.slick(self), lambda toy: toy.solid(self)))
        at, me, far, who = c, (self.player.x, self.player.y), 0, self.actor_at(*c)
        while far < n or at in slick and far:      # on ice it goes on until something stops it
            t = self.lap((at[0] + way[0], at[1] + way[1]))
            if sent and (past := FOLDS.past(self, at, way, who)):
                t, way = past
            if t == me and who is not None and self.hostile(self.player, who) and self.firm():      # as good as a wall
                return dict(to=at, far=far, stop="wall", at=t)
            if t == me or t in self.steps or t in self._gates:
                break
            if (other := self.actor_at(*t)) is not None and other is not who:
                return dict(to=at, far=far, stop="who", at=t, other=other)
            if t in self.rigs:
                return dict(to=at, far=far, stop="rig", at=t)
            if not self.level.walkable(*t) or t in shut:
                return dict(to=at, far=far, stop="wall", at=t)
            if t in self.loads:
                return dict(to=at, far=far, stop="load", at=t)
            at, far = t, far + 1
        return dict(to=at, far=far, stop="", at=at)

    def runs(self, foe) -> int:
        """How far a blow would send this one: as many squares as you have taken steps in a row, from two on, whichever way they went.
        (Only straight ones: that came about in one fight of eight, look/mech/run_vary.py.)"""
        still = foe.is_boss or getattr(foe, "kind", "") == "warden" or getattr(foe, "braced", False)
        return 0 if still else max(PIECES.sends(self), min(self.run, FLY) if self.run > 1 else 0)

    def paced(self, way=None) -> int:
        """The run you will have behind you after a step this way."""
        n = 1
        for i in BODY.has(self):
            n = i.stride(self, way, n)
        return self.run + n

    def firm(self) -> bool:
        """You have not moved this turn, and nothing else can move you."""
        return self.at in (None, (self.player.x, self.player.y)) and any(i.firm(self) for i in BODY.has(self))

    def stops(self, a, say) -> bool:
        """This one has tried to move you, and could not: it stands open. That was its turn."""
        a.open = max(a.open, SHORT)
        self.fx.append(dict(t="body", what="firm", at=[self.player.x, self.player.y], b=tag(a), say=say))
        self.log(say)
        return True

    def flies(self, foe) -> dict | None:
        """What the run behind your next blow would add to it: `flight`, and the harm where it ends."""
        if not (n := self.runs(foe)) or not (d := self.takes(foe, self.might(), "blow")):      # a blow that is not felt moves nothing
            return None
        w = self.flight((foe.x, foe.y), octant(*self.off((self.player.x, self.player.y), (foe.x, foe.y))), n, True)
        w["by"] = FOLDS.by(self, (foe.x, foe.y), octant(*self.off((self.player.x, self.player.y), (foe.x, foe.y))), w["to"])
        now = (self.ahead() or [{}])[0].get(w["to"], (0,))[0]
        return dict(w, n=n, body=d >= foe.hp, due=now, hurt=self._crash(w["stop"]))

    def _crash(self, stop) -> int:
        return {"who": self.might(), "wall": max(1, self.might() // 2)}.get(stop, 0)

    def _send(self, c, way, n):
        """And off it goes: whoever stands there, or else what is left of it."""
        w, who, ok = self.flight(c, way, n, True), self.actor_at(*c), self.fair()
        if who is None and c not in self.loads:
            return
        if who is not None:
            who.x, who.y = w["to"]
            if ok and not self.fair():             # it would shut you in
                who.x, who.y = c
                return
        self.passes(c, w["to"])
        self.fx.append(dict(t="fly", b=tag(who) if who else 0, at=[*c], to=[*w["to"]], into=[*w["at"]], stop=w["stop"], by=FOLDS.by(self, c, way, w["to"])))
        if who is None:
            if w["stop"] in ("who", "load"):       # what is loaded goes off on whatever it meets
                self._burst(c, w["at"], ride=False)
            elif w["far"]:
                self._slide(c, w["to"])
        elif w["stop"] == "wall" and not getattr(who, "slammed", False):
            who._staggered, who.slammed = 1, True
        if w["stop"] == "rig" and not self.rigs[w["at"]][1]:
            self._set_off(w["at"])
        elif w["stop"] == "load" and who is not None and w["at"] in self.loads:
            self._burst(w["at"], ride=False)
        hurt = self._crash(w["stop"])
        for a in [who, w.get("other")] if hurt and who is not None else ():
            if a is not None and a in self.actors:
                self.fx.append(dict(t="hit", a=0, b=tag(a), at=[a.x, a.y], n=self.feels(a, hurt)))
                self._rouse(a) if a.allegiance == "monster" else None
                self._ping(a, hurt)
        if who is not None and who in self.actors and (by := FOLDS.by(self, c, way, w["to"])):
            FOLDS.puts(self, who, by)

    def thrown(self, foe, dx, dy):
        """Where a shove would leave this creature: one tile along, or two in the wastes. None if it cannot move."""
        c, me = (foe.x, foe.y), (self.player.x, self.player.y)
        slick, left = {t for toy in TOYS for t in toy.slick(self)}, 2 if self.country(c) == "wastes" else 1
        while left or c in slick:                  # on ice it goes on until something stops it
            n, (dx, dy) = FOLDS.past(self, c, (dx, dy), foe) or ((c[0] + dx, c[1] + dy), (dx, dy))
            left = max(0, left - 1)
            if not self.level.walkable(*n) or n == me or self.actor_at(*n) is not None:
                break
            c = n
        return c if c != (foe.x, foe.y) else None

    def shove(self, dx, dy):
        if not self.dark_rules:
            return super().shove(dx, dy)
        would = self.heft(dx, dy)
        if would is None:
            return self.log("Nothing to shove there.")
        kind, foe, p = would["kind"], would["foe"], self.player
        self.deed = "take"
        if kind == "pull":
            return self._haul(would, dx, dy)
        if kind == "rig":
            self._rouse(foe)
            return self.work(would["at"], (-dx, -dy))
        self.fx.append(dict(t="shove", what=kind, at=[p.x + dx, p.y + dy], way=[dx, dy], to=list(would.get("to") or (p.x + dx, p.y + dy)), by=would.get("by")))
        if kind == "body":
            c, to = would["at"], would["to"]
            if foe is not None:
                self.log(f"You shove {foe.name} against the post." if would.get("post") else f"You shove what is left of it into {foe.name}.")
                self.passes(c, to)
                self._burst(c, to)
            else:
                self._slide(c, to)
        elif kind == "along":
            self.passes((foe.x, foe.y), would["to"])
            foe.x, foe.y = would["to"]
            self.log(f"You shove {foe.name}.")
            if would["by"]:
                FOLDS.puts(self, foe, would["by"])
        else:
            n = self.might() if kind == "pair" else max(1, self.might() // 2)
            if kind == "wall" and would["winds"]:
                foe._staggered, foe.slammed = 1, True
            self.log(f"You shove {foe.name} into {would['other'].name if kind == 'pair' else 'the wall'}.")
            for a in (foe, *([would["other"]] if kind == "pair" else [])):
                self.fx.append(dict(t="hit", a=tag(p), b=tag(a), at=[a.x, a.y], n=self.feels(a, n)))
                self._rouse(a)
                self._ping(a, n)
        super().wait(allow_heal=False)
        return None

    def _room(self, note):
        i = getattr(self.level, "room_of", {}).get(note)
        return self._places[i][0].cells if i is not None and i < len(self._places) else ()

    def _settle(self, note):
        self.lit.add(note)
        if self._on_surface():
            room = set(self._room(note))
            self._town_tiles |= room
            self._sweep(room)

    crossed = False                                # you came through a door or a fold with your last step
    still = None                                   # while the page is being told how things stand nothing moves, so nobody has to walk the whole ground twice: see `Session.state`

    def _reach(self, start) -> dict:
        if self.still is None:
            return self._walked(start)
        if tuple(start) not in self.still:
            self.still[tuple(start)] = self._walked(start)
        return dict(self.still[tuple(start)])

    def _walked(self, start) -> dict:
        far, q, no, free = {tuple(start): 0}, deque([tuple(start)]), set(), self.level.walkable
        while q:
            x, y = q.popleft()
            for dx, dy in ORTH:
                n = (x + dx, y + dy)
                if n in far or n in no:
                    continue
                if not free(*n):
                    no.add(n)                      # a wall is asked about once, not from every side
                else:
                    far[n] = far[x, y] + 1
                    if n in self.steps:            # nobody stops on a threshold
                        n = self.steps[n]
                        if n in far:
                            continue
                        far[n] = far[x, y] + 1
                    q.append(n)
        return far

    @property
    def loop(self):
        """(wide, high) if this world has no edge and you come round again, else None."""
        return getattr(self.level, "loop", None)

    def lap(self, c) -> tuple:
        return lap(c, self.loop)

    def off(self, a, b) -> tuple:
        """How far, and which way, from one tile to another: the short way round, if there is one."""
        return tuple(d if not self.loop else (d + n // 2) % n - n // 2 for d, n in zip((b[0] - a[0], b[1] - a[1]), self.loop or (0, 0)))

    def actor_at(self, x, y):
        return super().actor_at(*self.lap((x, y)))

    def _come_round(self):
        """Nobody stays on the rim of a plain. It is the same place as the far side, and that is where they are."""
        if not self.loop:
            return
        p = self.player
        p.x, p.y = self.lap((p.x, p.y))
        for a in self.actors:
            if (a.x, a.y) in self.steps or (a.x, a.y) == (p.x, p.y):
                x, y = self.lap((a.x, a.y))
                a.x, a.y = next((c for i, j in ((0, 0), *CLOCK) for c in [self.lap((x + i, y + j))] if self.level.walkable(*c)
                                 and c != (p.x, p.y) and self.actor_at(*c) in (None, a)), (x, y))

    def _keep_up(self, a) -> bool:
        """Whoever walks with you, when the short way to you is across the seam."""
        me = (self.player.x, self.player.y)
        far = lambda c: (max(map(abs, self.off(c, me))), sum(map(abs, self.off(c, me))))
        if not self.loop or far((a.x, a.y))[0] == gap((a.x, a.y), me):
            return False
        a.x, a.y = min((c for i, j in ((0, 0), *CLOCK) for c in [self.lap((a.x + i, a.y + j))] if c == (a.x, a.y) or c != me
                        and self.level.walkable(*c) and self.actor_at(*c) is None and c not in self.marks), key=far)
        return True

    @property
    def steps(self) -> dict:
        """The doors of houses, and the rim of a plain: {threshold: where crossing it puts you}."""
        return getattr(self.level, "steps", {})

    @property
    def sills(self) -> dict:
        """Of those, the ones that are not a fold in a wall (web/toys/folds.py): the way in that everybody knows."""
        folds = getattr(self.level, "toys", {}).get("folds", ())
        return {p: to for p, to in self.steps.items() if p not in folds}

    def route(self, goal, avoid=()):
        """The first step of the shortest walk to `goal`, through houses' doors if need be; None if there is none.
        It keeps off whatever would carry you away, unless there is no other way."""
        wards = [c for c, v in self.system("caches").caches.items() if v["peril"]]
        return self._way(goal, {*avoid, *wards, *(c for t in TOYS for c in t.skirt(self))}) or self._way(goal, avoid)

    def _way(self, goal, avoid):
        me = (self.player.x, self.player.y)
        if goal == me:
            return 0, 0
        first, q = {me: None}, deque([me])
        yours = self.level.__dict__.get("yours", ())        # bars only your own weight holds down: no way through unless you step straight onto them
        while q:
            c = q.popleft()
            for d in ORTH:
                n = (c[0] + d[0], c[1] + d[1])
                to = self.steps.get(n, n)
                if n in first or not self.level.walkable(*n) or n in yours and c != me or (n in avoid or to in avoid) and goal not in (n, to):
                    continue
                first[n] = first[c] or d
                if goal in (n, to):
                    return first[n]
                if to not in first or to == n:
                    first[to] = first[n]
                    q.append(to)
        return None

    @property
    def indoors(self) -> bool:
        return self.player.y >= getattr(self.level, "below", 1 << 30)

    def _cross(self, to):
        """Through a door. It shuts on whatever was going on: the marks go out, and whoever is after you comes too, as far behind you as it was."""
        p, after, turned = self.player, self._after(), [b for b in self.behind if not getattr(b[0], "abroad", False)]
        near = sorted(self._reach(to).items(), key=lambda c: (c[1], c[0]))
        side = to[1] >= self.level.below
        p.x, p.y = next(c for c, n in near if gap(c, to) <= n and (c[1] >= self.level.below) == side and c not in self.steps and c not in self.ways and (c == (p.x, p.y) or self.actor_at(*c) is None))
        self.crossed = True                        # whoever walks with you is through it as well a turn later
        self.marks.clear()
        self.sown.clear()
        self.fumes.clear()
        self.run = 0
        for a in [a for a in self.actors if getattr(a, "awake", False)]:
            BED.stays_out(self, a, to) or FOLDS.stays(self, a, to, after) or self._rest(a)
        self._turn_back(turned)
        self._comes(after)
        self.show("door", inside=self.indoors)
        self._arrive()
        self.at = (p.x, p.y)                       # it is here that your next turn begins

    def _arm(self, a, danger, boss=False):
        a.danger = danger = min(danger, len(LIFE) - 1)
        a.hp = a.max_hp = LIFE[danger] * (2 if boss else 1)
        a.atk, a.defense, a.speed, a.body = BLOW[danger], 0, 1.0, None
        a.shape = OWN.get(self.creature_look(a)[0], "jab")
        a.awake, a.wind, a.open, a.commit = False, None, 0, 0
        seed = zlib.crc32(str(a.source).encode())
        home = self.lands.get(self.land, {}).get("element")
        first = HOME.get(home, seed % 6)
        rest = [e for e in range(6) if e != first]
        second = rest[seed // 6 % 5]
        beats = 1 if danger < 2 else 3 if boss or danger > 4 else 2
        kinds = [first, second, next(e for e in rest if e != second)]
        if boss:                                   # fire and acid would set a whole room off at once: they come second
            kinds.sort(key=lambda e: e in (FIRE, ACID))
            a.wide = sorted(WIDE, key=lambda w: zlib.crc32(f"{a.source}{w}".encode()))[:3]
        then = ("wall", "sweep") if seed // 30 % 2 else ("lance", "wall")
        a.score, a.kinds = [*zip((a.shape, *then), kinds)][:beats], kinds
        a.quality, a.name = 0, re.sub(r"\b(Uncommon|Rare|Epic|Legendary) ", "", a.name)
        a._special_actions = []
        a.kind, a.home = self.creature_look(a)[0], kinds[0] if danger >= SETTLED else None
        if t := self.trade(a):
            t.arm(self, a)
        for toy in TOYS:
            toy.arms(self, a)

    def apply_upheaval(self, a, src: str) -> str:
        """Its note has grown or shrunk since the last time (web/grown.py). Here that is no number: web/toys/pieces.py says what it comes to."""
        a.grew = "Ascendant" if src in self.up.ascended else "Fading" if src in self.up.waned else ""
        return {"Ascendant": "empowered", "Fading": "diminished"}.get(a.grew, "untouched")

    def trade(self, a):
        """What this one is known for, if its kind is known for anything. A warden and a loose line go by other rules."""
        return None if a.is_boss or getattr(a, "small", False) or getattr(a, "undone", False) else TRADES.get(getattr(a, "kind", ""))

    def takes(self, a, n, how="blast", wait=0) -> int:
        """How much of a wound this one would feel: in what is left of this turn, or `wait` turns after it."""
        n = homely(a, n) if how == "blast" else n
        n = min(n, a.max_hp // CAP) if a.allegiance == "companion" else n      # yours bears no more at once than you do
        n = t.takes(self, a, n, how, wait) if (t := self.trade(a)) and n > 0 else n
        for toy in FELT:
            n = toy.felt(self, a, n, how, wait)
        return n

    def feels(self, a, n, how="blast", wait=0) -> int:
        """The same, and never more than the life it has: what every promise on the page counts with."""
        return min(a.hp, self.takes(a, n, how, wait))

    @contextmanager
    def as_if(self, stand, me=None):
        """Ask while they, [(creature, tile)], and you stand somewhere else: what some of them feel depends on where they are."""
        p = self.player
        was = [(a, (a.x, a.y)) for a in (*(a for a, _ in stand), p)]
        for a, (x, y) in (*stand, (p, me or (p.x, p.y))):
            a.x, a.y = x, y
        try:
            yield
        finally:
            for a, (x, y) in was:
                a.x, a.y = x, y

    def _guard(self, lord, n):
        """Higher rooms do not hold alone: loose lines of the notes this one links to."""
        links = self.m["graph"]["nodes"].get(lord.source, {}).get("neighbors") or [lord.source]
        spots = [c for c in sorted(self._reach((lord.x, lord.y)), key=lambda c: (gap(c, (lord.x, lord.y)), c))[1:40]
                 if self.actor_at(*c) is None and c != (self.player.x, self.player.y) and c not in self._town_tiles]
        for i, (x, y) in enumerate(spots[1:n * 2:2]):
            a = Actor(x=x, y=y, glyph="w", name="a loose line", hp=1, max_hp=1, atk=1,
                      source=links[i % len(links)], faction=lord.faction)
            self._arm(a, 1)
            a.hp = a.max_hp = 4
            a.atk, a.shape, a.awake, a.lord, a.small = max(2, lord.atk // 2), "jab", True, lord, True
            a.score = [("jab", a.score[0][1])]
            a._home = lord._home
            self.actors.append(a)
            if not self.fair():
                self.actors.remove(a)

    # ================================================================ how they fight
    def _drawn(self, a, shape) -> dict:
        """The tiles this figure would mark from here and how late each is, or nothing if it cannot reach you."""
        foe, me = (a.x, a.y), self.prey(a)
        if shape in WIDE:
            room, edge = {foe}, [foe]
            while edge:
                edge = [n for c in edge for n in ((c[0] + i, c[1] + j) for i, j in ORTH)
                        if n not in room and gap(n, foe) <= ROOM and self.level.walkable(*n) and not room.add(n)]
            return WIDE[shape](foe, room - {foe}, a.beat) if me in room else {}
        if gap(foe, me) > REACH or not self._sees(foe, me):
            return {}
        out = SMALL[shape](foe, me, self.trail)
        return {c: n for c, n in out.items() if c != foe and self.level.walkable(*c) and not (self.loop and c in self.steps)
                and (self._sees(foe, c) or self._sees(me, c))} if me in out else {}

    def prey(self, a) -> tuple:
        """The tile this one is after: yours, unless something else has its eye."""
        return next((c for t in sorted(TOYS, key=lambda t: t.name != "hunters") if (c := t.aims(self, a))), (self.player.x, self.player.y))      # whom it hates comes first

    def cap(self) -> int:
        """The most that one wound takes. It goes by what you would have unhurt: being hurt is no shelter."""
        return max(1, BODY.of(self)["whole"] // CAP)

    def felt(self, n, part="torso") -> int:
        """And what of it reaches you, past the powers that stand in the way. On your torso, if you stand still for it."""
        return max(1, n - self.boons["mech"]) if n and (n := self.born(n, part)) and not self.standins else 0

    def born(self, n, part="torso") -> int:
        """How much of a wound of `n` on this part you would feel."""
        what = getattr(n, "mask", 0)
        n = min(n, self.cap())
        for t in TOYS:
            n = t.bears(self, n)
        n = PIECES.keeps(self, lined(self, n, what, part), part)
        for i in BODY.has(self) if n else ():
            n = i.feels(self, n, what)
        return n

    sense, bed = SENSE, BED

    def knows(self, a) -> bool:
        """Does it know where you are, and not only where it thinks?"""
        return SENSE.knows(self, a)

    def _look(self):
        """What you can see from here. No creature sees you from anywhere else, but for what an injury keeps from you."""
        know = self.system("knowledge")
        self._open = know._whole(self, self.player.x, self.player.y, know._sight(self)) if BODY.has(self) else None
        self._eyes = know._visible(self, self.player.x, self.player.y, know._sight(self))

    def _sees(self, a, b) -> bool:
        """Nothing solid stands between two tiles."""
        n = gap(a, b)
        return all(self.level.walkable(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n))
                   for i in range(1, n))

    def wet(self) -> set:
        if self.damp is not None:                  # looking a turn ahead
            return self.damp
        ice = getattr(self.level, "ice", {})
        wet = {c for c, v in self.system("reactions").props.items() if "wet" in v} | getattr(self.level, "pools", set())
        return Floor(wet - ice.keys(), ice, getattr(self.level, "grass", frozenset()))

    def glide(self, c, way, who=None) -> tuple:
        """Where somebody who comes onto this tile, going that way, ends up: over ice they go on until it ends or something stops
        them. You are only carried where you come to no harm. Nobody asks the others."""
        end, full = c, {(a.x, a.y) for a in self.actors if a is not who} | {(self.player.x, self.player.y)}
        for _ in (ice := getattr(self.level, "ice", {})) if c not in full else ():
            n = self.lap((c[0] + way[0], c[1] + way[1]))
            if c not in ice or not self.level.walkable(*n) or n in full or n in self.steps or n in self._gates or who and n in self._town_tiles:
                break
            c = n
            if who or self.haven(c):
                end = c
        return end

    def ahead(self) -> list:
        """What the marked ground will do on each coming turn."""
        return forecast(self.marks, self.wet(), self.law) if self.marks else []

    def _sweep(self, tiles):
        """Take the marks off these tiles, and any other that would now do something else than it said it would:
        light beside acid shows nothing, and must not go off because the acid is gone."""
        said = (self.ahead() or [{}])[0]
        while tiles:
            self.marks = {c: m for c, m in self.marks.items() if c not in tiles}
            tiles = {c for c, gone in (self.ahead() or [{}])[0].items() if c in self.marks and gone[0] != said.get(c, (0,))[0]}

    def threat(self) -> set:
        """Where not to be standing when this turn ends."""
        return {c for c, gone in (self.ahead() or [{}])[0].items() if gone[0]}

    def fair(self, marks=None, ways=ORTH) -> bool:
        """Is there still a way for you to walk through all of it untouched? Straight steps are enough, unless told."""
        marks, p = self.marks if marks is None else marks, self.player
        if not marks:
            return True
        full = {(a.x, a.y) for a in self.actors}
        return survivable((p.x, p.y), forecast(marks, self.wet(), self.law),
                          lambda c: self.level.walkable(*c) and c not in full, ways)

    def outs(self, marks=None, most=99) -> list:
        """What gets you through when no walk does: everything you could do from this very tile that leaves you untouched
        this turn and with a walk through the rest, and every step that takes you where such a thing lies to hand.
        Each is [what, which ability, which way]."""
        p, was, wet, out = self.player, self.marks, self.wet(), []
        me = home = p.x, p.y
        stand = {(a.x, a.y) for a in self.actors}
        self.marks = was if marks is None else marks

        def clear(full=stand, burst=None):
            """Untouched this turn, and able to walk through what is left, with this laid on it."""
            left, damp, gone = step(self.marks, wet, self.law)
            at, full = (burst["me"], {*burst["stand"].values()}) if burst else (me, full)
            if gone.get(at, (0,))[0]:
                return False
            left = self._fit(left, damp, at, self._seeds(burst["seeds"]), full) if burst else left
            return left is not None and survivable(at, forecast(left, damp, self.law), lambda c: self.level.walkable(*c) and c not in full)

        vault = next(t for t in TOYS if t.name == "vault")

        def lying():                               # what costs no spark
            for way in vault.ways(self):
                yield ["vault", "", way]
            for i, j in CLOCK:
                w = self.heft(i, j)
                if w and w["kind"] == "along" and clear(full=stand - {(w["foe"].x, w["foe"].y)} | {w["to"]}):
                    yield ["shove", "", (i, j)]
                elif w and w["kind"] == "body" and w["foe"] and clear(burst=w):
                    yield ["shove", "", (i, j)]
                c = (me[0] + i, me[1] + j)
                if c in self.rigs and not self.rigs[c][1] and (w := self.tipped(c, (i, j))) and w["way"] and not w["me"]:
                    yield ["move", "", (i, j)]
                w = self.flung(i, j)
                if w and "seeds" in w and clear(burst=w):
                    yield ["toss", "", (i, j)]

        def tries():
            nonlocal me, wet
            yield from lying()
            left, damp, gone = step(self.marks, wet, self.law)
            full, dry, then = {*stand}, wet, self.marks
            for i, j in ORTH:                      # a step first, and then something
                n = (home[0] + i, home[1] + j)
                if self.level.walkable(*n) and n not in full and n not in self.steps and n not in self._gates and not gone.get(n, (0,))[0]:
                    self.marks, self.damp, wet, me = left, damp, damp, n
                    p.x, p.y = n
                    found = next(lying(), None)
                    self.marks, self.damp, wet, me = then, None, dry, home
                    p.x, p.y = home
                    if found:
                        yield ["step", found[0], (i, j)]
            for name, (_, need, _) in ARTS.items():
                if self.sparks > 0 and self.relit >= need:
                    for way in CLOCK if name in ("Phase", "Recall") else (None,):
                        if (w := self.foresee(name, way)) and w["way"] and not w["me"]:
                            yield ["art", name, way]
        try:
            for it in tries():
                out.append(it)
                if len(out) >= most:
                    break
        finally:
            self.marks, self.damp = was, None
            p.x, p.y = home
        return out

    def knotted(self) -> bool:
        """You cannot walk out of this one, and something else here gets you out."""
        return bool(self.marks) and not self.fair() and bool(self.outs(most=1))

    def _arrive(self):
        if self.ground is not self.level:          # marks do not follow you down a stair
            self.ground, self.marks, self.steam, self.signed, self.last = self.level, {}, {}, {}, {}
            self.yours, self.strays, self.lain = set(), set(), {}
            self.sown, self.loops, self.fumes = [], 0, []
            self.trail.clear()
            self._come_round()

    def _tick(self):
        """The ground moves on one turn, and whatever is due goes off."""
        self._arrive()
        self.steam = {c: n - 1 for c, n in self.steam.items() if n > 1}
        self.went, self.strays = {}, set()
        if not self.marks:                         # nothing is anybody's any more, or whoever laid the last of it would stand open for ever
            self.signed = {}
            if not getattr(self.level, "ice", None):
                return
        p, was = self.player, self.wet()
        due = self.shown and self.shown[0]
        before = borne(self.marks, self.law)
        self._follow()
        self.marks, now, gone = step(self.marks, was, self.law)
        fire = self.system("reactions")
        for c in now - was:
            fire.add_prop(*c, "wet")
        for c in was - now:
            fire.clear_prop(*c, "wet")
            getattr(self.level, "pools", set()).discard(c)
        self.level.ice, self.level.grass = now.ice, now.grass
        if not gone:
            self.signed = {c: a for c, a in self.signed.items() if c in self.marks}
            return
        self.last = {c: (before[c][0], 1, 99) for c in gone if c in before}
        self.went = {c: a for c, a in self.signed.items() if c in gone}      # whose they were
        mine, q = set(), [c for c in gone if c in self.yours and c not in self.went]
        while q:                                   # and what ran on from it over ground nobody had marked
            c = q.pop()
            if c not in mine:
                mine.add(c)
                q += [n for i, j in CLOCK for n in [(c[0] + i, c[1] + j)] if n in gone and n not in before]
        self.strays, self.cause = set(gone) - mine - self.went.keys(), bool(mine) and not self.went
        for t in TOYS:
            t.blown(self, gone)
        self.steam.update({c: STEAM for c, g in gone.items() if g[3]})
        self.fx.append(dict(t="boom", tiles=[[*c, *g] for c, g in sorted(gone.items())]))
        if self.boons["desk"]:
            if not self.loops:                     # a blast that is itself a loop does not count toward the next
                self.blasts += 1
                self.loops = self.boons["desk"] + 1 if self.blasts % 3 == 0 else 0
                self.looped = self.last            # always this one: repeating a repeat would double it with light
            if self.loops:
                self.loops -= 1
            if self.loops:
                self.sown.append(("desk", lambda marks: [pile(marks, c, m) for c, m in self.looped.items()]))
        me, landed, slipped, loads = (p.x, p.y), False, False, self.loads        # what falls now is not set off by what felled it
        # what stands guard first: when the one they guard falls, they are gone. Each where it stood: one that falls may move another
        for c, a in sorted((((a.x, a.y), a) for a in self.actors if (a.x, a.y) in gone), key=lambda o: not getattr(o[1], "small", False)):
            n, has, link, _ = gone[c]
            if not n or a not in self.actors:
                continue
            landed = landed or a.allegiance == "monster" and bin(has).count("1") > 1
            by = self.signed.get(c)
            self.fx.append(dict(t="hit", a=0, b=tag(a), at=[*c], n=self.feels(a, n), link=link))
            if hasattr(a, "awake"):
                self._rouse(a)
            self._ping(a, n, by)
            if has >> 3 & 1:                       # cold takes its turn, once the harm is done: some do not feel it while they can move
                a._staggered = 1
        by = self.signed.get(me)
        if gone.get(me, (0,))[0]:
            self._wound(by, gone[me][0], gone[me][2], how="own" if me in mine else "mark", what=gone[me][1])
        elif due and self.at in due and due[self.at][0] and me != self.at and not self.phased and not self.hauling:
            landed = slipped = True                # slipped, on foot
            self._slip(self.signed.get(self.at), before.get(self.at))
        for c, rig in self.rigs.items():           # a blast beside a machine sets it off, every way at once
            if not rig[1] and rig[0] in KIND and any(gone.get((c[0] + i, c[1] + j), (0,))[0] for i, j in ORTH):
                self.cause = any((c[0] + i, c[1] + j) in mine for i, j in ORTH)
                self._set_off(c)
        for c in loads:                            # and so do a body and a crystal
            if c in self.loads and any(gone.get(t, (0,))[0] for t in (c, *beside(c))):
                self.cause = any(t in mine for t in (c, *beside(c)))
                self._burst(c, ride=False)
        for fume in self.fumes:                    # acid is not done yet
            self.cause = fume[2]
            self._sow("fumes", *((t, ACID, self.force()) for t in (fume[0], *beside(fume[0]))))
            fume[1] -= 1
        self.fumes = [f for f in self.fumes if f[1] > 0]
        if landed and self.sparks < self.most():
            self.sparks = min(self.most(), self.sparks + (2 if slipped and self.country(self.at) == "archive" else 1))
            self.fx.append(dict(t="spark", b=tag(p)))
        self.signed = {c: a for c, a in self.signed.items() if c in self.marks}

    def _follow(self):
        """What stands about has moved the marks: whose they are goes with them."""
        if to := getattr(self.law, "stones", ()) and {c: sent(c, m, self.law)[0] for c, m in self.marks.items()}:
            self.signed = {to.get(c, c): a for c, a in self.signed.items()}
            for a in self.actors:
                if getattr(a, "wind", None):
                    a.wind = [to.get(c, c) for c in a.wind]

    def whose(self, n) -> dict:
        """{tile: whose mark goes off there}, `n` turns from now."""
        out = {}
        for c, a in self.signed.items():
            m = self.marks.get(c)
            for _ in range(n if m and getattr(self.law, "stones", ()) else 0):
                c, m = sent(c, m, self.law)
                m = m[0], m[1] - 1, m[2]
            out[c] = a
        return out

    def _slip(self, by, was):
        n = self.boons
        if n["mannequin"]:
            self._pop("mannequin")
            self._mend(n["mannequin"])
        if n["mirror"] and by in self.actors and was:
            self._sow("mirror", *(((by.x, by.y), e, p + n["mirror"]) for e, p in enumerate(was[0]) if p))
        foe = min((a for a in self.actors if self.hostile(self.player, a) and getattr(a, "awake", False)
                   and gap((a.x, a.y), self.at) <= 6), default=None, key=lambda a: (gap((a.x, a.y), self.at), a.x, a.y))
        if n["rocket"] and foe:
            self._sow("rocket", ((foe.x, foe.y), FIRE, 4 * n["rocket"]))

    # ---------------------------------------------------------------- what your powers lay
    def _more(self) -> int:
        return len(self.lit) // 6 + self.boons["board"] - 1 if self.boons["board"] else 0

    def _sow(self, kind, *seeds):
        """Marks of yours, to be laid once this turn's have gone off: so they are always seen first."""
        if seeds:
            self.sown.append((kind, lay := self._seeds(seeds)))
            lay.stray = kind in ("body", "rig", "fumes") and not self.cause      # what somebody else set off is not on you

    def _seeds(self, seeds):
        seeds, more = [*seeds], self._more()

        def lay(marks):
            for c, element, power in seeds:
                if self.level.walkable(*c):
                    add(marks, c, element, power + more, 1)
        return lay

    def _fit(self, marks, wet, me, change, full=None) -> dict | None:
        """These marks with something of yours laid on them: all of it, if that makes nothing worse where you stand, as when
        it undoes what is there. Or else all but what is nearest you. None if it would trap you even so."""
        free = {(a.x, a.y) for a in self.actors} if full is None else full
        burns = lambda ahead: sum(gone.get(me, (0,))[0] for gone in ahead)
        free_of = lambda ahead: survivable(me, ahead, lambda c: self.level.walkable(*c) and c not in free)
        old = forecast(marks, wet, self.law)
        was = burns(old) if free_of(old) else 1 << 30      # with no way out as it is, any way out is better
        for near in range(-1, 4):
            new = dict(marks)
            change(new)
            for c in [c for c in new if gap(c, me) <= near]:
                new[c] = marks.get(c)
                if new[c] is None:
                    del new[c]
            if any(marks.get(c) != m for c, m in new.items()) and burns(ahead := forecast(new, wet, self.law)) <= was and free_of(ahead):
                return new
        return None

    def _reap(self):
        """Lay what was sown, but nothing that would go off where you stand, and no part of it that would trap you.
        Walking into it is another matter."""
        sown, self.sown, me = self.sown, [], (self.player.x, self.player.y)
        for kind, change in sown:
            marks = self._fit(self.marks, self.wet(), me, change)
            if marks is not None:
                new = [c for c in marks if marks[c] != self.marks.get(c)]
                self.marks = marks
                if not getattr(change, "stray", False):
                    self.yours.update(new)
                self._pop(kind)
                self.fx.append(dict(t="lay", a=0, what=max(range(6), key=lambda e: marks[new[0]][0][e]),
                                    tiles=[[*c, 0] for c in new]))
            elif kind in ("body", "rig"):          # paid for, so never lost: it waits until you have a way out
                self.sown.append((kind, change))
                self.log("It smoulders. If it went off now you would have no way out.")

    def _legislate(self):
        """The law of the ground follows what you hold, but only changes between turns, so no turn is misread."""
        n = self.boons
        here = self.country()                      # and the place you are in
        law = Law(fire=n["stove"] + (here == "foundry"), cold=n["hourglass"] + (here == "spire"),
                  splash=n["paints"] + (here == "garden"), kinds=n["assembler"] + (here == "observatory"), sewn=getattr(self.level, "sewn", ()))
        for t in TOYS:
            law = t.law(self, law)
        if law != self.law:
            self.law = law
            if not self.fair():
                self.marks = {}

    def most(self) -> int:
        n = SPARKS + self.boons["arch"]
        for i in BODY.has(self):
            n = i.holds(self, n)
        return n

    @property
    def sparks(self) -> int:
        return self.__dict__.get("_sparks", 0)

    @sparks.setter
    def sparks(self, n):
        self.earned, self._sparks = self.earned + max(0, n - self.sparks), n

    def _act_once(self, a):
        """Everything that is not you moves through here, and none of it may close your last way through."""
        if not self.dark_rules:
            return super()._act_once(a)
        self._mind_the_way(lambda a: (self._act(a), self._come_round()), a)

    def _mind_the_way(self, go, what):
        """Let something happen, and take back any step or arrival that left you no way through."""
        if not self.marks and what is self:
            return go(what)
        walk, self.tied = self.fair(), False
        sure, stood = walk or self.knotted(), {id(o): (o, o.x, o.y) for o in self.actors}
        rot, shards, bodies = self.system("decay").corpses, self.system("structures").crystals, getattr(self.level, "bodies", {})
        lay = [(d, dict(d)) for d in (rot, shards, bodies)]
        go(what)
        # a knot is only ever tied on purpose: nobody closes your way by where they happen to step
        still = lambda: self.fair() or not (walk and not self.tied) and self.knotted()
        if sure and not still():
            for o, x, y in stood.values():
                o.x, o.y = x, y
            if not still():
                self.actors[:] = [o for o in self.actors if id(o) in stood]
            if not still():                        # nor does your one answer rot away, or go off by itself
                for now, was in lay:
                    now.update(was)

    def _act(self, a):
        if a.allegiance in ("npc", "wild") and (a.x, a.y) in self.marks:      # whoever has no part in it gets off a mark if there is a way
            to = next((c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if self.level.walkable(*c) and c not in self.marks and self.actor_at(*c) is None
                       and c != (self.player.x, self.player.y) and c not in self.steps and c not in self._gates), None)
            if to:
                a.x, a.y = to
                return None
        if a.allegiance != "monster":
            return None if any(t.leads(self, a) for t in TOYS) or a.allegiance == "companion" and self._keep_up(a) else super()._act_once(a)
        if not hasattr(a, "awake"):                # a hunter the engine sent: here, every foe holds a room
            self.actors.remove(a)
            return None
        if getattr(a, "wound", False) and not a.wind:      # an attack of its is over: it lets go of the ground
            a.dug = max(0, getattr(a, "dug", 0) - 1)
        a.wound = bool(a.wind)
        if (t := self.trade(a)) and a.awake:
            t.turn(self, a)
        if getattr(a, "_staggered", 0) > 0:
            a._staggered -= 1
            return None
        a.slammed = False
        self._call(a)
        here, me = (a.x, a.y), self.prey(a)
        yours = me == (self.player.x, self.player.y) and self.knows(a)
        if a.wind:
            a.commit -= 1
            if a.commit < 1 or not any(c in self.marks for c in a.wind):
                return self._spent(a)
            if a.commit < len(a.score) and not getattr(a, "tying", False):
                self._lay(a, len(a.score) - a.commit, a.commit)
            return None
        if a.open > 0:                             # and it stays open until its own waves have run out
            a.open -= not any(by is a for by in self.signed.values())
            return None
        home = getattr(a, "post", None) or getattr(a, "_home", None)
        if not self.hostile(a, self.player):       # nothing is afraid of what you are now, or it has not seen you
            return self._retire(a, home) if a.awake and home else None
        if not a.awake:
            # one room at a time: while another is fighting you, it stirs only if you walk right up to it
            if SENSE.wakes(self, a, any(getattr(o, "awake", False) and self.holders.get(o.source) is o for o in self.actors)):
                self._rouse(a, a.wits)
            return None
        if self.loses(a, me):
            return self._retire(a, home or (a.x, a.y))
        if any(toy.leads(self, a) for toy in TOYS):
            return None
        if t and t.plan(self, a) or yours and (self._hurl(a) or self._knot(a)):
            return None
        fuse = len(a.score)
        slow = self.boons["signal"] if not getattr(a, "signalled", False) else 0
        if a.is_boss:                              # the room first, then you. Half dead, it takes the room twice
            a.beat = getattr(a, "beat", -1) + 1
            big = [a.wide[(a.beat + i) % 3] for i in range(3)]
            shapes = (big[0], big[1], a.shape) if a.hp * 2 <= a.max_hp else (big[0], a.shape, "wall")
            a.score = [(w, e) for w, (_, e) in zip(shapes, a.score)]
        # an attack too wide to walk out of in time is called out earlier, not kept back for ever
        if due := next((n for n in range(fuse + slow, max(7, fuse + slow + 1)) if self._lay(a, 0, n)), 0):
            a.commit = due
            if slow:
                a.signalled = True
                self._pop("signal")
            return None
        if gap(here, me) > 1 and not self._walk(a, me) and home:
            self._retire(a, home)                  # no way to you: it gives up and goes back to its room
        return None

    def _hurl(self, a) -> bool:
        """Whatever you can do with a body, so can they: one lying beside it comes at you, wherever it can see you."""
        me = (self.player.x, self.player.y)
        if getattr(a, "small", False) or not self.knows(a):
            return False
        for (x, y), e in sorted(self.loads.items()):
            if gap((x, y), (a.x, a.y)) > 1 or not 1 < gap((x, y), me) <= SLIDE or not self._sees((x, y), me):
                continue
            marks, tiles, soft, power = dict(self.marks), [t for t in (me, *beside(me)) if self.level.walkable(*t)], BODY.ash(self), min(self.force(), a.atk)
            for t in tiles:
                add(marks, t, e, -(-power // 2) if t in soft else power, 2)
            if self.fair(marks):
                self.marks = marks
                self.signed.update(dict.fromkeys(tiles, a))
                self.system("structures").crystals.pop((x, y), None)
                self.system("decay").corpses.pop((x, y), None)
                self.fx += [dict(t="shove", what="body", at=[x, y], way=[0, 0], to=list(me), by=tag(a)),
                            dict(t="lay", a=tag(a), what=e, tiles=[[*t, 0] for t in tiles])]
                self.log(f"{a.name} throws what was lying there at you.")
                return True
        return False

    def _knot(self, a) -> bool:
        """The strong ones, once you have lit enough, close the ground further out than you can walk. Every other attack,
        and only where something you hold or something lying here is proven to get you out."""
        if self.relit < KNOT or a.danger < 3 or getattr(a, "small", False) or self.marks:
            return False
        a.tries = getattr(a, "tries", 0) + 1
        if a.tries % 2:
            return False
        first, best = a.tries // 2 + zlib.crc32(str(a.source).encode()), None
        for n in range(len(a.kinds) * 2):          # its own elements, in both shapes
            knot = sorted(KNOTS)[(first + n) % 2], a.kinds[(first // 2 + n // 2) % len(a.kinds)]
            marks = self._inked(a, knot, LEAD)
            ways = self.outs(marks, 99 if a.danger > 4 else 1) if marks and not self.fair(marks, CLOCK) else []      # not even by the corners
            if ways:                               # an answer lying in the room beats a spark, and the strongest leave you the fewest
                rank = (all(w[0] == "art" for w in ways), len(ways) if a.danger > 4 else 0, n)
                best = min(best or (rank, knot), (rank, knot))
                if a.danger < 5 and not rank[0]:
                    break
        if best is None or not self._lay(a, 0, LEAD, best[1]):
            return False
        a.commit, a.tying = LEAD, True                # it is the whole of this attack
        return True

    def _inked(self, a, knot, fuse) -> dict | None:
        """The ground with one figure of its attack on it, or None if it does not reach you."""
        shape, element = knot
        shut = lambda e: {c for toy in TOYS for c in toy.closes(self, e)}
        no, lent = shut(element), self.lent(a, element)
        tiles = {c: late for c, late in self._drawn(a, shape).items() if c not in no}
        for toy in TOYS if tiles else ():
            tiles = {c: late for c, late in toy.wider(self, a, tiles).items() if c not in no}
        bare = () if lent is None else tiles.keys() - shut(lent)
        if not tiles:
            return None
        soft = BODY.ash(self)
        marks, power = dict(self.marks), max(2, -(-a.atk * 3 // 5))      # 3, 4, 5, 6, 8 for the five dangers, however many beats it has
        if self.boons["lectern"] and self.creature_look(a)[0] in self.beaten:
            power = max(1, power - self.boons["lectern"])
        for c, late in tiles.items():
            add(marks, c, element, -(-power // 2) if c in soft else power, fuse + late)
            if c in bare:
                add(marks, c, lent, 1, fuse + late)
        self.inked = tiles
        return marks

    def _lay(self, a, beat, fuse, knot=None) -> bool:
        """Mark the ground for one beat of its attack, if that leaves you a way through."""
        shape, element = knot or a.score[beat]
        marks = self._inked(a, (shape, element), fuse)
        if marks is None:
            return False
        tiles = self.inked
        if not self.fair(marks):
            if not (knot and self.outs(marks, 1)):
                return False
            self.tied = True
        self.marks, a.blow, a.goal = marks, shape, self.prey(a)
        self.signed.update(dict.fromkeys(tiles, a))
        a.wind = [*(a.wind or ()), *tiles]
        self.fx.append(dict(t="lay", a=tag(a), what=element, tiles=[[*c, late] for c, late in tiles.items()]))
        return True

    def _spent(self, a):
        """Its marks have gone off. It is wide open, for as long as it takes you to reach it and strike."""
        near = min(5, gap((a.x, a.y), (self.player.x, self.player.y)))
        a.wind, a.commit, a.open, a.tying = None, 0, near + self.boons["hourglass"], False
        if a.blow in LEAPS:
            x, y = a.goal
            land = min((c for c in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
                        if self.level.walkable(*c) and c not in self._town_tiles and c != (self.player.x, self.player.y)
                        and c not in self.marks and self.actor_at(*c) in (None, a)),
                       key=lambda c: (gap(c, (x, y)), gap(c, (a.x, a.y)), c), default=None)
            if land:
                a.x, a.y = land
        for toy in TOYS:
            toy.over(self, a)

    # ---------------------------------------------------------------- a note calls one it links to
    def _friend(self, a):
        """Who would come if this one called: the holder of a dark room its note links to, the weakest first."""
        links = self.m["graph"]["nodes"].get(a.source, {}).get("neighbors") or ()
        return min((b for n in links if (b := self.holders.get(n)) and b is not a and b in self.actors and not b.awake),
                   key=lambda b: (b.danger, zlib.crc32(f"{a.source}{b.source}".encode())), default=None)

    def _call(self, a):
        """Nearly felled, a keeper calls a note it links to. You have as many turns as the blows it still takes; then somebody comes."""
        blows = -(-a.hp // self.might())
        if getattr(a, "calling", 0):
            a.calling -= 1
            if a.calling < 1 and not self._answer(a):
                a.calling = 1                      # no room to stand yet, or none that leaves you a way through
        elif (a.awake and a.hp < a.max_hp and blows <= CALL and self.relit >= KNOWN and not getattr(a, "called", False)
              and self.holders.get(a.source) is a and not getattr(a, "bound", None) and self._friend(a)):
            a.called, a.calling = self._friend(a), blows
            self.fx.append(dict(t="call", b=tag(a), at=[a.x, a.y], what=self._title(a.called.source)))
            self.log(f"{a.name} calls. {self._title(a.called.source)} hears it.")

    def _title(self, note) -> str:
        return self.m["graph"]["nodes"].get(note, {}).get("title", note).strip("_ ")

    def _answer(self, a) -> bool:
        b, me = a.called, (self.player.x, self.player.y)
        if b not in self.actors or b.awake or self.holders.get(b.source) is not b:
            return True                            # its room was lit in the meantime
        was = b.x, b.y
        # where you see it arrive, if there is such a place, and with a few steps between you
        for c, far in sorted(self._reach((a.x, a.y)).items(), key=lambda c: (c[0] not in self._eyes, c[0] in self._town_tiles, abs(gap(c[0], me) - 4), c[1], c[0])):
            if far > 12 or gap(c, me) < 2 or c in self.marks or c in self.steps or c in self._gates or self.actor_at(*c):
                continue
            b.x, b.y = c
            if self.fair():
                break
            b.x, b.y = was
        else:
            return False
        b.stood, b.post, b.kept = was, a._home, getattr(b, "guarded", False)
        b.guarded, b._acted_turn = True, self.turn     # it comes alone
        self._rouse(b, dict(pin=None if self.knows(a) else self.prey(a), how="call"))      # it knows what the one that called it knows
        a.bound, b.bound, a.hp = b, a, a.max_hp        # help is here, and it has its life back
        self.fx.append(dict(t="answer", a=tag(a), b=tag(b), at=[b.x, b.y], what=self._title(b.source)))
        return True

    def _go_home(self, a):
        """Back to its own room, asleep. What you did to it, it still has."""
        x, y = a.stood if getattr(a, "post", None) else getattr(a, "_home", None) or (a.x, a.y)
        if self.actor_at(x, y) in (None, a) and (x, y) != (self.player.x, self.player.y) and self.level.walkable(x, y):
            a.x, a.y = x, y
        a.awake, a.wind, a.open, a.commit = False, None, 0, 0
        if getattr(a, "post", None):
            a.post, a.guarded = None, a.kept
        self._unbind(a)

    def _rest(self, a):
        """Off to its own room, wherever that is: one that followed you to another world goes back there."""
        if not getattr(a, "abroad", False):
            return self._go_home(a)
        self._sweep({c for c, by in self.signed.items() if by is a})
        self._unbind(a)
        self.actors[:] = [o for o in self.actors if o is not a]
        a.awake, a.wind, a.open, a.commit, a.post, a.abroad, (a.x, a.y) = False, None, 0, 0, None, False, a._home
        self._realms[a.of]["actors"].append(a)

    def _after(self) -> list:
        """Who is after you as you leave: [(steps behind, who)], the nearest first."""
        me = self.player.x, self.player.y
        for a in self.actors:
            a.left_at = a.x, a.y
            if not getattr(a, "abroad", False):
                a.of = self._realm
        return sorted(((gap((a.x, a.y), me), a) for a in self.actors if getattr(a, "awake", False) and a.allegiance == "monster" and getattr(a, "_home", None)
                       and (self.keeps(a) or getattr(a, "abroad", False)) and not self.loses(a) and self.knows(a) and self.hostile(a, self.player) and not any(t.spares(self, a) for t in TOYS)),
                      key=lambda o: (o[0], o[1].x, o[1].y))

    def _comes(self, after):
        """They come out where you did, one at a time."""
        self.behind, n = [], 0
        for far, a in after:
            n = max(BEHIND, far + 1, n + 1)
            self.behind.append([a, n, (self.player.x, self.player.y), a.left_at])

    def _turn_back(self, them):
        """You are back before they were through: they stand where you left them."""
        for a, _, _, at in them:
            if self.keeps(a) and a in self.actors and self.actor_at(*at) in (None, a) and at != (self.player.x, self.player.y):
                (a.x, a.y), a.awake = at, True
                SENSE.woke(self, a)

    def loses(self, a, me=None) -> bool:
        """Does it let you go? A keeper comes after you as far as you like, as long as it is near you; on a plain it stops well short of the seam."""
        me, here, home = me or (self.player.x, self.player.y), (a.x, a.y), getattr(a, "post", None) or getattr(a, "_home", None)
        if not home:                               # nowhere to go back to: it lies down where it gives up
            return SENSE.minds(self, a) and getattr(a, "awake", False) and bool(getattr(a, "wits", None)) and a.wits["lost"]
        if not self.keeps(a) and not getattr(a, "abroad", False):      # a warden keeps to its hall, and the loose ones to their lord's room
            return gap(me, home) > LEASH and (gap(here, me) > 2 or bool(self.loop))
        if SENSE.minds(self, a) and (wits := getattr(a, "wits", None)) and wits["pin"] is not None and me == wits["pin"]:
            return wits["lost"] or self._seam(here)      # it goes by what it believes, and lets go when it has looked long enough
        return gap(here, me) > LEASH or self._seam(here)

    def keeps(self, a) -> bool:
        """Does it hold a room, or did it until you lay in its bed? Such a one comes after you wherever you go."""
        return self.holders.get(a.source) is a or a.allegiance == "monster" and bool(getattr(a, "bears", None))

    def _seam(self, here) -> bool:
        return bool(self.loop) and min(here[0], here[1], self.level.w - 1 - here[0], self.level.h - 1 - here[1]) < 4

    def _come_through(self):
        """Who was at your heels comes out of the door you came by, and stands open that turn. While somebody is on that square it waits."""
        for b in list(getattr(self, "behind", ())):
            a, n, at, _ = b
            b[1] = max(0, n - 1)
            here = self.actors if a.of == self._realm else self._realms[a.of]["actors"]
            if not any(o is a for o in here) or a.hp <= 0 or not self.hostile(a, self.player):
                self.behind.remove(b)
            elif not b[1] and self.actor_at(*at) is None and at != (self.player.x, self.player.y):
                was, sure, far = (a.x, a.y), self.fair(), here is not self.actors
                a.x, a.y = at
                if far:
                    self.actors.append(a)
                if sure and not self.fair():
                    a.x, a.y = was
                    if far:
                        self.actors.pop()
                    continue
                self.behind.remove(b)
                if far:
                    here[:], a.abroad = [o for o in here if o is not a], True
                a.awake, a.open = True, 2
                SENSE.woke(self, a)                # it came the way you went
                self.fx.append(dict(t="behind", b=tag(a), at=list(at)))
                self.log(f"{a.name} comes through the door after you.")

    def lent(self, a, element):
        """While two are tied, every mark either lays has a little of the other's element in it: two kinds, so it more than doubles."""
        other = getattr(a, "bound", None)
        return next((e for e in other.kinds if e != element), None) if other else PIECES.lends(self, a, element)

    def _unbind(self, a):
        a.called, a.calling, a.chain = None, 0, 0
        if other := getattr(a, "bound", None):
            a.bound = other.bound = None
        return other

    def _retire(self, a, home):
        if getattr(a, "post", None) or getattr(a, "abroad", False):
            return self._rest(a)
        self._unbind(a)
        a.called = a                               # it has given up on help until it has slept
        if gap((a.x, a.y), home) > 1:
            if not self._walk(a, home) and (a.x, a.y) not in self._eyes and self.keeps(a):
                self._go_home(a)                   # no way back on foot, and nobody is looking
        elif not getattr(a, "small", False):
            a.awake, a.called = False, None

    def _walk(self, a, goal) -> bool:
        lit = () if getattr(a, "post", None) else self._town_tiles     # one that was called walks in the light until that fight is over
        foes = {(o.x, o.y) for o in self.actors if o is not a and o.allegiance == "monster"}.union(lit)
        d = bfs_step(self.level, (a.x, a.y), tuple(goal), foes)
        if not d or d == (0, 0):
            return False
        to = (a.x + d[0], a.y + d[1])
        other = self.actor_at(*to)
        if other is not None and other.allegiance in ("npc", "wild"):
            other.x, other.y = a.x, a.y            # it shoulders past whoever is in the way
            a.x, a.y = to
        elif other is None and to != (self.player.x, self.player.y) and to not in lit \
                and (to not in self.marks or getattr(a, "small", False) or PIECES.treads(self, a, to, d)):    # the loose ones do not look where they step
            a.x, a.y = end = self.glide(to, d, a)
            self.passes(to, end)
        a._acted_turn = self.turn
        return True

    def _rouse(self, a, knows=None):
        """It is awake. Unless told what it knows, it only knows that something was here."""
        if getattr(a, "awake", True):              # one the engine sent has no such thing
            return
        a.awake = True
        SENSE.woke(self, a, **{k: v for k, v in (knows or dict(pin=(a.x, a.y), how="")).items() if k in ("pin", "how")})
        if a.source in self.holders:
            # the dark thickens as you go: nothing stays easy because you left it for later
            danger = max(a.danger, min(5, 1 + self.relit // 4))
            if danger > a.danger and a.hp == a.max_hp:
                self._arm(a, danger)
                a.awake = True
            self.standins = self.boons["figure"]
            if a.danger >= 3 and not getattr(a, "guarded", False):
                a.guarded = True
                self._guard(a, min(3, a.danger - 2))
        self.fx.append(dict(t="wake", b=tag(a), at=[a.x, a.y]))

    # ================================================================ how you fight
    def attack(self, att, dfn):
        if not self.dark_rules:
            return super().attack(att, dfn)
        if att.is_player and dfn.allegiance == "monster":
            return self._blow(dfn)
        if dfn.is_player:
            return self._wound(att, att.atk, how="blow")
        if att.allegiance == "monster":
            return self._ping(dfn, att.atk, att)
        if dfn.allegiance == "monster":            # one of yours, or a beast. The old rules know nothing of what it has lost so far
            return self._ping(dfn, att.atk, att)
        return super().attack(att, dfn)

    def _blow(self, foe):
        n, d = self.boons, self.might()
        if not hasattr(foe, "awake"):
            self._arm(foe, 1)
        self.blows += 1
        self.deed = "strike"
        at, me = (foe.x, foe.y), (self.player.x, self.player.y)
        self.struck_way = octant(*self.off(me, at)) if max(map(abs, self.off(me, at))) < 2 else None      # who reads it looks right beside you
        if n["sword"]:
            self._pop("sword")
        if BODY.ails(self, "smoulder"):
            self._sow("ember", (at, FIRE, EMBER))
        for i in BODY.has(self):
            i.lays(self, at)
        if full := fed(self):
            self._sow("lining", *((at, e, v) for e, v in full.items()))
            full.clear()
        if n["jar"]:
            self._sow("jar", (at, CHARGE, 2 * n["jar"]))
        if n["gramophone"] and self.stepped:
            self._sow("gramophone", (at, LIGHT, 2 * n["gramophone"]))
        if n["paints"] and not getattr(foe, "coated", False):
            self._sow("paints", (at, ACID, 3 * n["paints"]))
        if n["railway"] and self.run >= 3:
            dx, dy = octant(*self.off(me, at))
            self._sow("railway", *(((at[0] + dx * k, at[1] + dy * k), FIRE, 3 * n["railway"]) for k in range(4)))
        if n["mast"] and not foe.awake:
            self._sow("mast", *((c, CHARGE, 3 * n["mast"]) for c in [at, *((at[0] + i, at[1] + j) for i, j in CLOCK)] if c != me))
        if n["drawers"] and foe.open > 0:
            def missing(marks, power=3 * n["drawers"] + self._more()):
                has = marks[at][0] if at in marks else (0,) * 6
                e = next((e for e in range(6) if not has[e] and (pair(e) < 0 or not has[pair(e)])), None)
                if e is not None:
                    add(marks, at, e, power, 1)
            self.sown.append(("drawers", missing))
        if n["wartable"] and foe.wind:
            def drag(marks, wind=tuple(dict.fromkeys(foe.wind))):
                own = sorted((c for c in wind if c in marks and c != at), key=lambda c: (gap(c, at), c))
                for c in own[:n["wartable"]]:
                    pile(marks, at, marks.pop(c))
            self.sown.append(("wartable", drag))
        sent, way, after = self.runs(foe), octant(*self.off(me, at)), PIECES.after(self, foe)
        for i in BODY.has(self):
            i.struck(self, self.run)
        foe.coated, self.stepped, self.run = True, False, 0
        self._rouse(foe)
        foe.hp -= (d := self.takes(foe, d, "blow"))
        if d:
            self.log(f"You strike {foe.name} for {d}.", ambient=True)
        elif t := self.trade(foe):
            t.missed(self, foe)
        for toy in TOYS if d else ():
            toy.hurt(self, foe, d, "blow")
        more = PIECES.sweeps(self, foe)            # a blade on your arms finds whoever stands on either side
        if foe.hp <= 0 and foe in self.actors:
            self._fell(foe)
        for o in more:
            self._rouse(o)
            n = self.takes(o, self.might(), "blow")
            self.fx.append(dict(t="hit", a=tag(self.player), b=tag(o), at=[o.x, o.y], n=n))
            o.hp -= n
            for toy in TOYS if n else ():
                toy.hurt(self, o, n, "blow")
            if o.hp <= 0 and o in self.actors:
                self._fell(o)
        if d and sent:
            self._send(at, way, sent)
            if after and self.actor_at(*after) is None and after not in self.loads:      # horns take you along
                (self.player.x, self.player.y), self.phased = after, True

    def _ping(self, a, n, by=None):
        """A wound that is not a blow of yours: sparks, stars, one foe standing in another's way."""
        if a.hp <= 0 or a not in self.actors:
            return
        a.hp -= (n := self.takes(a, n))
        for toy in TOYS if n else ():
            toy.hurt(self, a, n, "blast")
        if a.hp <= 0 and a in self.actors:
            self._fell(a, by)

    def _fell(self, foe, by=None):
        if (t := self.trade(foe)) and t.falls(self, foe):
            return
        if foe.allegiance != "monster":            # one of yours, or nobody's: no room, no power, nobody's victory
            return self.kill(foe, "struck down", killer=by)
        self.kills += 1
        for toy in TOYS:
            toy.fell(self, foe)
        self.beaten.add(self.creature_look(foe)[0])
        for s in self.systems:
            s.on_enemy_killed(self, foe)
        self.emit("enemy_killed", enemy=foe, cause="melee")
        if self.boons["stove"]:
            self._pop("stove")
            self._mend(2 * self.boons["stove"])
        if self.country((foe.x, foe.y)) == "catacomb":
            self._sow("cold", *(((foe.x + i, foe.y + j), ICE, 3) for i, j in CLOCK
                                if (foe.x + i, foe.y + j) != (self.player.x, self.player.y)))
        if self.boons["shatter"]:
            self._sow("shatter", *(((foe.x + i, foe.y + j), ICE, 2 * self.boons["shatter"]) for i, j in CLOCK
                                   if (foe.x + i, foe.y + j) != (self.player.x, self.player.y)))
        if not hasattr(self.level, "bodies"):
            self.level.bodies = {}
        if (foe.x, foe.y) not in self.system("structures").crystals:
            self.level.bodies[foe.x, foe.y] = getattr(foe, "score", ((0, FIRE),))[0][1]      # what is left of it is still loaded
        self.kill(foe, "melee", killer=self.player)

    def _wound(self, att, n, link=0, how="", what=0):
        """`how`: a blow, a mark, a blast of your own. `what`: the elements in it."""
        p = self.player
        ails, part, came = BODY.has(self), BODY.part(self), n
        n = n and self.born(n, part)
        if came and (not n or self.standins < 1) and all(t.bears(self, 1) for t in TOYS):
            if lined(self, came, what, part):
                PIECES.found(self, came, what, part)
            wears(self, came, what, part)
        if came and not n:
            for i in ails:
                i.felt(self, 0, what)
            return None
        if self.standins > 0:
            self.standins -= 1
            return self._pop("figure")
        n = max(1, n - self.boons["mech"])
        self.fx.append(dict(t="hit", a=0, b=tag(p), at=[p.x, p.y], n=n, link=link, by=att.name if att is not None else "", how=how, what=what))
        if self.boons["mech"]:
            self._pop("mech")
        for i in ails:
            i.felt(self, n, what)
        BODY.wounds(self, n, what)
        name = att.name if att is not None else "The ground"
        self.log(f"{name} hits you for {n}.", ambient=True)
        if self.boons["scales"] and att is not None:
            self._sow("scales", ((att.x, att.y), ACID, 5 * self.boons["scales"]))
        if p.hp <= 0 and self.spare > 0:
            self.spare -= 1
            p.hp = 10
            self._pop("rack")
            self._sweep({c for c in self.marks if gap(c, (p.x, p.y)) <= 3})
        if p.hp <= 0:
            self.alive = False
            self._save_death(cause=name, text=self._epitaph(name, att))
            self.log(f"{name} strikes you down.")

    def _epitaph(self, name, att=None) -> str:
        """What your grave says to whoever comes after: who it was, where, and the rule of one that is too much for you as you are."""
        from web.toys.heavy import burden
        b = burden(att) or burden(getattr(att, "lord", None))
        where = self.lands.get(self.land, {}).get("name", "the hall")
        return f"Here lies you, slain by {name[0].lower() + name[1:] if name[:4] == 'The ' else name} in {where}, with {self.relit} room{'s' * (self.relit != 1)} lit." + (f"\n{b.word}: {b.rule}" if b else "") + f"\n{BODY.epitaph(self)}"

    def resting(self) -> str:
        """Whose light you stand in: the note of a lit room, or the whole place where all of it is lit. Nothing in the dark."""
        c = (self.player.x, self.player.y)
        if c not in self._town_tiles:
            return ""
        return next((n for n in getattr(self.level, "room_of", {}) if n in self.lit and c in self._room(n)), f"land:{self.land}")

    def rests(self) -> set:
        """The squares where there is rest left to be had."""
        rooms = [(n, set(self._room(n))) for n in getattr(self.level, "room_of", {}) if n in self.lit]
        gone = set().union(*(r for n, r in rooms if self.rested[n] >= REST))
        if self.rested[f"land:{self.land}"] >= REST:
            return set().union(*(r for _, r in rooms)) & self._town_tiles - gone
        return self._town_tiles - gone

    def _mend(self, n):
        p = self.player
        p.hp = min(p.max_hp, p.hp + n)

    def _pop(self, kind):
        """A power did something: the page shows which."""
        self.fx.append(dict(t="boon", what=kind, b=tag(self.player)))

    # ================================================================ the lights come back
    def kill(self, actor, cause="other", killer=None):
        super().kill(actor, cause, killer)
        if self.dark_rules:
            if actor.is_boss:
                self._unseat(actor)
            elif self.holders.get(actor.source) is actor:
                self._relight(actor.source, (actor.x, actor.y))
            elif getattr(actor, "bears", None):    # it had lost its room, and kept what was in it
                self._hand(actor.bears, (actor.x, actor.y), 9, actor)

    def _unseat(self, boss):
        """A warden is gone, felled or talked round: its region's heart lights, and it was standing on the way out."""
        rid = self._dungeon and self._dungeon["region"]["id"]
        note = next((n for n, r in self.hearts.items() if r == rid), None)
        if note and note not in self.lit:
            self._relight(note, (boss.x, boss.y))
            if (boss.x, boss.y) not in self._gates:
                self.level.tiles[boss.y][boss.x] = "<"
                self._gates[boss.x, boss.y] = LAND + rid

    def _full(self, note, lord) -> int:
        """How many times its power is in this room, less what you have had of it."""
        full = (2 if note in self.hearts or getattr(lord, "burden", "") else 1) + getattr(lord, "chain", 0)      # and twice what is in it for one that was too much for you
        return max(0, full - self.taken[note])

    def _hand(self, note, at, copies, lord=None):
        """The power of a room without its light: lifted from under its keeper, or left by one that had lost its room. What you have had you do not get again."""
        copies = min(copies, self._full(note, lord))
        if copies < 1:
            return
        kind = self.subject(note)
        got = self.last_boon or "sword" if kind == "bench" else kind
        self._grant(got, copies)
        self.taken[note] += copies
        self.fx.append(dict(t="took", note=note, at=list(at), what=kind, got=got, name=BOONS[got][0], line=boon_line(got, self.boons[got]), n=copies))

    def _relight(self, note, at, how=""):
        """This room is lit. `how` is one of WAYS: any but the first gives its light and its lamp, and leaves the power where it is."""
        if note in self.lit:
            return
        lord = self.holders.pop(note, None)
        chain, full = getattr(lord, "chain", 0), self._full(note, lord)      # before the tie is cut, which is part of it
        self.opened_by[note] = how
        self._settle(note)
        if (other := lord and self._unbind(lord)) in self.actors:      # felled or talked round, the tie has snapped
            other.wind, other.commit, other.open = None, 0, max(other.open, SNAP)
            had = lord if chain >= getattr(other, "chain", 0) else other
            other.first = (*getattr(had, "first", ()), self._title(note))     # which rooms were lit before its own, for `_why`
            other.chain = min(CHAIN, max(chain, getattr(other, "chain", 0)) + 1)
            self.fx.append(dict(t="snap", b=tag(other), at=[other.x, other.y]))
        for a in [a for a in self.actors if getattr(a, "lord", None) is lord and lord is not None or
                  note in self.hearts and a.allegiance == "monster" and a.hp > 0 and not self._on_surface()]:
            if a in self.actors:                   # what it was holding falls apart with it
                self.kill(a, "scattered")
        kind, node = self.subject(note), self.m["graph"]["nodes"].get(note, {})
        got = why = ""
        if not how:
            self._mend(MEND)
        if not how and (copies := full):
            got, why = self.last_boon or "sword" if kind == "bench" else kind, self._why(note, lord, kind, copies, chain)
            self._grant(got, copies)
            self.taken[note] += copies
        else:
            copies = 0
        self.relit += 1
        for name, (_, need, line) in ARTS.items():
            if need == self.relit:
                self.sparks = self.most()
                self.fx.append(dict(t="learn", what=name, line=line))
        self.log(f"{node.get('title', note).strip('_ ')} is lit.")
        self.fx.append(dict(t="relit", note=note, at=list(at), what=kind, got=got, name=BOONS[got][0] if got else "", how=how,
                            line=boon_line(got, self.boons[got]) if got else WAYS[how] or "You had its power already", copies=self.boons[got] if got else 0, heart=note in self.hearts, chain=chain, n=copies, why=why))
        for rid, (have, need) in self.lamps().items():
            if have == need and rid not in getattr(self, "opened", set()):
                self.opened = getattr(self, "opened", set()) | {rid}
                self.fx.append(dict(t="open", at=list(self.doors[rid]), last=rid == self.last_region, name=self.lands[rid]["name"]))
                self.log("Somewhere, a way down opens.")
        if self.came is None and self.hearts.get(note) not in (None, self.last_region) and self.last_open():
            self.came = self.last_region not in self.known      # is its door new to the hall, or one you knew
            self.known.add(self.last_region)       # however many worlds there are, the last is never more than a door from the hall
            self.fx.append(dict(t="hall", new=self.came))
            self.log("The last way down is open. " + ("A door has come to stand in the hall. It was not there before." if self.came else "It is behind a door in the hall."))
        if self.hearts.get(note) is not None and self.hearts[note] == self.last_region:
            self._win("boss_killed")

    def _why(self, note, lord, kind, copies, chain) -> str:
        """Why a room gave what it gave, in one line of fact, or nothing if it gave what any room gives. Asked before it is given.
        It speaks of rooms lit and not of who felled whom: that is so whoever did it, and for one that was talked round."""
        from web.toys.heavy import burden
        since = []
        if note in self.hearts:
            since.append(f"it is the heart of {self.lands[self.hearts[note]]['name']}")
        elif b := burden(lord):
            since.append(f"{'an' if b.word[0] in 'AEIOU' else 'a'} {b.word} keeper held it")
        if chain:
            first = lord.first[-chain:]
            since.append(f"{' and '.join(first)} {'was' if len(first) == 1 else 'were'} lit first")
        if not since and kind != "bench":
            return ""
        got = BOONS[self.last_boon or "sword" if kind == "bench" else kind][0]
        does = "gave" if kind != "bench" else "copied" if self.last_boon else "had no power to copy and gave"
        return f"{self._title(note)} {does} {got}{TIMES[copies]}{', since ' * bool(since)}{' and '.join(since)}."

    def _grant(self, kind, copies):
        p = self.player
        self.boons[kind] += copies
        self.last_boon = kind                      # from a room or from a Keeper: what copies the last one copies this
        life = 6 * copies if kind == "groceries" else 0
        p.max_hp += life
        p._base_max_hp += life
        self._mend(life if kind != "arch" else p.max_hp)
        if kind == "arch":
            self.sparks = self.most()
        if kind == "rack":
            self.spare += copies

    def lamps(self) -> dict:
        """Each region's way down: how many lamps burn around it, and how many it needs."""
        out = {}
        for rid in self.doors:
            if rid == self.last_region:
                rest = [n for n, r in self.hearts.items() if r != rid]
                need, have = min(LAMPS, len(rest)), sum(n in self.lit for n in rest)
            else:
                rooms = self.region_rooms.get(rid, [])
                need, have = min(LAMPS, sum(n not in self.__dict__.get("burdened", ()) for n in rooms)), sum(n in self.lit for n in rooms)
            out[rid] = (min(have, need), need)
        return out

    def last_open(self) -> bool:
        """Enough wardens have fallen for the last way down, wherever it is."""
        return sum(n in self.lit for n in self.hearts) >= min(LAMPS, len(self.hearts) - 1)

    def next_dark(self) -> list:
        """Dark rooms a lit one links to: where the light wants to go."""
        nodes = self.m["graph"]["nodes"]
        return sorted({b for a in self.lit for b in nodes.get(a, {}).get("neighbors", []) if b in self.holders})

    # ================================================================ what you do to the marks
    def might(self) -> int:
        """What a plain blow of yours does."""
        n = self.player.atk + self.boons["sword"] * (1 + WHET * self.stood) + self.boons["mannequin"] * FIT * len(BODY.of(self)["ill"])
        for i in BODY.has(self):
            n = i.might(self, n)
        return n

    def haven(self, at) -> bool:
        """Would ending this turn here leave you untouched, with a way through whatever comes after?"""
        full, ahead = {(a.x, a.y) for a in self.actors}, self.ahead()
        return self.level.walkable(*at) and at not in full and at not in self.system("structures").traps and not (ahead and ahead[0].get(at, (0,))[0]) and survivable(
            at, ahead[1:], lambda c: self.level.walkable(*c) and c not in full)

    def foresee(self, name, way=None) -> dict | None:
        """What this art would do if you used it now: the ground ahead, where you would stand, what it does to
        your foes when the turn ends, what it does to you, and whether it leaves you a way through."""
        me = at = (self.player.x, self.player.y)
        stand = {(a.x, a.y): a for a in self.actors if a.allegiance == "monster"}
        ahead = self.ahead()
        if name == "Phase":
            foe = next(iter(self.in_reach(way)), None)
            if foe is None:
                return None
            at = (foe.x, foe.y)
            del stand[at]
            stand[me] = foe
        else:
            marks = self.turned(name, way)
            if marks is None:
                return None
            ahead = forecast(marks, self.wet(), self.law)
        now, full = ahead[0] if ahead else {}, {(a.x, a.y) for a in self.actors} - {at} | ({me} if at != me else set())
        with self.as_if([(a, c) for c, a in stand.items()], at):
            hurt = sum(self.feels(a, now.get(c, (0,))[0]) for c, a in stand.items())
        return dict(ahead=ahead, at=at, hurt=hurt,
                    me=now.get(at, (0,))[0], way=survivable(at, ahead[1:], lambda c: self.level.walkable(*c) and c not in full))

    def in_reach(self, way=None) -> list:
        """Foes you could change places with, nearest first; `way` keeps those lying that way."""
        p, out = self.player, []
        for a in self.actors:
            dx, dy = a.x - p.x, a.y - p.y
            if self.hostile(p, a) and max(abs(dx), abs(dy)) <= ARTS["Phase"][0] + self.boons["globe"] and (a.x, a.y) in self._eyes and (
                    way is None or way == octant(dx, dy)):
                out.append(a)
        return sorted(out, key=lambda a: (gap((a.x, a.y), (p.x, p.y)), a.x, a.y))

    def turned(self, name, way=None) -> dict | None:
        """The marks as this art would leave them, or None if it has nothing to work on."""
        x, y = self.player.x, self.player.y
        near = {c for c in self.marks if gap(c, (x, y)) <= ARTS[name][0] + self.boons["globe"]}
        if name == "Rally":
            out = {c: (m[0], 1, 99) if c in near else m for c, m in self.marks.items()}
        elif name == "Echo":
            out = dict(self.marks)
            for c, m in self.last.items():
                pile(out, c, m)
            near = self.last
        else:
            def to(c):
                if c not in near:
                    return c
                n = (2 * x - c[0], 2 * y - c[1]) if name == "Ward" else (c[0] + way[0], c[1] + way[1])
                return n if self.level.walkable(*n) else c     # stone keeps a mark where it is
            out = moved({c: m for c, m in self.marks.items() if name != "Ward" or c != (x, y)}, to)
            self._to = to
        return out if near else None

    def art(self, name, way=None, free=False) -> bool:
        """Do something to the marks around you. Costs a spark and the turn."""
        p = self.player
        if not free and (self.sparks < 1 or self.relit < ARTS[name][1]) or name == "Recall" and not way:
            return False
        was = [p.x, p.y]
        if name == "Phase":
            foe = next(iter(self.in_reach(way)), None)
            if foe is None:
                return False
            p.x, p.y, foe.x, foe.y = foe.x, foe.y, p.x, p.y
            self._rouse(foe)
        else:
            marks = self.turned(name, way)
            if marks is None:
                return False
            if name in ("Ward", "Recall"):
                self.signed = {self._to(c): a for c, a in self.signed.items() if c in self.marks}
            self.marks = marks
        self.sparks -= not free
        self.fx.append(dict(t="art", what=name, b=tag(p), was=was, at=[p.x, p.y], way=way))
        self.phased, self.deed = True, "head"      # only your own two feet earn a spark for getting clear
        super().wait(allow_heal=False)
        return True

    # ================================================================ the turn
    def try_move(self, dx, dy):
        if not self.dark_rules:
            return super().try_move(dx, dy)
        was, blows = (self.player.x, self.player.y), self.blows
        if (led := getattr(self, "led", None)) and (led.x, led.y) == (was[0] + dx, was[1] + dy):
            led.x, led.y = was                     # whoever you lead makes room for you
        to = was[0] + dx, was[1] + dy
        if (to not in self.rigs or self.rigs[to][1]) and next(t for t in TOYS if t.name == "vault").go(self, (dx, dy)):
            return True                            # over a post, or a machine that rests
        if to in self.rigs:
            return self.work(to, (dx, dy))
        if (toy := next((t for t in TOYS if to in t.solid(self)), None)) and self.actor_at(*to) is None:
            return toy.bump(self, to, (dx, dy))
        if self.loop and to in self.steps and not ((met := self.actor_at(*to)) and self.hostile(self.player, met)):
            x, y = self.steps[to]                  # the step is taken on the far side, where whatever lies there is
            self.player.x, self.player.y = x - dx, y - dy
        if self.actor_at(*to) is None and (end := self.glide(to, (dx, dy))) != to:
            self.player.x, self.player.y, self.slid = end[0] - dx, end[1] - dy, (dx, dy)       # it is all one step
            self.fx.append(dict(t="ride", how="ice", path=[[*was], [*to], [*end]], me=True, to=[*end]))
            self.passes(to, end)
        out = super().try_move(dx, dy)
        if (self.player.x, self.player.y) != was:
            self.run = 1 if BODY.ails(self, "stutter") else self.paced((dx, dy))
            self.heading, self.stepped = (dx, dy), True
            if self.alive and (self.player.x, self.player.y) in self.ways:
                self._go(self._gates[self.player.x, self.player.y])
            elif self.alive and (to := self.steps.get((self.player.x, self.player.y))):
                self._cross(to)
            me, own = (self.player.x, self.player.y), self.system("effects")
            for toy in TOYS:
                toy.entered(self, me)
            if getattr(self.level, "watcher", None) and max(map(abs, self.off(me, self.level.watcher))) < 6:
                self.level.watcher, self.gone = None, self.gone + 1
            if me == self.gift:
                own.collected[self.lands[self.land]["gift"]] = self.lands[self.land]["sourceNoteId"]
                own.worn = self.lands[self.land]["gift"]
                self.show("become", what=own.worn)
        elif self.blows == blows:
            self.run, self.stepped = 0, False
        return out

    def enemies_act(self):
        if not self.dark_rules:
            return super().enemies_act()
        self.yours = {c for c in self.marks if c in self.yours or self.marks[c] != self.lain.get(c)} - self.signed.keys()      # what is new since the last turn ended is your doing
        self.cause = False
        try:
            return self._others_act()
        finally:
            self.lain, self.cause, self.crossed = dict(self.marks), True, False
            if self.alive and self.player.hp <= 0:     # whatever it was, nobody walks on without a life
                self.alive = False
                self._save_death(cause="the ground", text=self._epitaph("the ground"))

    def _others_act(self):
        self._come_round()
        p, burn = self.player, self.system("reactions")
        for c in () if self.marks else burn.props.keys() & self._town_tiles:      # lit ground is safe: nothing lies on it for long
            burn.props.pop(c)
            burn.fire_life.pop(c, None)
        self._look()
        if not self.trail or self.trail[-1] != (p.x, p.y):
            self.trail.append((p.x, p.y))
        else:                                      # whatever you did, it was no step
            self.run = 0
        self._come_through()
        BODY.pays(self)
        PIECES.steps(self)
        self._tick()
        for a in self.holders.values():            # asleep in its own room it mends, one a turn, and never before what goes off now: the page has said what that takes
            if a.allegiance == "monster" and not getattr(a, "awake", True) and 0 < a.hp < a.max_hp:
                a.hp += 1
        if self.steam:
            self._look()                           # some of it has only just come up
        for rig in self.rigs.values():
            rig[1] = max(0, rig[1] - 1)
        if not self.alive:
            return None
        self._legislate()
        stars = min(4, self.boons["orrery"])
        if stars and any(getattr(a, "awake", False) and gap((a.x, a.y), (p.x, p.y)) <= 5 for a in self.actors):
            self._sow("orrery", *(((p.x + 2 * i, p.y + 2 * j), LIGHT, 2 * self.boons["orrery"]) for i, j in
                                  (CLOCK[(self.turn + 8 * k // stars) % 8] for k in range(stars))))
        self._reap()
        for toy in TOYS:
            self._mind_the_way(toy.turn, self)
        for t in TRADES.values():
            self._mind_the_way(t.world, self)
        super().enemies_act()
        for toy in TOYS:
            toy.settled(self)
        self._come_round()
        # one that was talked round, or burned, has let go of its room all the same
        if self._on_surface():
            for note, a in list(self.holders.items()):
                if a.allegiance != "monster" or a not in self.actors:
                    self._relight(note, (a.x, a.y))
            for a in [a for a in self.actors if getattr(a, "bears", None) and a.allegiance == "companion"]:
                self._hand(a.bears, (a.x, a.y), 9, a)
                a.bears = None
        else:
            for a in [a for a in self.actors if a.is_boss and a.allegiance != "monster"]:
                self._unseat(a)
        self.shown, self.at, self.phased, self.slid, self.deed, self.deed_rig = self.ahead(), (p.x, p.y), False, None, "", False
        return None

    def hostile(self, a, b):
        if self.dark_rules and "neighbour" in (a.allegiance, b.allegiance):      # it gave its room up (web/toys/way_word.py): it is at peace with all but the creatures
            return {"monster", "neighbour"} == {a.allegiance, b.allegiance}
        if self.dark_rules and "monster" in (a.allegiance, b.allegiance):
            return a.allegiance != b.allegiance and "npc" not in (a.allegiance, b.allegiance)      # they never fight each other, no house's favour opens a room, and nothing you turn into stops a fight
        return super().hostile(a, b)

    def wait(self, allow_heal=True):
        if not self.dark_rules:
            return super().wait(allow_heal)
        p = self.player
        calm = not any(getattr(a, "awake", False) and gap((a.x, a.y), (p.x, p.y)) <= LEASH for a in self.actors)
        self.stepped, self.run = False, 0
        if calm and allow_heal and p.hp < p.max_hp and all(i.mends(self) for i in BODY.has(self)) and (room := self.resting()):      # lit rooms are where you get your breath back, as long as there is some
            if n := min(BREATH, REST - self.rested[room], p.max_hp - p.hp):
                self.rested[room] += BODY.rest(self, n)
                self._mend(n)
            else:
                self.log("There is no more rest in this light.")
        if calm and allow_heal and self.boons["groceries"] and p.hp >= p.max_hp and self.resting():
            for part in BODY.light(self):
                self._pop("groceries")
                BODY.heal(self, part, "You ate and slept it off.")
        super().wait(allow_heal=False)

    def encounter_resolve(self, *a, **k):
        """The engine settles meetings for you: it buys, talks or slips past whoever you walk up to.
        That suits an agent. Here the meeting is the game."""
        return None if self.dark_rules else super().encounter_resolve(*a, **k)

    def _tick_tension(self, resting=False):
        if not self.dark_rules:
            super()._tick_tension(resting)

    def traverse(self):
        to = self._gates.get((self.player.x, self.player.y))
        if to is None:
            return False
        have, need = self.lamps().get(to, (0, 0))
        if have < need:
            self.log("The way down is sealed. The lamps around it are waiting.")
            self.fx.append(dict(t="sealed", at=[self.player.x, self.player.y]))
            return False
        return self._go(to)

    def _generate_depths(self, region_id, from_realm):
        super()._generate_depths(region_id, from_realm)
        for pos, to in list(self._gates.items()):  # each world is its own way down, and up
            if to != "surface":
                del self._gates[pos]
                self.level.tiles[pos[1]][pos[0]] = "."
            else:
                self._gates[pos] = LAND + region_id
        felled = sum(n in self.lit for n in self.hearts)
        for a in self.actors:
            if a.is_boss:
                at = self.level.rooms[-1].center
                if self.actor_at(*at) is None and at != (self.player.x, self.player.y):
                    a.x, a.y = at
                self._arm(a, 6 if region_id == self.last_region else min(5, 2 + felled), boss=True)
            elif a.allegiance == "monster":
                self._arm(a, min(5, 1 + felled + self.relit // 8))
                a._home = (a.x, a.y)
        self.system("structures").on_floor_enter(self)
        self.furnish({i: {(x, y) for x in range(r.x, r.x + r.w) for y in range(r.y, r.y + r.h) if self.level.walkable(x, y)}
                      for i, r in enumerate(self.level.rooms)})
