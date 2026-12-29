"""What there is to know about a dark room before you go in: the scrap by its door is true, and you can always find out the rest."""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_relight import play  # noqa: F401
from web.folk import mind
from web.heavy import BURDENS
from web.marks import ELEMENTS
from web.relight import HALL, LAND
from web.toys import TOYS, life
from web.toys.heavy import know
from web.toys.signs import RULE, SHED, WHOSE

SIGNS, HEAVY, LIFE = (next(t for t in TOYS if t.name == n) for n in ("signs", "heavy", "life"))
WEB = Path(__file__).resolve().parent.parent / "web"


@pytest.fixture
def ground(play, monkeypatch):  # noqa: F811
    """A real floor on which nobody comes by on their own account: (game, the room of an ordinary keeper, the room of one with a burden)."""
    for name in ("hunters", "life"):
        monkeypatch.setattr(next(t for t in TOYS if t.name == name), "turn", lambda g: None)

    def start(name="world"):
        g = play(name).game
        g.actors[:] = [a for a in g.actors if g.holders.get(a.source) is a]
        LIFE.at(g).update(folk=[], drops=[])
        own, odd = (sorted(n for n, a in g.holders.items() if bool(getattr(a, "burden", "")) == is_) for is_ in (False, True))
        return g, own[0], odd[0]
    return start


def stand(g, n):
    """You are where the scrap of that room lies, and nobody has noticed."""
    (at, door), *_ = SIGNS.at(g)["doors"][n]
    g.player.x, g.player.y = at
    g.marks.clear()
    for a in g.actors:
        a.awake = False
    return tuple(at), tuple(door)


def seen(g):
    return g.system("knowledge").seen.setdefault(g.floor, set())


def by(g, n, known=None):
    return next(o for o in SIGNS.show(g, known or {tuple(at) for at, _ in SIGNS.at(g)["doors"][n]}) if o["at"] == SIGNS.at(g)["doors"][n][0][0])


def test_every_dark_room_has_one_outside_and_it_is_true(play):  # noqa: F811
    g = play().game
    for r in [r for r in g.m["regions"] if not r["still"]]:
        g._go(LAND + r["id"])
        doors, dark = SIGNS.at(g)["doors"], {c for n in g.holders for c in g._room(n)}
        assert set(doors) == set(g.holders)
        for n, a in g.holders.items():
            assert 1 <= len(doors[n]) <= 4
            for at, door in doors[n]:
                assert g.level.walkable(*at) and not {tuple(at), tuple(door)} & dark and tuple(at) not in g.steps and SIGNS.gap(g, at, door) <= 3
            o = by(g, n)
            es = [*dict.fromkeys(e for _, e in a.score)]         # one that is plated strikes twice in one colour
            assert o["kind"] == a.kind and o["hard"] == a.danger and o["e"][:len(es)] == es


def test_it_goes_on_being_true_as_the_dark_thickens(ground):
    g, n, _ = ground()
    for lit in (0, 5, 9, 13, 17):
        g.relit = lit
        was = copy.deepcopy(g.holders[n].__dict__)
        o, a = by(g, n), g.holders[n]
        g._rouse(a)
        assert o["hard"] == a.danger and o["e"][:len(a.score)] == [e for _, e in a.score]
        g.actors[:] = [b for b in g.actors if not getattr(b, "small", False)]
        a.__dict__.clear()
        a.__dict__.update(was)


def test_only_a_track_until_you_have_met_that_kind(ground):
    g, n, _ = ground()
    a = g.holders[n]
    g._eyes = frozenset()
    o = by(g, n)
    assert not o["sure"] and a.kind not in (o["name"] + o["says"]).lower() and not any(e in o["says"] for e in ELEMENTS)
    g.signs_met = [a.kind]
    assert not by(g, n)["sure"]                    # you have not seen the scrap yet
    seen(g).add(tuple(SIGNS.at(g)["doors"][n][0][0]))
    o = by(g, n)
    assert o["sure"] and a.kind.capitalize() in o["name"] and ELEMENTS[a.score[0][1]] in o["says"]


def test_whoever_you_have_seen_you_have_met(ground):
    g, n, _ = ground()
    a = g.holders[n]
    g._eyes = {(a.x, a.y)}
    SIGNS.settled(g)
    assert a.kind in g.signs_met and SIGNS.reads(g, n, a) and n not in SIGNS.at(g)["told"]


def test_standing_still_at_its_door_you_hear_who_and_then_what(ground):
    g, _, n = ground()
    a = g.holders[n]
    stand(g, n)
    g._eyes = frozenset()
    SIGNS.settled(g)
    for turn in range(1, RULE + 1):
        assert SIGNS.can(g)[0][3].startswith(f"Stand still: in {(WHOSE if turn <= WHOSE else RULE) - turn + 1} turn")
        g.wait()
        assert not a.awake
        assert (n in SIGNS.at(g)["told"]) == (turn >= WHOSE)
        assert (a.burden in g.__dict__.get("heavy_known", ())) == (turn >= RULE)
    assert not SIGNS.can(g)
    assert next(o for o in HEAVY.show(g, seen(g) | set(map(tuple, HEAVY.at(g)["doors"].values())))["list"] if o["note"] == n)["rule"] == BURDENS[a.burden].rule


def test_a_step_or_a_fight_and_you_begin_again(ground):
    g, _, n = ground()
    at, door = stand(g, n)
    SIGNS.settled(g)
    g.wait()
    assert SIGNS.at(g)["ear"] == [n, 1]
    g.player.x, g.player.y = door
    SIGNS.settled(g)
    assert SIGNS.at(g)["ear"] == [n, 0]
    g.marks[at] = ((1, 0, 0, 0, 0, 0), 9, 0)
    SIGNS.settled(g)
    assert SIGNS.at(g)["ear"][1] == 0 and not SIGNS.can(g)


@pytest.mark.parametrize("how", ["owl", "birds", "page", "chart", "shown"])
def test_whoever_shows_you_the_room_from_afar_has_told_you(ground, how):
    g, _, n = ground()
    a, s = g.holders[n], LIFE.at(g)
    g._eyes, g.fx = frozenset(), []
    seen(g).clear()
    w = life.Turn(g, s).begin()
    c = w.me
    w.onward = life.Turn.onward = lambda self=None, at=None: (a.x, a.y)
    try:
        if how == "page":
            w.drop(c, "page", 9)
            LIFE.entered(g, c)
        elif how == "shown":
            w.show((a.x, a.y), 5)
        else:
            f = life.add(s, how, (c[0] + 1, c[1]), **(dict(want=None) if how == "chart" else {}))
            if how == "chart":
                f["room"] = [n, 0]
                SIGNS.settled(g)
                assert a.burden not in g.__dict__.get("heavy_known", ())
            if how == "birds":
                life.rise(w, f)
            else:
                next(o for o in LIFE.deeds(g) if o[4].startswith(("Look where the owl", "Look at his map")))[5]()
    finally:
        life.Turn.onward = ONWARD
    SIGNS.settled(g)
    assert SIGNS.at(g)["told"][n] == how and a.burden in g.heavy_known
    assert a.name in next(f["say"] for f in g.fx if f["t"] == "signs")


ONWARD = life.Turn.onward


def test_a_map_drawn_in_a_hurry_has_only_the_way_in(ground):
    g, _, n = ground()
    a = g.holders[n]
    g._eyes, g.fx = frozenset(), []
    seen(g).clear()
    f = life.add(LIFE.at(g), "chart", (g.player.x + 1, g.player.y), want=None)
    f["room"] = [n, 1]
    SIGNS.settled(g)
    next(o for o in LIFE.deeds(g) if o[4].startswith("Look at his map"))[5]()
    SIGNS.settled(g)
    assert n not in SIGNS.at(g)["told"] and a.burden not in g.__dict__.get("heavy_known", ())


def test_one_of_the_ten_who_likes_you_and_has_been_by_there_tells_you(ground):
    g, _, n = ground()
    a, (_, door) = g.holders[n], SIGNS.at(g)["doors"][n][0]
    me = (g.player.x, g.player.y)
    g._eyes = frozenset({me})
    seen(g).clear()
    f = life.add(LIFE.at(g), "post", tuple(door), want=None)
    SIGNS.settled(g)
    f["at"] = me
    mind(g, "post")["you"] = 0
    SIGNS.settled(g)
    assert n not in SIGNS.at(g)["told"]
    mind(g, "post")["you"] = 1
    SIGNS.settled(g)
    assert SIGNS.at(g)["told"][n] == "post" and a.burden in g.heavy_known


def test_what_you_have_seen_for_yourself_nobody_has_shown_you(ground):
    g, _, n = ground()
    a = g.holders[n]
    g._eyes = {(a.x, a.y)}
    SIGNS.settled(g)
    seen(g).add((a.x, a.y))
    g._eyes = frozenset()
    SIGNS.settled(g)
    assert a.burden not in g.__dict__.get("heavy_known", ()) and SIGNS.lacks(g, n, a) == RULE
    know(g, a)
    assert not SIGNS.lacks(g, n, a)


def test_asking_changes_nothing_and_the_page_gets_something_plain(ground):
    g, n, odd = ground()
    stand(g, odd)
    SIGNS.settled(g)
    was = copy.deepcopy(SIGNS.at(g)), set(seen(g)), list(g.__dict__.get("signs_met", ()))
    everywhere = {(x, y) for x in range(g.level.w) for y in range(g.level.h)}
    for _ in range(2):
        json.dumps([SIGNS.show(g, everywhere), SIGNS.can(g)])
    assert was == (SIGNS.at(g), seen(g), list(g.__dict__.get("signs_met", ()))) and SIGNS.show(g, set()) is None


def test_a_lit_room_has_none_and_the_hall_has_none(play):  # noqa: F811
    g = play().game
    n, a = sorted(g.holders.items())[0]
    known = {tuple(d[0]) for d in SIGNS.at(g)["doors"][n]}
    assert SIGNS.show(g, known)
    g._relight(n, (a.x, a.y))
    assert not SIGNS.show(g, known)
    g._go(LAND + HALL)
    assert SIGNS.show(g, {(x, y) for x in range(g.level.w) for y in range(g.level.h)}) is None and not SIGNS.can(g)


def test_same_moves_same_end(play):  # noqa: F811
    def go():
        import random
        from tests.test_relight import reader
        s, rng = play(), random.Random(3)
        for _ in range(60):
            s.game.fx = []
            t = s.game.turn
            reader(s, rng)
            if s.game.turn == t:
                s.game.wait()
        return json.dumps([SIGNS.at(s.game), s.game.__dict__.get("signs_met"), s.game.__dict__.get("heavy_known"), s.game.player.hp], sort_keys=True)
    assert go() == go()


def test_the_same_whatever_the_hash_seed(tmp_path):
    run = """
import json, random, sys
from web.serve import Session
s = Session(sys.argv[1], None, 'exploiter', False); g = s.game; g._go('land:' + g.m['first'][0]); rng = random.Random(2); out = []
for _ in range(60):
    o = s.state()['can']; c = rng.choice(o) if o and rng.random() < .5 else ['', 'explore', None]
    s.act(c[1], c[2]); out.append(s.state()['toys'].get('signs'))
print(json.dumps(out))
"""
    world = str(shutil.copy(WEB.parent / "examples" / "world.json", tmp_path))
    said = [subprocess.run([sys.executable, "-c", run, world], cwd=WEB.parent, env={**os.environ, "HOME": str(tmp_path), "PYTHONHASHSEED": n}, capture_output=True, text=True, check=True).stdout for n in ("1", "77")]
    assert said[0] == said[1] and '"hard"' in said[0]


def test_there_is_a_drawing_for_each_of_the_kinds():
    js, kinds = (WEB / "toys_signs.js").read_text(encoding="utf-8"), re.search(r"const BODY = \{(.*?)\}", (WEB / "creatures.js").read_text(encoding="utf-8"))[1]
    names = set(re.findall(r"(\w+): \"", kinds))
    cut = js[js.index("const CUT"):js.index("const BODY")]
    assert names == set(SHED) == set(re.findall(r"^  (\w+): \[", cut, re.M)) and len(names) == 18
    assert re.search(r"const BODY = \{(.*?)\}", js)[1] == kinds
    assert all({len(r) for r in re.findall(r'"([^"]*)"', row)} == {13} for row in re.findall(r"^  \w+: \[(.*)\],$", cut, re.M))
