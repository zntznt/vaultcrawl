"""What is made out of matter: each does what the page says it does, to the marks, on the tile you chose."""
import random
from collections import Counter

import pytest

from tests.test_relight import arena, play, reader  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, ICE, WATER, add
from web.relight import LAND
from web.toys import TOYS
from web.toys.brews import HOLD, MAKES, STAYS

BREWS = next(t for t in TOYS if t.name == "brews")


def bag(g, n=99):
    own = g.system("salvage").inventory(g)
    own.comp.clear()
    own.add({"scrap": n})
    return own


def ready(play, trade=None):  # noqa: F811
    """You at (x + 1, y), a creature at (x + 3, y) that does nothing by itself, everything known and matter for all of it."""
    g, a, (x, y) = arena(play)
    g.relit = 9
    a.kind = trade or "hound"
    if trade:
        g.trade(a).arm(g, a)
        a.hp = a.max_hp = 200
    bag(g)
    g.fx = []
    return g, a, (x, y)


def make(g, kind, c):
    BREWS.do(g, [kind, *c])
    assert any(f["t"] == "made" for f in g.fx), g.messages[-1]
    g.fx = [f for f in g.fx if f["t"] != "made"]


def due(g, c):
    return (g.ahead() or [{}])[0].get(c, (0,))[0]


def test_whoever_is_after_you_goes_for_the_double(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    a.open, a.score, c = 0, [("leap", FIRE)], (x + 3, y + 1)
    own = bag(g, 5)
    make(g, "double", c)
    assert own.total() == 5 - MAKES["double"][1] and g.prey(a) == c
    assert set(g.marks) == {c} and not g.marks.get((g.player.x, g.player.y))
    g.wait()                                       # its marks go off there, and that is the end of it
    assert g.prey(a) == (g.player.x, g.player.y) and any(f["t"] == "torn" for f in g.fx)


def test_a_double_nobody_strikes_stands_three_turns(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    a.score = [("leap", FIRE)]
    make(g, "double", (x + 2, y + 1))
    for _ in range(STAYS - 1):
        a.open = 9
        g.wait()
        assert g.prey(a) == (x + 2, y + 1)
    a.open = 9
    g.wait()
    assert g.prey(a) == (g.player.x, g.player.y)


def test_a_cup_takes_the_mark_and_gives_it_back_as_a_crystal(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    me = x + 1, y
    add(g.marks, me, ACID, 7, 1)
    add(g.marks, (x + 1, y + 1), ACID, 7, 1)
    assert not g.haven(me)
    make(g, "cup", me)
    assert g.player.hp == 999 and g.loads[me] == ACID and not g.marks      # what goes off beside it now does not set it off
    assert g.take() and g.held == ACID


def test_a_drawstring_adds_up_what_lies_round_a_tile(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    for c in ((x + 2, y), (x + 4, y), (x + 3, y + 1), (x + 3, y - 1)):
        add(g.marks, c, FIRE if c[1] == y else ACID, 3, 1)
    words = next(o for o in BREWS.options(g) if o[:3] == ["string", a.x, a.y])
    assert "24 this turn" in words[3] and words[4]
    make(g, "string", (a.x, a.y))
    assert a.hp == 200 - 24                        # four threes, of two kinds


def test_a_paperweight_holds_them_and_whoever_laid_them_stays_open(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    a.open, a.score = 0, [("leap", FIRE)]
    g.wait()
    me = g.player.x, g.player.y
    assert due(g, me)
    make(g, "weight", me)
    assert g.player.hp == 999 and g.marks[me][1] == HOLD and a.open
    g.wait()
    assert a.open and g.player.hp == 999 and due(g, me)


def test_what_goes_off_at_one_end_of_a_stitch_goes_off_at_both(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    me = x + 1, y
    add(g.marks, me, ICE, 6, 2)
    make(g, "stitch", (a.x, a.y))
    assert due(g, me) == due(g, (a.x, a.y)) == 6
    g.try_move(0, 1)
    assert a.hp == 194 and g.player.hp == 999 and not g.law.sewn and not g.level.sewn


def test_a_stitch_works_both_ways(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    add(g.marks, (a.x, a.y), CHARGE, 6, 2)
    make(g, "stitch", (a.x, a.y))
    assert due(g, (x + 1, y)) == 6


# ---- three that go together
def test_its_own_attack_lands_on_its_friend(play):  # noqa: F811
    """A double beside a friend of its: what was meant for you goes off under them."""
    g, a, (x, y) = ready(play)
    from runtime.entities import Actor
    b = Actor(x=x + 5, y=y, glyph="w", name="b", hp=50, max_hp=50, atk=1, source=a.source, faction=a.faction)
    g._arm(b, 1)
    b.hp = b.max_hp = 50
    b.awake, b.open, b.kind = True, 9, "hound"
    g.actors.append(b)
    a.open, a.score = 0, [("wall", FIRE)]
    make(g, "double", (x + 5, y + 1))
    n = due(g, (b.x, b.y))
    assert n and not due(g, (g.player.x, g.player.y))
    g.wait()
    assert b.hp == 50 - n and g.player.hp == 999


def test_a_crystal_out_of_a_cup_stops_an_echo_in_its_way(play):  # noqa: F811
    """It goes where you went. Put something in its way and it is caught, and every hit counts."""
    g, a, (x, y) = ready(play, "echo")
    echo = g.trade(a)
    add(g.marks, (x + 4, y), WATER, 2, 2)
    make(g, "cup", (x + 4, y))
    assert g.loads[x + 4, y] == WATER
    g.marks.clear()
    a.rest, a.wind, a.open = 9, None, 0
    g.player.x = x
    g.try_move(1, 0)                               # you go east, and it wants to
    assert not echo.slips(g, a) and g.takes(a, 4, "blow") == 4


def test_a_wisps_own_cross_drawn_together_comes_down_on_it(play):  # noqa: F811
    g, a, (x, y) = ready(play, "wisp")
    g.player.x, g.player.y = x + 2, y - 1          # its corner
    a.lull, a.flap = 99, 1
    g.wait()                                       # shut
    assert not g.trade(a).wide(a)
    g.try_move(1, 1)                               # a blow goes in, and it opens
    assert g.trade(a).wide(a) and due(g, (a.x, a.y)) == g.might()
    make(g, "string", (a.x, a.y))
    assert a.hp == 200 - 5 * g.might()


def test_a_revenant_is_ended_by_its_own_swing_kept_in_a_cup(play):  # noqa: F811
    g, a, (x, y) = ready(play, "revenant")
    a.hp, a.max_hp = 4, 14
    add(g.marks, (x + 3, y + 1), ICE, 3, 2)
    make(g, "cup", (x + 3, y + 1))
    g.marks.clear()
    a._staggered = 9
    g.player.x = x + 2
    g.try_move(1, 0)
    assert a in g.actors and a.down
    g._burst((x + 3, y + 1))                       # as a piece of scrap would
    g.wait()
    g.wait()
    g.wait()
    assert a not in g.actors


def test_what_you_leave_beside_a_creature_it_throws_back(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    add(g.marks, (x + 3, y + 1), WATER, 2, 2)
    make(g, "cup", (x + 3, y + 1))
    a.open = 0
    g.marks.clear()
    g.wait()
    assert (x + 3, y + 1) not in g.loads and g.marks[g.player.x, g.player.y][0][WATER]


# ---- the promises
def test_four_are_known_from_the_start_and_the_rest_come_with_the_rooms(play):  # noqa: F811
    s = play()
    g = s.game
    assert g.system("salvage").inventory(g).total() >= min(m[1] for m in MAKES.values())
    assert sum(not m[2] for m in MAKES.values()) == 4 and max(m[2] for m in MAKES.values()) <= 8
    told = []
    for _ in range(9):
        g.relit += 1
        g.fx = []
        g.wait()
        told += [f["what"] for f in g.fx if f["t"] == "recipe"]
    assert told == sorted((k for k, m in MAKES.items() if m[2]), key=lambda k: MAKES[k][2])


def test_nothing_is_made_without_matter_or_where_it_would_trap_you(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    me = x + 1, y
    add(g.marks, me, FIRE, 3, 1)
    bag(g, 1)
    turn = g.turn
    BREWS.do(g, ["cup", *me])
    assert g.turn == turn and me in g.marks and not BREWS.options(g)
    bag(g)
    for junk in (None, [], ["cup"], ["cup", 1], ["cup", True, 1], ["cup", 1e9, 2], ["nothing", 1, 1], [["cup"], 1, 1], ["cup", 9999, -3], ["double", *me], {"a": 1}, "cup"):
        BREWS.do(g, junk)
    assert g.turn == turn


@pytest.mark.parametrize("seed", range(4))
def test_what_is_offered_works_and_does_what_the_ground_then_says(play, seed):  # noqa: F811
    """Whole fights with everything made at random: nobody who minds the marks is ever hurt, and what is said is what goes off."""
    s = play("world_mega")
    g, rng, made = s.game, random.Random(seed), Counter()
    for _ in range(260):
        g.relit, turn, g.fx = max(g.relit, 6), g.turn, []
        if g.system("salvage").inventory(g).total() < 5:
            bag(g, 9)
        ways = BREWS.options(g)
        if ways and rng.random() < .5:
            kind, x, y, *_ = rng.choice(ways)
            w = BREWS.would(g, kind, (x, y))
            foe, hp = w["foe"], w["foe"] and w["foe"].hp
            BREWS.do(g, [kind, x, y])
            assert g.turn == turn + 1
            booms = {(t[0], t[1]): t[2] for f in g.fx if f["t"] == "boom" for t in f["tiles"]}
            if w["due"] and not w["due"][0]:
                assert booms[x, y] == w["due"][1] and foe.hp <= max(0, hp)
            made[kind] += 1
        else:
            reader(s, rng)
            if g.turn == turn:
                g.wait()
        assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
        if not g.alive or g.won:
            break
        assert g.fair() or g.knotted()
    assert g.alive and len(made) > 2


def test_it_stays_on_its_own_ground(play):  # noqa: F811
    g, a, (x, y) = ready(play)
    make(g, "stitch", (a.x, a.y))
    assert g.law.sewn
    here = g._realm
    g._go(LAND + "hall")
    assert not g.law.sewn
    g._go(here)
    assert g.law.sewn
