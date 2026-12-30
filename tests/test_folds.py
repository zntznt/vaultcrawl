"""Folds: rooms whose notes link touch, once there is light on one side."""
import pytest

from tests.test_relight import play  # noqa: F401
from web.relight import LAND
from web.toys import TOYS

FOLDS = next(t for t in TOYS if t.name == "folds")


def folds(g):
    return {c: ends for c, ends in FOLDS.at(g).items() if ends}


@pytest.fixture(params=["world", "world_v2"])
def lands(play, request):  # noqa: F811
    """Every world of a small vault, one after the other."""
    def each():
        g = play(request.param, hall=True).game
        for land in sorted(g.lands):
            g._go(LAND + land)
            yield g
    return each


def test_a_fold_joins_two_rooms_whose_notes_link_and_comes_back(lands):
    some = 0
    for g in lands():
        nodes = g.m["graph"]["nodes"]
        for c, (a, b) in folds(g).items():
            some += 1
            assert b in nodes[a]["neighbors"] or a in nodes[b]["neighbors"]
            out = g.steps[c]
            assert g.level.tiles[out[1]][out[0]] != "#" and out not in g.steps
            back = next(p for p in folds(g) if abs(p[0] - out[0]) + abs(p[1] - out[1]) == 1 and folds(g)[p] == (b, a))
            assert abs(g.steps[back][0] - c[0]) + abs(g.steps[back][1] - c[1]) == 1
    assert some


def test_it_is_shut_until_one_of_the_two_is_lit(lands):
    for g in lands():
        for c, (a, b) in folds(g).items():
            g.lit -= {a, b}
            assert FOLDS.shut(g, c) and not g.level.walkable(*c)
            g.lit.add(b)
            assert not FOLDS.shut(g, c) and g.level.walkable(*c)


def test_you_step_in_and_stand_in_the_other_room(lands):
    for g in lands():
        for c, (a, b) in list(folds(g).items())[:4]:
            g._settle(a)
            g.actors[:] = []
            at = next((x, y) for x, y in FOLDS.at(g) if FOLDS.at(g)[x, y] is None and abs(x - c[0]) + abs(y - c[1]) == 1)
            g.player.x, g.player.y = at
            g.try_move(c[0] - at[0], c[1] - at[1])
            assert (g.player.x, g.player.y) == g.steps[c]


def test_nobody_mistakes_a_fold_for_the_front_door(lands):
    for g in lands():
        assert not set(g.sills) & set(folds(g))
