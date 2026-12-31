"""The shared court: one room that lies in two worlds. Its ground is laid in web/patterns/court.py.

Two things are true of it. Each half keeps the rule of its own country: every tile has one law (`on` in web/marks.py) and one country
(`Relit.country`), so whatever looks ahead sees both. And there is only one of it: its keeper, its power, its light and whatever lies there
are in whichever of the two worlds you are in. Go through its door and you have not left the room. Only the way out has changed, and so
whoever was not in the room with you is on the wrong side of the wall.
"""
from __future__ import annotations

from web.places import PLACES, RULES, spare
from web.toys import Toy


class Court(Toy):
    name = "court"

    # ---------------------------------------------------------------- two countries on one floor
    def law(self, g, law):
        halves = getattr(g.level, "halves", None)
        if not halves:
            return law
        own, here, laws = law._replace(half=()), RULES.get(g.country()), {}
        for b in sorted({*halves.values()}):
            there = own._replace(**{here: getattr(own, here) - 1}) if here else own
            laws[b] = there._replace(**{RULES[b]: getattr(there, RULES[b]) + 1}) if b in RULES else there
        return law._replace(half={c: laws[b] for c, b in halves.items()})

    def place(self, g, rooms):
        """Nobody sleeps on the seam: the door stands there."""
        for n in sorted(self.those(g).keys() & g.holders.keys()):
            a, busy = g.holders[n], g._busy()
            if (a.x, a.y) in g._gates:
                a.x, a.y = a._home = min((c for c in g._room(n) if c not in busy and g.level.walkable(*c)), key=lambda c: (max(abs(c[0] - a.x), abs(c[1] - a.y)) != 2, c))

    # ---------------------------------------------------------------- one room
    @staticmethod
    def those(g, land=None) -> dict:
        """The courts of a world: {note: what `courts` in web/worlds.py says of it}."""
        return g.lands.get(land or g.land, {}).get("court", {})

    def mine(self, g, n, land) -> bool:
        """Is this room's keeper to be made here? It is wherever you come first, but never in a world where nothing wants to hurt you."""
        c = self.those(g, land).get(n)
        return not c or not g.lands[land]["still"] and (f"land:{c['to']}" not in g._realms or g.lands[c["to"]]["still"])

    def dark(self, g, n) -> bool:
        """Is it held by somebody who is on the other side?"""
        return n in self.those(g) and n not in g.lit and not self.mine(g, n, g.land) and any(e["sourceNoteId"] == n for e in g.m["enemies"])

    def stay(self, g, to) -> dict:
        """You are about to step through its door: who and what is in the room with you, and does not know that anything has happened."""
        n = next((n for n, c in self.those(g).items() if f"land:{c['to']}" == to), None) if g._on_surface() else None
        if n is None or g._gates.get((g.player.x, g.player.y)) != to:
            return {}
        cells = set(g._room(n))
        who = [] if g.lands[self.those(g)[n]["to"]]["still"] else [a for a in g.actors if (a.x, a.y) in cells and a.allegiance == "monster" and getattr(a, "awake", False)]
        mine = [(c, m) for c, m in g.marks.items() if c in cells and (c not in g.signed or any(g.signed[c] is a for a in who))]
        return dict(note=n, who=who, marks=mine, signed=dict(g.signed), yours=set(g.yours), steam={c: v for c, v in g.steam.items() if c in cells})

    def join(self, g, stay):
        """You have come into a world. Every court of it that you last saw from the other side is brought over as you left it."""
        if not g._on_surface():
            return
        last = g.__dict__.setdefault("courts", {})
        for n in sorted(self.those(g)):
            was, last[n] = last.get(n), g._realm
            if was not in (None, g._realm):
                self._bring(g, n, was, stay if stay.get("note") == n else {})
            if n in g.lit:
                g.holders.pop(n, None)
                g._settle(n)

    def _bring(self, g, n, was, stay):
        from web.relight import LYING, SENSE
        snap, level = g._realms[was], g.level
        old = snap["levels"][snap["current_z"]]
        i, j = (b - a for a, b in zip(old.courts[n], level.courts[n]))
        to, here = lambda c: (c[0] + i, c[1] + j), set(g._room(n))
        there = {(x - i, y - j) for x, y in here}

        def carry(a, b):
            """What is on its tiles in `a` lies in `b` now. Sets of tiles, or dicts by tile."""
            for c in sorted(here & set(b)):
                b.pop(c) if isinstance(b, dict) else b.discard(c)
            for c in sorted(there & set(a)):
                if isinstance(a, dict):
                    b[to(c)] = a.pop(c)
                else:
                    a.discard(c)
                    b.add(to(c))
        kept = g._kept[was][1]
        for name, fields in LYING.items():
            for f in fields if name != "portals" else ():      # a gate leads out of one world only, and stays in it
                a, b = kept.get((name, f)), getattr(g.system(name), f, None)
                if isinstance(a, (dict, set)) and isinstance(b, (dict, set)):
                    carry(a, b)
        for f in ("rigs", "bodies", "pools", "ice"):
            if hasattr(old, f) and hasattr(level, f):
                carry(getattr(old, f), getattr(level, f))
        rigs, full = getattr(level, "rigs", {}), {*g.steps, *g.steps.values(), *g._gates}
        for c in sorted(here & rigs.keys()):       # a machine that would stand in a way out on this side is a step further along
            rig, busy = rigs.pop(c), g._busy()
            free = [t for t in here if t not in full and (t == c or t not in busy) and level.walkable(*t) and spare(t, level.walkable)]
            if free:
                rigs[min(free, key=lambda t: (max(abs(t[0] - c[0]), abs(t[1] - c[1])), t))] = rig
        level.grass = frozenset(level.grass - here | {to(c) for c in old.grass & there})
        fell = g.__dict__.get("fell", {})
        for c in sorted(there & fell.keys()):
            fell[to(c)] = fell.pop(c)
        for it in [it for it in snap["items"] if (it.x, it.y) in there]:
            snap["items"][:] = [o for o in snap["items"] if o is not it]
            it.x, it.y = to((it.x, it.y))
            g.items.append(it)
        def shifted(v):
            """The same, with every tile of the room in it where that tile is now."""
            if isinstance(v, dict):
                return {k: shifted(o) for k, o in v.items()}
            return to(v) if isinstance(v, tuple) and v in there else type(v)(shifted(o) for o in v) if type(v) in (list, tuple) else v
        toys, mine = (lv.__dict__.setdefault("toys", {}) for lv in (old, level))
        for a, b in [(toys.get(k), mine.setdefault(k, {})) for k in ("corners", "sigils", "way_gift")] + [(toys.get("pieces", {}).get("lie"), mine.setdefault("pieces", {}).setdefault("lie", {}))]:
            if a:
                carry(a, b)
                b.update({c: shifted(b[c]) for c in sorted(here & b.keys())})
        if s := toys.get("way_gift", {}).get("stands", {}).pop(n, None):      # the power its keeper lies beside
            mine["way_gift"].setdefault("stands", {})[n] = shifted(s)
        # who is in there: its keeper always, and with you whoever was in the room when you went through
        lord = None if g.lands[g.land]["still"] else getattr(old, "holders", {}).pop(n, None)
        if lord is not None:
            level.holders = {**getattr(level, "holders", {}), n: lord}
        come = [a for a in stay.get("who", ()) if any(a is o for o in snap["actors"])]
        for a in [*([lord] if lord is not None and not any(a is lord for a in come) and any(a is lord for a in snap["actors"]) else []), *come]:
            snap["actors"][:] = [o for o in snap["actors"] if o is not a]
            home = getattr(a, "_home", (a.x, a.y))
            at = (a.x, a.y) if any(a is o for o in come) else home
            if a is lord:
                a._home = to(home)
            elif getattr(a, "of", g._realm) == g._realm:
                a.abroad = False                   # and this is where it is from
            else:
                a._home, a.abroad = home, True
            full = {(o.x, o.y) for o in g.actors} | {(g.player.x, g.player.y)}
            a.x, a.y = min((c for c in here if c not in full and level.walkable(*c)), key=lambda c: (abs(c[0] - to(at)[0]) + abs(c[1] - to(at)[1]), c), default=to(at))
            g.actors.append(a)
            if any(a is o for o in come):
                a.wind = [to(c) for c in a.wind] if getattr(a, "wind", None) else a.wind
                a.goal = to(a.goal) if isinstance(getattr(a, "goal", None), tuple) else None
                SENSE.woke(g, a, pin=(g.player.x, g.player.y))
            else:
                a.awake, a.wind, a.open, a.commit = False, None, 0, 0
        if stay:                                   # and what is marked goes off where it said it would
            g.marks = {to(c): m for c, m in stay["marks"]}
            g.signed = {to(c): stay["signed"][c] for c, _ in stay["marks"] if c in stay["signed"]}
            g.yours = {to(c) for c, _ in stay["marks"] if c in stay["yours"]}
            g.steam = {to(c): v for c, v in stay["steam"].items()}
            if not g.fair():
                g.marks, g.signed, g.yours = {}, {}, set()
            g.lain, g.shown = dict(g.marks), g.ahead()

    def show(self, g, known):
        """What the page says of each half: its rule, and how much more three elements count for there. Where the halves lie does not change (`realm`)."""
        if not g._on_surface() or not getattr(g.level, "courts", None):
            return None
        return dict(rules={b: PLACES[b][0] for b in sorted({g.country(), *g.level.halves.values()}) if b in PLACES},
                    kinds={b: next((l.kinds for c, l in (g.law.half or {}).items() if g.level.halves[c] == b), g.law.kinds) for b in sorted({*g.level.halves.values()})})


TOYS = [Court]
