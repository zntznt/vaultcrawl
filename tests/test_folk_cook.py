"""The cook: a pot that keeps the arithmetic of the ground, and somebody who cannot leave it alone."""
from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from types import SimpleNamespace as N

from web.folk import PEOPLE, mind
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER

COOK = PEOPLE["cook"]


def pot(g, f, *inn, **more):
    f.update({"pot": (f["at"][0] + 1, f["at"][1]), "in": [*inn], "stage": "", "fed": [], "bowl": 0, "t": 0, **more})
    return f["pot"]


def until(g, ok, most=60):
    for n in range(most):
        if ok():
            return n
        g.fx = []
        turn(g)
    if ok():
        return most
    raise AssertionError("it never came to that")


def test_what_lay_about_is_in_the_pot_then_cooked_then_carried_to_whoever_is_hurt(scene):  # noqa: F811
    g, w, (f, post, horn) = scene(("cook", 2, 0), ("post", -3, 2), ("horn", -3, -3), only="cook")
    for i, e in enumerate((FIRE, ICE, CHARGE)):
        w.lay((w.me[0] + i, w.me[1] + 3), e)
    horn["hurt"], horn["at"] = 1, (w.me[0] - 3, w.me[1] - 3)
    until(g, lambda: f.get("stage") == "serve")
    assert not w.shards and sorted(f["in"]) == [FIRE, CHARGE, ICE] and f["n"] == 3
    until(g, lambda: not horn.get("hurt"))
    assert f["fed"] == ["horn"]                    # he likes the letter carrier better, but the horn player was hurt
    until(g, lambda: "post" in f["fed"])
    until(g, lambda: not f["pot"])
    assert w.plants                                # and something comes up where he cooked


def test_with_nothing_about_he_sows_and_chases_the_birds_off(scene):  # noqa: F811
    g, w, (f, b) = scene(("cook", 2, 0), ("birds", -1, 1))
    pot(g, f)
    was = b["at"]
    until(g, lambda: any(e.get("what") == "shoo" for e in g.fx or ()), 20)
    assert w.gap(was, b["at"]) > 4
    until(g, lambda: w.plants, 30)


def test_a_crystal_you_give_counts_and_he_thinks_better_of_you(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 1, 1))
    c = pot(g, f, CHARGE)
    g.held = ICE
    (o,) = offers(g).values()
    assert "crystal of ice" in o[4] and "2 things in it, 2 different" in o[4]
    o[5]()
    assert g.held is None and f["in"] == [CHARGE, ICE] and mind(g, "cook")["you"] == 1 and f["pot"] == c


def test_water_on_the_fire_is_steam_to_hide_in(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 1, 1))
    c = pot(g, f, FIRE)
    g.held = WATER
    (o,) = offers(g).values()
    assert "undoes the fire" in o[4] and "steam" in o[4]
    o[5]()
    assert not f["in"] and {c, (c[0] - 1, c[1])} <= set(g.steam)


def test_he_ladles_marks_into_the_pot_until_it_boils_over(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 2, 1))
    c = pot(g, f, CHARGE, CHARGE, CHARGE, CHARGE)
    x, y = f["at"]
    assert w.mark([(x, y), (x - 1, y)], ACID, 5, 3)
    turn(g)
    assert (x, y) not in g.marks and (x - 1, y) in g.marks and f["in"].count(ACID) == 1
    turn(g)
    assert not f["in"] and c in g.marks and g.fair()      # one too many
    v = g.marks[c][0]
    assert v[CHARGE] == 8 and v[ACID] == 4


def test_nobody_comes_near_that_pot(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 3, 1))
    c = pot(g, f, FIRE, CHARGE)
    foe = N(x=c[0] + 1, y=c[1], awake=True, allegiance="monster")
    g.fx = []
    assert COOK.danger(w, f, [foe]) and (foe.x, foe.y) in g.marks and f["at"] not in g.marks


def test_the_pot_goes_over_as_he_says_and_it_costs_you_his_good_will(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 2, 1))
    c = pot(g, f, FIRE, CHARGE, "weed")
    assert not offers(g)
    mind(g, "cook")["you"] = 2
    (o,) = offers(g).values()
    assert "fire and charge on every square round it, 8 in 2 turns" in o[4]
    o[5]()
    g.pass_turn()
    assert g.ahead()[1][c][0] == 8 and not g.ahead()[0]
    assert mind(g, "cook")["you"] == 1 and not f["in"]


def test_what_he_says_of_the_pot_holds_on_wet_and_marked_ground(scene):  # noqa: F811
    import re
    for inn in ((FIRE, CHARGE), (WATER, CHARGE), (ICE, CHARGE), (ICE, LIGHT, CHARGE)):
        g, w, (f,) = scene(("cook", 2, 1))
        c, mind(g, "cook")["you"] = pot(g, f, *inn), 2
        g.level.pools.add((c[0] + 1, c[1]))
        assert w.mark([(c[0], c[1] + 1)], ACID, 3, 5)
        (o,) = offers(g).values()
        lo, hi, n = re.search(r"it, (\d+)(?: to (\d+))? in (\d) turn", o[4]).groups()
        tiles = [t for t in [c, *w.about(c)] if g.level.walkable(*t)]
        o[5]()
        g.pass_turn()
        got = [g.ahead()[int(n) - 1].get(t, (0,))[0] for t in tiles]
        assert (min(got), max(got)) == (int(lo), int(hi or lo)) and not any(t in a for a in g.ahead()[:int(n) - 1] for t in tiles if a.get(t, (0,))[0]), (inn, o[4], got)


def test_a_bowl_is_worth_what_he_says(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 1, 1))
    pot(g, f, FIRE, CHARGE, "weed", stage="serve", n=3)
    w.bag.add({"scrap": 2})
    had, g.player.hp = w.bag.total(), 10
    (o,) = offers(g).values()
    assert o[4] == "Take a bowl of the cook's soup for 1 matter: 6 life"
    o[5]()
    assert g.player.hp == 16 and w.bag.total() == had - 1 and len(f["in"]) == 2 and not offers(g)
    f["fed"], mind(g, "cook")["you"] = [], -1
    assert not offers(g)
    mind(g, "cook")["you"] = 2
    until(g, lambda: g.player.hp > 16, 12)         # to a friend he brings it


def test_the_kettle_hen_is_a_kettle_and_the_woman_with_the_cage_saw_it(scene):  # noqa: F811
    g, w, (f, cage, hen) = scene(("cook", 2, 0), ("cage", -3, 0), ("hen", 3, 3))
    pot(g, f, LIGHT)
    until(g, lambda: f["in"] == [LIGHT, FIRE], 20)
    assert hen in LIFE.at(g)["folk"] and mind(g, "cage")["cook"] < PEOPLE["cage"].likes.get("cook", 0)


def test_same_seed_same_end(scene):  # noqa: F811
    ends = []
    for _ in range(2):
        g, w, (f, p, b) = scene(("cook", 2, 0), ("post", -2, 2), ("birds", 1, 3))
        w.lay((w.me[0], w.me[1] + 3), FIRE)
        for _ in range(60):
            turn(g)
        ends.append((repr(LIFE.at(g)["folk"]), sorted(w.plants), sorted(w.shards)))
    assert ends[0] == ends[1]
