"""The punched roll: a floor that marks itself, a scale that wants one number, and brews lent for the run."""
import random

import pytest

from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.marks import CHARGE, FIRE, ICE, WATER, Law, add
from web.puzzles import brews as B
from web.toys.brews import FAR, HOLD, MAKES

IT = B.Bench()
TOY = B.brews()


@pytest.fixture
def roll(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "brews")

    def lay(n=0, hard=0):
        g, o = ground(play, "brews", n)
        if o and hard:
            o.update(hard=hard, **IT.asks(g.law, B.punch(random.Random(n), Law(*g.law[:4]), hard)))
        if o:
            g.level.toys["life"]["folk"][:] = []       # anybody may come and spoil it, but not while we look whether it can be done
            g._legislate()
            IT.again(g, o)
        return g, o
    return lay


def crank(g, o):
    g.player.x, g.player.y = o["cord"]
    g.try_move(o["crank"][0] - g.player.x, o["crank"][1] - g.player.y)


def play_it(g, o, way):
    """These brews at these beats, standing where one may stand, and then it goes off."""
    crank(g, o)
    x, y = o["at"]
    for beat in range(1, 16):
        if o["done"]:
            return
        if use := next((u for u in way if u[0] == beat), None):
            c = (x + use[2][0], y + use[2][1])
            if use[1] == "string":
                g.player.x, g.player.y = next(t for t in ((x + a, y + b) for a, b in sorted(B.BESIDE[use[2]])) if t in g.marks)
            TOY.do(g, [use[1], *c])
        else:
            g.player.x, g.player.y = o["cord"]
            g.wait(False)


@pytest.mark.parametrize("hard", (1, 2, 3))
@pytest.mark.parametrize("n", range(3))
def test_it_can_be_done_as_it_lies(roll, n, hard):
    g, o = roll(n, hard)
    if not o:
        pytest.skip("no room in this world")
    had, life = g.system("salvage").inventory(g).total(), g.player.hp
    play_it(g, o, o["way"])
    assert o["done"], (o["roll"], o["way"], o["want"], o["last"])
    assert g.system("salvage").inventory(g).total() == had and g.player.hp == life
    assert not g.level.lent


@pytest.mark.parametrize("hard", (1, 2, 3))
def test_the_number_takes_everything_that_is_lent(hard):
    law, seen = Law(), set()
    for n in range(6):
        cards, kit, want, way = B.punch(random.Random(n), law, hard)
        seen.add((repr(cards), want))
        assert len(way) == len(kit) and want in B.sums(cards, law, 2)
        for i in range(len(kit)):
            assert want not in B.explore(cards, kit[:i] + kit[i + 1:], law)
    assert len(seen) == 6


def test_every_way_it_counts_can_be_walked():
    """Two draws one after the other from tiles two steps apart are no way, even where another way leaves the same marks."""
    cards = [[1, 1, FIRE, 4, 1, 3], [1, 2, ICE, 4, 4, 4], [1, 3, WATER, 2, 3, 3], [2, 3, 5, 3, 4, 3], [3, 3, CHARGE, 6, 4, 4]]
    ways = B.explore(cards, ("string", "string"), Law())[39]
    assert ways and not any(p[0][:3] == (5, "string", (3, 2)) and p[1][:3] == (6, "string", (2, 2)) for p in ways)


def test_a_try_that_fails_shows_what_it_came_to_and_the_cord_puts_all_back(roll):
    g, o = roll()
    laid = repr({k: v for k, v in o.items()})
    crank(g, o)
    assert o["beat"] == 2 and g.marks and g.level.lent == dict(B.Counter(o["kit"])) and IT.moved(g, o)
    while o["beat"] or any(c in g.marks for c in o["tiles"]):
        g.wait(False)
    add(g.marks, o["mid"], CHARGE, 3, 1)
    g.wait(False)
    assert o["last"] == 3 and "was 3" in IT.says(g, o) and not o["done"]
    g.player.x, g.player.y = o["cord"]
    assert P.act(g) and not IT.moved(g, o)
    assert repr({k: v for k, v in o.items()}) == laid
    assert not {c for c in o["tiles"] if c in g.wet() or c in g.wet().ice}


def test_the_crank_waits_until_the_ground_is_quiet(roll):
    g, o = roll()
    crank(g, o)
    turn, beat = g.turn, o["beat"]
    crank(g, o)
    assert (g.turn, o["beat"]) == (turn, beat)


def test_what_is_lent_stays_there(roll):
    g, o = roll()
    crank(g, o)
    assert {k for k, *_ in TOY.options(g)} >= {"weight"} & set(o["kit"])
    g.player.x, g.player.y = next((x, y) for y in range(g.level.h) for x in range(g.level.w) if g.level.walkable(x, y) and (x, y) not in o["tiles"] and max(abs(x - o["at"][0]), abs(y - o["at"][1])) > 9)
    g.wait(False)
    assert not g.level.lent


def test_what_you_learn_does_not_spoil_it(roll):
    g, o = roll()
    g.boons["assembler"] += 1                      # three kinds together count for more from now on
    for _ in range(2):
        g.wait(False)
    assert o["law"][3] == g.law.kinds > 0
    play_it(g, o, o["way"])
    assert o["done"]


def test_a_cup_may_be_set_down_there_and_its_crystal_goes_back(roll):
    g, o = next((g, o) for g, o in (roll(n, 1) for n in range(12)) if o and "cup" in o["kit"])
    crank(g, o)
    c = next(c for c in sorted(g.marks) if c != o["cord"])
    TOY.do(g, ["cup", *c])
    g.wait(False)
    assert c in g.loads and o["cups"] == [c]
    while o["beat"] or any(t in g.marks for t in o["tiles"]):
        g.wait(False)
    crank(g, o)
    assert c not in g.loads


def test_it_is_so_everywhere(roll):
    """The same in a fight, paid for, under a creature: fire and water undo each other, three kinds count three times, and a weight makes it wait."""
    g, o = roll()
    x, y = o["mid"]
    g.relit = 9
    g.system("salvage").inventory(g).add({"scrap": 20})
    g.player.x, g.player.y = x + 1, y
    for t, e, n in (((x + 1, y), CHARGE, 4), ((x - 1, y), FIRE, 3), ((x, y - 1), ICE, 2)):
        add(g.marks, t, e, n, 3)
    foe = next(a for a in g.actors if a is not g.player)
    foe.allegiance, foe.x, foe.y = "monster", x, y
    was = {t: m[1] for t, m in g.marks.items()}
    w = TOY.would(g, "weight", (x, y))
    assert all(w["marks"][t][1] == was[t] + HOLD for t in was)
    drawn = TOY.would(g, "string", (x, y))["marks"]
    assert B.step({(x, y): (drawn[x, y][0], 1, 9)}, set(), g.law)[2][x, y][0] == (4 + 3 + 2) * (3 + g.law.kinds)
    add(drawn, (x, y), WATER, 1, 1)
    assert B.step({(x, y): (drawn[x, y][0], 1, 9)}, set(), g.law)[2][x, y][0] == (4 + 2) * 2
    assert B.FAR == FAR and MAKES["string"][1] > 0
