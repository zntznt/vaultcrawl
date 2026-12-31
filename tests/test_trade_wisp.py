"""The Wisp: what hits its shut wings comes out again when they open."""
import random

import pytest

from tests.test_relight import arena, lie, play  # noqa: F401
from web.marks import ACID, FIRE, ICE, LIGHT, ORTH, add
from web.relight import Relit


@pytest.fixture
def wisp(play, monkeypatch):  # noqa: F811
    def start(danger=2, awake=True):
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("wisp", ""))
        g, a, at = arena(play)
        g._arm(a, danger)
        a.score, a.kinds = [("saltire", ICE), *a.score[1:]], [ICE, FIRE, *a.kinds[2:]]
        a.awake, a.hp, a.max_hp, a.guarded = awake, 200, 200, True
        a.open = 99 if awake else 0                # it only beats its wings, and never attacks
        return g, a, at
    return start


def beat(g, a, shut):
    """Wait until its wings are so."""
    for _ in range(3):
        if a.flap == 1 - shut:
            return
        g.wait()
    raise AssertionError("its wings do not beat")


def test_a_blow_on_shut_wings_comes_out_a_turn_later_round_it(wisp):
    g, a, (x, y) = wisp()
    g.player.x, g.player.y = a.x - 1, a.y - 1
    beat(g, a, shut=True)
    g.try_move(1, 1)
    out = {(a.x, a.y), *((a.x + i, a.y + j) for i, j in ORTH if g.level.walkable(a.x + i, a.y + j))}
    assert a.hp == 200 and {c for c, v in g.ahead()[0].items() if v[0] == g.might()} == out and a.flap
    g.try_move(1, 1)                               # from its corner you can go on striking while it goes off
    assert a.hp == 200 - 2 * g.might() and g.player.hp == 999


def test_what_goes_in_together_comes_out_multiplied_and_hits_whoever_is_near(wisp):
    g, a, (x, y) = wisp()
    g.player.x = a.x - 1
    b = type(a)(x=a.x + 1, y=y, glyph="w", name="another", hp=50, max_hp=50, atk=2, source=a.source)
    g._arm(b, 1)
    b.awake, b.hp, b.open, b.kind = False, 50, 0, ""
    g.actors.append(b)
    beat(g, a, shut=True)
    add(g.marks, (a.x, a.y), FIRE, 5, 1)
    g.try_move(1, 0)
    assert a.hp == 200 and g.ahead()[0][a.x, a.y][0] == (5 + g.might()) * 2 == g.ahead()[0][b.x, b.y][0]
    g.try_move(-1, 0)
    assert a.hp == 200 - 18 and b.hp == 50 - 18 and not any(a.inside)


def test_every_number_said_beforehand_is_what_then_happens(wisp):
    for danger in (2, 4, 5):
        g, a, (x, y) = wisp(danger, awake=False)
        a.open, a.hp, a.max_hp = 0, 5000, 5000
        for own in ("reactions", "weather"):       # these wound everybody without a word, and promise nothing
            g.system(own).on_player_act = lambda g: None
        rng, soon, hurt, spared = random.Random(danger), None, 0, 0
        for n in range(120):
            g.player.hp = g.player.max_hp              # it is about the Wisp: you last as long as it takes
            if soon is not None:
                assert bool(g.takes(a, 1)) == soon, n
            if not n % 3 and g.fair():
                add(g.marks, (a.x, a.y), rng.randrange(6), 3, rng.choice((1, 2)))
            due, was = (g.ahead() or [{}])[0].get((a.x, a.y), (0,))[0], a.hp
            soon, said = g.takes(a, 1, "blast", 1) > 0, g.takes(a, due)
            way = (a.x - g.player.x, a.y - g.player.y)
            if max(map(abs, way)) == 1 and rng.random() < .6:
                said += g.takes(a, g.might(), "blow")
                g.try_move(*way)
            elif a.awake or n > 1:
                g.try_move(*min(ORTH, key=lambda d: (abs(way[0] - d[0]) + abs(way[1] - d[1]), rng.random()))) if max(map(abs, way)) > 1 else g.wait()
            else:
                g.wait()
            if a.awake and not n:
                continue
            assert was - a.hp == said, (danger, n)
            hurt, spared = hurt + (said > 0), spared + (due > 0 and not said)
        assert hurt > 9 and spared > 3


@pytest.mark.parametrize("shut", [True, False])
def test_a_crystal_promises_what_it_will_do_next_turn(wisp, shut):
    g, a, (x, y) = wisp()
    beat(g, a, shut)
    lie(g, (x + 2, y), FIRE)
    w = g.heft(1, 0)
    assert w["gain"] == (g.force() if shut else 0)      # it goes off a turn from now, on wings that are then the other way
    g.shove(1, 0)
    was = a.hp
    g.wait()
    assert was - a.hp == w["gain"]


def test_the_page_never_calls_shut_wings_open(play, wisp):  # noqa: F811
    from web.serve import Session  # noqa: F401
    g, a, _ = wisp()
    a.open, words = 0, set()
    for n in range(60):
        g.wait() if n % 3 else g.try_move(*random.Random(n).choice(ORTH))
        t = g.trade(a)
        assert not (a.open and t.show(g, a)["shut"]) and t.says(g, a).startswith("Wings shut" if t.show(g, a)["shut"] else "Wings open")
        words.add(t.says(g, a))
    assert len(words) > 1 and not any("\u2014" in w for w in words)


def test_from_danger_three_the_cross_turns_each_time(wisp):
    g, a, (x, y) = wisp(3)
    seen = []
    for _ in range(3):
        beat(g, a, shut=True)
        g.player.x, g.player.y = a.x - 1, a.y      # wherever that is, back to the same side
        g.try_move(1, 0)
        seen.append((a.x + 1, a.y) in g.marks)
        g.try_move(-1, 0)
    assert seen == [True, False, True]


def test_at_danger_five_whoever_stands_beside_it_puts_a_colour_in(wisp):
    for danger, own, comes in ((4, ICE, 4), (5, ICE, (4 + 1) * 2), (5, LIGHT, (4 + 1) * 2)):      # and never one that undoes it
        g, a, (x, y) = wisp(danger)
        a.score[0] = ("saltire", own)
        b = type(a)(x=a.x, y=y + 1, glyph="w", name="another", hp=50, max_hp=50, atk=2, source=a.source)
        g._arm(b, 1)
        b.kinds = [ICE if own == ICE else ACID, FIRE, ICE]
        g.actors.append(b)
        g.player.x = a.x - 1
        beat(g, a, shut=True)
        g.try_move(1, 0)
        assert g.ahead()[0][a.x, a.y][0] == comes


def test_it_keeps_it_in_while_you_would_have_no_way_out(wisp):
    g, a, (x, y) = wisp()
    beat(g, a, shut=True)
    g.player.x = a.x - 1
    solid, g.level.walkable = g.level.walkable, lambda i, j: (i, j) in {(a.x, y), (a.x - 1, y)}
    g.try_move(1, 0)
    assert any(a.inside) and not g.marks and a.flap
    g.level.walkable = solid
    g.wait()
    g.wait()
    assert not any(a.inside) and (a.x, y) in g.marks


def test_it_can_be_armed_twice(wisp):
    g, a, _ = wisp()
    g._arm(a, 3)
    was = a.max_hp
    g._arm(a, 3)
    assert a.max_hp == was and g.takes(a, 4, "blow") == 4
