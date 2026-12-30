"""What there is to know about a dark room before you go in.

    the scrap    whoever holds a dark room has left something on the ground outside it: a thing of its kind, in the colours it strikes with, the first of
                 them first, and beside it as many cuts in the floor as it is hard. That is true and there for everybody. The page only says whose it is
                 once you have seen one of that kind for yourself, or somebody has told you about this room.
    listening    stand still at its door, with nobody after you: after two turns you know who is in there, after four what is always true of it.
    being told   whoever shows you the inside of a room you have not looked into has told you who holds it: a page, an owl, the birds, a moth, the map of the
                 one with the map. So does any of the ten who thinks well of you and has been by that door. That is a walk you save, and four turns.

Nothing here changes the fight. What you know goes with you: a kind you have met you can read at every door, and so with a burden (`know` in heavy.py).
"""
from __future__ import annotations

from collections import deque

from web.folk import PEOPLE, mind
from web.marks import ELEMENTS, ORTH
from web.toys import Toy
from web.toys.hands import Hands
from web.toys.heavy import Heavy, burden, know
from web.toys.life import WHO, Life

WHOSE, RULE, BY = 2, 4, 4             # turns of standing still until you know who it is, and until you know its burden; how near a door one of the ten has to have been
MOST, APART = 4, 7                    # how many ways into one room have a scrap by them at most, and how far from each other they are
# what each kind leaves lying about: said as somebody would who has never seen one
SHED = {"echo": "a strip of skin, shed in one piece, with the mouth still open", "drifter": "a spiral, drawn in the dust with one stroke of something heavy", "colossus": "the print of one split hoof, a hand deep",
        "wisp": "a corner off a wing, with an eye painted on it", "beast": "the print of a hand, with four round fingertips", "hound": "three quills, standing in the floor", "swarm": "small fish bones, a whole handful",
        "myriad": "two rows of tiny prints that never end", "golem": "four knuckles, pressed into the stone side by side", "gloom": "threads from here to there, as if to keep something in", "construct": "a strip of card in many folds",
        "revenant": "the tip of a horn, with a bud on it that has not opened", "sentinel": "a round scale with a ring in it, and a dot in the ring", "scribe": "three lines of writing, and a trail of slime under them",
        "chorus": "three prints that do not belong to one animal", "shade": "two long prints and two short ones, far apart", "warden": "one big claw and one very small one, both empty", "seraph": "a tail feather with an eye that is shut"}
LEAD = {"ear": "You stand still and listen", "owl": "The owl has watched that room", "chart": "It is on his map", "birds": "The birds have been over it", "shown": "Something has shown you that room", "road": "A room it links to is lit"}


def an(word) -> str:
    return ("an " if word[0] in "aeiou" else "a ") + word.capitalize()


class Signs(Toy):
    name = "signs"

    # ---------------------------------------------------------------- where they lie
    def place(self, g, rooms):
        s = self.at(g)
        s.update(doors={}, told={}, own={}, by={}, ear=["", 0], map=None, me=None)
        dark, busy, far = {c for n in rooms for c in rooms[n]}, g._busy() | set(g.system("structures").crystals), g._reach((g.player.x, g.player.y))
        for n in sorted(rooms):
            a = g.holders.get(n)
            for door in self.ways_in(g, set(rooms[n]), dark, far) if a and not a.is_boss else ():
                at = self.beside(g, a, door, dark, busy)
                busy.add(at)
                s["doors"].setdefault(n, []).append([[*at], [*door]])

    @staticmethod
    def ways_in(g, room, dark, far) -> list:
        """Where one stands before going in, from every side there is. The first is the one where a burden has its sign (`Heavy.door`), and no two are close to each other unless there is a wall between them."""
        first = Heavy.door(g, room)
        near = [(p[0] + i, p[1] + j) for p in (sorted(p for p, to in g.steps.items() if to in room) or room) for i, j in ORTH]
        out = [first] if first else []
        for c in sorted({c for c in near if c in far and c not in dark and c not in g.steps and c not in g._gates}, key=lambda c: (far[c], c)):
            if len(out) < MOST and all(max(map(abs, g.off(c, o))) > APART or not g._sees(c, o) for o in out):
                out.append(c)
        return out

    @staticmethod
    def beside(g, a, door, dark, busy) -> tuple:
        """By the door, but not on it, where a burden has its own sign: off to one side, and if it can be helped not where the one inside would notice you reading."""
        far, q, wakes = {door: 0}, deque([door]), lambda c: max(map(abs, g.off(c, (a.x, a.y)))) <= 4 and g._sees(c, (a.x, a.y))
        while q:
            c = q.popleft()
            for i, j in ORTH:
                n = (c[0] + i, c[1] + j)
                if n not in far and far[c] < 3 and n not in dark and n not in g.steps and n not in g._gates and g.level.walkable(*n):
                    far[n] = far[c] + 1
                    q.append(n)
        return min((c for c in far if c != door and c not in busy), key=lambda c: (wakes(c), far[c], c[0] == door[0], c), default=door)

    # ---------------------------------------------------------------- what is true of whoever is in there
    @staticmethod
    def hard(g, a) -> int:
        """How hard it is if you wake it now: the dark thickens as you go (`_rouse`)."""
        return max(a.danger, min(5, 1 + g.relit // 4)) if a.hp == a.max_hp and not a.awake else a.danger

    def holds(self, g, a) -> list:
        """The colours it strikes with, in that order."""
        n = self.hard(g, a)
        return a.kinds[:3 if n > 4 else 2] if n > a.danger else [*dict.fromkeys([e for _, e in a.score] + Hands.left(a))][:3]

    def reads(self, g, n, a) -> bool:
        """Do you know who that is?"""
        s = self.at(g)
        return n in s["told"] or n in s["own"] or a.kind in g.__dict__.get("signs_met", ()) and any(tuple(at) in g.system("knowledge").seen.get(g.floor, ()) for at, _ in s["doors"][n])

    def lacks(self, g, n, a) -> int:
        """What there still is to hear at this door: the turns it takes, or 0."""
        return RULE if burden(a) and a.burden not in g.__dict__.get("heavy_known", ()) else 0 if self.reads(g, n, a) else WHOSE

    # ---------------------------------------------------------------- how you come to know
    def learn(self, g, n, a, how, rule=True) -> bool:
        """From now on you know who holds this room, and what is always true of it. True if that was news."""
        s, news = self.at(g), not self.reads(g, n, a)
        if not news and not (rule and self.lacks(g, n, a)):
            return False
        s["told"].setdefault(n, how)
        g.system("knowledge").seen.setdefault(g.floor, set()).update(map(tuple, s["doors"][n][0]))
        lead = LEAD.get(how) or (f'"{g._weave_note(n, salt="page") or g._title(n)}"' if how == "page" else f"{WHO[how][0].upper()}{WHO[how][1:]} has been by there")
        g.fx.append(dict(t="signs", how=how, note=n, at=min((d[0] for d in s["doors"][n]), key=lambda c: self.gap(g, c, (g.player.x, g.player.y))), say=f"{lead}: {a.name}. It strikes with {self.colours(g, a)}." if news or how != "ear" else ""))
        if rule:
            know(g, a)                         # which says the rule itself
        return True

    def colours(self, g, a) -> str:
        return ", then ".join(ELEMENTS[e] for e in self.holds(g, a))

    def settled(self, g):
        s, me = self.at(g), (g.player.x, g.player.y)
        if not s.get("doors"):
            return
        still, s["me"] = s["me"] == me, me
        folk = [f for f in Life().at(g).get("folk", ()) if f["k"] in PEOPLE]
        calm = not g.marks and not any(getattr(a, "awake", False) and a.allegiance == "monster" and self.gap(g, (a.x, a.y), me) <= 9 for a in g.actors)
        self.shown(g, s, me)
        s["map"] = next((f["room"] for f in folk if f["k"] == "chart" and f.get("room")), None)
        for f in folk:
            been = s["by"].setdefault(f["k"], [])
            been += [n for n in sorted(s["doors"]) if n in g.holders and n not in been and min(self.gap(g, f["at"], d) for _, d in s["doors"][n]) <= BY and s["map"] != [n, 1]]
        if not calm or self._deaf(g):
            s["ear"] = ["", 0]
            return
        for f in folk:                         # one thing in a turn, and only to somebody they like
            if self.gap(g, f["at"], me) <= 2 and f["at"] in g._eyes and mind(g, f["k"])["you"] > 0 and any(self.learn(g, n, g.holders[n], f["k"]) for n in s["by"][f["k"]] if n in g.holders):
                break
        n = self.door(g, me)
        s["ear"] = [n, s["ear"][1] + 1 if still and s["ear"][0] == n else 0]
        if n and s["ear"][1] in (WHOSE, RULE):
            self.learn(g, n, g.holders[n], "ear", s["ear"][1] == RULE)

    def shown(self, g, s, me):
        """Whose tile has come onto your map without your having looked in yourself? Then somebody has shown you."""
        know_, seen = g.system("knowledge"), g.system("knowledge").seen.get(g.floor, ())
        by = {tuple(f["to"]): "page" if f["t"] == "gave" else f["k"] for f in g.fx if f.get("to") and (f["t"] == "gave" or f["t"] == "life" and (f["k"], f["what"]) in (("owl", "through"), ("birds", "rise"), ("chart", "tell")))}
        for n in sorted(s["doors"]):
            a = g.holders.get(n)
            if not a or not isinstance(a.kind, str):
                continue
            at = (a.x, a.y)
            if at in g._eyes:
                s["own"][n] = 1
                met = g.__dict__.setdefault("signs_met", [])
                met += [a.kind] * (a.kind not in met)
            elif a.awake or n not in s["own"] and at not in seen or n in s["own"] and at not in by:
                continue
            elif n not in s["own"] and at not in by and any(at in know_._visible(g, *c, know_._sight(g)) for c in {me, *g.trail}):
                s["own"][n] = 1                # you saw that yourself, a step ago
            elif by.get(at) == "chart" and s["map"] == [n, 1]:
                s["own"][n] = 1                # he was in a hurry, and has only the way in
            else:
                self.learn(g, n, a, by.get(at, "shown"))
                s["own"][n] = 1

    @staticmethod
    def gap(g, a, b) -> int:
        return max(map(abs, g.off(a, b)))

    @staticmethod
    def _deaf(g) -> bool:
        from web.relight import BODY
        return BODY.deaf(g)

    def door(self, g, me) -> str:
        """The dark room at whose door you stand, or nothing."""
        s = self.at(g)
        near = [(min(self.gap(g, me, c) for d in cs for c in d), n) for n, cs in s["doors"].items() if n in g.holders]
        far, n = min(near, default=(9, ""))
        return n if far <= 1 and me not in g._room(n) else ""

    def can(self, g):
        s = self.at(g)
        n = s.get("doors") and self.door(g, (g.player.x, g.player.y))
        need = n and self.lacks(g, n, g.holders[n])
        if not need or g.marks or self._deaf(g):
            return []
        had = s["ear"][1] if s["ear"][0] == n else 0
        soon = WHOSE if had < WHOSE and not self.reads(g, n, g.holders[n]) else need
        left = max(1, soon - had)
        return [["Space", "wait", None, f"Stand still: in {left} turn{'s' * (left > 1)} you hear {'who is in there' if soon == WHOSE else 'what is odd about whoever is in there'}", False]]

    # ---------------------------------------------------------------- what the page gets
    def show(self, g, known):
        s, out = self.at(g), []
        for n in sorted(s.get("doors", {})):
            a, there = g.holders.get(n), [d for d in s["doors"][n] if tuple(d[0]) in known]
            if not a or not there:
                continue
            hard, sure = self.hard(g, a), self.reads(g, n, a)
            cuts = f"{hard} cut{'s' * (hard > 1)} beside it"
            words = f"It strikes with {self.colours(g, a)}. {cuts}: that is how hard it is, and 5 is the hardest." if sure else f"You have not met whoever leaves such a thing. {cuts}."
            ear = s["ear"][1] if s["ear"][0] == n and self.lacks(g, n, a) > s["ear"][1] else 0
            near = min(there, key=lambda d: self.gap(g, d[1], (g.player.x, g.player.y)))
            out += [dict(at=d[0], door=d[1], kind=a.kind, e=self.holds(g, a), hard=hard, sure=sure, ear=ear if d is near else 0,
                         name=(a.name if n in s["told"] else f"{an(a.kind)} lives here") if sure else "Somebody has left this", says=f"{SHED[a.kind][0].upper()}{SHED[a.kind][1:]}. {words}") for d in there]
        return out or None


TOYS = (Signs,)
