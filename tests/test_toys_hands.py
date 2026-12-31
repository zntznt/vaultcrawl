"""The hand of three colours: used up in order, stuck at the end, and what everything else does to that."""
import random
from copy import copy

import pytest

from tests.test_relight import arena, lie, play  # noqa: F401
from web import relight, serve
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER, Bent, Law, Stone, add
from web.toys import TOYS, Toy

T = next(t for t in TOYS if t.name == "hands")


def ring(play, kinds=(CHARGE, ICE, FIRE), danger=1, left=1, kind="beast"):  # noqa: F811
    """One keeper two tiles off, free to act, with this hand and only so much of it left."""
    g, a, (x, y) = arena(play)
    a.kind = kind
    g._arm(a, danger)
    a.kind = kind
    if t := g.trade(a):
        t.arm(g, a)
    a.temper, a.awake, a.hp, a.max_hp, a.open = "", True, 200, 200, 0
    a.kinds, a.shape = [*kinds], "wall"
    a.shapes, a.hand = ("wall", "lance", "sweep")[:len(a.score)], [*kinds][-left:]
    a.score = [*zip(a.shapes, a.hand)]
    a.dealt = [*a.score]
    g.level.pools, g.level.grass = set(), frozenset()
    for c in list(g.system("reactions").props):
        g.system("reactions").clear_prop(*c, "wet")
    return g, a, (g.player.x, g.player.y)


def wet(g, c):
    g.system("reactions").add_prop(*c, "wet")


def stuck(g):
    return [f["why"] for f in g.fx if f["t"] == "stuck"]


@pytest.mark.parametrize("danger", [1, 2])
def test_each_colour_is_used_once_before_any_comes_back(play, danger):  # noqa: F811
    g, a, me = ring(play, danger=danger, left=3)
    laid = []
    for _ in range(60):
        g.player.hp, a._staggered = 999, 0
        g.fx = []
        g.wait()
        laid += [f["what"] for f in g.fx if f["t"] == "lay" and f["a"] == a._tag]
    assert len(laid) >= 6
    for n in range(0, len(laid) - 2, 3):
        assert len(set(laid[n:n + 3])) == 3
    assert laid[2] == laid[3] != laid[5]           # what it had left to the last comes first, and another is last now


def test_the_last_colour_is_nothing_in_water_and_the_water_is_used_up(play):  # noqa: F811
    g, a, me = ring(play)
    wet(g, me)
    assert T.show(g, set())[0][1:] == [["fire"], True, "ground"]
    g.wait()
    assert stuck(g) == ["ground"] and list(g.marks) == [(a.x, a.y)] and a.open == 3 and me not in g.wet() and len(T.left(a)) == 3
    assert T.left(a)[0] == FIRE                    # and it gets rid of that first


def test_a_colour_there_was_no_room_for_is_still_in_its_hand(play):  # noqa: F811
    g, a, me = ring(play, danger=2, left=3)
    a.wind = [me]
    T.settled(g)
    a.wind = None
    T.settled(g)
    assert T.left(a) == [ICE, FIRE] == [e for _, e in a.score]


def test_dry_it_simply_attacks_and_not_the_last_it_does_not_mind(play):  # noqa: F811
    g, a, me = ring(play)
    g.wait()
    assert not stuck(g) and g.marks
    g, a, me = ring(play, (FIRE, ICE, CHARGE), left=3)
    wet(g, me)
    g.wait()
    assert not stuck(g) and g.marks


@pytest.mark.parametrize("last,held,is_stuck", [(FIRE, WATER, 1), (WATER, FIRE, 1), (ACID, LIGHT, 1), (LIGHT, ACID, 1), (FIRE, FIRE, 0), (ICE, FIRE, 0), (CHARGE, WATER, 0)])
def test_what_you_hold_counts_as_lying_under_you_and_goes_with_it(play, last, held, is_stuck):  # noqa: F811
    g, a, me = ring(play, [e for e in range(6) if e != last][:2] + [last])
    g.held = held
    g.wait()
    assert (stuck(g) == ["held"]) == bool(is_stuck) and (g.held is None) == bool(is_stuck)


def test_it_stands_open_for_two_blows_once_you_are_there(play):  # noqa: F811
    g, a, me = ring(play)
    wet(g, me)
    a.x = me[0] + 1
    g.wait()
    for _ in range(2):
        assert a.open > 0
        g.try_move(1, 0)
    assert a.hp == 200 - 2 * g.might() - a.atk


def test_it_wakes_with_two(play):  # noqa: F811
    g, a, me = ring(play)
    g._arm(a, 2)
    assert T.left(a) == a.kinds[:2] == [e for _, e in a.score]
    g._arm(a, 5)
    assert T.left(a) == a.kinds


def test_a_whole_hand_in_one_attack_leaves_the_last_one_out(play):  # noqa: F811
    g, a, me = ring(play, danger=5, left=3)
    seen = []
    for _ in range(12):
        g.player.hp = 999
        wet(g, me)
        g.wait()
        seen += [f["what"] for f in g.fx if f["t"] == "lay" and f["a"] == a._tag]
        if stuck(g):
            break
        g.fx = []
    assert stuck(g) == ["ground"] and "fire" not in seen
    while a.wind:
        g.player.hp = 999
        g.wait()
    assert a.open == max(abs(a.x - me[0]), abs(a.y - me[1])) + 1 and len(a.score) == 3      # as far as you have to go, and one more


# ---------------------------------------------------------------- what nobody wrote
def test_a_square_closed_to_its_colour_leaves_it_stuck(play, monkeypatch):  # noqa: F811
    class Shut(Toy):
        name = "shut"

        def closes(self, g, element):
            return {(g.player.x, g.player.y)} if element == CHARGE else set()

    for m in (relight, serve):
        monkeypatch.setattr(m, "TOYS", [*TOYS, Shut()])
    monkeypatch.setattr(T, "_toys", lambda: relight.TOYS)
    g, a, me = ring(play, (FIRE, ICE, CHARGE))
    g.wait()
    assert stuck(g) == ["closed"]


def test_a_loaded_thing_beside_you_undoes_it_and_is_spent(play):  # noqa: F811
    g, a, me = ring(play)
    c = (me[0] - 1, me[1])
    lie(g, c, WATER)
    g.wait()
    assert stuck(g) == ["beside"] and c not in g.loads
    g, a, me = ring(play)
    lie(g, c, ICE)
    g.wait()
    assert not stuck(g) and c in g.loads


def test_what_it_is_stuck_with_goes_off_under_it_and_lights_the_grass_there(play):  # noqa: F811
    g, a, me = ring(play)
    g.held, g.level.grass = WATER, frozenset({(a.x, a.y)})
    g.wait()
    n = g.ahead()[0][a.x, a.y][0]
    g.wait()
    assert n == 2 * a.atk and a.hp == 200 - n


def test_what_it_is_stuck_with_bursts_a_crystal_beside_it_and_sets_off_a_mark(play):  # noqa: F811
    g, a, me = ring(play)
    g.held = WATER
    lie(g, (a.x + 1, a.y), CHARGE)
    add(g.marks, (a.x, a.y + 1), LIGHT, 3, 6)
    g.wait()
    g.fx = []
    g.wait()
    boom = next(f for f in g.fx if f["t"] == "boom")
    assert [a.x, a.y + 1] in [t[:2] for t in boom["tiles"]] and any(f["t"] == "burst" for f in g.fx)


def test_a_shove_takes_it_off_what_it_is_stuck_with(play):  # noqa: F811
    g, a, me = ring(play)
    g.held, a.x = WATER, me[0] + 1
    g.wait()
    assert g.ahead()[0][a.x, a.y][0] == a.atk
    g.shove(1, 0)
    assert a.hp == 200 and a.x > me[0] + 1


def test_a_stuck_scribe_is_open_to_everything(play):  # noqa: F811
    g, a, me = ring(play, kind="scribe")
    g.held = WATER
    g.wait()
    assert stuck(g) == ["held"] and g.takes(a, 4, "blow") == 4
    g.wait()
    assert a.hp == 200 - a.atk


def test_whoever_it_is_after_stands_for_you(play, monkeypatch):  # noqa: F811
    g, a, me = ring(play)
    c = (me[0], me[1] + 1)
    wet(g, c)
    monkeypatch.setattr(type(g), "prey", lambda self, _: c)       # a paper double, or one of yours
    g.held = WATER
    g.wait()
    assert stuck(g) == ["ground"] and c not in g.wet() and g.held == WATER


def test_somebody_elses_mark_undoes_it(play):  # noqa: F811
    g, a, me = ring(play, (FIRE, ICE, ACID))
    add(g.marks, me, LIGHT, 5, 3)
    g.wait()
    assert stuck(g) == ["ground"]


def test_a_ward_that_carries_it_off_leaves_it_stuck(play):  # noqa: F811
    g, a, me = ring(play, (FIRE, ICE, CHARGE))
    law = Bent(*g.law[:len(Law._fields)], (Stone(me, "Ward", 2, (), {me: (me[0], me[1] + 1)}),))
    g.law = law
    assert T._stuck(g, a) == ("ground", me)


def test_water_left_by_its_own_attack_undoes_its_fire(play):  # noqa: F811
    g, a, me = ring(play, (CHARGE, WATER, FIRE), left=2)
    for _ in range(14):
        g.player.hp = 999
        g.wait()
        if stuck(g):
            break
    assert stuck(g) == ["ground"]


def test_frozen_water_does_not_save_you(play):  # noqa: F811
    g, a, me = ring(play)
    wet(g, me)
    g.level.ice = {me: (4, True)}
    assert T._stuck(g, a) == ()


def test_its_body_is_loaded_with_what_it_had_left(play):  # noqa: F811
    g, a, me = ring(play)
    g._fell(a)
    assert g.loads[a.x, a.y] == FIRE


def test_a_stuck_echo_can_be_struck_while_it_has_room_to_go(play):  # noqa: F811
    g, a, me = ring(play, kind="echo")
    g.held = WATER
    g.wait()
    assert stuck(g) == ["held"] and a.open > 1
    g.try_move(0, 1)
    assert g.takes(a, 4, "blow") == 4


def test_a_stuck_wisp_goes_on_beating_its_wings(play):  # noqa: F811
    g, a, me = ring(play, kind="wisp")
    g.held = WATER
    for _ in range(3):
        g.player.hp = 999
        g.wait()
        if stuck(g):
            break
    n = T.left(a)
    was, turns = T.left(a), []
    for _ in range(2):
        turns.append(g.trade(a).wide(a))
        g.wait()
    assert stuck(g) == ["held"] and sorted(turns) == [False, True] and T.left(a) == was == n and not a.wind


def test_yours_uses_up_its_hand_and_is_never_left_with_nothing(play):  # noqa: F811
    g, a, me = ring(play)
    foe = copy(a)
    foe.x, foe.source = a.x + 2, "nobody"
    foe._tag = 999999
    g.actors.append(foe)
    a.allegiance, a.sends, a.life, a.danger, g.ally = "companion", 3, 200, 1, a
    foe.open = 9
    wet(g, (foe.x, foe.y))
    assert g.prey(a) == (foe.x, foe.y)
    g.wait()
    assert len(T.left(a)) == 3 and a.open == 0 and not stuck(g)


def test_it_takes_nothing_that_is_your_way_out(play, monkeypatch):  # noqa: F811
    g, a, me = ring(play)
    g.held = WATER
    monkeypatch.setattr(type(g), "fair", lambda self, *_, **__: False)
    T._pay(g, a, ("held", me))
    assert g.held == WATER


def test_drying_never_opens_a_fire_under_you(play):  # noqa: F811
    g, a, me = ring(play)
    wet(g, me)
    full = [(i, j) for i in range(g.level.w) for j in range(g.level.h) if g.level.walkable(i, j)]
    for c in full:
        add(g.marks, c, FIRE, 5, 2)
        wet(g, c) if c == me else None
    fair = g.fair()
    T._pay(g, a, ("ground", me))
    assert fair and g.fair() and me in g.wet()


def test_what_is_offered_leaves_it_stuck(play):  # noqa: F811
    g, a, me = ring(play)
    c = (me[0], me[1] + 1)
    wet(g, c)
    o = T.strike(g)
    assert o and o[0][:3] == ["j", "move", "j"] and "ends its hand with fire" in o[0][3]
    g.try_move(0, 1)
    assert stuck(g) == ["ground"]
    g, a, me = ring(play)
    wet(g, me)
    assert T.strike(g)[0][:2] == ["Space", "wait"]


def test_whole_fights_run_the_same_twice_and_never_trap_you(play):  # noqa: F811
    def run():
        s = play()
        g, rng, out = s.game, random.Random(3), []
        for _ in range(250):
            st = s.state()
            c = rng.choice(st["can"] or [["", "wait", None]])
            s.reply({"do": c[1], "arg": c[2]})
            g = s.game
            assert not g.alive or g.fair() or g.knotted()
            g.player.hp = max(g.player.hp, 20)
            out.append((g.turn, g.player.x, g.player.y, sorted((a.x, a.y, a.hp) for a in g.actors)))
        return out
    assert run() == run()


def test_what_goes_off_this_turn_is_not_promised_to_undo_anything(play):  # noqa: F811
    g, a, me = ring(play, (CHARGE, ICE, ACID))
    add(g.marks, me, LIGHT, 3, 1)                  # it would undo the acid, and is gone before the acid comes
    assert T.show(g, set())[0][3] == "" and T._stuck(g, a)
    g.marks.clear()
    add(g.marks, me, LIGHT, 3, 2)
    assert T.show(g, set())[0][3] == "ground"
