"""The two in one coat. The red-haired one is fond of everybody and takes what is warm: fire, charge, light. The blue-haired one forgets nothing and
takes what is cool: water, ice, acid. That is the whole rule. At peace they bring two things together: a crystal of the one kind is carried to one of
the other and laid beside it, so that whatever sets off the first sets off both. Under pressure they pull one thing in two: a mark under
their feet goes to pieces, warm one way and cool the other, and so does the coat. Then there are two of them about, until they find each other again.

Together they are one `f`; apart there is a second one with `half` "blue", and the first is "red". Each has an opinion of you of their own
(`mind["red"]`, `mind["blue"]`); "you" is the two added up. When one has fallen the other goes on alone, in every world (`g.twins_lone`).
"""
from __future__ import annotations

from web import folk
from web.folk import Person, mind
from web.marks import ELEMENTS, ORTH, pair, pile

WARM = (0, 2, 5)
FOND = {"red": ("horn", "scarf"), "blue": ("cage", "diver")}     # whom each of them climbs out of the coat for
FAR = 24                                                         # how far they go for a crystal
WAYS = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
OTHER = {"red": "blue", "blue": "red"}
side = lambda e: "red" if e in WARM else "blue"                  # noqa: E731
goes = lambda a, b: side(a) != side(b) and pair(a) != b          # noqa: E731     fire and water, light and acid only undo each other


def lay(w, c, e):
    """Put down what was picked up. There are not more of them than before."""
    w.shards[c], w.g.level.bodies[c] = 0, e
    return True


def go(w, f, c):
    """A step toward it, and round whoever is standing in the way."""
    at, far = f["at"], w.field(c)
    if at == c or w.to(f, c):
        f["came"] = None
        return at != c
    by = [n for n in w.about(at) if w.gap(at, c) > 1 and n != f.get("came") and far.get(n, 1 << 20) <= far.get(at, 0) + 1 and w.free(n) and w.g._sees(at, n)]
    if by:
        w.put(f, min(by, key=lambda n: (far[n], n)))
        f["came"] = at
    return bool(by)


def feel(g, red=0, blue=0):
    m = mind(g, "twins")
    m["red"], m["blue"] = max(-3, min(3, m["red"] + red)), max(-3, min(3, m["blue"] + blue))
    m["you"] = max(-3, min(3, m["red"] + m["blue"]))


class Twins(Person):
    name = "twins"
    likes = {"red": 1, "you": 1}

    def other(self, w, f):
        return next((o for o in w.folk if o["k"] == "twins" and o is not f and not o.get("gone")), None)

    # ---------------------------------------------------------------- at peace
    def live(self, w, f):
        g, m = w.g, mind(w.g, "twins")
        if f.get("gone"):
            return True
        o, lone = self.other(w, f), g.__dict__.get("twins_lone")
        if o and lone:                                           # it happened in another world, while they stood apart in this one
            (o if (f.get("half") or "red") == lone else f)["gone"] = 1
            return True
        if o:
            return self.apart(w, f, o)
        f.pop("half", None)
        if "e" not in f:                                         # nobody has pockets like that for nothing
            f["e"] = self.rummage(w, f)
        if lone:
            return self.alone(w, f, lone)
        d = w.gap(f["at"], w.me)
        self.shoo(w, f)
        self.missed(w, f, d)
        if g.turn >= f.get("next", 0) and not self.scales(w, f):     # one of them wants to go to somebody, and the other does not
            for s, names in FOND.items():
                p = next((p for k in names if (p := w.person(k)) and 1 < w.gap(p["at"], f["at"]) <= 9 and f["at"] in w.field(p["at"])), None)
                if p and self.part(w, f, s, p["k"], 16):
                    return True
            if d <= 4 and m["red"] >= 1 and m["blue"] <= -1 and self.part(w, f, "red", "you", 8):
                return True
        if f.get("rest", 0) > 0:
            f["rest"] -= 1
            return True
        if g.held is not None and f.get("beg", 0) < 6 and 1 < d <= 6 and m["you"] > -1 and self.fits(f, g.held):
            f["beg"] = f.get("beg", 0) + 1                       # you have what they are looking for
            return go(w, f, w.me)
        if g.held is None:
            f["beg"] = 0
        return self.match(w, f) or self.tend(w, f) or self.roam(w, f)

    def rummage(self, w, f):
        return w.rng.choice([e for e in range(6) if f.get("want") != ["crystal", e]])

    def fits(self, f, e):
        return f.get("e") is None or goes(f["e"], e)

    def match(self, w, f):
        """Take up a crystal that lies by itself, bring it to something that goes with it, lay it down beside that."""
        g, at, e, loads = w.g, f["at"], f.get("e"), w.g.loads
        o, busy = self.theirs(w), bool(self.scales(w, f))        # what lies on their scales and what lies elsewhere are two different things to them
        single = lambda c: (not o or (c in o["tiles"]) == busy) and c in w.s["floor"] and c not in w.s["dark"] and w.gap(c, at) <= FAR and w.gap(c, w.me) > 1 and c not in f.get("shun", ()) and not any(n in loads and goes(loads[c], loads[n]) for n in w.about(c))   # noqa: E731
        near = sorted((c for c in loads if single(c)), key=lambda c: (c != f.get("aim"), w.gap(c, at), c))
        if e is None:
            for c in near:
                if c in w.shards and f.get("want") != ["crystal", loads[c]] and any(goes(loads[c], x) for n, x in loads.items() if n != c and n in near):
                    if c == at:
                        f["e"] = w.lift(c)
                        w.did(f, "stow", e=f["e"], cry="mine" if side(f["e"]) == "red" else "mine.")
                        return True
                    if self.walk(w, f, c):
                        return True
            return False
        for c in near:
            if goes(loads[c], e):
                if w.gap(c, at) <= 1:
                    n = w.spot(c)
                    if n and lay(w, n, e):
                        f.update(e=None, rest=3, pairs=[*f.get("pairs", [])[-2:], (c, n, loads[c], e)])
                        w.did(f, "paired", e=e, to=[*n], by=[*c], cry="there")
                        return True
                elif self.walk(w, f, c):
                    return True
        return False

    def shoo(self, w, f):
        """Whoever else comes close to what they have laid together, or to their scales while they are at them, is sent off. A word each turn, to one of them."""
        o = self.theirs(w) if self.scales(w, f) else None
        ours = [c for p in f.get("pairs", ()) for c in p[:2]] + ([c for c in o["tiles"] if c in w.g.loads] if o else [])
        far = lambda c: min((w.gap(c, t) for t in ours), default=9)                       # noqa: E731
        who = next((n for n in w.folk if n["k"] not in ("twins", "birds", "fin") and n["pose"] not in ("walk", "glad", "perch", "tuck", "shut") and far(n["at"]) < 2 and w.gap(n["at"], f["at"]) < 5), None)
        was = who and who["at"]
        for _ in range(2) if who else ():
            c = max((c for c in w.about(who["at"]) if w.free(c)), key=lambda c: (far(c), w.gap(c, f["at"]), c), default=was)
            if far(c) > far(who["at"]):
                w.put(who, c)
        if who and who["at"] != was:
            w.did(f, "shoo", to=[*who["at"]], **(dict(cry="ours!") if w.g.turn - f.get("said", -9) > 6 else {}))
            f["said"] = w.g.turn

    def scales(self, w, f):
        """Two scales that do not stand level leave them no peace, as long as there is somebody about who might do something for it."""
        o = self.theirs(w)
        return o["mid"] if o and w.gap(o["mid"], w.me) <= 9 and f["at"] in w.field(o["mid"]) else None

    @staticmethod
    def theirs(w):
        return next((o for o in w.g.level.__dict__.get("toys", {}).get("puzzles", {}).get("list", ()) if o["k"] == "twins" and not o["done"]), None)

    def tend(self, w, f):
        if not (mid := self.scales(w, f)):
            return False
        f["goal"] = None
        if w.gap(mid, f["at"]) > 1:
            go(w, f, mid)
        return True

    def walk(self, w, f, c):
        if f["at"] not in (far := w.field(c, 1500)) and len(far) < 1500:
            del w.s["maps"][c]                                   # somebody else has asked, and not as far
        if f["at"] not in w.field(c, 1500):
            return False
        f["aim"], f["stuck"] = c, 0 if go(w, f, c) else f.get("stuck", 0) + 1      # and no changing their minds half way
        if f["stuck"] > 4:                                       # somebody stands in the way, and stays there
            f["shun"], f["stuck"] = [*f.get("shun", [])[-3:], c], 0
        return True

    def missed(self, w, f, d):
        """You took one of two that they had laid together, and they saw it. One of them minds."""
        for p in list(f.get("pairs", ())):
            here = [c in w.shards or c in w.rot for c in p[:2]]
            if all(here):
                continue
            f["pairs"].remove(p)
            c, e = (p[0], p[2]) if not here[0] else (p[1], p[3])
            if any(here) and w.g.held == e and w.gap(c, w.me) <= 1 and d <= 9:
                feel(w.g, 0, -1)
                w.did(f, "minds", cry="that was ours")

    def roam(self, w, f):
        """Nothing to match. They take turns at choosing the way: the red one to where somebody is, the blue one to where nobody is."""
        goal = f.get("goal")
        there = goal and w.gap(f["at"], goal) <= 2
        if there and f.get("chose") == "blue" and w.bare(c := w.spot(f["at"]) or f["at"]) and w.gap(c, w.me) > 1:      # quiet enough
            e, f["goal"], f["rest"] = f.get("e"), None, 4
            if e is not None:
                f["e"] = None
                lay(w, c, e)
                w.did(f, "left", e=e, to=[*c], cry="wait here")
                return True
            if f.get("found", 0) < 6:                            # pockets that deep are never quite empty
                f["found"], f["e"] = f.get("found", 0) + 1, self.rummage(w, f)
                w.did(f, "stow", e=f["e"], cry="look what I had")
                return True
        if not goal or there or f.get("left", 0) <= 0:
            f["chose"] = who = OTHER[f.get("chose", "blue")]
            most = [o["at"] for o in w.folk if o is not f and o["k"] in folk.PEOPLE] + [w.me]
            if who == "red":
                far = sorted({o["at"] for o in w.folk if 3 < w.gap(o["at"], f["at"]) <= FAR and f["at"] in w.field(o["at"])})      # animals are somebody too
                goal = w.rng.choice(far) if far else None
            else:
                goal = max((c for c in w.field(f["at"]) if w.free(c)), key=lambda c: (min(12, *(w.gap(c, o) for o in most), 12), -w.gap(c, f["at"]), c), default=None)
            f["goal"], f["left"], f["rest"] = goal, 18, 2 if goal and goal != f["at"] else 12
            w.did(f, "chose", **(dict(cry="no, this way") if who == "blue" else {}))
            return True
        f["left"] -= 1
        if not go(w, f, goal):
            f["left"] = 0
        return True

    # ---------------------------------------------------------------- the coat comes apart, and is one again
    def part(self, w, f, who=None, call=None, turns=0, spots=None):
        """`who` goes to `call` for so many turns, the other waits. Or, in danger, each to a spot of their own."""
        from web.toys.life import add             # it is what loads this file
        g, e = w.g, f.get("e")
        c = spots[1] if spots else w.spot(f["at"], bare=False)
        if c is None:
            return False
        if spots and spots[0] != f["at"]:
            w.put(f, spots[0])
        o = add(w.s, "twins", c, want=None, half="blue", e=e if e is not None and side(e) == "blue" else None, till=g.turn + turns, call=call if who == "blue" else None)
        f.update(half="red", e=e if e is not None and side(e) == "red" else None, till=g.turn + turns, call=call if who == "red" else None, next=g.turn + turns + 30)
        if f.get("hurt"):
            o["hurt"] = 1
        w.full.add(c)
        w.did(f, "apart", to=[*c], cry="!" if spots else "back soon" if who == "red" else "wait here")
        return True

    def apart(self, w, f, o):
        g, me, half = w.g, f["at"], f["half"] if f.get("half") else "red"
        horn = w.person("horn")
        if g.turn < f.get("till", 0):
            call = f.get("call")
            if half == "blue" and horn and w.gap(horn["at"], me) < 6:            # hands over the ears
                far = [c for c in w.about(me) if w.free(c) and w.gap(c, horn["at"]) > w.gap(me, horn["at"])]
                if far:
                    w.put(f, far[0])
                return True
            if call == "you":
                return go(w, f, w.me) if w.gap(me, w.me) > 1 else True
            if o.get("call") == "you" and w.gap(me, w.me) < 6:                    # and this is the one that does not want to be near you
                w.flee(f)
                return True
            p = call and w.person(call)
            if p and w.gap(p["at"], me) > 1:
                go(w, f, p["at"])
            elif p:
                if f.get("e") is not None and (c := w.spot(p["at"])) and lay(w, c, f["e"]):      # not with empty hands
                    w.did(f, "gave", e=f["e"], to=[*c], cry="for you")
                    w.news("helped", "twins", call, me)
                    f["e"] = None
                    f["till"] = g.turn + 3
            return True
        if w.gap(me, o["at"]) <= 1 and g.turn >= o.get("till", 0):
            red, blue = (f, o) if half == "red" else (o, f)
            blue["gone"] = 1
            w.full.discard(blue["at"])
            x, y = red.get("e"), blue.get("e")
            red.update(half=None, call=None, e=y if x is None else x, hurt=red.get("hurt") or blue.get("hurt") or 0, next=max(red.get("next", 0), g.turn + 20))
            if x is not None and y is not None and (c := w.spot(red["at"], 2)):   # each has found something in the meantime
                lay(w, c, y)
            w.did(red, "one", cry="there you are")
        elif not go(w, f, o["at"]) and w.gap(me, o["at"]) > 1:
            f["lost"] = f.get("lost", 0) + 1
            if f["lost"] > 9 and not w.sees(me) and not w.sees(o["at"]) and (c := w.spot(o["at"], bare=False)):
                w.put(f, c)                                      # round by a way that you do not know
                f["lost"] = 0
        return True

    def alone(self, w, f, lone):
        """The coat is too big now. Whatever goes in it is brought to where the other one fell."""
        g, at, grave, e = w.g, f["at"], f.get("grave"), f.get("e")
        f["half"] = lone
        if not grave:                                            # in another world: what they always did
            return self.match(w, f) or self.roam(w, f)
        if e is not None and w.gap(at, grave) <= 1 and (c := w.spot(grave, 2)):
            f["e"] = None
            lay(w, c, e)
            w.did(f, "brought", e=e, to=[*c], cry="for you")
            return True
        if e is None and sum(w.gap(c, grave) <= 2 for c in w.shards) < 6:
            c = min((c for c in w.shards if 2 < w.gap(c, grave) <= FAR and c in w.s["floor"] and c not in w.s["dark"] and w.gap(c, w.me) > 1 and c not in f.get("shun", ())), key=lambda c: (w.gap(c, at), c), default=None)
            if c == at:
                f["e"] = w.lift(c)
                w.did(f, "stow", e=f["e"])
                return True
            if c and self.walk(w, f, c):
                return True
        return w.gap(at, grave) <= 1 or self.walk(w, f, grave)

    # ---------------------------------------------------------------- when something is wrong
    def danger(self, w, f, foes):
        g, at = w.g, f["at"]
        foes = sorted(((a.x, a.y) for a in foes if a.allegiance == "monster" and w.gap((a.x, a.y), at) <= 5), key=lambda c: (w.gap(c, at), c))
        if self.other(w, f):
            e = f.get("e")
            if f.get("half") != "red" or e is None or not foes or at in g.marks:
                return False
            if w.gap(foes[0], at) > 2:                           # that one does not run: there is something in the pocket
                return go(w, f, foes[0])
            c = next((c for c in sorted(w.about(foes[0])) if w.bare(c) and w.gap(c, w.me) > 1), None)
            if c and lay(w, c, e):
                f["e"] = None
                w.did(f, "threw", e=e, to=[*c], cry="catch!")
                return True
            return False
        if g.__dict__.get("twins_lone") or at not in g.marks and not (foes and w.gap(foes[0], at) <= 3):
            return False
        torn = at in g.marks and self.tear(w, at)
        if torn:
            self.pull(w, f, at, torn)
        ok = [c for c in sorted(w.about(at, 2)) if w.free(c) and g._sees(at, c)]
        if len(ok) < 2:
            return bool(torn) and at not in g.marks
        run = lambda c: min((w.gap(c, o) for o in foes), default=0)          # noqa: E731
        blue = max(ok, key=lambda c: (run(c), w.gap(c, at), c))
        red = max((c for c in ok if c != blue), key=lambda c: (w.gap(c, blue), c))
        return self.part(w, f, spots=(red, blue))

    def tear(self, w, c, safe=False):
        """The mark on this tile in two: what is warm two tiles one way, what is cool two tiles the other. None if it cannot be, or leaves you no way out."""
        g, (v, fuse, waited), best = w.g, w.g.marks[c], None
        parts = [tuple(n if (i in WARM) == warm else 0 for i, n in enumerate(v)) for warm in (True, False)]
        theirs, foes, old = {f["at"] for f in w.folk}, {(a.x, a.y) for a in g.actors if a.allegiance == "monster"}, g.marks
        hit = w.me in g.threat()
        for i, j in ORTH:
            ends = [(c[0] + 2 * k * i, c[1] + 2 * k * j) for k, p in zip((1, -1), parts) if any(p)]
            if any(n not in w.s["floor"] or n == w.me or not g.level.walkable(*n) or not g._sees(c, n) for n in ends):
                continue
            marks = {t: m for t, m in old.items() if t != c}
            for n, p in zip(ends, [p for p in parts if any(p)]):
                pile(marks, n, (p, fuse, waited))
            g.marks = marks
            fine = g.fair() and (w.me not in g.threat() or hit and not safe)
            g.marks = old
            key = sum(n in theirs for n in ends), -sum(n in foes for n in ends)
            if fine and (best is None or key < best[0]):
                best = key, marks, ends, [(e, p[e], WAYS[(i * k, j * k)]) for k, p in zip((1, -1), parts) for e in range(6) if p[e]]
        return best

    def pull(self, w, f, c, torn):
        g = w.g
        _, g.marks, ends, bits = torn
        if by := g.signed.pop(c, None):
            for n in ends:
                g.signed.setdefault(n, by)
        w.did(f, "tore", to=[*ends[0]], ends=[[*n] for n in ends], of=[*c], es=[ELEMENTS[e] for e, _, _ in bits], cry="mine! no, mine!")

    def caught(self, w, f, by, yours):
        """The second wound takes one of them, not both. The other goes on."""
        g, c, o = w.g, f["at"], self.other(w, f)
        if not f.get("hurt") or g.__dict__.get("twins_lone") or f.get("gone"):
            return False
        gone = f.get("half") if o else "red"                     # in the coat it is always the same one who steps in front
        left = o or f
        g.twins_lone = left["half"] = OTHER[gone or "red"]
        if o:
            w.folk.remove(f)
            left["want"] = left.get("want") or f.get("want")
            if f["pose"] == "walk":
                left["pose"] = "walk"
        if f.get("e") is not None and c not in g.loads and lay(w, c, f["e"]):
            f["e"] = None
        left.update(grave=c, till=0, call=None, hurt=1)
        w.news("fell", "you" if yours else getattr(by, "faction", None), "twins", c)
        say = f"The {gone or 'red'}-haired one is gone. The other one keeps the coat."
        if yours and (house := g.lands.get(g.land, {}).get("factionId")):
            from web.toys import TOYS
            next(t for t in TOYS if t.name == "hunters")._sway(g, house, 1)
            say += " That was you, and the house here holds it against you."
        g.fx.append(dict(t="life", k="twins", id=f["id"], what="caught", at=[*c], **(dict(say=say) if c in g._eyes or yours else {})))
        return True

    # ---------------------------------------------------------------- the others, and you
    def heard(self, w, f, n):
        if f.get("half") == "blue" and self.other(w, f):         # once is enough: they tell each other everything
            return
        m = mind(w.g, "twins")
        was = m["you"]
        super().heard(w, f, n)
        d, own = m["you"] - was, n.get("to") == "twins"
        if n.get("by") != "you":
            return
        if n["what"] in ("glad", "helped"):                      # the red one is pleased for anybody, the blue one only for themselves
            feel(w.g, 2 if own else 1, 1 if own else 0)
        elif n["what"] in ("hurt", "fell"):                      # the red one says it was an accident
            feel(w.g, -1 if own else 0, -2 if own or d < 0 else 0)

    def offers(self, w, f, fight):
        g, m, e, lone = w.g, mind(w.g, "twins"), w.g.held, w.g.__dict__.get("twins_lone")
        if lone or self.other(w, f):
            return []
        w.begin()
        if fight:
            if w.me in g.marks and m["red"] >= 2 and m["blue"] > -2 and (torn := self.tear(w, w.me, True)):
                where = ", ".join(f"{n} {ELEMENTS[e]} two squares {way}" for e, n, way in torn[3])

                def go():
                    self.pull(w, f, w.me, torn)
                    feel(g, 0, -1)
                return [(9, f"Have the two pull apart the mark you stand on: {where}. The blue one likes you less for it", go)]
            return []
        if e is None or f["pose"] or f.get("want") and f["want"][0] == "crystal" and f["want"][1] == e:
            return []
        who, name = side(e), f"crystal of {ELEMENTS[e]}"
        if f.get("e") is None:
            def take():
                g.held, f["e"], f["rest"] = None, e, 0
                feel(g, **{who: 1})
                w.did(f, "stow", e=e, cry="for me?")
            return [(5, f"Give them your {name}: the {who} one likes you better, and they look for something to lay it beside", take)]
        if goes(f["e"], e):
            a = w.spot(f["at"])
            b = a and next((c for c in ((a[0] + i, a[1] + j) for i, j in ORTH) if w.bare(c)), None)
            if b:
                def both():
                    g.held, mine = None, f["e"]
                    lay(w, a, mine)
                    lay(w, b, e)
                    f.update(e=None, rest=3, pairs=[*f.get("pairs", [])[-2:], (a, b, mine, e)])
                    feel(g, **{who: 1})
                    w.did(f, "paired", e=e, to=[*b], by=[*a], cry="there")
                return [(6, f"Give them your {name}: they lay it here beside their {ELEMENTS[f['e']]}, and the {who} one likes you better", both)]
        return []

    def says(self, w, f):
        g, m, o, e, lone = w.g, mind(w.g, "twins"), self.other(w, f), f.get("e"), w.g.__dict__.get("twins_lone")
        have = f" There is a crystal of {ELEMENTS[e]} in the pocket." if e is not None else ""
        if lone:
            return f"Only the {lone}-haired one is left. " + ("Everything they find is brought to where the other one fell." if f.get("grave") else "The coat is too big.") + have
        if o:
            half, call = f.get("half") or "red", f.get("call")
            if g.turn < f.get("till", 0):
                they = "Has come out of the coat to be with you." if call == "you" else f"Has come out of the coat to see {_who(call)}." if call else "Keeps away from you." if o.get("call") == "you" else "Waits for the other one to come back."
            else:
                they = "Looks for the other one."
            return f"The {half}-haired one, in half a coat. {they}{have}"
        if f["pose"]:
            return ""
        now = f"They look for something to lay beside their crystal of {ELEMENTS[e]}." if e is not None else "They look at what they have laid together." if f.get("rest") and f.get("pairs") else f"The {f.get('chose', 'red')} one chooses the way." if f.get("goal") else "They look for two crystals that go together."
        split = "The red one likes you, the blue one does not." if m["red"] > 0 > m["blue"] else ""
        return f"{now} {split}".strip()

    def show(self, w, f):
        out = {}
        if half := w.g.__dict__.get("twins_lone") or self.other(w, f) and (f.get("half") or "red"):
            out.update(half=half, lone=int(not self.other(w, f)))
        return out


def _who(k):
    from web.toys.life import WHO
    return WHO.get(k, "somebody")
