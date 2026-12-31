"""The gongs: laid so that it can be done and not by the first try, put back by the cord, and done with what holds everywhere else."""
import random

import pytest

from tests.folk_kit import scene, turn  # noqa: F401
from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.folk import mind
from web.folk.tailor import Tailor
from web.marks import ICE, LIGHT, WATER
from web.puzzles import PUZZLES
from web.puzzles.tailor import falls, gap, picks, rung
from web.toys import TOYS

IT = PUZZLES["tailor"]


@pytest.fixture
def board(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "tailor")
    monkeypatch.setattr(next(t for t in TOYS if t.name == "hunters"), "turn", lambda g: None)      # who comes after you is another matter

    return lambda n=0: ground(play, "tailor", n)


def boards(board, many=2):
    out = [(g, o) for n in range(many) for g, o in [board(n)] if o]
    assert out, "it is never laid"
    return out


def quiet(g, o):
    """Nobody else about, and you on the cord."""
    g.actors.clear()
    life = g.level.toys["life"]
    life["folk"][:] = [f for f in life["folk"] if f["k"] == "tailor"]
    life["due"] = 1 << 20
    g.player.x, g.player.y = o["cord"]
    g._arrive()
    return life["folk"][0]


def lie(g, o, where):
    """Everything of it is put there, as if it had been drawn there."""
    for c in o["at"]:
        g.system("structures").crystals.pop(c, None)
        g.level.bodies.pop(c, None)
    for c, (_, e) in zip(where, o["laid"]):
        IT.put(g, c, e)
    IT.settled(g, o)
    o["at"] = list(where)
    o["others"] = sorted(g.loads.keys() - set(where))


def test_as_laid_it_does_not_come_out_and_as_it_should_lie_it_does(board):
    for g, o in boards(board):
        loads = dict(o["laid"])
        assert not falls(g, loads, o["tiles"], o["gongs"])
        a, b = o["end"]
        assert picks(dict(zip((a, b), loads.values())), o["tiles"]) == [tuple(sorted((a, b)))]
        assert rung(g, dict(zip((a, b), loads.values())), [(a, b)], a, o["gongs"]) == len(o["gongs"])


@pytest.mark.parametrize("hard", [2, 3])
def test_the_harder_ones_need_each_thing_put_right(board, hard):
    """What would mislead him has to go, and one blast has to take two gongs: none of it for show, and no two alike."""
    g, o = board()
    xs, ys = zip(*o["tiles"])
    x, y = min(xs) + 1, min(ys) + 1
    if max(xs) - x < 7 and max(ys) - y < 7:
        x, y = 30, 30                                  # too small here: a bare floor will do
        for j in range(28, 37):
            for i in range(28, 39):
                if j < g.level.h and i < g.level.w:
                    g.level.tiles[j][i] = "."
    inner = [(i, j) for j in range(y, y + 5) for i in range(x, x + 7)]
    tiles = [(i, j) for j in range(y - 1, y + 6) for i in range(x - 1, x + 8)]
    rng, out = random.Random(3), []
    for _ in range(9000):
        if len(out) < 3 and (d := IT.draft(g, rng, inner, tiles, hard)):
            out.append(d)
    assert len(out) == 3 and len({repr(d) for d in out}) == 3
    for d in out:
        (p, k), (q, e), (c, n) = d["laid"]
        a, b = d["end"]
        assert len(d["gongs"]) == (3 if hard > 2 else 2) and (p != a) == (hard > 2) and q != b
        assert not falls(g, {a: k, b: e, c: n}, tiles, d["gongs"]) and falls(g, {a: k, b: e}, tiles, d["gongs"])


def test_what_was_reckoned_is_what_happens(board):
    """He sews it himself, it is thrown at, and it opens; and one turn out if what lies at the far end is only near its gong."""
    done = 0
    for g, o in boards(board):
        f = quiet(g, o)
        for right in (False, True):
            lie(g, o, o["end"] if right else [c for c, _ in o["laid"][:2]])
            two = tuple(o["at"][:2])
            for _ in range(60):
                if any({*two} == {*s} for s in getattr(g.level, "sewn", ())):
                    break
                g.wait(False)
                g.player.hp = g.player.max_hp
                f["reel"] = 2
            else:
                break                                  # something else lies nearer to him here
            g.cause = False
            g._burst(two[0], ride=False)
            for _ in range(4):
                g.wait(False)
            assert o["done"] is right
            if not right and min(o["hit"]) >= 0:
                assert max(o["hit"]) - min(o["hit"]) == 1
        done += o["done"]
    assert done


def test_the_cord_puts_all_of_it_back_and_gives_anew_what_is_gone(board):
    g, o = boards(board)[0]
    quiet(g, o)
    assert not IT.moved(g, o)
    laid = dict(o["laid"])
    first = o["laid"][0][0]
    e = laid[first]
    g.system("structures").crystals.pop(first)
    g.level.bodies.pop(first)
    g.held = e                                         # your own, brought from elsewhere
    o["at"][0] = None
    assert IT.moved(g, o) and P.act(g)
    assert all(g.loads.get(c) == e for c, e in laid.items()) and g.held == e
    assert not IT.moved(g, o)


def test_what_you_carry_off_from_here_goes_back_and_never_doubles(board):
    g, o = boards(board)[0]
    quiet(g, o)
    c, e = o["laid"][0]
    many = len(g.loads)
    g.player.x, g.player.y = c
    assert g.take() and o["at"][0] == "hand"
    g.player.x, g.player.y = o["cord"]
    assert P.act(g) and g.held is None and len(g.loads) == many


def test_with_nothing_to_throw_the_cord_gives_one_and_no_more(board):
    g, o = boards(board)[0]
    quiet(g, o)
    bag = g.system("salvage").inventory(g)
    from runtime.game import _spend_matter
    _spend_matter(bag, bag.total())
    assert P.act(g) and bag.total() == 1 and not IT.moved(g, o)


def test_it_says_how_it_stands(board):
    g, o = boards(board)[0]
    o["hit"] = [4, 5]
    was = repr(o)
    assert "1 turn after" in IT.says(g, o) and IT.shows(g, o)["late"] == 1
    g.level.toys["life"]["folk"][:] = []
    assert "not in this world" in IT.says(g, o) and repr(o) == was


def test_the_neighbours_leave_it_and_what_lies_elsewhere_is_fair_game_again(board):
    """He sews what they walk round; and he thinks better of whoever tore it for this."""
    g, o = boards(board)[0]
    f, floor = quiet(g, o), g.level.toys["life"]["floor"]
    g.wait(False)
    mine = {c for c, _ in o["laid"]}
    assert not mine & floor
    there = next(c for c in o["tiles"] if c in floor and c not in o["gongs"] and c != o["cord"])
    lie(g, o, [there, *[c for c, _ in o["laid"][1:]]])
    IT.settled(g, o)
    assert there not in floor and o["laid"][0][0] in floor
    was = mind(g, "tailor")["you"]
    o["hit"] = [g.turn] * len(o["gongs"])
    P.turn(g)
    assert o["done"] and mine | {there} <= floor and mind(g, "tailor")["you"] == was + 2 and f


def test_nobody_is_held_fast_by_what_is_drawn_under_him(board):
    g, o = boards(board)[0]
    f = quiet(g, o)
    f["at"] = tuple(o["end"][1])
    lie(g, o, o["end"])
    for _ in range(40):
        g.wait(False)
        if any({*o["end"]} == {*s} for s in getattr(g.level, "sewn", ())):
            return
    raise AssertionError("he never got off it")


def test_out_in_the_open_as_well_the_far_end_goes_at_once_and_what_lies_there_a_turn_later(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 2, 1))
    a, b = ((w.me[0] + 3, w.me[1] - 3), (w.me[0] + 3, w.me[1] + 3))
    w.lay(a, WATER)
    w.lay(b, ICE)
    for _ in range(60):
        turn(g)
        if getattr(g.level, "sewn", ()):
            break
    g._burst(a, ride=False)
    g._reap()
    g._tick()
    boom = next(q for q in reversed(g.fx) if q["t"] == "boom")
    hit = {(x, y) for x, y, n, *_ in boom["tiles"] if n}
    assert b in hit and (b[0], b[1] - 1) not in hit                  # the one square, and nothing round it
    g._reap()
    g._tick()
    boom = next(q for q in reversed(g.fx) if q["t"] == "boom")
    assert any((x, y) == (b[0], b[1] - 1) and n for x, y, n, *_ in boom["tiles"])


def test_he_takes_the_two_that_are_the_least_walk(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 2, 1))
    three = {(w.me[0] - 4, w.me[1] - 4): WATER, (w.me[0], w.me[1] - 4): ICE, (w.me[0] + 4, w.me[1] - 4): LIGHT}
    for c, e in three.items():
        w.lay(c, e)
    for _ in range(60):
        turn(g)
        if f.get("end"):
            break
    assert gap(*map(tuple, f["end"])) == 4 and Tailor.pick(gap, (w.me[0] + 2, w.me[1] + 1), three, ()) == tuple(map(tuple, f["end"]))


def test_settled_by_his_lamp_he_goes_on_sewing(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 2, 1))
    f["pose"] = "glad"
    w.lay((w.me[0] + 3, w.me[1] - 3), WATER)
    w.lay((w.me[0] + 3, w.me[1] + 3), ICE)
    for _ in range(60):
        turn(g)
        if getattr(g.level, "sewn", ()):
            return
    raise AssertionError("never")
