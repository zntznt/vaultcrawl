"""The letter carrier. He goes a round between everybody who lives here, and nothing has ever stopped it: not weather, not teeth, not a wall of fire.

What lies near one of them he leaves beside the next: a crystal is a parcel, and so is a fish or a bundle, whoever it was meant for. What he saw he tells at every
stop, so a thing you did in one corner is known in the other, and what he likes about you decides which half of it he tells. He puts his
foot only where nothing goes off this turn, but he never looks two turns ahead. His bag and his stories are his own: they come with him
from world to world (`g.folk_post`). In a world, `f` keeps the round: stop, done, t (turns he still stands here), get (a crystal he has seen).
"""
from __future__ import annotations

from collections import deque

import web.folk as folk                # the ten themselves are only there once all their files are read
from web.folk import FAR, Person, mind, sway
from web.marks import ELEMENTS, ORTH

HOUSED = ("hermit", "hen", "snail", "tent", "owl", "dog", "porter")      # where few people live, these have a letterbox as well
ROUND = (*ORTH, (1, 1), (-1, 1), (1, -1), (-1, -1))


THINGS = {"scrap": "some scrap", "bundle": "a bundle", "float": "a crate", "ember": "an ember", "star": "a star", "fish": "a fish", "candle": "a candle", "rime": "clean ice", "page": "a loose page", "bottle": "a bottle"}


def named(e) -> str:
    return THINGS.get(e) or f"a crystal of {ELEMENTS[e]}"


def letters(w):
    """The letterboxes of this world (web/puzzles/post.py), or None. `flag` is the one that calls him, `on` where he has been since he came to it."""
    return next((o for o in w.g.level.__dict__.get("toys", {}).get("puzzles", {}).get("list", ()) if o["k"] == "post" and not o["done"]), None)


def here(w, f):
    """Where he reckons from: the tile the thing lay on. It is the one he stands on, but nobody stands on a letterbox."""
    post = letters(w)
    return post["at"] if post and post["on"] is not None else f["at"]


def off(w, a, b) -> tuple:
    """How far that is, and of two that are as far, the straighter one."""
    return w.gap(a, b), sum(map(abs, w.off(a, b)))


def way(w, goal, till=None, shut=()) -> dict:
    """How far each tile is from the goal, till it has reached him. His own, and never kept: the page asks as well, and asking must change nothing."""
    floor, dark, far, q = w.s["floor"], w.s["dark"], {goal: 0}, deque([goal])
    while q and len(far) < 1800 and (at := q.popleft()) != till:
        for c in ((at[0] + i, at[1] + j) for i, j in ORTH):
            if c not in far and c in floor and c not in dark and (c not in shut or c == till):
                far[c] = far[at] + 1
                q.append(c)
    return far


def path(w, f, goal) -> dict:
    """The way there round whoever stands about, or, if they fill it, up to them."""
    far = way(w, goal, f["at"], {w.me, *((a.x, a.y) for a in w.g.actors), *(o["at"] for o in w.folk)})
    return far if f["at"] in far else way(w, goal, f["at"])


def turns(w, f, goal, near=1) -> int:
    """How many turns till he is there, if nobody gets in his way: he cuts corners, so it is fewer than the steps of the field."""
    far, c, n = path(w, f, goal), f["at"], 0
    while c in far and (w.gap(c, goal) > near if near else c != goal):
        c = min((o for i, j in ROUND for o in [(c[0] + i, c[1] + j)] if far.get(o, far[c]) < far[c] and (not (i and j) or (c[0] + i, c[1]) in w.s["floor"] and (c[0], c[1] + j) in w.s["floor"])), key=lambda o: far[o])
        n += 1
    return n + 1                               # and one to hand it over


class Post(Person):
    name = "post"
    likes = {"cook": 2, "horn": 1, "tailor": 1, "diver": 1, "scarf": 1, "chart": 1, "twins": 1, "moon": 1}      # and nothing for the one with the cage

    # ---------------------------------------------------------------- his bag, and whom he goes to
    def bag(self, w, f) -> dict:
        b = w.g.__dict__.setdefault("folk_post", {"e": None, "by": None, "to": None, "heard": []})
        f["e"] = b["e"] if b["e"] in range(6) else None      # so that it is seen, and lies there if he falls
        return b

    def pack(self, w, f, e, by=None, to=None):
        self.bag(w, f).update(e=e, by=by, to=to)
        f["stop"] = None
        self.bag(w, f)

    def stops(self, w, f) -> dict:
        """{who: where}: everybody he can walk to, you too once he likes you. Where few people live, whoever sits in a shell or a hedge has a letterbox as well, and so has a dark room."""
        if (post := letters(w)) and post["on"] is not None:      # at the letterboxes he sees to them, and then to people again
            return {("box", i): c for i, c in enumerate(post["boxes"])}
        far = way(w, f["at"])
        out = {o["k"]: o["at"] for o in w.folk if o["k"] in folk.PEOPLE and o is not f and o["at"] in far}
        if mind(w.g, "post")["you"] > 0 and w.me in far:
            out["you"] = w.me
        if len(out) < 3:
            near = sorted((far[o["at"]], o["id"], o["at"]) for o in w.folk if o["k"] in HOUSED and o["at"] in far)
            out.update({i: at for _, i, at in near[:3 - len(out)]})
            out.update({n: c for _, n, c in self.doors(w, f, far)[:3 - len(out)]})
        return out

    def doors(self, w, f, far=None) -> list:
        """Rooms still held, their keeper asleep: (steps, whose, the last tile before it). He does not go in."""
        g, far, out = w.g, far or way(w, f["at"]), []
        for n, a in sorted(g.holders.items()):
            if a.allegiance == "monster" and not getattr(a, "awake", True) and (a.x, a.y) in (room := set(g._room(n))):
                beside = {(x + i, y + j) for x, y in [*room, *(s for s, to in g.sills.items() if to in room)] for i, j in ORTH}
                out += [(far[c], n, c) for c in beside if c in far and w.gap(c, w.me) <= 16]
        return sorted(out)

    def next(self, w, f, foes=()):
        """Who is next, and where they are: (who, where), or None. Only looks: what is asked by the page must change nothing."""
        g, b = w.g, self.bag(w, f)
        to, all_ = b["to"], self.stops(w, f)
        if b["e"] in range(6) and to in (None, "foe"):
            foe = min(((w.gap((a.x, a.y), f["at"]), (a.x, a.y)) for a in foes if a.allegiance == "monster"), default=None)
            if foe and foe[0] <= (16 if to else 5):
                return "foe", foe[1]
        if isinstance(to, tuple):              # a room: its keeper, the door, the world
            a = g.holders.get(to[0]) if to[2] == g.land else None
            return (to[0], to[1]) if a and not getattr(a, "awake", True) else ("you", w.me)
        if to:                                 # nobody of that name here: back to whoever sent it
            return (to, all_[to]) if to in all_ else ("you", w.me)
        if (post := letters(w)) and post["flag"] is not None:
            return ("box", post["flag"]), post["boxes"][post["flag"]]
        if f.get("stop") in all_ and f["stop"] != b["by"]:
            return f["stop"], all_[f["stop"]]
        done, ok = f.get("done", []), lambda k: k != b["by"]
        left = [k for k in all_ if ok(k) and k not in done] or [k for k in all_ if ok(k) and k not in done[-1:]] or [*all_]
        who = min(left, key=lambda k: (off(w, all_[k], here(w, f)), all_[k], str(k)), default=None)
        return (who, all_[who]) if left else None

    def called(self, w, k) -> str:
        from web.toys.life import CALLED, WHO
        if isinstance(k, tuple) and k[0] == "box":
            return f"the letterbox for {ELEMENTS[post['wants'][k[1]]]}" if (post := letters(w)) and k[1] < len(post["wants"]) else "a letterbox"
        return {"you": "you", "foe": "whatever is in his way"}.get(k) or WHO.get(k) or (w.g.holders[k].name if k in w.g.holders else next((CALLED[o["k"]] for o in w.folk if o["id"] == k), "nobody"))

    # ---------------------------------------------------------------- the round
    def live(self, w, f) -> bool:
        return self.round(w, f, lambda goal: w.step(f, path(w, f, goal)))

    settled = live                             # a light of his own, and the round goes on from there

    def round(self, w, f, go, foes=()) -> bool:
        b, get, post = self.bag(w, f), f.get("get"), letters(w)
        trays = {c: i for i, c in enumerate(post["boxes"]) if post["tray"][i] is not None} if post and post["on"] is not None else {}
        if f.get("t", 0) > 0:
            f["t"] -= 1
            return True
        lying = {d["at"]: d for d in w.s["drops"]}
        if get and (tuple(get) not in w.shards and tuple(get) not in lying and tuple(get) not in trays or b["e"] is not None or post and post["flag"] is not None):
            f["get"] = get = None
        if get and (f["at"] == tuple(get) or tuple(get) in trays and w.gap(f["at"], get) <= 1):
            box = trays.get(tuple(get))
            if box is not None:
                e, post["tray"][box] = post["tray"][box], None
            elif f["at"] in w.shards:
                e = w.lift(f["at"])
            else:
                w.s["drops"].remove(lying[f["at"]])
                e = lying[f["at"]]["k"]
            near = min(((w.gap(o["at"], f["at"]), o["k"]) for o in w.folk if o["k"] in folk.PEOPLE and o is not f), default=(99, None))
            if post and post["on"] is not None:
                post["at"] = tuple(get)
            f["get"] = None
            self.pack(w, f, e, by=("box", box) if box is not None else near[1] if near[0] <= 6 else None)      # it lay by them, so it is from them
            w.did(f, "stow", **(dict(e=e) if e in range(6) else {}))
            return True
        if b["e"] is None and not get and not (post and post["flag"] is not None):      # a flag is up: there first
            seen = [(*off(w, c, here(w, f)), c) for c in [w.crystal(f, 8), *(trays if post and post["on"] is not None else lying)] if c and list(c) not in f.get("laid", []) and c != w.me]
            c = min((c for c in seen if c[0] <= (4 if w.fight else 8)), default=(None,))[-1]
            f["get"] = get = c if c and f["at"] in way(w, c, f["at"]) else None
        who, at = (None, tuple(get)) if get else self.next(w, f, foes) or (None, None)
        if at is None:
            return False
        if not get and who != "foe" and not b["to"]:
            f["stop"] = who
            if who in f.setdefault("done", []):
                f["done"] = f["done"][-1:]     # once round
        if not get and w.gap(f["at"], at) <= 1 or who in w.g.holders and f["at"] == at:
            self.arrive(w, f, who, at)
        elif go(at):
            f["stuck"] = 0
        else:                                  # no way there, or somebody stands in it
            f["stuck"] = f.get("stuck", 0) + 1
            if f["stuck"] > (8 if b["to"] else 3) or f["at"] not in way(w, at, f["at"]):
                f["laid"] = [*f.get("laid", []), [*at]][-4:]      # let it lie
                f["get"], f["stuck"], f["stop"] = None, 0, None
                f.setdefault("done", []).append(who) if who in self.stops(w, f) else None
                b["to"] = "you" if b["to"] and who != "you" else None
        return True

    def arrive(self, w, f, who, at):
        b, them = self.bag(w, f), w.person(who)
        if isinstance(who, tuple) and who[0] == "box":
            return self.box(w, f, who, at)
        f["stop"], f["t"] = None, 5 if who == "horn" or who in f.get("done", [])[-1:] else 2
        f.setdefault("done", []).append(who)
        if who != "foe" and who not in w.g.holders:
            w.startle(f["at"], 3)              # he knocks, wherever it is
        if b["e"] is not None and (b["to"] or who != "cage"):
            self.deliver(w, f, who, at, them)
        elif who == "horn":
            w.did(f, "knock", cry="no letter?")
        else:
            w.did(f, "knock", cry="post!")
        for n in b["heard"] if them else ():
            if who not in n["know"]:
                n["know"].append(who)
                mood = mind(w.g, "post")["you"]
                if n["by"] == "you" and mood and (n["what"] in ("hurt", "fell")) == (mood > 0):
                    continue                   # he keeps it to himself: who likes you leaves out the bad half, who does not, the good
                folk.PEOPLE[who].heard(w, them, dict(what=n["what"], by=n["by"], to=n["to"], at=at))
                if n["by"] == "you":
                    w.did(f, "tell", say=f"The letter carrier tells {self.called(w, who)} what you did {'to' if n['what'] in ('hurt', 'fell') else 'for'} {'him' if n['to'] == 'post' else self.called(w, n['to'])}.")
        if who == "cook" and f.pop("hurt", None):
            f["t"] = 4
            w.did(f, "ate", say="The cook feeds the letter carrier until he is whole again.")

    def box(self, w, f, who, at):
        """At a letterbox. The one with the flag up is where he begins; then each has one visit, and what he has with him goes in, if there is room."""
        b, post = self.bag(w, f), letters(w)
        w.startle(f["at"], 3)
        if post["on"] is None:
            post.update(flag=None, on=[], ran=[], at=tuple(at))
            f.update(stop=None, done=[], laid=[])
            return self.deliver(w, f, who, at, None) if b["e"] is not None else w.did(f, "knock", cry="post!")      # what he had with him he sets down there, and does not take up again
        post["on"].append(who[1])
        post["at"] = tuple(at)
        f["stop"] = None
        f.setdefault("done", []).append(who)
        if isinstance(b["by"], tuple):
            post["ran"].append([b["by"][1], who[1]])      # from there to here: the string he leaves lying behind him
        if b["e"] in range(6) and post["slot"][who[1]] is None:
            e, post["slot"][who[1]] = b["e"], b["e"]
            self.pack(w, f, None)
            f["sent"] = [*at]
            w.did(f, "post", to=[*at], cry="post!", e=e)
        elif b["e"] is not None:
            self.deliver(w, f, who, at, None)

    def deliver(self, w, f, who, at, them):
        from web.toys.life import glad
        g, b = w.g, self.bag(w, f)
        e, by = b["e"], b["by"]
        if who in g.holders:
            a = g.holders[who]
            room = g._room(who)
            c = next((c for c in sorted(w.about((a.x, a.y))) if c in room and g.level.walkable(*c) and g.actor_at(*c) is None and c not in g.loads and c not in w.s["busy"] and c not in g._gates), None)
        else:
            c = w.spot(at) or w.spot(f["at"])
        kept = them and by == "you" and (them.get("want") or [0])[:2] == ["crystal", e] and them["pose"] != "glad"
        if not kept:
            if not c:
                return                         # no room for it: he keeps it
            if e in THINGS:
                w.drop(c, e, 40)
            else:                              # not `w.lay`: there is no more lying about than before he took it
                w.shards[c], g.level.bodies[c] = 0, e
        self.pack(w, f, None)
        f["sent"], what = [*(c or at)], named(e)
        f["laid"] = [*f.get("laid", []), [*(c or at)]][-4:]
        more = dict(e=e) if e in range(6) else {}
        say = {"foe": f"The letter carrier has {what} for whatever is after you.", "you": f"Nobody there: your {what[2:]} comes back." if by == "you" else f"Post for you: {what}{', from ' + self.called(w, by) if by else ''}."}.get(who) or by == "you" and f"Your crystal of {ELEMENTS[e]} is with {self.called(w, who)}."
        w.did(f, "post", to=[*(c or at)], cry="post!", **more, **(dict(say=say) if say else {}))
        if kept:
            glad(w, them)
        elif them and by == "you":
            w.news("helped", "you", who, at)
        elif them and isinstance(by, str) and mind(g, who)[by] < 2:
            sway(g, who, by, 1)                # they think it was meant for them

    # ---------------------------------------------------------------- when something is wrong
    def danger(self, w, f, foes) -> bool:
        """The round goes on, through marked ground as well: he only never stands where it goes off this turn. A parcel for nobody in particular goes to whoever is in his way."""
        if f["pose"] == "walk":
            return False
        soon = w.g.threat()
        ok = lambda c: c not in soon and c in w.s["floor"] and c not in w.s["dark"] and w.g.level.walkable(*c) and c not in w.full
        around = lambda: [(f["at"][0] + i, f["at"][1] + j) for i, j in ROUND if not (i and j) or (f["at"][0] + i, f["at"][1]) in w.s["floor"] and (f["at"][0], f["at"][1] + j) in w.s["floor"]]

        def go(goal):
            far = path(w, f, goal)
            best = min((c for c in around() if ok(c) and c in far), key=lambda c: (far[c], c), default=None)
            if best and far[best] < far.get(f["at"], 1 << 20):
                w.did(f, "through", cry="mind the post") if best in w.g.marks and f["at"] not in w.g.marks else None
                w.put(f, best)
            return best is not None
        if f["at"] in soon:
            f["t"] = 0
            to = self.next(w, f, foes)
            far = path(w, f, to[1]) if to else {}
            c = min((c for c in around() if ok(c)), key=lambda c: (far.get(c, 1 << 20), c in w.g.marks, c), default=None)
            return c is not None and (w.put(f, c) or True)      # back, if it must be: the way to go only reaches as far as him
        return self.round(w, f, go, foes)

    def caught(self, w, f, by, yours) -> bool:
        """What he carries takes it for him, and is lit now."""
        g, e = w.g, self.bag(w, f)["e"]
        if e is None:
            return False
        self.pack(w, f, None)
        if e in THINGS:
            w.did(f, "split", cry="the parcel!", say="The parcel took it for the letter carrier.")
            return True
        tiles = [f["at"], *((f["at"][0] + i, f["at"][1] + j) for i, j in ORTH)]
        lit = w.mark(tiles, e, g.force(), 2)
        if lit and by:
            g.signed.update({c: by for c in tiles if c in g.marks and c not in g.signed})
        if yours:
            sway(g, "post", "you", -1)
        w.did(f, "split", cry="the parcel!", e=e, say="The parcel took it for the letter carrier." + (" It goes off in 2 turns." if lit else ""))
        return True

    # ---------------------------------------------------------------- others, and you
    def heard(self, w, f, n):
        super().heard(w, f, n)
        if n["what"] in ("hurt", "fell", "helped", "glad") and n.get("by") and n.get("to"):
            saw = [o["k"] for o in w.folk if o["k"] in folk.PEOPLE and w.gap(o["at"], n["at"]) <= FAR and (o["at"] == n["at"] or w.g._sees(o["at"], n["at"]))]
            b = self.bag(w, f)
            b["heard"] = [*b["heard"], dict(what=n["what"], by=n["by"], to=n["to"], know=[*saw, n["to"]])][-4:]

    def offers(self, w, f, fight) -> list:
        g, b, held = w.g, self.bag(w, f), w.g.held
        crystal, mood = lambda e: f"crystal of {ELEMENTS[e]}", mind(g, "post")["you"]
        if f["pose"] == "walk":
            return []

        def send(to):
            e, g.held = g.held, None
            self.pack(w, f, e, "you", to)
            f.update(t=0, get=None)
            w.did(f, "stow", e=e)

        def take(cross=()):
            g.held = b["e"]
            for k in cross:
                sway(g, k, "you", -1)
            w.did(f, "trade", e=g.held)
            self.pack(w, f, None)
        if b["e"] is not None:
            to = self.next(w, f)
            if b["e"] in THINGS or held is not None or fight or not to:
                return []
            if "you" in (to[0], b["by"]):
                return [(6 if to[0] == "you" else 1, f"Take your {crystal(b['e'])} from the letter carrier", take)]
            who = to[0] if to[0] in folk.PEOPLE else None
            return [(1, f"Take the {crystal(b['e'])} out of the letter carrier's bag: it was for {self.called(w, to[0])}, and {'both think' if who else 'he thinks'} less of you", lambda: take(["post", *([who] if who else [])]))]
        if held is None or mood < 0:
            return []
        if fight:
            foe = min(((w.gap((a.x, a.y), f["at"]), a.x, a.y, a.name) for a in g.actors if getattr(a, "awake", False) and a.allegiance == "monster"), default=None)
            return [(5, f"Post your {crystal(held)} to {foe[3]}: he walks up and leaves it beside them", lambda: send("foe"))] if foe and foe[0] <= 16 else []
        far = way(w, f["at"])
        near = min(((o.get("want") != ["crystal", held] or o["pose"] == "glad", far[o["at"]], o["k"]) for o in w.folk if o["k"] in folk.PEOPLE and o is not f and o["at"] in far and w.gap(o["at"], w.me) <= 16), default=None)
        if mood >= 2 and (not near or near[0]) and (doors := self.doors(w, f, far)):
            _, note, c = doors[0]
            return [(7, f"Post your {crystal(held)} to {g.holders[note].name}: in {turns(w, f, c, 0)} turns he slips it under the door, and it lies beside them", lambda: send((note, c, g.land)))]
        return [(5, f"Post your {crystal(held)} to {self.called(w, near[2])}: in {turns(w, f, w.person(near[2])['at'])} turns {'he leaves it beside them, and they think better of you' if near[0] else 'they have it, and it is what they want'}", lambda: send(near[2]))] if near else []

    def says(self, w, f) -> str:
        b, at = self.bag(w, f), f.get("stop")
        if b["e"] is not None:
            to = self.next(w, f)
            return f"Has {named(b['e'])}{' from ' + self.called(w, b['by']) if b['by'] else ''}{' for ' + self.called(w, to[0]) if to else ''}."
        if f.get("t") and f.get("done") and f["done"][-1] == "horn":
            return "Waits for a letter from the horn player, who never writes back."
        return "Has seen something to take along." if f.get("get") else f"On his round, to {self.called(w, at)}." if at is not None else "On his round."

    def show(self, w, f) -> dict:
        b = self.bag(w, f)
        tale = [n["what"] in ("hurt", "fell") for n in b["heard"] if n["by"] == "you" and any(k not in n["know"] for k in self.stops(w, f) if k in folk.PEOPLE)]
        return dict(e=ELEMENTS[b["e"]] if b["e"] in range(6) else None, has=b["e"] is not None, sent=f.get("sent"), tale=0 if not tale else 2 if any(tale) and mind(w.g, "post")["you"] <= 0 else 1)
