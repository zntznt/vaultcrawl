"""The gift: what a dark room gives can be lifted from under its sleeper, once, by whoever is quiet.

The thing that stands in a dark room has its power in it, and keeps its colour as long as it has. Stand beside it while its keeper does not know where you are, and lift
it: yours, as often as one room gives one, and never again. The room stays dark, and no lamp burns. LEAD turns later the keeper finds it gone, gets up if it lay, and goes to
that very square to look. What becomes of it from there is with web/toys/senses.py: a wall helps against eyes, standing still against ears, wet ground against a nose, and
against those that feel you nothing but distance.

Where it stands is a question to whoever wants it, by what the sleeper goes by: outside of what it perceives in its sleep, but so that the straight way there leads through that, if the
room allows it. With one that hears it is inside of where it hears you run, and outside of where it hears a single step. Where no such square can be come by, the page says so.
Nothing here is decided by dice."""
from __future__ import annotations

from collections import deque
from functools import lru_cache

from web.marks import ORTH
from web.toys import Toy
from web.toys.hunters import STAND, Hunters
from web.toys.senses import RUN, WAKES, ears, shines, spot, way, wits
from web.toys.ways import ajar
from web.worlds import HALL

LEAD = 8                              # turns between the lift and the keeper noticing
NEARBY = 12                           # from how far off you see where a sleeper would notice you


@lru_cache(None)
def _rays(r, dx, dy) -> tuple:
    """What lies before this square on every line of sight that comes by it: the eyes of the engine (`KnowledgeSystem._visible`), asked for one square instead of all."""
    out = set()
    for d in range(-r, r + 1):
        for tx, ty in ((d, -r), (d, r), (-r, d), (r, d)):
            line = [(round(tx * i / r), round(ty * i / r)) for i in range(1, r + 1)]
            if (dx, dy) in line:
                out.add(tuple(line[:line.index((dx, dy))]))
    return tuple(sorted(out, key=lambda line: (len(line), line)))


def _toys():
    from web.toys import TOYS             # this one is in it
    return TOYS


class Gift(Toy):
    name = "way_gift"

    # ---------------------------------------------------------------- where a sleeper would notice you
    @staticmethod
    def eyed(g, c, bed) -> bool:
        """Could you see its bed from here?"""
        know = g.system("knowledge")
        i, j = g.off(c, bed)
        return any(not any(know._occludes(g, c[0] + x, c[1] + y) for x, y in line) for line in _rays(know._sight(g), i, j)) or (i, j) == (0, 0)

    def zone(self, g, a, louds=(1, RUN)) -> list:
        """The squares on which this sleeper would notice you, for each of these: how loud the step was that took you there. It is what `Senses.wakes` will say, asked before."""
        sense, bed, me = g.sense, spot(a), (g.player.x, g.player.y)
        if g.prey(a) != me or wits(a)["blank"]:
            return [set() for _ in louds]
        part = 4 if any(getattr(o, "awake", False) and g.holders.get(o.source) is o for o in g.actors) else 2
        r, hear = WAKES // (part // 2) + shines(g), sense.minds(g, a)
        far, eyes, out = sense.carry(g, bed, r), g._eyes, [set() for _ in louds]
        try:
            for i in range(-r, r + 1):
                for j in range(-r, r + 1):
                    c = g.lap((bed[0] + i, bed[1] + j))
                    if c == bed or not g.level.walkable(*c):
                        continue
                    with g.as_if([], c):
                        if not self.eyed(g, c, bed):
                            continue
                        g._eyes = {bed}
                        sure = sense.senses(g, a, part)
                    for loud, z in zip(louds, out):
                        if sure or hear and 0 < far.get(c, 99) <= ears(a, loud, part):
                            z.add(c)
        finally:
            g._eyes = eyes
        return out

    # ---------------------------------------------------------------- where the things stand
    def stands(self, g) -> dict:
        """{note: what stands in its room}: at, quiet (is there a way there on foot that wakes nobody), taken, due (turns until its keeper finds it gone)."""
        return self.at(g).get("stands", {})

    def place(self, g, rooms):
        have = self.at(g)
        have.clear()
        have["stands"] = {}
        if not g._on_surface():
            return
        busy, free = g._busy(), None
        start = getattr(g.level, "spots", {}).get(HALL) or (g.player.x, g.player.y)      # you come in by the door from the hall
        for note in sorted(rooms):
            a = g.holders.get(note)
            if a is None or a.is_boss:
                continue
            free = free or self.walks(g, start, ())
            soft, loud = self.zone(g, a)
            room, bed, calm = set(rooms[note]), spot(a), self.walks(g, start, soft)
            ok = [c for c in sorted(room) if c not in busy and c not in g.steps and c not in g._gates and g.level.walkable(*c) and not any(c == (x + i, y + j) for x, y in g.steps for i, j in ORTH)]
            if not ok:
                continue
            open_ = lambda c: sum((c[0] + i, c[1] + j) in room and g.level.walkable(c[0] + i, c[1] + j) and (c[0] + i, c[1] + j) not in busy for i, j in ORTH)      # room about it, so that nothing stands in front of it
            far = lambda c: max(map(abs, g.off(c, bed)))
            quiet = [c for c in ok if c in calm]
            if quiet:
                asks = (lambda c: c in loud) if loud != soft else (lambda c: calm[c] > free.get(c, 0))      # a careful foot, or a way round
                c = min(quiet, key=lambda c: (-min(3, open_(c)), not asks(c), far(c) > WAKES + 2, -calm[c], c))      # deep inside: you have to come out again
            else:
                c = max(ok, key=lambda c: (open_(c), far(c), c))
            have["stands"][note] = dict(at=c, quiet=bool(quiet), taken=False, due=0)
            have[c] = note
            busy.add(c)

    @staticmethod
    def walks(g, start, no) -> dict:
        """{square: steps} from where you come in, with these left out."""
        far, q = {start: 0}, deque([start])
        while q:
            c = q.popleft()
            for i, j in ORTH:
                n = (c[0] + i, c[1] + j)
                if n in far or n in no or not g.level.walkable(*n):
                    continue
                far[n] = far[c] + 1
                to = g.steps.get(n, n)
                if to == n or not g.loop or to not in no:      # no turn ends on the mat behind a house's door: from there you go straight on
                    far.setdefault(to, far[c] + 1)
                    q.append(to)
        return far

    # ---------------------------------------------------------------- your hand
    def full(self, g, note) -> bool:
        """Is there still a power in it that a hand could lift?"""
        s = self.stands(g).get(note)
        return bool(s) and not s["taken"] and ajar(g, note) and g._full(note, g.holders[note]) > 0

    @staticmethod
    def unaware(g, a) -> bool:
        """It sleeps, or it is up and does not know where you are."""
        return not a.awake or a in g.actors and g.sense.minds(g, a) and not g.knows(a)

    def reached(self, g):
        """The room whose power you could lift from here, if its keeper lets you."""
        me = (g.player.x, g.player.y)
        return next((n for n, s in sorted(self.stands(g).items()) if self.full(g, n) and max(map(abs, g.off(me, s["at"]))) < 2 and g._sees(me, s["at"])), None)

    def hand(self, arg):
        return "take"

    def do(self, g, arg):
        n = self.reached(g)
        if n is None or arg != n:
            return
        a, s = g.holders[n], self.stands(g)[n]
        if not self.unaware(g, a):
            g.log("Its keeper has you, and you will not get your hands on that.")
            return
        s.update(taken=True, due=LEAD + 1)
        g._hand(n, s["at"], 1, a)
        if (house := Hunters.house(a)) and self.favour(g, a):      # no friend is robbed for nothing: else you would have its power, and then its room for the asking
            next(t for t in _toys() if t.name == "hunters")._sway(g, house, 1)
        g.log(f"You lift the power out of {g._title(n)}. The room stays dark.")
        g.pass_turn()

    @staticmethod
    def favour(g, a) -> int:
        """How many good turns its house has to your credit."""
        house = Hunters.house(a)
        return max(0, -next(t for t in _toys() if t.name == "hunters").mind(g)["hurts"][house]) if house else 0

    def words(self, g, n) -> str:
        from web.relight import BOONS
        k = g.subject(n)
        what = BOONS[g.last_boon or "sword" if k == "bench" else k][0]
        a = g.holders[n]
        does = "is after you" if not g.sense.minds(g, a) else "comes here" if a.awake else "wakes, comes here"
        return f"Lift {what}, once. No light, no lamp. In {LEAD} turns its keeper {does}" + (". Its house no longer stands with you" if (f := self.favour(g, a)) >= STAND else ". Costs a good turn with its house" if f else "")

    def offers(self, g):
        n = self.reached(g)
        return [["e", "use", [self.name, n], self.words(g, n), False]] if n and self.unaware(g, g.holders[n]) else []

    can = strike = offers

    # ---------------------------------------------------------------- it finds it gone
    def turn(self, g):
        for n, s in sorted(self.stands(g).items()):
            if not s["due"]:
                continue
            a = g.holders.get(n)
            s["due"] -= 1
            if not s["due"] and a in g.actors and a.allegiance == "monster" and self.unaware(g, a):      # else it has you already, or nothing to come for
                self.misses(g, a, s["at"])

    @staticmethod
    def misses(g, a, at):
        """It goes where its power stood, and knows no more than that."""
        g._rouse(a, dict(pin=at, how="gift"))
        if g.sense.minds(g, a):
            wits(a).update(pin=at, how="gift", since=0, look=0, lost=False, tried=None, blank=0)
        g.sense.fx(g, a, "misses")

    # ---------------------------------------------------------------- the picture
    def show(self, g, known):
        from web.relight import BOONS, boon_line, tag
        out, me = [], (g.player.x, g.player.y)
        near, busy = None, []
        for n, s in sorted(self.stands(g).items()):
            a = g.holders.get(n)
            if a is None or a.allegiance != "monster" or s["at"] not in known and me not in g._room(n):      # it glows: you see it as soon as you are in
                continue
            k = g.subject(n)
            k = g.last_boon or "sword" if k == "bench" else k
            out.append(dict(note=n, at=[*s["at"]], full=self.full(g, n), quiet=s["quiet"], due=s["due"], id=tag(a), name=BOONS[k][0], line=boon_line(k), by=way(a), up=bool(a.awake)))
            d = max(map(abs, g.off(me, s["at"])))
            if (self.full(g, n) or s["due"]) and not a.awake and d <= NEARBY and spot(a) in known:      # also on your way out
                busy.append((d, n, a))
        if busy:
            _, n, a = min(busy, key=lambda o: o[:2])
            soft, now, loud = self.zone(g, a, (1, min(RUN, g.paced()), RUN))      # by a step after standing still, by your next step, at a run
            near = dict(note=n, soft=[[*c] for c in sorted(soft)], now=[[*c] for c in sorted(now)], loud=[[*c] for c in sorted(loud)] if loud != now else [])
        return dict(list=out, near=near, lead=LEAD, kinds={a.kind: way(a) for _, a in sorted(g.holders.items())}) if out else None


TOYS = (Gift,)
