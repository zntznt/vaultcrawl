"""At home in one colour: what the ground does to a keeper from danger 3 on, that the page's number is the one that comes true, and that you are no part of it."""
import json
import random

import pytest

from tests.test_relight import add, arena, play  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER, Harm
from web.toys.home import Home, at_home, foil


@pytest.fixture
def held(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    a.kind, a.danger, a.home, a.burden, a.temper = "beast", 3, FIRE, "", ""
    g.level.pools, g.level.ice, g.level.grass = set(), {}, set()
    g.rigs.clear()
    a.score = [("jab", CHARGE)]
    return g, a


@pytest.mark.parametrize("lies, you, it", [
    ({FIRE: 6}, 6, 0),                             # its own alone is nothing
    ({CHARGE: 6}, 6, 6),
    ({LIGHT: 3, CHARGE: 3}, 12, 12),
    ({FIRE: 3, CHARGE: 3}, 12, 6),                 # its own adds, and does not multiply
    ({WATER: 6}, 6, 12),                           # what undoes it counts for two
    ({WATER: 3, CHARGE: 3}, 12, 18),
])
def test_what_the_same_tile_does_to_you_and_to_it(held, lies, you, it):
    g, a = held
    for e, n in lies.items():
        add(g.marks, (a.x, a.y), e, n, 1)
    n = g.ahead()[0][a.x, a.y][0]
    assert (n, g.takes(a, n)) == (you, it)
    was = a.hp
    assert Home().show(g, {(a.x, a.y)})["list"][0][1:] == ["fire", "water", you, it]
    g.wait()
    assert was - a.hp == it


def test_a_blow_is_a_blow_and_who_is_at_home_nowhere(held):
    g, a = held
    assert g.takes(a, g.might(), "blow") == g.might()
    a.burden = "plate"
    assert at_home(a) is None
    a.burden, a.kind = "", "scribe"                # beaten with its own words, so they have to hurt it
    assert at_home(a) is None


def test_every_colour_is_undone_by_another():
    assert {e: foil(e) for e in range(6)} == {FIRE: WATER, WATER: FIRE, ACID: LIGHT, LIGHT: ACID, ICE: FIRE, CHARGE: ICE}


def test_only_from_danger_three_and_in_its_first_colour(held):
    g, a = held
    for danger in range(1, 6):
        g._arm(a, danger)
        assert (a.home is None) == (danger < 3)


def test_the_number_is_a_plain_one_to_everybody_else():
    n = Harm(12, 3, 5)
    assert json.dumps([n, n + 2, min(n, 40)]) == "[12, 14, 12]" and (n + 2).per == 3 and n == 12


def test_what_the_page_says_is_what_it_feels(held):
    g, a = held
    dice, some = random.Random(4), 0
    for _ in range(200):
        a.hp, a.max_hp, a.home, a.open, g.player.hp = 5000, 5000, dice.randrange(6), 9, g.player.max_hp
        g.marks, g.level.ice, g.level.pools = {}, {}, set()
        for _ in range(dice.randint(1, 3)):
            add(g.marks, (a.x, a.y), dice.randrange(6), dice.randint(1, 5), 1)
        _, _, _, due, felt = Home().show(g, {(a.x, a.y)})["list"][0]
        g.wait()
        assert 5000 - a.hp == felt
        some += due != felt
    assert some > 50
