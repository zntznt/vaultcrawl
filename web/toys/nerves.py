"""What each animal does when the ground is marked or something is awake beside it. The habits of quiet days are in life.py; these grow out of them.

A nerve is `(w, f, foes) -> bool`: True if that was its turn. `foes` are the awake creatures. With False, or for a kind that has none, it runs: off the mark it stands on, or away from
whoever is within two steps. They act on whatever is there, and what they do to the ground is real: a crystal that was going to burst is in somebody's mouth.
"""
from __future__ import annotations

import web.toys.life as life
from web.marks import CHARGE, FIRE, LIGHT, WATER

HEAR = 7                              # from how far trouble gets to them


def fuse(w, c) -> int:
    return w.g.marks[c][1] if c in w.g.marks else 99


def burns(w, c, *elements) -> bool:
    return c in w.g.marks and any(w.g.marks[c][0][e] for e in elements)


def nearest(w, f, tiles, r=HEAR):
    return min((c for c in tiles if w.gap(c, f["at"]) <= r and c in w.s["floor"] and c not in w.s["dark"] and c != w.me), key=lambda c: (w.gap(c, f["at"]), c), default=None)


def pressed(w, f, foes) -> bool:
    """On a mark, or with one of them close by."""
    return f["at"] in w.g.marks or any(w.gap(f["at"], (a.x, a.y)) <= 2 for a in foes)


def tuck(w, f, foes):
    """In. It will do for one blast (see `spared`)."""
    if not pressed(w, f, foes) or f.get("crack") or f["k"] == "hermit" and f.get("e") is None:
        return False
    if f["pose"] not in ("tuck", "shut"):
        w.did(f, "tuck")
    f["pose"], f["t"] = "shut" if f["k"] == "tent" else "tuck", 2
    return True


def spared(w, f) -> str:
    """It went off under them, and they are still there. What it cost them, in words, or nothing."""
    if f["pose"] not in ("tuck", "shut") or f.get("crack"):
        return ""
    c = f["at"]
    f["pose"] = ""
    if f["k"] == "snail":
        f["crack"] = 1
        w.g.level.pools.add(c)
        w.g.system("reactions").add_prop(*c, "wet")
        return "The snail's can has sprung a leak."
    if f["k"] == "hermit":
        f["e"], f["rest"] = None, 0
        return "The hermit's shell is gone. It needs another."
    f["crack"] = 1
    if spot := w.spot(c):
        w.drop(spot, "bundle", 40)
    return "The tent still stands. Something fell out of it."


def dog(w, f, foes):
    """Whoever started it. Sparks, right under them."""
    foe = min((a for a in foes if a.allegiance == "monster" and w.gap((a.x, a.y), f["at"]) <= HEAR), key=lambda a: (w.gap((a.x, a.y), f["at"]), a.x, a.y), default=None)
    if not foe and not pressed(w, f, foes):
        return False
    if f["pose"] in ("sleep", "wake"):
        f["pose"] = ""
        w.did(f, "bark")
        w.startle(f["at"], HEAR)
        return True
    f["home"], f["t"] = f["at"], 0         # where it stops, it sleeps
    f["rest"] = max(0, f.get("rest", 0) - 1)
    if not foe or f["rest"] and pressed(w, f, foes):
        return False
    c = foe.x, foe.y
    w.dash(f, c, 2)
    if w.gap(f["at"], c) <= 1 and not f["rest"] and w.mark([c], FIRE, 3, 2):
        f["rest"] = 4
        w.did(f, "bark", e=FIRE, to=[*c])
    return True


def rat(w, f, foes):
    """First the crystal, then the running."""
    c = None if f.get("e") is not None else nearest(w, f, w.shards, 5)
    if c == f["at"] or c and w.dash(f, c, 2) and c == f["at"]:
        f["e"] = w.lift(c)
        w.did(f, "steal", e=f["e"])
        return True
    return bool(c) and f["at"] not in w.g.marks


def silverfish(w, f, foes):
    """A body that will burst is still a meal, only quicker."""
    c = None if f.get("e") is not None else nearest(w, f, w.rot, 5)
    if c and (c == f["at"] or w.dash(f, c, 2) and c == f["at"]):
        f["e"], f["pose"] = w.g.loads.get(c), ""
        w.rot.pop(c, None)
        w.g.level.bodies.pop(c, None)
        w.did(f, "ate", e=f["e"])
        return True
    return bool(c) and f["at"] not in w.g.marks


def moth(w, f, foes):
    """How beautiful."""
    c = nearest(w, f, (c for c in w.g.marks if burns(w, c, FIRE, LIGHT)), HEAR)
    if c and c != f["at"]:
        w.dash(f, c, 2)
        if f["at"] == c:
            w.did(f, "circle", cry="oh")
    return bool(c)


def hen(w, f, foes):
    """Oh no, oh no. And there it is."""
    if not pressed(w, f, foes):
        return False
    f["rest"], c = max(0, f.get("rest", 0) - 1), w.spot(f["at"])
    if not f["rest"] and c and w.lay(c, FIRE):
        f["rest"], f["pose"] = 12, ""
        w.did(f, "laid", cry="BWAAK", to=[*c])
        w.startle(f["at"], 4)
    return False                       # and she runs all the same


def hare(w, f, foes):
    """Down its hole. Nothing reaches it there, and now you know where that is."""
    if f["at"] == f["den"]:
        f["pose"] = "sit"
        return True
    return pressed(w, f, foes) and w.gap(f["at"], f["den"]) <= 9 and w.dash(f, tuple(f["den"]), 3)


def up(w, f, foes):
    """Up, and down again somewhere else."""
    if f["at"] in w.g.marks and f["pose"] != "up" or f["k"] == "heron" and pressed(w, f, foes):
        life.rise(w, f)
    elif f["pose"] == "up":
        f["pose"] = ""
    return True


def bearers(w, f, foes):
    """They set down the clock. All about them, nothing gets any later for a turn. Then they take it up and walk on."""
    f["rest"] = max(0, f.get("rest", 0) - 1)
    near = {c for c in w.g.marks if w.gap(c, f["at"]) <= 2}
    if not near or f["rest"]:
        return not pressed(w, f, foes)
    marks = {c: (m[0], m[1] + (c in near), *m[2:]) for c, m in w.g.marks.items()}
    if not w.g.fair(marks):
        return False
    w.g.marks, f["rest"] = marks, 8
    w.did(f, "halt", cry="tick")
    return True


def owl(w, f, foes):
    """It looks at the worst of it, until the last moment."""
    c = min((c for c in w.g.marks if w.gap(c, f["at"]) <= 12), key=lambda c: (-sum(w.g.marks[c][0]) * sum(map(bool, w.g.marks[c][0])), w.gap(c, f["at"]), c), default=None)
    if not c or fuse(w, f["at"]) <= 1:
        return False
    f["to"], f["pose"] = [*w.off(f["at"], c)], ""
    return True


def jelly(w, f, foes):
    """Light and charge are drink, marked or not. Somebody has to drink it."""
    pure = [c for c in w.g.marks if burns(w, c, LIGHT, CHARGE) and not any(n for e, n in enumerate(w.g.marks[c][0]) if e not in (LIGHT, CHARGE))]
    c = None if f.get("with") else nearest(w, f, pure, HEAR)
    if not c:
        return False
    w.dash(f, c, 2)
    if f["at"] == c:
        e = LIGHT if burns(w, c, LIGHT) else CHARGE
        w.g._sweep({c})
        f["with"], f["e"], f["pose"] = 24, e, "full"
        w.did(f, "drink", e=e)
    return True


def mitten(w, f, foes):
    """To the other one. Without the other one, to you."""
    if not pressed(w, f, foes):
        return False
    other = next((o for o in w.folk if o["k"] == "mitten" and o is not f and w.gap(o["at"], f["at"]) <= 9), None)
    goal = other["at"] if other else w.me
    return goal not in w.g.marks and w.gap(goal, f["at"]) > 1 and w.dash(f, goal, 2)


def elk(w, f, foes):
    """All the candles at once, and everybody else with it."""
    if pressed(w, f, foes) and f["pose"] != "out":
        f["pose"], f["t"] = "out", 40
        w.did(f, "bolt")
        w.startle(f["at"], 6)
    return False


def chair(w, f, foes):
    """Behind you. You are the furniture now."""
    of = min((c for c in (*w.g.marks, *((a.x, a.y) for a in foes)) if w.gap(c, w.me) <= 6 and c != w.me), key=lambda c: (w.gap(c, w.me), c), default=None)
    if not of or w.gap(f["at"], w.me) > HEAR:
        return False
    i, j = w.off(of, w.me)
    c = w.me[0] + (i > 0) - (i < 0), w.me[1] + (j > 0) - (j < 0)
    if f["at"] != c and w.free(c):
        w.dash(f, c, 2)
    return f["at"] not in w.g.marks


def porter(w, f, foes):
    """This way, please."""
    door = min((c for c in w.g.ways if w.gap(c, f["at"]) <= 14), key=lambda c: (w.gap(c, f["at"]), c), default=None)
    if not door or f["at"] in w.g.marks:
        return False
    if w.gap(f["at"], door) > 2:
        return w.to(f, door, 2)
    if f["pose"] != "point":
        w.did(f, "try", cry="this way", to=[*door])
    f["pose"] = "point"
    return True


NERVE = dict(snail=tuck, hermit=tuck, tent=tuck, dog=dog, rat=rat, silverfish=silverfish, moth=moth, hen=hen, hare=hare, heron=up, birds=up, bearers=bearers, owl=owl, jelly=jelly,
             mitten=mitten, elk=elk, chair=chair, porter=porter)
