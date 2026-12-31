"""The Revenant: felled it is not done, and what ends it is whatever sets off a body."""
import json

import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.marks import add
from web.relight import LAND, Relit
from web.trades.revenant import LIES


@pytest.fixture
def meet(play, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("revenant", ""))

    def start(danger=2, at=2):
        """You at x + 1, and it one swing from falling, `at` tiles along and open."""
        g, a, (x, y) = arena(play)
        g._arm(a, danger)
        a.x, a.awake, a.hp, a.open, a.guarded = x + at, True, 1, 9, True
        return g, a, x, y
    return start


def fell(g, a):
    g.try_move(a.x - g.player.x, a.y - g.player.y)
    assert a in g.actors and a.down == LIES


def another(g, a, x, y, danger=2):
    b = type(a)(x=x, y=y, glyph="w", name="another", hp=1, max_hp=1, atk=1, source=a.source)
    g._arm(b, danger)
    b.awake, b.hp, b.max_hp, b.open, b.rose = True, 99, 99, 99, True
    g.actors.append(b)
    return b


def lit(g, a):
    return a.source in g.lit


def test_it_gets_up_once_and_the_room_is_not_won_until_it_stays_down(meet):
    g, a, x, y = meet()
    fell(g, a)
    for left in range(LIES - 1, 0, -1):
        g.wait()
        assert a.down == left and not lit(g, a) and a.hp == (a.max_hp + 1) // 2 and g.kills == 0
        assert f"in {left} turns" in g.trade(a).says(g, a) or left == 1 and "end of this turn" in g.trade(a).says(g, a)
    g.wait()
    assert not a.down and (a.x, a.y) == (x + 2, y) and not g.loads and not lit(g, a)
    g.marks, a.hp, a.wind = {}, 1, None
    g.try_move(1, 0)
    assert lit(g, a) and a not in g.actors and g.kills == 1 and (x + 2, y) in g.loads


def test_a_blow_does_nothing_to_it_and_anything_else_ends_it(meet):
    g, a, x, y = meet()
    fell(g, a)
    assert g.takes(a, 4, "blow") == 0 and g.feels(a, 1) == a.hp
    g.try_move(1, 0)
    assert a in g.actors and a.down == LIES - 1
    assert g.feels(a, 1, wait=1) == a.hp
    g.wait()
    assert g.feels(a, 1, wait=1) == 1              # by then it is on its feet


def test_what_it_had_marked_goes_out_and_what_others_marked_ends_it(meet):
    for whose, ends in ((True, False), (False, True)):
        g, a, x, y = meet()
        add(g.marks, (x + 2, y - 1), 0, 3, 3)
        if whose:
            g.signed[x + 2, y - 1] = a
        assert ("ends it for good" in g.trade(a).says(g, a)) is ends
        fell(g, a)
        assert bool(g.marks) is ends
        for _ in range(3):
            g.wait()
        assert lit(g, a) is ends and (a in g.actors) is not ends


def test_shoved_into_a_neighbour_it_goes_off_on_both(meet):
    g, a, x, y = meet()
    b = another(g, a, x + 3, y)
    fell(g, a)
    w = g.heft(1, 0)
    assert w["kind"] == "pair" and w["gain"] == a.hp + g.might()
    g.shove(1, 0)
    assert a.broken and b.hp == 99 - g.might() and g.ahead()[0][b.x, b.y][0] >= g.force()
    g.wait()
    assert a not in g.actors and lit(g, a) and b.hp == 90             # 4 for the shove, 5 for the blast
    assert (x + 2, y) not in g.loads               # and there is nothing left in it


def test_a_shove_takes_the_body_along(meet):
    g, a, x, y = meet()
    fell(g, a)
    g.shove(1, 0)
    assert (a.x, a.y) == (x + 3, y) and set(g.loads) == {(x + 3, y)}


def test_scrap_ends_it_from_afar(meet):
    g, a, x, y = meet()
    fell(g, a)
    g.system("salvage").inventory(g).add({"scrap": 1})
    assert g.toss(1, 0)
    g.wait()
    g.wait()
    assert lit(g, a)


def test_a_friend_that_throws_it_ends_it(meet):
    g, a, x, y = meet(at=2)
    g.player.x = x
    a.x = x + 3
    b = another(g, a, x + 4, y)
    b.open, a.hp = 0, 0
    g._fell(a)
    g.wait()
    assert (x + 3, y) not in g.loads and any(c in g.marks for c in [(x, y), (x + 1, y)])
    g.wait()
    assert lit(g, a) and a not in g.actors


def test_it_does_not_rot_and_ice_holds_it_a_turn(meet):
    g, a, x, y = meet()
    fell(g, a)
    a._staggered = 1
    g.wait()
    assert a.down == LIES and g.system("decay").corpses[a.x, a.y] > 9


def test_on_top_of_a_crystal_it_leaves_the_crystal_alone(meet):
    g, a, x, y = meet()
    g.system("structures").crystals[x + 2, y] = 0
    g.level.bodies = {(x + 2, y): 3}
    fell(g, a)
    for _ in range(LIES):
        g.wait()
    assert not a.down and g.loads == {(x + 2, y): 3}


@pytest.mark.parametrize("where", ["door", "land"])
def test_it_is_never_lost_half_dead(meet, where):
    """Through a door it sleeps like everyone. Another world leaves it lying as it was, and it goes on from there."""
    g, a, x, y = meet()
    fell(g, a)
    if where == "door":
        g.level.below = getattr(g.level, "below", 1 << 30)
        g._cross((x + 5, y))
        g.wait()
        assert not a.down and a.hp > 0 and not g.loads
        a.awake, a.open = True, 9
    else:
        here = g._realm
        g._go(LAND + "hall")
        for _ in range(9):
            g.wait()
        assert a.down == LIES
        g._go(here)
        g.actors[:] = [a]
        assert a.down == LIES and (a.x, a.y) in g.loads
        for _ in range(LIES):
            g.wait()
        assert not a.down
    g.kill(a, "test")
    assert lit(g, a)


def test_it_stops_calling_and_a_tie_holds_until_it_is_over(meet):
    g, a, x, y = meet()
    b = another(g, a, x + 5, y + 1)
    a.calling, a.called, a.bound, b.bound = 2, b, b, a
    g.holders["elsewhere"], b.source = b, "elsewhere"
    fell(g, a)
    assert not a.calling and a.bound is b
    g.shove(1, 0)
    g._ping(a, 1)
    g.wait()
    g.wait()
    assert lit(g, a) and b.bound is None and b.chain == 1


def test_the_strong_get_up_beside_you_on_the_side_they_fell(meet):
    g, a, x, y = meet(3, 4)
    a.hp = 0
    g._fell(a)
    g.wait()
    for _ in range(LIES - 1):
        g.wait()
    said = g.trade(a).show(g, a)["to"]
    assert a.down == 1 and said == [[x + 4, y, x + 2, y]]
    g.wait()
    assert not a.down and (a.x, a.y) == (x + 2, y) and g.fair() and not g.loads


def test_out_of_its_sight_or_in_steam_the_strong_get_up_where_they_lie(meet):
    for hide in ("steam", "sight"):
        g, a, x, y = meet(3, 4)
        a.hp = 0
        g._fell(a)
        assert g.trade(a)._where(g, a) == [(a, (x + 2, y))]
        if hide == "steam":                        # it feels you all the same, but there is no getting up beside somebody from out of a cloud
            g.steam[a.x, a.y] = 9
            g._look()
        else:
            g._eyes = set()
        assert g.trade(a)._where(g, a) == [(a, (x + 4, y))]


def test_it_can_be_made_to_get_up_in_a_fire(meet):
    g, a, x, y = meet(3, 4)
    a.hp = 0
    g._fell(a)
    for _ in range(LIES):
        g.wait()
    add(g.marks, (x + 2, y), 0, 5, 2)
    g.wait()
    was = a.hp
    assert (a.x, a.y) == (x + 2, y) and g.ahead()[0][a.x, a.y][0] == 5
    g.wait()
    assert a.hp == was - 5


def test_walk_away_and_it_goes_home_and_the_room_can_still_be_won(meet):
    g, a, x, y = meet()
    fell(g, a)
    far = max(g._reach((x, y)).items(), key=lambda c: (c[1], c[0]))[0]
    g.player.x, g.player.y = far
    for _ in range(LIES + 12):
        g.wait()
    assert not a.down and not a.awake and a.hp == a.max_hp and a.source in g.holders and not lit(g, a)
    a.awake, a.hp = True, 0
    g._fell(a)
    assert lit(g, a)


def test_the_strongest_bring_whoever_stands_by_them_and_never_wall_you_in(meet):
    g, a, x, y = meet(5, 4)
    b = another(g, a, x + 5, y)
    a.hp = 0
    g._fell(a)
    for _ in range(LIES + 1):
        g.wait()
    near = [o for o in (a, b) if max(abs(o.x - g.player.x), abs(o.y - g.player.y)) == 1]
    assert near == [a, b] and any(g.level.walkable(g.player.x + i, g.player.y + j) and not g.actor_at(g.player.x + i, g.player.y + j)
                                  for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def test_the_page_can_be_told(meet):
    g, a, x, y = meet(5)
    fell(g, a)
    json.dumps(g.trade(a).show(g, a))
    assert any(f["t"] == "lies" for f in g.fx)
