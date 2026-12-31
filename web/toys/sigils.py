"""A sigil set down on the ground, and what it does to the marks round it, whoever laid them.

It works two squares round it, wherever it can see, and it can stand as many blasts within those two squares as the number on it says.

    Ward    what is about to go off goes off across it, on the far side
    Recall  every mark comes one square nearer to it each turn, and stops on it
    Rally   every mark goes off this turn, not later
    Echo    what goes off goes off once more, a turn later
    Phase   you and a creature straight across it from you change places as the turn ends

The first four are a law of the ground (`sent` and `step` in web/marks.py). So the numbers on the floor, what is called safe and what a
creature may do all count with it, and two that stand near each other work together with no rule of their own: a row of Wards hands a mark
along, an Echo beside a Ward throws it across and then back, and what a Recall has gathered goes off twice beside an Echo.
Creatures go for it when it is nearer to them than you are. Step onto it and you have it back, with what is left in it.
"""
from __future__ import annotations

from runtime.sigils import ROLE_ABILITY, base_ability
from web.figures import CLOCK, REACH
from web.marks import Bent, Law, Stone, forecast, sent, survivable
from web.toys import Toy

FAR = 2                                # how many squares round it a sigil works
KINDS = ("Ward", "Recall", "Rally", "Echo", "Phase")
KEYS = {(1, 0): "l", (-1, 0): "h", (0, 1): "j", (0, -1): "k", (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n"}
WAYS = {k: d for d, k in KEYS.items()}
RULE = {"Ward": "what is about to go off by it goes off on its far side", "Recall": "marks by it come a square nearer each turn",
        "Rally": "marks by it go off this turn, not later", "Echo": "what goes off by it goes off twice",
        "Phase": "you change places with a creature straight across it"}


def gap(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Sigils(Toy):
    """Each one standing is {tile: the sigil as you carried it}, the oldest first. Its `durability` is the blasts it can still stand."""
    name = "sigils"

    # ---------------------------------------------------------------- the law round it
    def stone(self, g, at, sigil) -> Stone:
        kind, walk = base_ability(sigil), g.level.walkable
        near = {c for i in range(-FAR, FAR + 1) for j in range(-FAR, FAR + 1) for c in [(at[0] + i, at[1] + j)] if walk(*c) and (c == at or g._sees(at, c))}
        to = {}
        for x, y in near - {at}:
            i, j = x - at[0], y - at[1]
            if kind == "Ward":
                to[x, y] = at[0] - i, at[1] - j
            elif kind == "Recall":                 # straight along the longer way, slanted only from a corner
                k = gap((x, y), at)
                to[x, y] = x - int(i / k), y - int(j / k)
        return Stone(at, kind, sigil["durability"], frozenset(near), {c: t for c, t in sorted(to.items()) if t in near})     # stone keeps a mark where it is

    def law(self, g, law, more=()):
        stones = tuple(self.stone(g, at, s) for at, s in (*self.at(g).items(), *more))
        return Bent(*law[:len(Law._fields)], stones) if stones else law

    def blown(self, g, gone):
        for s in getattr(g.law, "stones", ()):
            if (held := self.at(g).get(s.at)) and any(gone.get(t, (0,))[0] for t in s.near):
                held["durability"] -= 1
                broke = held["durability"] < 1
                if broke:
                    del self.at(g)[s.at]
                    g.log(f"The {s.kind} has stood all it could, and falls apart.")
                g.fx.append(dict(t="stood", what=s.kind, at=list(s.at), broke=broke))

    # ---------------------------------------------------------------- setting one down, and having it back
    def slots(self, g) -> list:
        return g.system("sigils").slots

    def carried(self, g) -> dict:
        """The one of each kind you would set down: the one with most left in it."""
        out = {}
        for s in self.slots(g):
            kind = base_ability(s)
            if kind in KINDS and (kind not in out or s["durability"] > out[kind]["durability"]):
                out[kind] = s
        return out

    def free(self, g, c) -> bool:
        spots = {*getattr(g.level, "fronts", {}).values(), *getattr(g.level, "spots", {}).values()}
        return g.level.walkable(*c) and c not in g.steps and c not in g._gates and c not in g.loads and c not in spots and c not in g._busy()

    def would(self, g, sigil, c) -> dict:
        """What setting this one down there does to the ground, from the turn it takes."""
        me, full = (g.player.x, g.player.y), {(a.x, a.y) for a in g.actors}
        law = self.law(g, g.law, [(c, sigil)])
        ahead = forecast(g.marks, g.wet(), law)
        walk = lambda t: g.level.walkable(*t) and t not in full
        now = ahead[0] if ahead else {}
        return dict(at=c, ahead=ahead, me=now.get(me, (0,))[0], way=survivable(me, ahead, walk) and survivable(me, ahead[1:], walk),
                    hurt=sum(g.feels(a, now.get((a.x, a.y), (0,))[0]) for a in g.actors if a.allegiance == "monster"))

    def spots(self, g) -> list:
        """Everything you could set down, everywhere you could: (kind, way, what it would do)."""
        x, y = g.player.x, g.player.y
        free = [(k, c) for (i, j), k in KEYS.items() if self.free(g, c := (x + i, y + j))]
        return [(kind, k, w) for kind, s in self.carried(g).items() for k, c in free if (w := self.would(g, s, c))["way"]]

    def hand(self, arg):
        return "lay"

    def do(self, g, arg):
        if not (isinstance(arg, list) and len(arg) == 2 and all(isinstance(v, str) for v in arg) and arg[1] in WAYS):
            return
        sigil, (i, j) = self.carried(g).get(arg[0]), WAYS[arg[1]]
        c = g.player.x + i, g.player.y + j
        if sigil is None:
            return g.log("You have none of those to set down.")
        if not self.free(g, c):
            return g.log("There is no room for it there.")
        if not self.would(g, sigil, c)["way"]:
            return g.log("It would leave you no way out.")
        self.slots(g).remove(sigil)
        self.at(g)[c] = sigil
        g._legislate()
        g.fx.append(dict(t="setdown", what=arg[0], at=list(c)))
        g.log(f"You set the {arg[0]} down: {RULE[arg[0]]}.")
        g.pass_turn()

    def lies(self, g, c):
        return f"your sigil of {base_ability(self.at(g)[c])}" if c in self.at(g) and len(self.slots(g)) < g.system("sigils").max_slots(g) else ""

    def entered(self, g, c):
        held = self.at(g).get(c)
        if held is None or len(self.slots(g)) >= g.system("sigils").max_slots(g):
            return
        order = dict(self.at(g))
        del self.at(g)[c]
        g.law, was = self.law(g, Law(*g.law[:len(Law._fields)])), g.law
        if g.marks and not g.fair():               # it is what keeps your way open
            self.at(g).clear()
            self.at(g).update(order)
            g.law = was
            return g.log("It is all that keeps a way open for you. It stays where it stands.")
        self.slots(g).append(held)
        g.shown = g.ahead()
        g.fx.append(dict(t="tookup", what=base_ability(held), at=list(c)))

    def place(self, g, rooms):
        """One lies in every second dark room, each kind in its turn, so that you meet them all."""
        sig, rng, busy = g.system("sigils"), self.rng(g), g._busy()
        sig._seen.update(KINDS)                    # what the old game has to say about each is not true here
        kinds, me = [*ROLE_ABILITY.values()], (g.player.x, g.player.y)
        rng.shuffle(kinds)
        for n, room in enumerate(sorted(rooms, key=str)[::2]):
            free = [c for c in sorted(rooms[room]) if c not in busy and c not in g.steps and g.level.walkable(*c) and gap(c, me) > 2]
            if free:
                kind = kinds[n % len(kinds)]
                sig.ground[rng.choice(free)] = dict(note=room if isinstance(room, str) else "", role="", ability=kind, base=kind, durability=2, quality=0)

    # ---------------------------------------------------------------- what the others make of it
    def aims(self, g, a):
        if not self.at(g) or a.allegiance != "monster" or a.is_boss or not getattr(a, "awake", False):
            return None
        here = a.x, a.y
        near = [c for c in self.at(g) if gap(here, c) < min(REACH + 1, gap(here, (g.player.x, g.player.y))) and g._sees(here, c)]
        return min(near, key=lambda c: gap(here, c), default=None)

    def leads(self, g, a) -> bool:
        """After a sigil it still keeps to its own trade, which is asked only when it is after you."""
        return bool(self.aims(g, a) and (t := g.trade(a)) and t.plan(g, a))

    def across(self, g, at, near):
        """The creature you would change places with, standing where you stand, if a Phase stood here."""
        me = g.player.x, g.player.y
        a = g.actor_at(2 * at[0] - me[0], 2 * at[1] - me[1]) if me in near and me != at else None
        return a if a and (a.x, a.y) in near and g.hostile(g.player, a) and getattr(a, "awake", False) else None

    def turn(self, g):
        for at, s in self.at(g).items():
            if base_ability(s) == "Phase" and (a := self.across(g, at, self.stone(g, at, s).near)):
                p, was = g.player, (g.player.x, g.player.y)
                p.x, p.y, a.x, a.y = a.x, a.y, *was
                if not g.fair():
                    p.x, p.y, a.x, a.y = *was, p.x, p.y
                    continue
                g.phased = True
                g.fx.append(dict(t="swapped", b=getattr(a, "_tag", 0), at=list(at), was=list(was), to=[p.x, p.y]))
                return

    # ---------------------------------------------------------------- what the page is told
    def words(self, g, kind, k, w, base) -> tuple:
        """(what to say of setting it down there, how good that is). Nothing to say is 0."""
        me, now = (g.player.x, g.player.y), g.ahead()
        due = lambda t, n=0: now[n].get(t, (0,))[0] if n < len(now) else 0
        name = lambda a: a.name.split(" of ")[0]
        if w["me"]:
            return f"hits you for {w['me']}", 0
        if w["hurt"] > base:
            return f"does {w['hurt']}" + (", and you are clear" if due(me) else ""), 9 + w["hurt"]
        if due(me):
            return "you are clear", 8
        if kind == "Phase" and (a := self.across(g, w["at"], self.stone(g, w["at"], dict(base=kind, durability=1)).near)):
            return f"{name(a)} takes your place" + (f", on the {due(me, 1)}" if a.wind and due(me, 1) else ""), 7 * bool(a.wind and due(me, 1))
        return "", 0

    def offers(self, g) -> list:
        base, me = sum(g.feels(a, (g.ahead() or [{}])[0].get((a.x, a.y), (0,))[0]) for a in g.actors if a.allegiance == "monster"), (g.player.x, g.player.y)
        return [(kind, k, w, *self.words(g, kind, k, w, base)) for kind, k, w in self.spots(g)]

    def strike(self, g):
        if not self.carried(g):
            return []
        good = max(self.offers(g), key=lambda o: o[4], default=None)
        if good and good[4]:
            return [["s " + good[1], "use", [self.name, [good[0], good[1]]], f"Set the {good[0]} down: {good[3]}", True]]
        # nothing is marked yet: a thing to stand between you
        me = g.player.x, g.player.y
        foe = min((a for a in g.actors if getattr(a, "awake", False) and g.hostile(g.player, a) and 1 < gap((a.x, a.y), me) <= REACH), default=None,
                  key=lambda a: (gap((a.x, a.y), me), a.x, a.y))
        if g.marks or foe is None or any(gap(c, me) <= REACH for c in self.at(g)):
            return []
        kind = next(iter(self.carried(g)))
        way = min((o for o in self.spots(g) if o[0] == kind), default=None, key=lambda o: (abs(foe.x - o[2]["at"][0]) + abs(foe.y - o[2]["at"][1]), CLOCK.index(WAYS[o[1]])))
        return [["s " + way[1], "use", [self.name, [kind, way[1]]], f"Set the {kind} down: {RULE[kind]}", False]] if way else []

    def can(self, g):
        if not self.at(g) or len(self.slots(g)) >= g.system("sigils").max_slots(g):
            return []
        far = g._reach((g.player.x, g.player.y))
        at = min((c for c in self.at(g) if 0 < far.get(c, 99) <= 16), key=lambda c: (far[c], c), default=None)
        return [["g", "goto", list(at), f"Fetch the {base_ability(self.at(g)[at])} you set down", False]] if at else []

    def show(self, g, known):
        from web.relight import BODY
        stands = []
        for c, s in self.at(g).items():
            if c in known:
                st = self.stone(g, c, s)
                stands.append(dict(at=list(c), kind=st.kind, left=st.left, near=[list(t) for t in sorted(st.near)],
                                   swap=bool(st.kind == "Phase" and self.across(g, c, st.near)),
                                   lured=[a._tag for a in g.actors if hasattr(a, "_tag") and g.prey(a) == c]))
        flat = lambda ahead: BODY.told(g, list({c: [*c, n, *v] for n, gone in reversed([*enumerate(ahead, 1)]) for c, v in gone.items() if g.level.walkable(*c)}.values()))
        ways = [[kind, k, list(w["at"]), say, good > 0, bool(w["me"]), flat(w["ahead"])] for kind, k, w, say, good in self.offers(g)] if self.carried(g) else []
        flow = [[*c, *to] for c, m in g.marks.items() if stands and (to := sent(c, m, g.law)[0]) != c]      # what is carried off this turn, and where to
        return dict(stands=stands, ways=ways, flow=flow, rule=RULE) if stands or ways else None


TOYS = (Sigils,)
