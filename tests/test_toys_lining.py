"""A lining swallows what has its element in it on its part, three times, gives it to your next blow, and makes you louder. What the page says you would feel is what you feel."""
import random

import pytest

from tests.test_relight import play  # noqa: F401
from tests.test_toys_body import game, sums  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, ICE, add
from web.relight import BODY
from web.toys import TOYS
from web.toys.body import WAYS
from web.toys.lining import COST, HITS, PARTS, fed, linings


def quiet(g):
    g.actors[:], g.marks, g._town_tiles, g.phased = [], {}, set(), False
    g.level.pools.clear()
    return g.player.x, g.player.y


def sewn(g, part, e, n=HITS):
    BODY.of(g).setdefault("lined", {})[part] = [e, n]


def test_at_a_bench_with_a_crystal_and_matter_and_nowhere_else(game):  # noqa: F811
    s, g = game
    me = quiet(g)
    offered = lambda: any(o[1] == "line" for o in s.state()["can"])
    g.system("salvage").inventory(g).add({"scrap": COST})
    g.held = FIRE
    assert not offered()
    s.act("line", 2)
    assert g.held == FIRE and not linings(g)
    g.system("machines").fabricators = {(me[0] + 1, me[1])}
    assert offered()
    had = g.system("salvage").inventory(g).total()
    menu = s.act("line", None)["menu"]
    assert menu["do"] == "line" and len(menu["options"]) == 4 and g.held == FIRE
    for junk in (9, -1, "torso", [1], {}, True):
        s.act("line", junk if junk is not True else None)
        assert g.held == FIRE
    s.act("line", PARTS.index("legs"))
    assert linings(g) == {"legs": [FIRE, HITS]} and g.held is None and g.system("salvage").inventory(g).total() == had - COST
    assert s.state()["toys"]["lining"]["parts"] == {"legs": ["fire", HITS]}


@pytest.mark.parametrize("lies, swallowed", [({FIRE: 6}, True), ({FIRE: 3, CHARGE: 1}, True), ({FIRE: 2, CHARGE: 1, ACID: 1}, True), ({CHARGE: 6}, False)])
def test_it_swallows_whatever_has_its_element_in_it(game, lies, swallowed):  # noqa: F811
    s, g = game
    me = quiet(g)
    sewn(g, "torso", FIRE)
    for e, n in lies.items():
        add(g.marks, me, e, n, 1)
    whole = min(g.cap(), g.ahead()[0][me][0])
    says, g.fx = s.state()["me"]["feels"], []
    assert says == (0 if swallowed else whole)
    g.wait(False)
    assert sum(f["n"] for f in g.fx if f["t"] == "hit" and f["b"] == g.player._tag) == says
    assert linings(g)["torso"][1] == HITS - swallowed and bool(fed(g)) == swallowed
    sums(g)


def test_what_it_swallowed_goes_into_the_next_blow_and_two_kinds_multiply(game):  # noqa: F811
    s, g = game
    a = next(a for a in g.holders.values() if not getattr(a, "burden", ""))
    me = quiet(g)
    way = next(k for k, (i, j) in WAYS.items() if g.level.walkable(me[0] + i, me[1] + j) and not i * j)
    at = me[0] + WAYS[way][0], me[1] + WAYS[way][1]
    g.actors[:] = [a]
    g._arm(a, 1)
    a.x, a.y, a.awake, a.open, a.kind, a.hp, a.max_hp = *at, True, 9, "beast", 500, 500
    BODY.of(g)["fed"] = {FIRE: 3, CHARGE: 2}
    assert s.state()["toys"]["lining"]["full"] == {"fire": 3, "charge": 2}
    g._blow(a)
    assert not fed(g)
    laid = {}
    for who, *_ in g.sown:
        laid[who] = 1
    assert "lining" in laid


def test_both_offers_do_what_they_say(game):  # noqa: F811
    s, g = game
    me = quiet(g)
    way = next(k for k, (i, j) in WAYS.items() if g.level.walkable(me[0] + i, me[1] + j) and not i * j)
    at = me[0] + WAYS[way][0], me[1] + WAYS[way][1]
    toy = next(t for t in TOYS if t.name == "lining")
    sewn(g, "torso", FIRE)
    sewn(g, "legs", ICE)
    assert not toy.strike(g)
    add(g.marks, me, FIRE, 5, 1)
    assert [o[2] for o in toy.strike(g)] == [["lining", ["stay"]]]
    s.act("use", ["lining", ["stay"]])
    assert (g.player.x, g.player.y) == me and fed(g) == {FIRE: 5} and g.player.hp == g.player.max_hp
    quiet(g)
    add(g.marks, at, ICE, 9, 1)
    assert [o[2] for o in toy.strike(g)] == [["lining", ["step", way]]]
    turn = g.turn
    for junk in (["step"], ["step", "q"], ["step", [1]], [], None, "stay", ["stay"]):
        s.act("use", ["lining", junk])
    assert g.turn == turn
    s.act("use", ["lining", ["step", way]])
    assert (g.player.x, g.player.y) == at and fed(g) == {FIRE: 5, ICE: 6} and g.player.hp == g.player.max_hp


def test_only_on_its_own_part_and_three_times(game):  # noqa: F811
    _, g = game
    quiet(g)
    sewn(g, "legs", FIRE)
    g.at, g.deed = (g.player.x, g.player.y), ""
    from web.marks import Harm
    hit = lambda: g._wound(None, Harm(4, 4, 1 << FIRE), what=1 << FIRE)
    hit()
    assert linings(g)["legs"][1] == HITS and g.player.hp == g.player.max_hp - 4
    g.at = (g.player.x - 1, g.player.y)
    for _ in range(HITS):
        hit()
    assert not linings(g) and g.player.hp == g.player.max_hp - 4
    hit()
    assert g.player.hp == g.player.max_hp - 8


def test_every_lining_is_heard(game):  # noqa: F811
    from web.toys.senses import loud_of
    _, g = game
    quiet(g)
    g.run = 0
    one = loud_of(g, None)
    sewn(g, "legs", FIRE)
    sewn(g, "head", ICE)
    assert loud_of(g, None) == one + 2


def test_what_the_page_says_you_feel_comes_true(game):  # noqa: F811
    s, g = game
    me, dice = quiet(g), random.Random(3)
    met = set()
    for _ in range(200):
        quiet(g)
        g.level.ice.clear() if hasattr(g.level, "ice") else None
        BODY.of(g)["on"], g.player.hp, g.standins = {}, g.player.max_hp, 0
        BODY.of(g)["lined"] = {}
        sewn(g, dice.choice(PARTS), dice.randrange(6), dice.randint(1, 3))
        g.boons["mech"] = dice.randrange(2)
        for _ in range(dice.randint(1, 3)):
            add(g.marks, me, dice.randrange(6), dice.randint(1, 4), 1)
        says = s.state()["me"]["feels"]
        g.fx = []
        g.wait(False)
        assert sum(f["n"] for f in g.fx if f["t"] == "hit" and f["b"] == g.player._tag) == says
        met.add(any(f["t"] == "body" and f["what"] == "lining" for f in g.fx))
        sums(g)
    assert met == {True, False}
