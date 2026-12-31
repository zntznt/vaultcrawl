"""Your body, and what becomes of it.

Your life is spread over four parts: head, arms, torso and legs. What you did in the turn a blow lands says which part it finds: an art, the head; anything done with
your hands, the arms; a step, the legs; standing still, the torso. What one part cannot take goes on into the torso, and then into the rest. Nobody dies of one part.

A part that comes to nothing is injured, and holds less life until that has healed. Coming to nothing again makes it worse:

    light      a quarter of its life is shut. It is gone when two more rooms are lit, or by its cure
    serious    half of it. Only its cure ends it
    grave      all of it. No cure is enough then: a workbench binds you a new part, out of one of your powers, and that power is gone

For a serious or a grave one there is another way, if you are lucky. Those who came before you lie about the hall, and they were books like you: what was never injured of
them is still good, in the last few graves. Which parts those are you read there, and not before. A part is taken once, and yours stays in its place.

The one law of injuries: the key you press does what it says. An injury never moves you, never takes your turn, never uses what you carry and never shows you
anything that is not so. It puts a price on something, or shows you less, and it lets you do something you could not do before. What others do to you is another matter.

    Hushed         you are not told who comes after you or who is behind a door; and nobody hears your steps or your blows. A great noise beside you ends it
    Smouldering    a crystal you pick up becomes fire; your blows leave fire under what they hit, and a weed in reach can be lit like grass. Water ends it
    Loose Page     one of your powers sleeps. Lay the page on the floor: within three squares of it that power counts double. Creatures go for it. Thread ends it, or a workbench
    Stutter        steps do not add up to a run; but you can blink two squares, over whatever is between. Working a machine ends it

And before anything is injured, there is what the ground leaves on you. Where an attack has just gone off, its elements lie for two more turns, and whoever ends a turn there
has them on them. While you have one, ONE thing you do costs 1 life, out of the part that does it. The page says so before you do it, and it never takes your last:

    fire      standing still                               water   throwing, laying or making something
    charge    striking                                     acid    picking up, lifting, shoving or pulling
    ice       a step straight after another step           light   nothing. But you are seen from further off, and it clings for longer

Caught by the same element again before it is gone, you pay 1 more for that thing, and then 1 more: ground that is safe to stand on is not free to stay on.
What undoes an element on the ground undoes it on you, and any water puts fire out. Once nobody is after you and nothing is marked, all but light is gone. The arts, the
machines and a blink cost nothing, ever: they are the way round all six.

Creatures, beasts and your own carry it as you do, and the ground answers whoever carries something over it, you too (`Body._answers`): fire lights dry grass and weeds under
them, water leaves the square wet. So whoever is alight outruns the fire at its heels, or stops, and is caught by it.

What kind of harm brought a part to nothing says which injury it gets. The four above come from a blow, a throw, or an element none of the others in web/ills/ has claimed.
"""
from __future__ import annotations

from web.ills import ILLS, UNSEEN
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, add, pair
from web.toys import Toy

PARTS = ("head", "arms", "torso", "legs")
SHUT = {0: 0, 1: 1 / 4, 2: 1 / 2, 3: 1}
WORDS = ("", "light", "serious", "grave")
SOUND, DUST = "Still whole: ", 3        # how a grave says what is good in it, and how many of the last graves still have anything
ROOMS = 2                             # rooms lit until a light one is gone
LOUD, BY = 10, 2                      # how great a noise, and how near, opens your ears again
EMBER, TRACE = 2, 2                   # the fire your blows leave, and the charge that stays where you blinked from
FLAME = 3                             # and what somebody alight sets under them: twice that, for it needs dry grass
AGAIN = 4                             # turns until you can blink again
REACH, COST = 3, 2                    # how far from its page a power works, and what sewing it in takes at a workbench
ONCE = {"groceries", "arch", "bench", "rack", "figure"}      # powers that were given to you on the spot, and cannot sleep
FROM = {"head": "hushed", "arms": "smoulder", "torso": "loose", "legs": "stutter"}
INJURIES = {
    "hushed": ("Hushed", "You are not told who comes after you, or who is behind a door.", "Nobody hears your steps or your blows.", "a bell, a cracker or another great noise within two squares of you"),
    "smoulder": ("Smouldering", "A crystal you pick up becomes fire.", "Your blows leave fire under what they hit, and you can light weeds as you light grass.", "standing in water"),
    "loose": ("Loose Page", "One of your powers sleeps.", "Lay its page on the floor, and within three squares of it that power counts double. Creatures go for it.", "a thread of the tailor's, or a workbench and 2 matter"),
    "stutter": ("Stutter", "Steps do not add up to a run.", f"Every {AGAIN} turns you can blink two squares, over whatever is between. It leaves charge where you were.", "working a machine"),
    **{k: (i.name, i.takes, i.gives, i.ends) for k, i in ILLS.items()},
}
BROUGHT = {(i.part, e): k for k, i in ILLS.items() for e in i.by}
DEEPEST = 3                           # and how many times over, once it has caught you again and again
FRESH, PRICE = 2, 1                   # turns for which the ground keeps what has gone off on it, and what the deed costs that an element asks for
STAYS = {FIRE: 3, WATER: 3, CHARGE: 3, ICE: 3, ACID: 3, LIGHT: 9}      # turns for which it stays on you
CALM = 9                              # LEASH in web/relight.py: with nobody awake so near, and nothing marked, it is over
FURTHER = 4                           # squares further off from which you are seen with light on you
LIKE = {"hurl": "lay", "throw": "lay"}                # to throw what you hold is to throw. Only an injury may tell them apart
ASKS = {FIRE: "still", WATER: "lay", CHARGE: "strike", ICE: "step", ACID: "take"}
SAYS = {FIRE: "Standing still", WATER: "Throwing, laying or making something", CHARGE: "Striking", ICE: "A step straight after a step", ACID: "Picking up, lifting, shoving or pulling"}
LEAVES = {FIRE: " Dry grass and weeds you end a turn in catch fire from you.", WATER: " The square you end a turn on is left wet."}
DOES = {"still": "torso", "step": "legs"}                             # the rest is done with your hands
WAYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}


def shares(whole) -> dict:
    n = whole // 5
    return dict(head=n, arms=n, torso=whole - 3 * n, legs=n)


class Body(Toy):
    name = "body"

    # ---------------------------------------------------------------- the four parts
    def of(self, g) -> dict:
        """What you are made of. Others give and take life as a plain number: whatever they did since this was last asked is shared out here."""
        p = g.player
        f = g.__dict__.get("flesh")
        if f is None:
            f = g.flesh = dict(has=shares(p.max_hp), ill={}, whole=p.max_hp, max=p.max_hp, base=p._base_max_hp, page=None, blink=0, on={})
        if p._base_max_hp != f["base"] or p.max_hp != f["max"]:
            f["whole"] = f["whole"] + p._base_max_hp - f["base"] if p._base_max_hp != f["base"] else p.max_hp
            f["base"] = p._base_max_hp
            self._fit(g, f)
        if d := max(0, p.hp) - sum(f["has"].values()):
            self._share(f, d) if d > 0 else self._take(f, "torso", -d)
        return f

    @staticmethod
    def holds(f, part) -> int:
        """The most life this part can hold as it is."""
        n = shares(f["whole"])[part]
        return n - -int(-n * SHUT[f["ill"][part]["bad"]] // 1) if part in f["ill"] else n

    def _fit(self, g, f):
        """Your most life, once an injury has come or gone."""
        for part in PARTS:
            f["has"][part] = min(f["has"][part], self.holds(f, part))
        g.player.max_hp = f["max"] = max(1, sum(self.holds(f, part) for part in PARTS))
        g.player.hp = min(g.player.hp, f["max"])

    def _share(self, f, n):
        """Life comes back where most is missing."""
        for _ in range(n):
            part = max(PARTS, key=lambda q: ((c := self.holds(f, q)) and (c - f["has"][q]) / c, -PARTS.index(q)))
            if f["has"][part] >= self.holds(f, part):
                return
            f["has"][part] += 1

    @staticmethod
    def _take(f, part, n) -> list:
        """`n` life out of this part, then the torso, then whatever has most. Which of them came to nothing by it."""
        out = []
        for q in dict.fromkeys((part, "torso", *sorted(PARTS, key=lambda q: -f["has"][q]))):
            d = min(n, f["has"][q])
            f["has"][q] -= d
            n -= d
            if d and not f["has"][q]:
                out.append(q)
        return out

    def part(self, g) -> str:
        """Which part a blow finds if it lands now."""
        does = self.does(g)
        return does if does in PARTS else DOES.get(does, "arms")

    @staticmethod
    def does(g) -> str:
        """What you did this turn: strike, lay or take; the part it was done with, if no element asks anything for it; or else a step, or standing still."""
        return g.deed or ("step" if g.at and g.at != (g.player.x, g.player.y) else "still")

    # ---------------------------------------------------------------- what the ground leaves on you
    def price(self, g, does) -> int:
        """What it costs you to do this now. You are told beforehand."""
        f = g.__dict__.get("flesh") or {}
        n = max((self.deep(f, e) for e in f.get("on", {}) if ASKS.get(e) == LIKE.get(does, does)), default=0) if does and (does != "step" or g.run) else 0
        n += sum(i.price(g, does) for i in self.has(g)) if does else 0
        return max(0, min(n, g.player.hp - 1))

    @staticmethod
    def deep(f, e) -> int:
        """What this element on you asks: more for every time it has caught you again before it was gone."""
        return PRICE * f.get("deep", {}).get(e, 1)

    def pays(self, g):
        """At once, before anything goes off."""
        does = self.does(g)
        if n := self.price(g, does):
            e = next((e for e in sorted(g.flesh["on"], key=lambda e: -self.deep(g.flesh, e)) if ASKS.get(e) == LIKE.get(does, does) and (does != "step" or g.run)), None)
            f, part = self.of(g), self.part(g)
            gone = self._take(f, part, n)
            g.player.hp -= n
            why = ([] if e is None else [f"{ELEMENTS[e]} on you"]) + [i.name for i in self.has(g) if i.price(g, does)]
            g.fx.append(dict(t="body", what="price", part=part, e=ELEMENTS[e] if e is not None else "", n=n))
            g.log(f"That cost you {n}: {' and '.join(why)}.")
            for q in gone:
                self._harm(g, f, q, 0 if e is None else 1 << e)
        g.stood = does == "still"
        for i in self.has(g):
            i.did(g, does)

    def fresh(self, g) -> dict:
        """{tile: [the elements that lie there, turns left]}: where something has just gone off."""
        return self.at(g).setdefault("fresh", {})

    def lit(self, g) -> int:
        """How much further off you are seen."""
        return FURTHER * (LIGHT in (g.__dict__.get("flesh") or {}).get("on", {}))

    def _carries(self, g, on, at, over=63) -> dict:
        """What is on somebody who ends the turn here: one turn less of what was, and then what lies there. One law for you and for everybody else."""
        on, lies = {e: n - 1 for e, n in on.items() if n > 1}, self.fresh(g)
        for e in range(6) if at in lies and at not in g._town_tiles else ():
            if lies[at][0] & over & 1 << e:
                if pair(e) in on:
                    del on[pair(e)]
                else:
                    on[e] = STAYS[e]
        if FIRE in on and at in g.wet():
            del on[FIRE]
        return on

    def _clings(self, g, f, me):
        """The end of a turn: what is on you, and on everybody else. Under the umbrella only what reaches up to you."""
        from web.toys import TOYS
        from web.toys.beings import UP
        over = UP if next(t for t in TOYS if t.name == "beings").on(g, "drift") else 63
        on, lies, deep = self._carries(g, f["on"], me, self.sticks(g, over)), self.fresh(g), f.get("deep", {})
        again = {e: min(DEEPEST, deep.get(e, 1) + 1) if e in f["on"] else 1 for e, n in on.items() if n == STAYS[e]}
        f["calm"] = not g.marks and not any(a.awake and g.hostile(g.player, a) and max(map(abs, g.off((a.x, a.y), me))) <= CALM for a in g.actors if hasattr(a, "awake"))
        if f["calm"]:
            on = {e: n for e, n in on.items() if e == LIGHT}
        for e in sorted(on.keys() - f["on"].keys()):
            g.fx.append(dict(t="body", what="on", e=ELEMENTS[e]))
        f["on"], f["deep"] = on, {e: again.get(e, deep.get(e, 1)) for e in on}
        for a in g.actors:                         # they carry only what the ground answers to: the rest asks nothing of them
            if getattr(a, "on", None) or (a.x, a.y) in lies:
                a.on = {e: n for e, n in self._carries(g, getattr(a, "on", {}), (a.x, a.y)).items() if e in (FIRE, WATER)}
        self._answers(g, me, on)
        for a in g.actors:
            self._answers(g, (a.x, a.y), getattr(a, "on", None))
        for c in [*lies]:
            lies[c][1] -= 1
            if not lies[c][1]:
                del lies[c]

    @staticmethod
    def _answers(g, at, on):
        """The ground answers whoever carries something over it: fire lights dry grass and weeds under them, with the turn after next, and water leaves the
        square wet. Only while you keep a way out, and never on a square that is marked or that the fire comes to by itself.
        ponytail: fire and water alone. Charge in water would strike whoever stands there again and again, and needs a rule of its own."""
        if not on or at in g._town_tiles or at in g.steps or at in g._gates or at in g.marks:
            return
        floor = g.wet()
        if WATER in on and at not in floor and at not in floor.ice:
            g.system("reactions").add_prop(*at, "wet")
            if not g.fair():
                g.system("reactions").clear_prop(*at, "wet")
        elif FIRE in on and at in floor.grass and at not in floor and at not in floor.ice and not any(gone.get(at, (0, 0))[1] >> FIRE & 1 for gone in g.ahead()):
            marks = dict(g.marks)
            add(marks, at, FIRE, FLAME, 2)
            if g.fair(marks):
                g.marks = marks
                g.fx.append(dict(t="lay", a=0, what=FIRE, tiles=[[*at, 0]]))

    @staticmethod
    def has(g) -> list:
        """The injuries of web/ills/ you have, in the order of the parts."""
        ill = (g.__dict__.get("flesh") or {}).get("ill", {})
        return [ILLS[ill[q]["what"]] for q in PARTS if q in ill and ill[q]["what"] in ILLS]

    def sees(self, g, seen, at) -> set:
        for i in self.has(g):
            seen = i.sees(g, seen, at)
        return seen

    def rest(self, g, n) -> int:
        for i in self.has(g):
            n = i.rest(g, n)
        return n

    def told(self, g, marks) -> list:
        """These marks as the page is told of them. Where something is left out, their order does not tell it either."""
        for i in self.has(g):
            marks = sorted((i.told(g, m) for m in marks), key=lambda m: (m[1], m[0]))
        return marks

    def whole(self, g, c) -> tuple:
        """Is it said of a mark on this square when it goes off, and of what it is made? Whatever else would give it away asks here."""
        m = self.told(g, [[*c, 1, 1, 1, 0, False]])[0]
        return bool(m[2]), m[4] != UNSEEN

    def sticks(self, g, what) -> int:
        """Which of these elements (as bits) get to you from the ground, past what ails you."""
        for i in self.has(g):
            what = i.clings(g, what)
        return what

    def ash(self, g) -> set:
        return {c for i in self.has(g) for c in i.ash(g)}

    def wounds(self, g, n, what=0):
        """You lose `n` life, by these elements. `Relit._wound` has seen to everything that makes it less."""
        f, part = self.of(g), self.part(g)
        gone = self._take(f, part, n)
        g.player.hp -= n
        g.fx.append(dict(t="body", what="hit", part=part))
        for q in gone if g.player.hp > 0 else ():
            self._harm(g, f, q, what)

    def yields(self, g) -> tuple:
        """What gives way when you are thrown out: (part, how much life that is). Never your last."""
        has = self.of(g)["has"]
        part = next((q for q in ("legs", "torso", "arms", "head") if has[q]), "legs")
        return part, min(has[part], g.cap(), max(0, g.player.hp - 1))

    def lame(self, g, by):
        """You are thrown out, and something in you does not come through it. A copy of you may take your place."""
        from web.relight import tag
        if g.standins:
            g.standins -= 1
            return g._pop("figure")
        f, (part, n) = self.of(g), self.yields(g)
        f["has"][part] -= n
        g.player.hp -= n
        g.fx += [dict(t="hit", a=0, b=tag(g.player), at=[g.player.x, g.player.y], n=n, link=0, by=by.name, how="throw", what=0), dict(t="body", what="hit", part=part)]
        g.log(f"{by.name} hits you for {n}.", ambient=True)
        self._harm(g, f, part)

    def _harm(self, g, f, part, what=0):
        """This part came to nothing, by these elements (as bits)."""
        had = f["ill"].get(part)
        if had:
            had["bad"], had["lit"] = min(3, had["bad"] + 1), g.relit
        else:
            f["ill"][part] = had = dict(what=next((BROUGHT[part, e] for e in range(6) if what >> e & 1 and (part, e) in BROUGHT), FROM[part]), bad=1, lit=g.relit, turn=g.turn)
            if had["what"] == "loose":
                self._loosen(g, f)
            elif had["what"] in ILLS:
                ILLS[had["what"]].begins(g)
        self._fit(g, f)
        name, takes, gives, _ = INJURIES[had["what"]]
        if had["what"] == "loose":
            takes = f"{self._called(f['page'])} sleeps." if f["page"] else "You have no power yet that could come loose."
        g.fx.append(dict(t="body", what="ill", part=part, name=name, bad=had["bad"], say=f"{takes} {gives}" if had["bad"] == 1 else f"Your {part} came to nothing again: {WORDS[had['bad']]} now, and {'it holds no life any more' if had['bad'] > 2 else 'it holds half its life'}."))
        g.log(f"Your {part}: {name}, {WORDS[had['bad']]}.")

    def light(self, g) -> list:
        """The parts that are injured lightly."""
        return [q for q in PARTS if self.of(g)["ill"].get(q, {}).get("bad") == 1]

    def heal(self, g, part, why):
        f = self.of(g)
        if f["ill"][part]["what"] in ILLS:
            ILLS[f["ill"][part]["what"]].over(g)
        name = INJURIES[f["ill"].pop(part)["what"]][0]
        if name == "Loose Page" and f["page"]:
            self._works(g, f["page"], 1)
            f["page"] = None
        self._fit(g, f)
        g.fx.append(dict(t="body", what="well", part=part, name=name, say=f"{why} Your {part} {'are' if part[-1] == 's' else 'is'} whole again."))
        g.log(f"{name} is over. {why}")

    def ails(self, g, what) -> bool:
        return any(i["what"] == what for i in (g.__dict__.get("flesh") or {}).get("ill", {}).values())

    def deaf(self, g) -> bool:
        """You are told nothing you would have to hear. With the long ears on you hear all the same."""
        return self.ails(g, "hushed") and g.system("effects").worn != "hush"

    def curable(self, g, what):
        """The part that has this, if there is still something to be done about it."""
        return next((q for q, i in self.of(g)["ill"].items() if i["what"] == what and i["bad"] < 3), None)

    # ---------------------------------------------------------------- the page that came loose
    @staticmethod
    def _called(page) -> str:
        from web.relight import BOONS
        return BOONS[page["kind"]][0]

    @staticmethod
    def _works(g, page, times):
        """How many times over the power on this page counts now: 0 asleep, 1 as it was, 2 near its page."""
        if d := (times - page["on"]) * page["n"]:
            g.boons[page["kind"]] += d
            if not g.boons[page["kind"]]:
                del g.boons[page["kind"]]
        page["on"] = times

    def _loosen(self, g, f, kind=None):
        can = [k for k, n in g.boons.items() if n > 0 and k not in ONCE]
        if can and f["page"] is None:
            kind = kind if kind in can else g.last_boon if g.last_boon in can else can[-1]
            f["page"] = dict(kind=kind, n=g.boons[kind], on=1, at=None, land=None, who=None)
            self._works(g, f["page"], 0)

    def near(self, g, page) -> bool:
        return page["at"] is not None and page["who"] is None and page["land"] == (g.land, g.current_z) and max(map(abs, g.off(page["at"], (g.player.x, g.player.y)))) <= REACH

    def lying(self, g):
        """Where your page lies on this ground, or None."""
        page = (g.__dict__.get("flesh") or {}).get("page")
        return page["at"] if page and page["at"] and page["who"] is None and page["land"] == (g.land, g.current_z) else None

    def entered(self, g, c):
        if self.lying(g) == c:
            g.flesh["page"].update(at=None, land=None)
            g.fx.append(dict(t="body", what="page", at=[*c], say="You have your page back."))
            self._works(g, g.flesh["page"], 0)
        for i in self.has(g):
            i.entered(g, c)

    def lies(self, g, c):
        return f"your page of {self._called(g.flesh['page'])}" if self.lying(g) == c else ""

    def aims(self, g, a):
        """A page on the floor is something to have: whoever is nearer to it than to you goes for that."""
        c, here = self.lying(g), (a.x, a.y)
        if not c or a.is_boss or not g.sense.minds(g, a):
            return None
        far = lambda b: max(map(abs, g.off(here, b)))
        return c if far(c) < far((g.player.x, g.player.y)) and far(c) <= 6 else None

    def blown(self, g, gone):
        """An attack that lands on it is a hand on it."""
        self.fresh(g).update({t: [what[1], FRESH + 1] for t, what in gone.items() if what[1] and t not in g._town_tiles and g.level.walkable(*t)})
        for i in self.has(g):
            i.blown(g, gone)
        for c in gone.keys() & self.at(g).get("ash", {}).keys():
            del self.at(g)["ash"][c]               # and blows ash away
        c = self.lying(g)
        a = g.went.get(c) if c in gone else None
        if a is not None and a in g.actors and a.hp > 0 and a.allegiance == "monster":
            g.flesh["page"]["who"] = a
            g.fx.append(dict(t="body", what="took", at=[*c], say=f"{a.name.split(' of ')[0]} has your page. Fell it, or win it over, and the page falls."))

    # ---------------------------------------------------------------- the turn
    def settled(self, g):
        f = self.of(g)
        me, page = (g.player.x, g.player.y), f["page"]
        f["blink"] = max(0, f["blink"] - 1)
        self._clings(g, f, me)
        if page and page["who"] is not None:
            a = page["who"]
            if a in g.actors and a.allegiance == "monster":
                page.update(at=(a.x, a.y), land=(g.land, g.current_z))
            elif page["land"] == (g.land, g.current_z):
                page["who"] = None
                g.fx.append(dict(t="body", what="fell", at=[*page["at"]], say="Your page lies where it fell."))
        if page:
            self._works(g, page, 2 if self.near(g, page) else 0)
        for i in self.has(g):
            i.turns(g)
        for part, i in [*f["ill"].items()]:
            if i["turn"] == g.turn or i["bad"] > 2:
                continue
            what = i["what"]
            if what in ILLS and (why := ILLS[what].settled(g)):
                self.heal(g, part, why)
            elif what == "smoulder" and me in g.wet():
                self.heal(g, part, "The water put it out.")
            elif what == "hushed" and self._roars(g, me):
                self.heal(g, part, "That was loud enough to get through.")
            elif what == "stutter" and g.deed_rig:
                self.heal(g, part, "The machine took the charge out of you.")
            elif i["bad"] == 1 and g.relit - i["lit"] >= ROOMS and not (what == "loose" and page and page["at"] or what in ILLS and ILLS[what].keeps(g)):
                self.heal(g, part, f"{ROOMS} rooms have been lit since.")

    @staticmethod
    def _roars(g, me) -> bool:
        from web.toys.senses import LOUD as SOUNDS
        field = g.system("senses")
        made = [((x, y), v) for x, y, v, left in field.sounds if left > 1] if field else []
        made += [(tuple(e[SOUNDS[e["t"]][0]]), SOUNDS[e["t"]][1]) for e in g.fx if e["t"] in SOUNDS]
        return any(v >= LOUD and max(map(abs, g.off(c, me))) <= BY for c, v in made)

    # ---------------------------------------------------------------- what you can do that you could not before
    def blinks(self, g) -> dict:
        """{way: where you would be}: two squares, over anybody and anything but rock and what is shut."""
        if not self.ails(g, "stutter") or g.flesh["blink"]:
            return {}
        x, y = g.player.x, g.player.y
        out = {}
        for k, (i, j) in WAYS.items():
            mid, to = g.lap((x + i, y + j)), g.lap((x + 2 * i, y + 2 * j))
            if (g.level.walkable(*mid) or mid in g.rigs) and g.level.walkable(*to) and g.actor_at(*to) is None and not {mid, to} & {*g.steps, *g._gates}:
                out[k] = to
        return out

    @staticmethod
    def _floor(g, c) -> bool:
        return c not in g.steps and c not in g._gates

    def benches(self, g) -> bool:
        me = (g.player.x, g.player.y)
        return any(max(map(abs, g.off(me, c))) <= 1 for c in g.system("machines").fabricators)

    def binds(self, g) -> list:
        """[(part, power)]: what a workbench can bind anew, and out of what. A page that is loose cannot be given up."""
        f = self.of(g)
        page = f["page"] and f["page"]["kind"]
        return [(q, k) for q in PARTS if f["ill"].get(q, {}).get("bad", 0) > 2 for k, n in g.boons.items() if n > 0 and k not in ONCE and k != page] if self.benches(g) else []

    def bind(self, g, part, kind):
        from web.relight import BOONS
        g.boons[kind] -= 1
        if not g.boons[kind]:
            del g.boons[kind]
        self.heal(g, part, f"Bound anew, out of {BOONS[kind][0]}.")
        g.deed = "arms"
        g.wait(False)

    def epitaph(self, g) -> str:
        """What is still good of you as you die: what was not injured, and is not what the last blow found."""
        sound = [q for q in PARTS if q not in self.of(g)["ill"] and q != self.part(g)]
        return SOUND + ", ".join(sound) + "." if sound else "Nothing of you is whole."

    @staticmethod
    def buried(g, c) -> list:
        """The parts still to be had from this grave: only the last few have not gone to dust."""
        graves = getattr(g, "_graves", {})
        if c not in list(graves)[:DUST]:
            return []
        line = next((w for w in reversed(graves[c].split("\n")) if w.startswith(SOUND)), "")
        return [q for q in PARTS if q in line[len(SOUND):].rstrip(".").split(", ") and (c, q) not in g.__dict__.get("robbed", ())]

    def spares(self, g, c) -> list:
        """And of those, the ones you need."""
        return [q for q in self.buried(g, c) if self.of(g)["ill"].get(q, {}).get("bad", 0) > 1]

    def hopes(self, g) -> list:
        """The graves that may have what you need: you have not read them, or you have, and they do."""
        if not any(i["bad"] > 1 for i in (g.__dict__.get("flesh") or {}).get("ill", {}).values()):
            return []
        return [c for c in list(getattr(g, "_graves", {}))[:DUST] if c not in g.__dict__.get("read", ()) or self.spares(g, c)]

    def rob(self, g, c, part):
        g.__dict__.setdefault("robbed", set()).add((c, part))
        self.heal(g, part, f"You took the {part} of who you were, and left yours.")
        g.deed = "arms"
        g.wait(False)

    def _offers(self, g, fight) -> list:
        f, out = g.__dict__.get("flesh"), []
        if not f or not f["ill"]:
            return out
        me, page = (g.player.x, g.player.y), f["page"]
        if (g.ahead() or [{}])[0].get(me, (0,))[0] and (safe := next((k for k, c in self.blinks(g).items() if g.haven(c)), None)):
            out.append(["e", "use", [self.name, ["blink", safe]], "Blink two squares, clear of this", True])
        if page and page["at"] is None and fight and self._floor(g, me):
            out.append(["e", "use", [self.name, ["lay"]], f"Lay down the page of {self._called(page)}: within {REACH} squares of it that counts double", False])
        if page and page["at"] is None and not fight and self.curable(g, "loose") and self.benches(g) and g.system("salvage").inventory(g).total() >= COST:
            out.append(["e", "use", [self.name, ["sew"]], f"Sew the page of {self._called(page)} back in at the workbench, for {COST} matter", True])
        if not fight and (new := self.binds(g)):
            out.append(["e", "bind", None, f"Bind your {' or '.join(dict.fromkeys(q for q, _ in new))} anew, out of one of your powers", True])
        out += [["g", "goto", [*w[0]], w[1], False] for i in self.has(g) if not fight and (w := i.walk(g))]
        return out + [["e", "use", [self.name, [i.key, *arg]], says, hot] for i in self.has(g) for arg, says, hot in i.offers(g, fight)]

    def strike(self, g):
        return self._offers(g, True)

    def can(self, g):
        return self._offers(g, False)

    def hand(self, arg):
        if isinstance(arg, list) and arg and isinstance(arg[0], str) and arg[0] in ILLS:
            return ILLS[arg[0]].hand(arg[1:])
        return "lay" if arg == ["lay"] else ""

    def do(self, g, arg):
        if not (isinstance(arg, list) and arg and all(isinstance(v, str) for v in arg)):
            return
        f, me = self.of(g), (g.player.x, g.player.y)
        what, which, page = arg[0], arg[-1], f["page"]
        if what in ILLS:
            return ILLS[what].do(g, arg[1:]) if self.ails(g, what) else g.log("There is nothing like that to do now.")
        if what == "blink":
            if (to := self.blinks(g).get(which)) is None:
                return g.log("You cannot blink there." if self.ails(g, "stutter") else "Your legs do as they are told, one square at a time.")
            g._arrive()
            g._sow("blink", (me, CHARGE, TRACE))
            g.player.x, g.player.y = to
            f["blink"], g.run, g.phased, g.deed = AGAIN, 0, True, "legs"
            g.fx.append(dict(t="body", what="blink", at=[*me], to=[*to]))
            g.pass_turn()
            if g.alive:
                from web.toys import TOYS
                for toy in TOYS:
                    toy.entered(g, to)
        elif what == "lay" and page and page["at"] is None and self._floor(g, me):
            page.update(at=me, land=(g.land, g.current_z), who=None)
            self._works(g, page, 2)
            g.fx.append(dict(t="body", what="laid", at=[*me]))
            g.pass_turn()
        elif what == "pick" and page and page["at"] is None and not g.marks and which != page["kind"] and which not in ONCE and g.boons[which] > 0:
            self._works(g, page, 1)                # which of them sleeps is yours to say. It takes no turn: nothing is awake to mind
            f["page"] = None
            self._loosen(g, f, which)
            g.log(f"{self._called(f['page'])} sleeps now.")
        elif what == "sew" and page and page["at"] is None and self.benches(g) and (part := self.curable(g, "loose")) and g.system("salvage").inventory(g).total() >= COST:
            from runtime.game import _spend_matter
            _spend_matter(g.system("salvage").inventory(g), COST)
            self.heal(g, part, "The workbench held it still, and you sewed.")
            g.pass_turn()
        else:
            g.log("There is nothing like that to do now.")

    # ---------------------------------------------------------------- what the page is told
    def show(self, g, known):
        from web.relight import BOONS, tag
        f = self.of(g)
        page, ahead = f["page"], (g.ahead() or [{}])[0]
        kept = None
        if page:
            on = page["land"] == (g.land, g.current_z)
            kept = dict(kind=page["kind"], name=self._called(page), at=[*page["at"]] if page["at"] and on and page["at"] in known else None, held=page["at"] is None,
                        who=page["who"].name.split(" of ")[0] if page["who"] is not None else "", id=tag(page["who"]) if page["who"] is not None else 0, on=page["on"], near=REACH,
                        others=[[k, BOONS[k][0]] for k, n in g.boons.items() if n > 0 and k not in ONCE and k != page["kind"]] if page["at"] is None and not g.marks else [])
        full = shares(f["whole"])
        on = [[ELEMENTS[e], n, f"{SAYS[e]} costs you {self.deep(f, e)} life. Caught by it again before it is gone, you pay 1 more each time, up to {DEEPEST * PRICE}.{LEAVES.get(e, '')}" if e in ASKS else f"You are seen from {FURTHER} squares further off.", ASKS.get(e, ""), self.price(g, ASKS.get(e)), min(self.deep(f, e), DEEPEST - 1)] for e, n in sorted(f["on"].items())]
        them = [[tag(a), [[ELEMENTS[e], n] for e, n in sorted(a.on.items())]] for a in g.actors if getattr(a, "on", None) and (a.x, a.y) in known]
        return dict(on=on, them=them, fresh=[[*c, [e for i, e in enumerate(ELEMENTS) if left >> i & 1], n] for c, (has, n) in sorted(self.fresh(g).items()) if c in known and c not in g._town_tiles and (left := self.sticks(g, has))], parts=[dict(k=q, has=f["has"][q], most=self.holds(f, q), whole=full[q], ill=(i := f["ill"].get(q)) and [i["what"], *INJURIES[i["what"]], i["bad"], WORDS[i["bad"]], max(0, ROOMS - g.relit + i["lit"]) if i["bad"] == 1 else 0]) for q in PARTS],
                    whole=f["whole"], step=self.price(g, "step"), page=kept, ills={i.key: i.show(g, known) for i in self.has(g)}, blink=f["blink"], ways=[[k, [*c], g.felt(ahead.get(c, (0,))[0], "legs"), g.haven(c)] for k, c in self.blinks(g).items()])


TOYS = (Body,)
