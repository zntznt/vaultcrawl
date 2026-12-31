"""A few strong things to make out of matter. Each is one thing on one tile you choose, used once, and each does one thing to the marks:
aim them (a paper double), take one (a cup), draw them together (a drawstring), hold them (a paperweight), join two tiles (a stitch).
Three more came over from the first game (runtime/recipes.py), and work on what a creature knows of you (web/toys/senses.py): a noise, no trail, and forgetting.

None of them does harm by itself. You pay, it takes your turn, and it is only ever offered where it leaves you unhurt this turn with a way
through the rest, counted from the ground as it will then lie. So what the page says it does is what happens.
"""
from __future__ import annotations

from web.figures import CLOCK
from web.marks import ELEMENTS, beside, moved, survivable
from web.toys import Toy
from web.toys.shy import toy

FAR = 4                               # how many tiles away you can set one down, if you can see the tile
STAYS = 3                             # turns a double stands and a stitch holds
HOLD = 2                              # turns a paperweight adds
CRACK = 15                            # steps a cracker is heard, as loud as the first game's lure
MASKS, BLANK = 10, 3                  # turns you leave no trail, and turns in which nothing of you reaches one that has forgotten
START = 3                             # matter you set out with, so that there is something to make in the first fight
# what it is called, its price, the rooms lit before you know it, and what it does
MAKES = {"double": ("Paper double", 2, 0, f"Whoever is after you goes for it instead, and its marks land there. It lasts {STAYS} turns, or until something goes off on it."),
         "cup": ("Paper cup", 2, 0, "Takes the mark off one tile. Next turn it is a crystal of that element, to shove, throw or carry."),
         "string": ("Drawstring", 4, 2, "Draws the marks on the four tiles beside a tile together onto it, where they add up."),
         "weight": ("Paperweight", 2, 4, f"The marks on a tile and all round it wait {HOLD} turns longer. Whoever laid them stays open until they go off."),
         "stitch": ("Stitch", 3, 6, f"Sews the tile you stand on to a creature's. What goes off at one end goes off at both, once, within {STAYS} turns."),
         "lure": ("Cracker", 2, 0, f"A crack where you throw it, heard {CRACK} steps along the ground. Whoever hears it and does not see or feel you goes there to look. It wakes sleepers half as far off."),
         "mask": ("Scent mask", 2, 0, f"Your trail is gone, and for {MASKS} turns you leave none and smell of nothing. For whatever goes by its nose."),
         "dust": ("Forgetting dust", 3, 2, f"One creature forgets you and goes home. For {BLANK} turns nothing of you reaches it, and until it sleeps it notices you only from near by. What it has marked still goes off.")}


def short(a) -> str:
    return a.name.split(" of ")[0]


def gap(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Brews(Toy):
    name = "brews"

    @staticmethod
    def lent(g) -> dict:
        """{kind: how many} that cost nothing right now, known or not: a puzzle may lend some, and puts them here (web/puzzles/brews.py)."""
        return getattr(g.level, "lent", {})

    def price(self, g, kind) -> int:
        """What one takes of you now."""
        return 0 if kind in self.lent(g) else g.costs(MAKES[kind][1])

    # ---------------------------------------------------------------- what stands on the ground, and what becomes of it
    def place(self, g, rooms):
        if not hasattr(g, "brewed"):
            g.brewed, g.brews_boom = 0, None
            g.system("salvage").inventory(g).add({"scrap": START})

    def _double(self, g):
        return next((c for c, v in self.at(g).items() if v[0] == "double"), None)

    def aims(self, g, a):
        c = self._double(g)
        return c if c and a.allegiance == "monster" and getattr(a, "awake", False) and self._sights(g, a, c) else None

    @staticmethod
    def _sights(g, a, c) -> bool:
        return gap((a.x, a.y), c) <= 8 and g._sees((a.x, a.y), c)

    def leads(self, g, a) -> bool:
        """Whoever is after the double still goes by its own rule: it rests when it would rest, and goes where you went."""
        c = self.aims(g, a)
        return c is not None and g.prey(a) == c and bool((t := g.trade(a)) and t.plan(g, a))

    def turn(self, g):
        at, boom = self.at(g), next((f for f in reversed(g.fx) if f["t"] == "boom"), None)
        hit = {(x, y) for x, y, n, *_ in boom["tiles"] if n} if boom is not None and boom is not g.brews_boom else set()
        g.brews_boom, stood = boom, {(g.player.x, g.player.y), *((a.x, a.y) for a in g.actors)}
        for c in sorted(c for c in at if isinstance(c, tuple)):
            what, left, *held = at[c]
            at[c][1] -= 1
            if what == "cup":
                del at[c]
                if c not in g.loads:
                    g.system("structures").crystals[c], g.level.bodies[c] = 0, held[0]
            elif c in hit or c in stood or left < 2:
                del at[c]
                g.fx.append(dict(t="torn", at=[*c]))
        if sewn := at.get("stitch"):
            sewn[2] -= 1
            if hit & {*sewn[:2]} or not sewn[2]:
                self._sew(g, None)
                g.fx += [dict(t="torn", at=[*c]) for c in sewn[:2]]
        for kind, (name, _, need, line) in MAKES.items():
            if g.brewed < need <= g.relit:
                g.fx.append(dict(t="recipe", what=kind, name=name, line=line))
        g.brewed = g.relit

    def _sew(self, g, ends):
        """The law of this ground knows about it, so that every forecast does."""
        self.at(g).pop("stitch", None)
        if ends:
            self.at(g)["stitch"] = [*ends, STAYS + 1]       # this turn does not count
        g.level.sewn = (ends,) if ends else ()
        g.law = g.law._replace(sewn=g.level.sewn)

    # ---------------------------------------------------------------- what making one there would do
    def tiles(self, g, kind) -> list:
        """Every tile you could set this down on: in sight, not far, and clear if it is to stand there."""
        x, y = me = g.player.x, g.player.y
        off = {*g.steps, *g._gates} | (g._busy(("puzzles",)) - {me} if kind in ("double", "cup") else set())
        return [c for j in range(-FAR, FAR + 1) for i in range(-FAR, FAR + 1)
                if g.level.walkable(*(c := (x + i, y + j))) and c not in off and g._sees(me, c)]

    def would(self, g, kind, c, ahead=None) -> dict | None:
        """What changes, and what that does. None if it would do nothing, hurt you or trap you. `ahead` is `g.ahead()`, if you have it."""
        me, foes = (g.player.x, g.player.y), {(a.x, a.y): a for a in g.actors if a.allegiance == "monster"}
        ahead = g.ahead() if ahead is None else ahead
        was, first = (g.marks, g.law), (ahead or [{}])[0]
        new = getattr(self, f"_{kind}_at")(g, c, me, foes, first)
        if new is None:
            return None
        g.marks, g.law = new.get("marks", g.marks), g.law._replace(sewn=((me, c),)) if kind == "stitch" else g.law
        then = g.ahead() if (g.marks, g.law) != was else ahead
        g.marks, g.law = was
        full = {(a.x, a.y) for a in g.actors}
        if then and then[0].get(me, (0,))[0] or not survivable(me, then[1:], lambda t: g.level.walkable(*t) and t not in full):
            return None
        hurt = lambda gone: sum(g.feels(a, gone.get(t, (0,))[0]) for t, a in foes.items())
        due = next(((n, gone[c][0]) for n, gone in enumerate(then) if gone.get(c, (0,))[0]), None) if c in foes else None
        more = g.feels(foes[c], due[1], wait=due[0]) - max((g.feels(foes[c], gone.get(c, (0,))[0]) for gone in ahead), default=0) if due and due[0] else 0
        return dict(new, gain=hurt((then or [{}])[0]) - hurt(first), more=more, saves=first.get(me, (0,))[0] > 0, due=due, foe=foes.get(c))

    def _double_at(self, g, c, me, foes, first):
        if c == me or self._double(g) or first.get(c, (0,))[0]:
            return None
        who = [a for _, a in sorted(foes.items()) if getattr(a, "awake", False) and g.hostile(g.player, a) and self._sights(g, a, c)]
        return dict(who=who) if who else None

    def _cup_at(self, g, c, me, foes, first):
        if c not in g.marks or c in g.loads:
            return None
        was, power = g.marks, g.marks[c][0]
        g._sweep({c})
        marks, g.marks = g.marks, was
        return dict(marks=marks, holds=max(range(6), key=lambda e: power[e]))

    def _string_at(self, g, c, me, foes, first):
        pulled = [t for t in beside(c) if t in g.marks]
        return dict(marks=moved(g.marks, lambda t: c if t in pulled else t), pulled=pulled) if pulled and c != me and (c in foes or me in pulled) else None

    def _weight_at(self, g, c, me, foes, first):
        held = {t: 1 for t in sorted(g.marks) if gap(t, c) < 2}
        return dict(marks={t: (v, fuse + HOLD * (t in held), waited) for t, (v, fuse, waited) in g.marks.items()}, held=held) if held else None

    # ---- what they know of you
    @staticmethod
    def _ears(g) -> list:
        """Those in sight who would go for a crack, asleep or awake, and from which squares: [(who, {square: steps})]. The same all through one look at the page."""
        from web.toys.senses import ears, spot, wits
        sense, me, kept = g.sense, (g.player.x, g.player.y), g.__dict__.get("_ears")
        key = (g.turn, me, g.land)
        if kept and kept[0] == key and g.still is not None:
            return kept[1]
        busy, out = any(a.awake for a in g.holders.values()), []
        for a in sorted((a for a in g.actors if sense.minds(g, a) and spot(a) in g._eyes), key=lambda a: (gap(spot(a), me), a.x, a.y))[:4]:
            part = 1 if a.awake and not wits(a)["lost"] else 2 if a.awake or not busy else 4
            if (n := ears(a, CRACK, part)) and not (a.awake and sense.senses(g, a, part)):
                out.append((a, sense.carry(g, spot(a), min(n, gap(spot(a), me) + FAR + 2))))
        g._ears = (key, out)
        return out

    def _lure_at(self, g, c, me, foes, first):
        who = [a for a, far in self._ears(g) if 0 < far.get(c, 0)]
        return dict(who=who, hot=any(a.awake for a in who)) if who else None

    def _mask_at(self, g, c, me, foes, first):
        who = [a for _, a in sorted(foes.items()) if a.awake and g.sense.minds(g, a) and a.__dict__.get("wits", {}).get("how") in ("smell", "trail")]
        return dict(who=who, hot=bool(who)) if c == me and not g.sense.masked(g) else None

    def _dust_at(self, g, c, me, foes, first):
        a = foes.get(c)
        return dict(who=[a], hot=g.player.hp * 3 < g.player.max_hp) if a is not None and a.awake and not a.is_boss and g.sense.minds(g, a) and not a.__dict__.get("wits", {}).get("lost") else None

    def _stitch_at(self, g, c, me, foes, first):
        return {} if c in foes and not self.at(g).get("stitch") else None

    @staticmethod
    def words(kind, w) -> str:
        """What it does there, said short. Every number in it is what the ground will show."""
        clear = ", and you are clear" if w["saves"] else ""
        n, hit = w["due"] or (0, 0)
        due = f"{hit} {'this turn' if not n else 'next turn' if n < 2 else f'in {n + 1} turns'}{" if it stays" * bool(n and toy("shy").wary(w["foe"]))}" if hit else ""
        if kind == "double":
            who = w["who"]
            return f"{short(who[0])}{f' and {len(who) - 1} more go' if len(who) > 1 else ' goes'} for it, not you"
        if kind == "lure":
            who = w["who"]
            return f"a crack, heard {CRACK} steps off. {short(who[0])[0].upper()}{short(who[0])[1:]}{f' and {len(who) - 1} more go' if len(who) > 1 else ' goes'} there"
        if kind == "mask":
            return f"no trail for {MASKS} turns" + (f". {short(w['who'][0])} loses yours" if w["who"] else "")
        if kind == "dust":
            return f"{short(w['who'][0])} forgets you and goes home"
        if kind == "cup":
            return f"catch the {ELEMENTS[w['holds']]}{clear}. Next turn it is a crystal"
        if kind == "string":
            return f"draw {len(w['pulled'])} mark{'s' * (len(w['pulled']) > 1)} " + (f"under {short(w['foe'])}" + f": {due}" * bool(due) if w["foe"] else "onto one tile") + clear
        if kind == "weight":
            return f"{len(w['held'])} mark{'s wait' if len(w['held']) > 1 else ' waits'} {HOLD} turns longer{clear}"
        return f"sew your tile to {short(w['foe'])}'s: " + (due or "what goes off here hits it too")

    def options(self, g) -> list:
        """Everything you could make now, and where, the best first: [kind, x, y, words, is it pressing, how good, and of a crack who hears it]."""
        have, out, ahead = g.system("salvage").inventory(g).total(), [], g.ahead()
        up, me = [a for a in g.actors if a.allegiance == "monster" and getattr(a, "awake", False)], (g.player.x, g.player.y)
        # a step off your tile is free: staying is worth paying for if there is no such step, or somebody beside you to strike
        stay = bool(ahead) and ahead[0].get(me, (0,))[0] > 0 and (any(gap((a.x, a.y), me) == 1 for a in up) or not any(g.haven((me[0] + i, me[1] + j)) for i, j in CLOCK))
        for kind, (_, _, need, _) in MAKES.items():
            if kind not in self.lent(g) and (g.relit < need or have < self.price(g, kind)) or not (up if kind in ("double", "stitch", "dust", "mask") else self._ears(g) if kind == "lure" else g.marks):
                continue
            near = sorted(self.tiles(g, kind), key=lambda c: (g.actor_at(*c) is None, gap(c, me)))
            for c in near[:81 if len(g.marks) < 40 else 16]:       # with the whole floor marked, only what is close and who is there
                if w := self.would(g, kind, c, ahead):
                    out.append([kind, *c, self.words(kind, w), w["gain"] > 0 or w["saves"] and stay or w.get("hot", False), self._good(g, kind, c, w, up, stay), *([w["who"]] if kind == "lure" else [])])
        return sorted(out, key=lambda o: (-o[5], o[2], o[1], o[0]))

    def _good(self, g, kind, c, w, up, stay) -> float:
        """What to put first. It only sorts, and promises nothing."""
        me = g.player.x, g.player.y
        if kind in ("lure", "mask", "dust"):       # a crack is for those who do not know where you are; the dust for when it has gone badly
            return {"lure": 3 * sum(a.awake for a in w["who"]), "mask": 4 * len(w["who"]), "dust": 5 * (g.player.hp * 3 < g.player.max_hp)}[kind] - MAKES[kind][1] - .1 * abs(gap(c, me) - FAR)
        good = w["gain"] + .7 * w["more"] + (6 + (kind == "weight")) * (w["saves"] and stay) - .1 * gap(c, me) - MAKES[kind][1]
        if kind == "double":                       # best where the next attack lands on somebody else, and not on you
            at = self.at(g)
            at[c] = ["double", STAYS]
            for a in w["who"]:
                drawn = {} if a.is_boss or a.open > 0 or a.wind else g._drawn(a, a.score[0][0])
                good += 3 * bool(drawn) - 5 * (me in drawn) + sum(4 for o in up if o is not a and (o.x, o.y) in drawn)
            del at[c]
        return good

    # ---------------------------------------------------------------- the page, and your hand
    def strike(self, g):
        out = {}
        for kind, x, y, words, hot, good, *_ in self.options(g):
            if good > 0 and len(out) < 2:
                out.setdefault(kind, ["w", "use", [self.name, [kind, x, y]], f"{MAKES[kind][0]}, {self.price(g, kind)} matter: {words}", hot])
        return [*out.values()]

    def hand(self, arg):
        return "lay"

    def do(self, g, arg):
        if not (isinstance(arg, list) and len(arg) == 3 and isinstance(arg[0], str) and arg[0] in MAKES and all(type(v) is int for v in arg[1:])):
            return None
        g._arrive()
        kind, c, bag = arg[0], tuple(arg[1:]), g.system("salvage").inventory(g)
        name, _, need, _ = MAKES[kind]
        price = self.price(g, kind)
        lent = self.lent(g)
        if kind not in lent and (g.relit < need or bag.total() < price):
            return g.log(f"You cannot make a {name.lower()} yet." if g.relit < need else f"A {name.lower()} takes {price} matter.")
        w = self.would(g, kind, c) if c in self.tiles(g, kind) else None
        if w is None:
            return g.log(f"A {name.lower()} would do you no good there.")
        from runtime.game import _spend_matter     # the engine loads after this file
        if kind not in lent:
            _spend_matter(bag, price)
        elif lent[kind] > 1:
            lent[kind] -= 1
        else:
            del lent[kind]
        g.made(kind)
        g.marks, me = w.get("marks", g.marks), (g.player.x, g.player.y)
        if kind == "double":
            self.at(g)[c] = ["double", STAYS + 1]
        elif kind == "cup":
            self.at(g)[c] = ["cup", 1, w["holds"]]
        elif kind == "stitch":
            self._sew(g, (me, c))
        elif kind == "lure":
            g.emit("noise", pos=c, volume=CRACK)
        elif kind == "mask":
            g.masked = g.turn + MASKS + 1
        elif kind == "dust":
            g.sense.forget(g, w["foe"], BLANK)
        elif kind == "string" and (by := next((g.signed[t] for t in w["pulled"] if t in g.signed), None)):
            g.signed[c] = by                       # still whoever's it was
        g.fx.append(dict(t="made", what=kind, at=[*c], me=[*me], of=[[*t] for t in w.get("pulled", w.get("held", ()))]))
        if w["due"] and kind in ("string", "stitch"):       # a mark lies there now that did not
            g.fx.append(dict(t="lay", a=0, what=max(range(6), key=lambda e: g.marks.get(c, g.marks.get(me, ((0,) * 6,)))[0][e]), tiles=[[*c, 0]]))
        g.pass_turn()
        return None

    def show(self, g, known):
        from web.relight import tag
        at, lent = self.at(g), self.lent(g)
        return dict(makes=[[k, name + " (lent)", 0, line, 0] if k in lent else [k, name, self.price(g, k), line, max(0, need - g.relit)] for k, (name, _, need, line) in MAKES.items()], ways=[o[:5] + [[tag(a) for a in who] for who in o[6:]] for o in self.options(g)],
                    double=next(([*c, at[c][1]] for c in [self._double(g)] if c in known), None), stitch=at.get("stitch"))


TOYS = (Brews,)
