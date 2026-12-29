"""The two scales: laid so that it can be done, by the ordinary code, and what they teach about the two in one coat holds anywhere."""
import random

import pytest

from tests.folk_kit import LIFE, scene, turn  # noqa: F401
from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.folk.twins import goes, lay
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, add, forecast
from web.puzzles import PUZZLES, twins as T
from web.serve import Session  # noqa: F401

US = PUZZLES["twins"]


@pytest.fixture
def board(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "twins")
    for n in range(6):
        g, o = ground(play, "twins", n)
        if o:
            return g, o
    pytest.skip("no room")


def drawn(n, hard, monkeypatch, size=(7, 5)):
    """One of them, without a world round it."""
    monkeypatch.setattr(T.Scales, "two", staticmethod(lambda g: {"pose": ""}))
    monkeypatch.setattr(T.Scales, "put", staticmethod(lambda g, lies: None))
    return T.Scales().lay(None, random.Random(n), (10, 10), size, hard)


def on(o, lies=None):
    lies = o["laid"] if lies is None else lies
    return tuple(T.add((), *(lies[c] for c in p if c in lies)) for p in o["pans"])


@pytest.mark.parametrize("hard", (1, 2, 3))
def test_as_laid_it_can_be_done_and_not_by_the_first_thing_one_tries(monkeypatch, hard):
    seen = set()
    for n in range(24):
        o = drawn(n, hard, monkeypatch, ((7, 5), (5, 5))[n % 2])
        start = on(o)
        seen.add(start)
        assert len(o["laid"]) == 6 and T.after(start, None) == ((start, None),)       # nothing in it for the two to do
        plan = T.way(start, o["asks"], 6)
        assert len(plan) == o["deeds"] in T.DEALS[hard][0] and T.holds(o["pans"], o["laid"], plan)
        assert not any(T.level(s[0], o["asks"]) for s in T.known(start, 2)[1]), "it falls to two deeds and some luck"
    assert len(seen) > 8, "always the same one"


def test_a_scale_reads_what_the_ground_would_do():
    for es in ((), (FIRE,), (FIRE, ICE), (FIRE, WATER), (FIRE, WATER, CHARGE), (LIGHT, ACID, ICE, CHARGE), (CHARGE, ICE, WATER)):
        marks = {}
        for e in es:
            add(marks, (0, 0), e, 1, 1)
        assert T.reads(T.add((), *es)) == next((gone[0, 0][0] for gone in forecast(marks, set()) if gone), 0)
    assert T.reads((FIRE, WATER)) == 0 and T.reads((WATER, CHARGE, ICE)) == 9


def test_what_is_true_on_the_scales_is_true_in_the_open(scene):  # noqa: F811
    """What has company they leave, what lies alone they carry to what lies alone, and what you stand beside they do not touch."""
    g, w, (f,) = scene(("twins", 0, -2))
    f.update(e=None, found=9)
    at = lambda x, y: (w.me[0] + x, w.me[1] + y)      # noqa: E731
    lay(w, at(-3, 3), WATER), lay(w, at(-2, 3), CHARGE), lay(w, at(3, 3), ICE), lay(w, at(3, -3), LIGHT), lay(w, at(1, 0), FIRE)
    for _ in range(30):
        turn(g)
    loads = g.loads
    assert loads.get(at(-3, 3)) == WATER and loads.get(at(-2, 3)) == CHARGE and loads.get(at(1, 0)) == FIRE
    a, b = (next(c for c, e in loads.items() if e == k) for k in (ICE, LIGHT))
    assert max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1 and goes(ICE, LIGHT)


def test_the_cord_puts_all_of_it_back_and_what_is_yours_stays_yours(board):
    g, o = board
    laid, tiles = dict(o["laid"]), [*o["laid"]]
    assert not US.moved(g, o) and US.lies(g, o) == laid
    US.settled(g, o)
    g.player.x, g.player.y = c = tiles[0]
    g.held = None
    assert g.take()
    US.settled(g, o)
    assert o["lent"] and US.moved(g, o)
    g.system("structures").crystals.pop(tiles[1]), g.level.bodies.pop(tiles[1])            # and somebody has carried one off
    US.undo(g, o)
    assert US.lies(g, o) == laid and g.held is None, "what was from here goes back"
    US.settled(g, o)
    g.held = laid[c]
    g.player.x, g.player.y = o["cord"]
    US.settled(g, o)
    g.system("structures").crystals.pop(c), g.level.bodies.pop(c)
    US.undo(g, o)
    assert US.lies(g, o) == laid and g.held == laid[c], "what you brought is yours"


def test_on_the_cord_a_is_the_cord_whoever_stands_by(board):
    g, o = board
    c = next(iter(o["laid"]))
    g.player.x, g.player.y = o["cord"]
    g.held = g.level.bodies[c]
    g.system("structures").crystals.pop(c), g.level.bodies.pop(c)
    US.two(g)["at"] = (o["cord"][0] + 1, o["cord"][1])
    assert [q for q in P.can(g) if q[0] == "a"] and not LIFE.act(g) and P.act(g) and US.lies(g, o) == o["laid"]


def test_level_is_not_enough_while_it_still_moves(board):
    g, o = board
    for c in o["laid"]:
        g.system("structures").crystals.pop(c), g.level.bodies.pop(c)
    a, b = (p[4] for p in o["pans"])                       # the middle of each
    US.put(g, {a: FIRE, (a[0] - 1, a[1]): CHARGE, (a[0], a[1] + 1): ACID, b: WATER, (b[0] + 1, b[1]): ICE, (b[0], b[1] + 1): LIGHT})
    assert US.turn(g, o)
    g.level.bodies[a[0], a[1] + 1], g.level.bodies[a] = FIRE, CHARGE
    g.level.bodies[a[0] - 1, a[1]] = CHARGE                # C C F on the one, and nothing cool among them: alone, all three
    assert T.reads(US.now(g, o)[0]) == 6 and not US.turn(g, o)
    assert "left one reads 6, the right one 9" in US.says(g, o)


def test_without_them_it_says_so_and_nobody_is_shut_in(board):
    g, o = board
    far = g._reach(o["cord"])
    assert all(c in far for c in o["tiles"] if c not in P.solid(g))
    g.level.toys["life"]["folk"][:] = [f for f in g.level.toys["life"]["folk"] if f["k"] != "twins"]
    assert "not here any more" in US.says(g, o) and str(US.shows(g, o)) and all(k in ELEMENTS for ks in US.shows(g, o)["kinds"] for k in ks)


def test_it_plays_out_by_the_ordinary_code(board):
    """Hand by hand as worked out, nobody else about: every crystal is moved by `take`, by what the two offer, and by what they do."""
    g, o = board
    folk = g.level.toys["life"]["folk"]
    folk[:] = [f for f in folk if f["k"] == "twins"]
    g.actors.clear()
    f, tiles = folk[0], P.those(g)[0]["tiles"]
    clear = [c for c in tiles if g.level.walkable(*c) and all(max(abs(c[0] - t[0]), abs(c[1] - t[1])) > 1 for t in o["laid"])] or [o["cord"]]
    for _ in range(12):
        plan = T.way(tuple(US.now(g, o)), o["asks"], 6, g.held, f.get("e"))
        assert plan or o["done"]
        if o["done"]:
            break
        if plan[0]:
            g.player.x, g.player.y = next(c for c in o["pans"][plan[0][0]] if g.loads.get(c) == plan[0][1])
            assert g.take()
        else:
            g.player.x, g.player.y = clear[0]
            f["at"] = o["mid"] if max(abs(o["mid"][0] - clear[0][0]), abs(o["mid"][1] - clear[0][1])) < 3 else clear[0][0], clear[0][1] + (1 if (clear[0][0], clear[0][1] + 1) in tiles else -1)
            next(q[5] for q in LIFE.deeds(g) if q[4].startswith("Give them"))()
            g.pass_turn()
        g.player.x, g.player.y = clear[0]
        for _ in range(30):
            if o["done"] or US.still(g, o):
                break
            g.wait(False)
    assert o["done"] and g.level.walkable(*o["box"])
