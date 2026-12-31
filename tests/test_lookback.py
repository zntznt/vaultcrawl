"""After your candle has gone out the page can show your last turn once more. What it says of it is the engine's, and it is only what happened."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.marks import FIRE, ICE, add
from web.relight import tag
from web.serve import DIRS


@pytest.fixture
def scene(play):  # noqa: F811
    """You on open ground with little life and one creature that is awake, three squares to your right."""
    s = play()
    g = s.game
    p, a = g.player, g.holders[sorted(g.holders)[0]]
    g.actors[:], g._relight = [a], lambda *_: None
    x, y = p.x, p.y = next((x, y) for y in range(3, g.level.h - 3) for x in range(3, g.level.w - 4)
                           if all(g.level.walkable(x + i, y + j) and (x + i, y + j) not in g.steps for i in range(-2, 4) for j in range(-2, 3)))
    a.x, a.y, a.awake, a._staggered, a.hp, a.max_hp, a.name = x + 3, y, True, 99, 50, 50, "the Golem of Rust"
    a.__dict__.pop("burden", None)
    g.ground, p.hp, g.spare, g.standins = g.level, 4, 0, 0
    s.reply({})
    return s, g, p, a


def last(s, do, arg=None):
    st = s.reply({"do": do, "arg": arg})["state"]
    json.dumps(st)
    return st


def test_a_mark_is_told_with_its_owner_its_elements_and_the_life_there_was(scene):
    s, g, p, a = scene
    add(g.marks, (p.x - 1, p.y), FIRE, 6, 1)
    g.signed[p.x - 1, p.y] = a
    g.lain = dict(g.marks)
    assert "end" not in last(s, "examine") and g.alive
    st = last(s, "move", "h")
    assert not st["alive"] and st["end"] == dict(life=4, did="You went left.", came=["A mark went off under you: fire, for 6. The Golem had laid it."])
    assert last(s, "wait")["end"] == st["end"]      # whatever you press after it


def test_a_blast_of_your_own_and_one_that_is_nobodys_are_told_apart(scene):
    s, g, p, a = scene
    add(g.marks, (p.x, p.y), ICE, 6, 1)              # new since the last turn ended, and nobody has signed it
    assert last(s, "wait")["end"] == dict(life=4, did="You waited.", came=["A blast of your own went off under you: ice, for 6."])


def test_nobodys_mark_has_no_name(scene):
    s, g, p, a = scene
    add(g.marks, (p.x, p.y), ICE, 6, 1)
    g.lain = dict(g.marks)
    assert last(s, "wait")["end"]["came"] == ["A mark went off under you: ice, for 6."]


def test_a_blow_is_told_as_a_blow_and_what_you_struck_first(scene, monkeypatch):
    s, g, p, a = scene
    a.x, a.y = p.x + 1, p.y
    monkeypatch.setattr(g, "_others_act", lambda: g.attack(a, p))
    s.reply({})
    end = last(s, "move", "l")["end"]
    assert end["did"].startswith("You struck the Golem for ") and end["came"] == [f"The Golem hit you for {g.cap()}."]


def test_one_key_that_walks_a_long_way_is_told_by_its_last_step(scene):
    s, g, p, a = scene
    add(g.marks, (p.x - 1, p.y), FIRE, 6, 2)
    g.signed[p.x - 1, p.y] = a
    g.lain, goal = dict(g.marks), [p.x - 2, p.y]
    p.x += 1
    g.level.tiles[p.y - 1][p.x - 1] = g.level.tiles[p.y + 1][p.x - 1] = g.level.tiles[p.y - 1][p.x - 2] = g.level.tiles[p.y + 1][p.x - 2] = "#"
    s.reply({})
    st = last(s, "goto", goal)
    assert st["alive"]
    was, st = st, last(s, "goto", goal)
    assert st["end"]["did"] == "You went left, one step of a walk." and st["end"]["life"] == was["me"]["hp"]
    assert not any("Golem" in m for m, _ in st["log"] if "strikes you down" not in m)      # the page hides the wound while you walk; the end does not
    assert st["end"]["came"] == ["A mark went off under you: fire, for 6. The Golem had laid it."]


def test_what_was_offered_is_told_in_the_words_it_was_offered_in(scene):
    s, g, p, a = scene
    a.x, a.y = p.x + 1, p.y
    add(g.marks, (p.x, p.y), FIRE, 6, 1)
    g.signed[p.x, p.y] = a
    offer = next(w for w in last(s, "examine")["shoves"] if w[0] == "l")
    assert last(s, "shove", "l")["end"]["did"] == f"You chose: {offer[1]}."


def test_every_wound_is_told_when_a_spare_candle_was_not_enough(scene):
    s, g, p, a = scene
    g.spare, p.max_hp, p._base_max_hp = 1, 48, 48        # so much life that one wound can take twelve of it
    add(g.marks, (p.x, p.y), FIRE, 16, 1)
    g.signed[p.x, p.y] = a
    g._come_round = lambda: g.marks or g.alive and g._wound(a, 12, how="blow")
    end = last(s, "wait")["end"]
    assert end["life"] == 4 and end["came"][1] == "A spare candle took over, with 10 life." and len(end["came"]) == 3


def test_fire_you_still_carry_takes_no_life_of_yours(scene):
    """The ground between fights takes none, and burning on must not either: you were dead with life still on the bar, and nothing said why."""
    s, g, p, a = scene
    a.awake = False
    p.hp, p._burning = 1, 2
    assert last(s, "wait")["alive"] and p.hp == 1


def test_a_run_that_is_won_or_begun_again_has_no_last_turn(scene):
    s, g, p, a = scene
    g.won = True
    assert "end" not in last(s, "wait")
    g.won, p.hp = False, 1
    g._wound(a, 9)
    assert "end" not in last(s, "new") and s.end is None


def test_no_way_you_can_go_is_without_a_word(scene):
    s, g, p, a = scene
    here = p.x, p.y
    for k, d in DIRS.items():
        p.x, p.y = here[0] + d[0], here[1] + d[1]
        assert s.did("move", k, here, g._realm, {tag(a): a.name}).startswith("You went ")
