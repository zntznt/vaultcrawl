"""A dark room opens in more than one way, and no way pays what another does."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.relight import WAYS
from web.toys import TOYS, ways


@pytest.fixture
def held(play):  # noqa: F811
    """The game, a room somebody holds, and its keeper, with nothing marked."""
    s = play()
    g = s.game
    note = next(n for n in sorted(g.holders) if ways.ajar(g, n) and not getattr(g.holders[n], "burden", "") and g.subject(n) != "groceries")
    g.player.hp = 7
    g.fx = []
    return s, g, note, g.holders[note]


def test_felling_pays_everything(held):
    s, g, note, a = held
    g._fell(a)
    assert note in g.lit and sum(g.boons.values()) == 1 and g.player.hp > 7 and ways.by_hand(g, note)


@pytest.mark.parametrize("how", sorted(set(WAYS) - {""}))
def test_no_other_way_pays_the_power_or_the_life(held, how):
    s, g, note, a = held
    land, (had, _) = g.land, g.lamps()[g.land]
    ways.give_up(g, note, how)
    assert note in g.lit and not sum(g.boons.values()) and g.player.hp == 7 and not ways.by_hand(g, note)
    assert g.lamps()[land][0] == had + 1 and g.relit == 1 and not ways.ajar(g, note)
    f = next(f for f in g.fx if f["t"] == "relit")
    assert f["line"] == WAYS[how] and f["got"] == ""
    json.dumps(s.state())


def test_who_lost_its_bed_still_has_the_power(held):
    _, g, note, a = held
    ways.give_up(g, note, "bed")
    assert a in g.actors and not sum(g.boons.values())
    g._fell(a)
    assert sum(g.boons.values()) == 1 and g.relit == 1


def test_what_you_took_is_not_given_again(held):
    _, g, note, a = held
    g._hand(note, (a.x, a.y), 1, a)
    g._hand(note, (a.x, a.y), 1, a)
    assert sum(g.boons.values()) == 1 and note not in g.lit and ways.ajar(g, note)
    g._fell(a)
    assert note in g.lit and sum(g.boons.values()) == 1


def test_one_too_much_for_you_has_twice_and_gives_up_once(held):
    _, g, note, a = held
    a.burden = "mirror"
    g._hand(note, (a.x, a.y), 1, a)
    assert g._full(note, a) == 1


def test_no_heart_and_no_warden_opens_this_way(held):
    _, g, *_ = held
    assert not any(ways.ajar(g, n) for n in g.hearts)


@pytest.mark.parametrize("how", sorted(set(WAYS) - {""}))
def test_no_house_takes_a_room_that_was_let_go_of_for_a_fall(held, how):
    """Nobody was felled: it holds nothing more against you, and its rivals are not pleased."""
    _, g, note, a = held
    hunters = next(t for t in TOYS if t.name == "hunters")
    g.wait()
    before = dict(hunters.mind(g)["hurts"])
    ways.give_up(g, note, how)
    g.wait()
    assert note not in hunters.at(g)["held"] and {k: v for k, v in hunters.mind(g)["hurts"].items() if v} == {k: v for k, v in before.items() if v}
    assert not hunters.mind(g)["owes"]
