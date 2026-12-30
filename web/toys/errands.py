"""What a Keeper asks of you. One thing in every country that still has dark rooms, in a real room of it, and best of all in one whose keeper is more than you can take on:

    fetch     a parcel lies in that room. Take it, and whoever holds the room wakes; bring it back to the Keeper. A wound knocks it out of your hands
    burn      the room is overgrown. It is done when nothing dry is left there, whoever's fire it was
    bring     the Keeper wants to go there itself. It walks with you, and whoever holds that room loses half its life to what it has to say

Nothing here counts what you pressed, only how things stand: every way there is a way. A note with something unfinished in it (a quest of the baked world)
goes before the others. You are thanked with what the room is worth, and with the rule of whoever holds it.
"""
from __future__ import annotations

import random

from web import relight
from web.toys import Toy
from web.toys.heavy import know
from web.toys.hunters import STAND

KINDS = ("fetch", "burn", "bring")
BAKED = {"fetch": "fetch", "recover": "fetch", "cleanse": "burn", "escort": "bring"}
DRY = 3                               # a room with less dry grass than this is not worth burning out
ABOUT = 30                            # from how far off you are told that a Keeper has something to ask


class Errands(Toy):
    name = "errands"

    # ---------------------------------------------------------------- who asks, and for what
    @staticmethod
    def keeper(g):
        npcs = g.system("dialogue").npcs
        return next((a for a in npcs if a in g.actors), None) if g.land != relight.HALL and g._on_surface() else None

    @staticmethod
    def of(g) -> dict | None:
        """What you were asked in this country, if you were."""
        return g.__dict__.setdefault("errands", {}).get(g.land)

    def open(self, g) -> dict | None:
        e = self.of(g)
        return e if e and not e["over"] else None

    @staticmethod
    def dry(g, note) -> set:
        return {c for c in g._room(note) if c in getattr(g.level, "grass", ())} - g.wet()

    def wish(self, g) -> tuple | None:
        """(kind, note): what the Keeper of this country would ask now."""
        who = self.keeper(g)
        if who is None or self.of(g):
            return None
        far = g._reach((who.x, who.y))
        way = {n: min((far[c] for c in g._room(n) if c in far), default=None) for n in g.holders if n not in g.hearts}
        rooms = sorted((n for n in way if way[n] is not None), key=lambda n: (not getattr(g.holders[n], "burden", ""), way[n], n))
        can = dict(fetch=lambda n: bool(self.spots(g, n)), burn=lambda n: len(self.dry(g, n)) >= DRY, bring=lambda n: True)
        baked = [(BAKED[q["kind"]], q.get("sourceNoteId")) for q in g.m.get("quests") or [] if q.get("kind") in BAKED]
        first = random.Random(f"{g.seed}:errands").randrange(3) + sorted(g.lands).index(g.land)       # a run has all three, wherever you begin
        turns = [KINDS[(first + i) % 3] for i in range(3)]
        return next(((k, n) for k, n in [*baked, *((k, n) for k in turns for n in rooms)] if n in rooms and can[k](n)), None)

    @staticmethod
    def asks(g, who) -> bool:
        """Is there a `wish`? To be brought somewhere can always be asked, so any dark room within its reach will do. The page wants to know every turn."""
        far = g._reach((who.x, who.y))
        return any(c in far for n in g.holders if n not in g.hearts for c in g._room(n))

    @staticmethod
    def spots(g, note) -> list:
        """Where a parcel could lie in this room: the farther from whoever sleeps there, the better."""
        a, busy = g.holders[note], g._busy() | g.steps.keys() | g._gates.keys()
        far = g._reach((a.x, a.y))
        return sorted((c for c in g._room(note) if c in far and c not in busy and g.level.walkable(*c)), key=lambda c: (-min(far[c], 6), c))

    def ask(self, g, who) -> bool:
        """You talk to the Keeper. True if it had something to say about this."""
        if who is not self.keeper(g):
            return False
        if new := self.wish(g):
            k, note = new
            g.errands[g.land] = e = dict(k=k, note=note, over="", at=None, held=False, hp=0, land=g.land)
            if k == "fetch":
                self.lay(g, e, self.spots(g, note)[0])
        elif not (e := self.open(g)):
            return False
        g.log(self.words(g, e))
        return True

    def words(self, g, e) -> str:
        room, a = g._title(e["note"]), g.holders.get(e["note"]) if e["land"] == g.land else None
        if e["over"]:
            return f"Done: {room}." if e["over"] == "done" else f"It came to nothing: {room}."
        who = f"{a.name.split(' of ')[0]} holds that room" if a else "Nobody holds that room any more"
        who = who[0].upper() + who[1:]
        house = g.lands[e["land"]].get("factionId")
        turn = f" {next(t for t in _toys() if t.name == 'hunters').title(g, house)} will stand with you for it." if house else ""
        return dict(fetch=f'"I left a parcel in the room of {room}. Bring it to me." {who}' + (", and wakes when you take it." if a else "."),
                    burn=f'"The room of {room} is overgrown. Burn it out: nothing dry may be left there." Any fire will do.',
                    bring=f'"Take me to the room of {room}. I have something to say there." ' + (f"{who}, and will lose half its life when it hears that." if a else f"{who}."))[e["k"]] + turn

    # ---------------------------------------------------------------- the parcel
    def lay(self, g, e, c):
        e.update(at=c, held=False)
        self.at(g)[c] = 1                          # nothing else is put there

    def take(self, g, e):
        self.at(g).pop(e["at"], None)
        e.update(at=None, held=True, hp=g.player.hp)
        a, say = g.holders.get(e["note"]), "You have the parcel. Get it to the Keeper."
        if a and not a.awake and (g.player.x, g.player.y) in g._room(e["note"]):
            g._rouse(a)
            say = f"You have the parcel, and {a.name.split(' of ')[0]} is awake. Get it to the Keeper."
        g.fx.append(dict(t="errands", what="take", at=[g.player.x, g.player.y], say=say))      # said here and not in the log, most of which is not shown while you walk

    # ---------------------------------------------------------------- the Keeper, on its way
    def leads(self, g, a):
        if a is not getattr(g, "led", None):
            return False
        from web.toys.allies import Allies, near
        me = (g.player.x, g.player.y)
        if g.crossed or g.indoors != (a.y >= getattr(g.level, "below", 1 << 30)):       # through a door or a fold behind you
            far = g._reach(me)
            if c := next((c for c in sorted(far, key=lambda c: (far[c], c)) if c != me and far[c] < 9 and g.actor_at(*c) is None and c not in g.steps and c not in g._gates and c not in g.marks), None):
                a.x, a.y = c
        elif near(g, a, me) > 1:
            Allies.walk(g, a, me)
        return True

    def felt(self, g, a, n, how, wait):
        return min(n, max(0, a.hp - 1)) if a.allegiance == "npc" else n        # a Keeper is hurt like anybody, and is still there afterwards

    # ---------------------------------------------------------------- how things stand
    def entered(self, g, c):
        e = self.open(g)
        if e and e["at"] == c and e.get("fell"):   # it fell out of your hands: step on it, and you have it again
            self.take(g, e)

    def lies(self, g, c):
        if not (e := self.open(g)) or e["at"] != c:
            return ""
        a = g.holders.get(e["note"])               # it wakes if you are in its room, wherever your hand is
        return "the parcel" + (f", and {a.name.split(' of ')[0]} wakes" if a and not a.awake and (g.player.x, g.player.y) in g._room(e["note"]) else "")

    def brings(self, g, c):
        self.take(g, self.open(g))

    def settled(self, g):
        led, e = getattr(g, "led", None), self.open(g)
        if led is not None and led not in g.actors:
            g.led = None                           # it does not come through that door
        if not e:
            return
        who, me, room = self.keeper(g), (g.player.x, g.player.y), g._room(e["note"])
        if who is None:
            e["over"] = "lost"
        elif e["at"] == me and not e.get("fell") and ((a := g.holders.get(e["note"])) is None or a.awake):      # nobody left to wake: standing on it is enough, even in a fight
            self.take(g, e)
        elif e["k"] == "fetch" and e["held"]:
            if abs(who.x - me[0]) <= 1 and abs(who.y - me[1]) <= 1:
                self.thanks(g, e, who)
            elif g.player.hp < e["hp"] and me not in g._busy(("errands",)) - {me} and me not in g.steps and me not in g._gates:
                self.lay(g, e, me)
                e["fell"] = True
                g.fx.append(dict(t="errands", what="drop", at=[*me], say="The parcel falls out of your hands."))
            e["hp"] = g.player.hp
        elif e["k"] == "burn" and not self.dry(g, e["note"]):
            self.thanks(g, e, who)
        elif e["k"] == "bring" and led is who:
            if who.hp < e["hp"]:
                g.led = None
                g.fx.append(dict(t="errands", what="hurt", at=[who.x, who.y], say="The Keeper is hurt, and stays where it is. Go and fetch it."))
            elif (who.x, who.y) in room or me in room and max(abs(who.x - me[0]), abs(who.y - me[1])) <= 2:
                g.led = None
                if a := g.holders.get(e["note"]):
                    a.max_hp = max(1, (a.max_hp + 1) // 2)
                    a.hp = min(a.hp, a.max_hp)
                    g.fx.append(dict(t="errands", what="said", at=[a.x, a.y], to=[who.x, who.y]))
                self.thanks(g, e, who)
            e["hp"] = who.hp

    def thanks(self, g, e, who):
        e.update(over="done", held=False)
        kind, a = g.subject(e["note"]), g.holders.get(e["note"])
        copied = kind == "bench" and g.last_boon
        got = copied or ("sword" if kind == "bench" else kind)
        g._grant(got, 1)
        said = dict(fetch="The Keeper has its parcel", burn=f"Nothing dry is left in the room of {g._title(e['note'])}",
                    bring=f"The Keeper has said it, and {a.name.split(' of ')[0]} has lost half its life" if a else "The Keeper is where it wanted to be")[e["k"]]
        g.fx.append(dict(t="errands", what="done", at=[who.x, who.y], got=got, say=f"{said}. You get {'a copy of ' if copied else ''}{relight.BOONS[got][0]}: {relight.boon_line(got, g.boons[got])}."))
        if a:
            know(g, a)
        if house := g.lands[g.land].get("factionId"):      # it speaks for its house: one errand done, and that house stands with you, whatever was before
            hunters = next(t for t in _toys() if t.name == "hunters")
            hunters._good(g, house)
            hunters._sway(g, house, -hunters.mind(g)["hurts"][house] - STAND)

    # ---------------------------------------------------------------- what you can do about it here
    def deed(self, g):
        """What `a` does here: (words, what happens), or None."""
        e, me = self.open(g), (g.player.x, g.player.y)
        if not e or g.marks or me in g.loads or me in g.system("sacrifice").shrines or me in g.system("flora").plants:
            return None
        if e["at"] == me:
            a = g.holders.get(e["note"])
            return "Take the parcel" + (f": {a.name.split(' of ')[0]} wakes" if a and not a.awake and me in g._room(e["note"]) else ""), lambda: (self.take(g, e), g.pass_turn())
        if e["k"] == "burn":
            fire = next(t for t in _toys() if t.name == "ground")
            dry = self.dry(g, e["note"])
            if c := next((c for c in sorted(dry) if max(abs(c[0] - me[0]), abs(c[1] - me[1])) == 1 and fire.lit(g, c)), None):
                return f"Set light to the dry grass: {len(dry)} left", lambda: fire.do(g, [*c])
        who = self.keeper(g)
        if e["k"] == "bring" and who and getattr(g, "led", None) is not who and max(abs(who.x - me[0]), abs(who.y - me[1])) == 1:
            def come():
                g.led, e["hp"] = who, who.hp
                g.log("The Keeper walks with you.")
                g.pass_turn()
            return "Take the Keeper with you", come
        return None

    def act(self, g):
        if not (d := self.deed(g)):
            return False
        d[1]()
        return True

    def goal(self, g):
        """Where to go next about it: (tile, words, steps), or None."""
        who, e, far = self.keeper(g), self.of(g), g._reach((g.player.x, g.player.y))
        if who is None or e and e["over"]:
            return None
        beside = [(who.x + i, who.y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and g.actor_at(who.x + i, who.y + j) is None]
        if not e:
            if (who.x, who.y) not in g.system("knowledge").seen.get(g.floor, ()) and (who.x, who.y) not in g._eyes or not self.wish(g):
                return None
            to, words = beside, "Go to the Keeper: it wants something of you"
        elif e["k"] == "fetch" and e["held"] or e["k"] == "bring" and getattr(g, "led", None) is not who:
            to, words = beside, "Bring the Keeper its parcel" if e["held"] else "Go to the Keeper: it is waiting for you"
        elif e["at"]:
            to, words = [e["at"]], f"Go to the parcel, in the room of {g._title(e['note'])}"
        elif e["k"] == "burn":
            dry = self.dry(g, e["note"])
            to, words = {(x + i, y + j) for x, y in dry for i in (-1, 0, 1) for j in (-1, 0, 1)} - dry or dry, f"Go to the dry grass, in the room of {g._title(e['note'])}"
        else:
            to, words = g._room(e["note"]), f"Lead the Keeper to the room of {g._title(e['note'])}"
        c = min((c for c in to if c in far and c not in g._gates), key=lambda c: (far[c], c), default=None)
        return (c, words, far[c]) if c and 0 < far[c] <= (999 if e else ABOUT) else None

    def can(self, g):
        out = []
        if (d := self.deed(g)) and not any(o[0] == "a" for t in _toys() if t is not self and t.name != "life" for o in t.can(g)):      # life steps back for whoever else has something
            out.append(["a", "act", None, d[0], False])
        elif d is None and (to := self.goal(g)):
            out.append(["g", "goto", [*to[0]], f"{to[1]}, {to[2]} step{'' if to[2] == 1 else 's'}", self.busy(g)])
        return out

    def busy(self, g) -> bool:
        """You carry the parcel or lead the Keeper: everything else can wait."""
        e = self.open(g)
        return bool(e and (e["held"] or getattr(g, "led", None) is not None))

    def told(self, g) -> list:
        """For the page of quests: everything you were asked, wherever that was."""
        return [f"{g.lands[r]['name']}. {self.words(g, e)}" for r, e in g.__dict__.get("errands", {}).items()]

    def show(self, g, known):
        who, e = self.keeper(g), self.of(g)
        if who is None:
            return None
        waits = not e and self.asks(g, who) or bool(e and not e["over"] and (e["held"] or e["k"] == "bring" and getattr(g, "led", None) is not who))
        return dict(who=[who.x, who.y] if (who.x, who.y) in known else None, waits=waits, led=getattr(g, "led", None) is who,
                    at=[*e["at"]] if e and not e["over"] and e["at"] and e["at"] in known else None, held=bool(e and e["held"]))


def _toys():
    from web.toys import TOYS
    return TOYS


TOYS = [Errands]
