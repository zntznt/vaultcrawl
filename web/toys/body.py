"""Your body, and what becomes of it.

Your life is spread over four parts: head, arms, torso and legs. What you did in the turn a blow lands says which part it finds: an art, the head; anything done with
your hands, the arms; a step, the legs; standing still, the torso. What one part cannot take goes on into the torso, and then into the rest. Nobody dies of one part.

A part that comes to nothing is injured, and holds less life until that has healed. Coming to nothing again makes it worse:

    light      a quarter of its life is shut. It is gone when two more rooms are lit, or by its cure
    serious    half of it. Only its cure ends it
    grave      all of it, and nothing here ends that

The one law of injuries: the key you press does what it says. An injury never moves you, never takes your turn, never uses what you carry and never shows you
anything that is not so. It puts a price on something, or shows you less, and it lets you do something you could not do before. What others do to you is another matter.

    Hushed         you are not told who comes after you or who is behind a door; and nobody hears your steps or your blows. A great noise beside you ends it
    Smouldering    a crystal you pick up becomes fire; your blows leave fire under what they hit, and a weed in reach can be lit like grass. Water ends it
    Loose Page     one of your powers sleeps. Lay the page on the floor: within three squares of it that power counts double. Creatures go for it. Thread ends it, or a workbench
    Stutter        steps do not add up to a run; but you can blink two squares, over whatever is between. Working a machine ends it

One injury to a part, for now: FROM says which, and what kind of harm makes which is a matter of adding rows to it.
"""
from __future__ import annotations

from web.marks import CHARGE, ELEMENTS, FIRE, survivable
from web.toys import Toy

PARTS = ("head", "arms", "torso", "legs")
SHUT = {0: 0, 1: 1 / 4, 2: 1 / 2, 3: 1}
WORDS = ("", "light", "serious", "grave")
ROOMS = 2                             # rooms lit until a light one is gone
LOUD, BY = 10, 2                      # how great a noise, and how near, opens your ears again
EMBER, TRACE = 2, 2                   # the fire your blows leave, and the charge that stays where you blinked from
AGAIN = 4                             # turns until you can blink again
REACH, COST = 3, 2                    # how far from its page a power works, and what sewing it in takes at a workbench
ONCE = {"groceries", "arch", "bench", "rack", "figure"}      # powers that were given to you on the spot, and cannot sleep
# ponytail: one injury a part, whatever the harm was. Give a part a row for each element as they are built: {("head", FIRE): "stray", ...}
FROM = {"head": "hushed", "arms": "smoulder", "torso": "loose", "legs": "stutter"}
INJURIES = {
    "hushed": ("Hushed", "You are not told who comes after you, or who is behind a door.", "Nobody hears your steps or your blows.", "a bell, a cracker or another great noise within two squares of you"),
    "smoulder": ("Smouldering", "A crystal you pick up becomes fire.", "Your blows leave fire under what they hit, and you can light weeds as you light grass.", "standing in water"),
    "loose": ("Loose Page", "One of your powers sleeps.", "Lay its page on the floor, and within three squares of it that power counts double. Creatures go for it.", "a thread of the tailor's, or a workbench and 2 matter"),
    "stutter": ("Stutter", "Steps do not add up to a run.", f"Every {AGAIN} turns you can blink two squares, over whatever is between. It leaves charge where you were.", "working a machine"),
}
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
            f = g.flesh = dict(has=shares(p.max_hp), ill={}, whole=p.max_hp, max=p.max_hp, base=p._base_max_hp, page=None, blink=0)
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

    @staticmethod
    def part(g) -> str:
        """Which part a blow finds if it lands now."""
        return g.deed or ("legs" if g.at and g.at != (g.player.x, g.player.y) else "torso")

    def wounds(self, g, n):
        """You lose `n` life. `Relit._wound` has seen to everything that makes it less."""
        f, part = self.of(g), self.part(g)
        gone = self._take(f, part, n)
        g.player.hp -= n
        g.fx.append(dict(t="body", what="hit", part=part))
        for q in gone if g.player.hp > 0 else ():
            self._harm(g, f, q)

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

    def _harm(self, g, f, part):
        had = f["ill"].get(part)
        if had:
            had["bad"], had["lit"] = min(3, had["bad"] + 1), g.relit
        else:
            f["ill"][part] = had = dict(what=FROM[part], bad=1, lit=g.relit, turn=g.turn)
            if had["what"] == "loose":
                self._loosen(g, f)
        self._fit(g, f)
        name, takes, gives, _ = INJURIES[had["what"]]
        if had["what"] == "loose":
            takes = f"{self._called(f['page'])} sleeps." if f["page"] else "You have no power yet that could come loose."
        g.fx.append(dict(t="body", what="ill", part=part, name=name, bad=had["bad"], say=f"{takes} {gives}" if had["bad"] == 1 else f"Your {part} came to nothing again: {WORDS[had['bad']]} now, and {'it holds no life any more' if had['bad'] > 2 else 'it holds half its life'}."))
        g.log(f"Your {part}: {name}, {WORDS[had['bad']]}.")

    def heal(self, g, part, why):
        f = self.of(g)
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

    def aims(self, g, a):
        """A page on the floor is something to have: whoever is nearer to it than to you goes for that."""
        c, here = self.lying(g), (a.x, a.y)
        if not c or a.is_boss or not g.sense.minds(g, a):
            return None
        far = lambda b: max(map(abs, g.off(here, b)))
        return c if far(c) < far((g.player.x, g.player.y)) and far(c) <= 6 else None

    def blown(self, g, gone):
        """An attack that lands on it is a hand on it."""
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
        if page and page["who"] is not None:
            a = page["who"]
            if a in g.actors and a.allegiance == "monster":
                page.update(at=(a.x, a.y), land=(g.land, g.current_z))
            elif page["land"] == (g.land, g.current_z):
                page["who"] = None
                g.fx.append(dict(t="body", what="fell", at=[*page["at"]], say="Your page lies where it fell."))
        if page:
            self._works(g, page, 2 if self.near(g, page) else 0)
        for part, i in [*f["ill"].items()]:
            if i["turn"] == g.turn or i["bad"] > 2:
                continue
            what = i["what"]
            if what == "smoulder" and me in g.wet():
                self.heal(g, part, "The water put it out.")
            elif what == "hushed" and self._roars(g, me):
                self.heal(g, part, "That was loud enough to get through.")
            elif what == "stutter" and g.deed_rig:
                self.heal(g, part, "The machine took the charge out of you.")
            elif i["bad"] == 1 and g.relit - i["lit"] >= ROOMS and not (what == "loose" and page and page["at"]):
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

    def _benches(self, g) -> bool:
        me = (g.player.x, g.player.y)
        return any(max(map(abs, g.off(me, c))) <= 1 for c in g.system("machines").fabricators)

    def _offers(self, g, fight) -> list:
        f, out = g.__dict__.get("flesh"), []
        if not f or not f["ill"]:
            return out
        me, page = (g.player.x, g.player.y), f["page"]
        if (g.ahead() or [{}])[0].get(me, (0,))[0] and (safe := next((k for k, c in self.blinks(g).items() if g.haven(c)), None)):
            out.append(["e", "use", [self.name, ["blink", safe]], "Blink two squares, clear of this", True])
        if page and page["at"] is None and fight and self._floor(g, me):
            out.append(["e", "use", [self.name, ["lay"]], f"Lay down the page of {self._called(page)}: within {REACH} squares of it that counts double", False])
        if page and page["at"] is None and not fight and self.curable(g, "loose") and self._benches(g) and g.system("salvage").inventory(g).total() >= COST:
            out.append(["e", "use", [self.name, ["sew"]], f"Sew the page of {self._called(page)} back in at the workbench, for {COST} matter", True])
        return out

    def strike(self, g):
        return self._offers(g, True)

    def can(self, g):
        return self._offers(g, False)

    def do(self, g, arg):
        if not (isinstance(arg, list) and arg and all(isinstance(v, str) for v in arg)):
            return
        f, me = self.of(g), (g.player.x, g.player.y)
        what, which, page = arg[0], arg[-1], f["page"]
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
        elif what == "sew" and page and page["at"] is None and self._benches(g) and (part := self.curable(g, "loose")) and g.system("salvage").inventory(g).total() >= COST:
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
        return dict(parts=[dict(k=q, has=f["has"][q], most=self.holds(f, q), whole=full[q], ill=(i := f["ill"].get(q)) and [i["what"], *INJURIES[i["what"]], i["bad"], WORDS[i["bad"]], max(0, ROOMS - g.relit + i["lit"]) if i["bad"] == 1 else 0]) for q in PARTS],
                    whole=f["whole"], page=kept, blink=f["blink"], ways=[[k, [*c], g.felt(ahead.get(c, (0,))[0]), g.haven(c)] for k, c in self.blinks(g).items()])


TOYS = (Body,)
