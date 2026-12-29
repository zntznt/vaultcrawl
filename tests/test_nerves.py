"""What each animal does when something is wrong. No two of them the same."""
from types import SimpleNamespace as N

import pytest

from tests.folk_kit import LIFE, scene, turn  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, LIGHT, add
from web.toys import life


def beast(g, w, k, at, **more):
    f = life.add(LIFE.at(g), k, (w.me[0] + at[0], w.me[1] + at[1]), **more)
    w.begin()
    return f


def bang(g, c):
    g.went = {}
    LIFE.blown(g, {tuple(c): (5, 1, 0, False)})


def alight(g, c, e=FIRE, n=3):
    add(g.marks, tuple(c), e, 5, n)


def test_the_snail_shuts_itself_in_and_its_can_leaks(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "snail", (2, 0))
    c = f["at"]
    alight(g, c)
    turn(g)
    assert f["pose"] == "tuck" and f["at"] == c
    bang(g, c)
    assert f in LIFE.at(g)["folk"] and c in g.level.pools
    turn(g)
    bang(g, f["at"])
    assert f not in LIFE.at(g)["folk"]                       # once


def test_the_hermit_loses_its_house_and_lives(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "hermit", (2, 0), e=ACID)
    alight(g, f["at"])
    turn(g)
    bang(g, f["at"])
    assert f in LIFE.at(g)["folk"] and f["e"] is None


def test_the_rat_takes_the_crystal_out_of_the_fire(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "rat", (3, 0))
    c = w.me[0] + 1, w.me[1]
    w.lay(c, ACID)
    alight(g, c)
    for _ in range(3):
        turn(g)
    assert f["e"] == ACID and c not in g.loads and f["at"] not in g.marks


def test_the_silverfish_eats_what_was_going_to_burst(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "silverfish", (3, 0))
    c = w.me[0] + 1, w.me[1]
    g.system("decay").corpses[c], g.level.bodies[c] = 40, CHARGE
    alight(g, c)
    for _ in range(3):
        turn(g)
    assert c not in g.loads and f["e"] == CHARGE


def test_the_moth_goes_to_the_fire(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "moth", (4, 0), far=(0, 0))
    c = w.me[0] + 1, w.me[1]
    alight(g, c)
    turn(g)
    turn(g)
    assert f["at"] == c


def test_the_dog_goes_for_whoever_started_it_and_nobody_blames_you(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "dog", (4, 0))
    f["pose"] = "sleep"
    foe = N(x=w.me[0] + 1, y=w.me[1] + 2, awake=True, allegiance="monster", glyph="x")
    g.actors[:] = [foe]
    alight(g, w.me)
    for _ in range(4):
        turn(g)
    assert f["pose"] == "" and w.gap(f["at"], (foe.x, foe.y)) <= 3
    assert g.marks[foe.x, foe.y][0][FIRE] and [foe.x, foe.y] in [list(c) for c in LIFE.at(g)["theirs"]]


def test_the_hen_lays_when_she_least_should(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "hen", (2, 0))
    alight(g, f["at"])
    turn(g)
    assert FIRE in g.loads.values() and f["at"] not in g.marks


def test_where_the_bearers_set_down_the_clock_nothing_gets_later(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "bearers", (2, 0))
    near, far = f["at"], (w.me[0] - 3, w.me[1])
    alight(g, near)
    alight(g, far)
    turn(g)
    assert g.marks[near][1] == 4 and g.marks[far][1] == 3
    turn(g)
    assert g.marks[near][1] == 4 if near in g.marks else True      # and not every turn


def test_the_jellyfish_drinks_a_mark_of_light_and_leaves_one_of_acid(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "jelly", (3, 0))
    light, acid = (w.me[0] + 1, w.me[1]), (w.me[0] - 2, w.me[1])
    alight(g, light, LIGHT, 5)
    alight(g, acid, ACID, 5)
    turn(g)
    turn(g)
    assert light not in g.marks and acid in g.marks and f["pose"] == "full"


def test_the_hare_is_safe_in_its_hole(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "hare", (2, 0), den=(w.me[0] + 4, w.me[1]))
    alight(g, f["at"])
    turn(g)
    assert f["at"] == f["den"]
    bang(g, f["den"])
    assert f in LIFE.at(g)["folk"]


def test_the_chair_gets_behind_you(scene):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, "chair", (0, 2))
    alight(g, (w.me[0] + 1, w.me[1]))
    turn(g)
    turn(g)
    assert f["at"] == (w.me[0] - 1, w.me[1])


@pytest.mark.parametrize("k", sorted(set(life.CALLED) - {"camel"}))
def test_none_of_them_hurts_you_moves_you_or_shuts_you_in(scene, k):  # noqa: F811
    g, w, _ = scene()
    f = beast(g, w, k, (2, 1), den=(w.me[0] + 3, w.me[1] + 1), far=(w.me[0], w.me[1] + 3))
    g.actors[:] = [N(x=w.me[0] + 3, y=w.me[1] + 3, awake=True, allegiance="monster", glyph="x")]
    for c in (f["at"], (w.me[0] + 1, w.me[1])):
        alight(g, c, n=4)
    w.lay((w.me[0] + 2, w.me[1] - 1), CHARGE)
    was = g.player.hp, g.player.x, g.player.y
    for _ in range(6):
        turn(g)
        assert g.fair() and was == (g.player.hp, g.player.x, g.player.y)
        assert all(o["at"] in LIFE.at(g)["floor"] for o in LIFE.at(g)["folk"])


def test_the_bold_ones_follow_you_into_a_held_room_and_come_out_again(scene):  # noqa: F811
    g, w, _ = scene()
    f, s, me = beast(g, w, "moth", (4, 0), far=(0, 0)), LIFE.at(g), w.me
    room = {(me[0] + i, me[1] + j) for i in range(-2, 3) for j in range(-2, 3)}
    g.holders["x"] = N(x=me[0], y=me[1])
    g._room = lambda n: room
    alight(g, (me[0] + 1, me[1]))
    turn(g)
    turn(g)
    assert f["at"] in room
    g.marks.clear()
    for _ in range(8):
        turn(g)
        if f["pose"] == "perch":
            break
    assert f["pose"] == "perch" or f["at"] not in room
