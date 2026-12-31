"""A surrounded keeper lets go, and a lit room tells who holds the dark ones it links to.

    the ring     the dark rooms of this land that a note links to, two at least, three round one with a burden, the way the roads are drawn. Once every one of them was lit by felling or winning, its keeper has
                 nothing left to hold on to: stand at its door and tell it so, and it goes. Or leave it, and win the room for what is in it. But only one that slept through all of it: who was ever up, or was robbed, knows why it stays. Its room gives light and its lamp (`WAYS` in web/relight.py), and what was in it is lost.
    what counts  a room that opened in any other way, this one too, never counts. So nothing runs on by itself, and every other way of opening a room costs you the rings it is part of.
    the news     whichever way a room was lit, you know who holds the dark rooms it links to: `Signs.learn`, as if somebody had told you. A keeper that lets go has more to tell:
                 who holds the rooms it links to in other lands, and the door there comes to stand in the hall.

Nobody lets go before the page has said so: which rooms are still missing stands by its door, and what a room would close stands on the card of whoever holds it.
"""
from __future__ import annotations

from web.toys import Toy
from web.toys.heavy import burden, know
from web.toys.ways import ajar, by_hand, give_up

LEAST = 2                             # a note with fewer roads than this holds on to something else


def some(names, most=3) -> str:
    more = len(names) - most
    names = [*names[:most], f"{more} more"] if more > 0 else [*names]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def who(a) -> str:
    return a.name.split(" of ")[0]


class Ring(Toy):
    name = "ring"

    @staticmethod
    def stirred(g, n) -> str:
        """Why it will not let go, whatever happens round about it: it has been "awake", or was "robbed" (web/toys/way_gift.py). For the whole run."""
        return "robbed" if g.taken[n] else g.__dict__.get("ring_stirred", {}).get(n, "")

    def place(self, g, rooms):
        nodes, own = g.m["graph"]["nodes"], {n for n in rooms if n in g.holders}
        self.at(g).update(web={n: sorted(own & set(nodes.get(n, {}).get("neighbors") or ()) - {n}) for n in sorted(own)}, spoke=[], heard={}, ready=[])

    # ---------------------------------------------------------------- how things stand
    def ring(self, g, n) -> tuple:
        """The rooms this one links to: (won, still dark, lit in a way that does not count). Nothing if it has too few to be surrounded."""
        near = self.at(g).get("web", {}).get(n, ())
        if len(near) < LEAST + bool(n in g.holders and burden(g.holders[n])):
            return [], [], []
        won = [m for m in near if by_hand(g, m)]
        return won, [m for m in near if m not in g.lit], [m for m in near if m in g.lit and m not in won]

    def closed(self, g, n) -> bool:
        won, dark, lost = self.ring(g, n)
        return bool(won) and not dark and not lost and ajar(g, n) and not self.stirred(g, n)

    def frees(self, g, n) -> list:
        """The rooms whose keepers let go once this one is won."""
        return [m for m in self.at(g).get("web", {}).get(n, ()) if ajar(g, m) and not self.stirred(g, m) and self.ring(g, m)[1:] == ([n], [])]

    def alone(self, g, n) -> bool:
        """Surrounded, asleep, and tied to nobody: this one goes if it is told."""
        a = g.holders.get(n)
        return a in g.actors and not a.awake and not getattr(a, "bound", None) and self.closed(g, n)

    # ---------------------------------------------------------------- your word
    @staticmethod
    def doors(g, n) -> list:
        """Where you can tell it: at any door of its room. One without a door is told from anywhere on its floor."""
        from web.toys.signs import Signs
        return [tuple(d[0]) for d in Signs().at(g).get("doors", {}).get(n, ())] or sorted(g._room(n))

    def here(self, g):
        me = g.player.x, g.player.y
        return next((n for n in self.at(g).get("web", ()) if self.alone(g, n) and any(max(map(abs, g.off(me, c))) < 2 for c in self.doors(g, n))), None)

    def can(self, g):
        words = lambda n: f"{who(g.holders[n])} that it is alone: {g._title(n)} lights. Not its power, and no life"
        if n := self.here(g):
            return [["e", "use", [self.name, n], f"Tell {words(n)}", False]]
        if not (them := [n for n in self.at(g).get("web", ()) if self.alone(g, n)]):
            return []
        far = g._reach((g.player.x, g.player.y))
        to = min(((far[c], c, n) for n in them for c in self.doors(g, n) if c in far and g.actor_at(*c) is None), default=None)
        return [["g", "goto", [*to[1]], f"Go and tell {words(to[2])}, {to[0]} step{'s' * (to[0] != 1)}", False]] if to else []

    def do(self, g, arg):
        if arg != self.here(g) or arg is None:
            return
        a = g.holders[arg]
        g.fx.append(dict(t="ring", what="closed", note=arg, at=[a.x, a.y], frm=self.ring(g, arg)[0]))
        give_up(g, arg, "ring")
        g.pass_turn()

    # ---------------------------------------------------------------- the end of a turn
    def settled(self, g):
        s = self.at(g)
        if not s.get("web") or not g.alive:
            return
        for n in s["web"]:
            a = g.holders.get(n)
            if a and a.awake:
                g.__dict__.setdefault("ring_stirred", {})[n] = "awake"
            if n not in s["ready"] and self.alone(g, n):
                s["ready"].append(n)
                g.fx.append(dict(t="ring", what="ready", note=n, at=[a.x, a.y], frm=self.ring(g, n)[0], say=f"{who(a)[0].upper()}{who(a)[1:]} in {g._title(n)} is alone now. Tell it so at its door, and it goes."))
        for n in s["web"]:
            if n in g.lit and n not in s["spoke"]:
                s["spoke"].append(n)
                self.speak(g, n)
        if heard := g.__dict__.get("ring_heard"):  # told of somebody in another land: now you are there
            if new := [m for m in s["web"] if m in heard and self.tell(g, m, heard.pop(m))]:
                self.say(g, new, "You had heard who is here", [g.player.x, g.player.y])

    def tell(self, g, m, by) -> bool:
        """From now on you know who holds this room. True if somebody does."""
        from web.toys.signs import Signs
        signs, a = Signs(), g.holders.get(m)
        if not ajar(g, m):
            return False
        n = len(g.fx)
        if m in signs.at(g).get("doors", {}):
            signs.learn(g, m, a, "road")
        else:
            know(g, a)
        del g.fx[n:]                               # it would say every one of them by itself: here they are one line
        self.at(g)["heard"][m] = by
        return True

    def say(self, g, rooms, lead, at, **more):
        g.fx.append(dict(t="ring", what="news", at=at, to=rooms, say=f"{lead}: {some([who(g.holders[m]) + ' in ' + g._title(m) for m in rooms])}.", **more))

    def speak(self, g, n):
        """This room is lit, and you hear who sits at the other end of its roads."""
        at = [g.player.x, g.player.y]
        if near := [m for m in self.at(g)["web"][n] if self.tell(g, m, n)]:
            self.say(g, near, f"{g._title(n)} knows its neighbours", at, note=n)
        if g.opened_by.get(n) != "ring":
            return
        far = self.elsewhere(g, n)
        for m, land in far:
            g.__dict__.setdefault("ring_heard", {})[m] = n
            if land != g.last_region:              # that door has a rule of its own
                g.known.add(land)
        if far:
            names, one = some([f"{g._title(m)} in {g.lands[land]['name']}" for m, land in far], 2), len(far) == 1
            g.fx.append(dict(t="ring", what="far", at=at, note=n, say=f"Its keeper spoke of {names}. You will know who holds {'it' if one else 'them'}, and the way there starts in the hall."))

    @staticmethod
    def elsewhere(g, n) -> list:
        """The dark rooms this note links to in other lands: [(note, land)]."""
        near = g.m["graph"]["nodes"].get(n, {}).get("neighbors") or ()
        return [(m, i) for i, r in sorted(g.lands.items()) if i != g.land and not r["still"] for m in sorted(near) if m in r["notes"] and m not in g.lit and m not in g.hearts]

    # ---------------------------------------------------------------- what the page gets
    def show(self, g, known):
        from web.relight import BOONS, boon_line
        from web.toys.signs import Signs
        s, signs, out = self.at(g), Signs(), []
        doors = signs.at(g).get("doors", {})
        for n in s.get("web", ()):
            a = g.holders.get(n)
            if not a or not ajar(g, n):
                continue
            by, there = n in s["heard"], [d[0] for d in doors.get(n, ()) if tuple(d[0]) in known]
            if not (by or there or a.awake or (a.x, a.y) in g._eyes):
                continue
            won, dark, lost = self.ring(g, n)
            o = dict(note=n, title=g._title(n), door=there, won=len(won), dark=[g._title(m) for m in dark], lost=[g._title(m) for m in lost], frees=[g._title(m) for m in self.frees(g, n)], stir=self.stirred(g, n))
            if by:
                kind = g.subject(n)
                o.update(frm=[m for m in s["web"][n] if m in g.lit], who=who(a), kind=a.kind, e=signs.holds(g, a), hard=signs.hard(g, a), odd=burden(a).rule if burden(a) else "",
                         gives=[BOONS[kind][0], boon_line(kind)], twice=bool(burden(a)))
            out.append(o)
        return out or None


TOYS = (Ring,)
