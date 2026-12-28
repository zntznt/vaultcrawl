"""The ways of being, put on in a fight: what each does, what it costs, and that there is always a way out."""
import random
import shutil
from copy import copy

import pytest

from tests.test_relight import EXAMPLES, arena, lie, play  # noqa: F401
from tests.test_trade_echo import echo  # noqa: F401
from tests.test_trade_revenant import fell, meet  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, WATER, add
from web.relight import LAND, gap
from web.serve import Session
from web.toys.beings import LASTS, NAMES, OPENS, REST, Beings
from web.trades import TRADES
from web.trades.revenant import LIES

B = Beings()


def ring(play, way, *more):  # noqa: F811
    g, a, (x, y) = arena(play)
    for w in (way, *more):
        g.system("effects").collected[w] = ""
    a.open = 9
    return g, a, (x, y)


def test_two_lie_on_your_way_in_each_dark_world_and_the_first_is_where_you_walk(play):
    s = play()
    g = s.game
    lying = [c for c in B.at(g)]
    assert len(lying) == 2
    start, own = (g.player.x, g.player.y), g.system("effects").collected
    for _ in range(12):                            # Seek, and nothing else
        s.do_explore(None)
    assert len(own) == 1 and next(iter(own)) in LASTS and gap(start, (g.player.x, g.player.y)) < 13
    assert not any(way in own for way in B.lying(g).values())
    s = play(hall=True)
    g, met = s.game, []
    for w in [r for r in g.lands if not g.lands[r]["still"]][:2]:
        g._go(LAND + w)
        met += B.lying(g).values()
    assert sorted(met) == sorted(LASTS)


def test_marks_pass_under_the_umbrella_and_the_wind_carries_you(play):
    g, a, (x, y) = ring(play, "drift")
    g.player.x = x + 5
    g.heading = (-1, 0)
    a.x, a.y = x, y + 1
    for k in range(7):
        for n in (1, 2, 3):
            if n - 1 == abs(k - 5) or k == 5:
                add(g.marks, (x + k, y), FIRE, 5, 1)
    life = g.player.hp
    o = next(o for o in B.strike(g) if o[2][1] == "drift")
    assert "west" in o[3] and o[4] and g.born(5) == 5
    B.do(g, "drift")
    assert g.player.hp == life and (g.player.x, g.player.y) == (x + 4, y) and g.sparks == 2
    add(g.marks, (x + 4, y), ACID, 5, 1)
    assert g.born(g.ahead()[0][x + 4, y][0]) == 0   # and the page says so beforehand
    g.wait()
    assert g.player.hp == life and g.player.x == x + 3
    g.wait()
    g.wait()
    s = B.me(g)
    assert not s["left"] and s["rest"] == REST and g.system("effects").worn is None and not B.strike(g)
    add(g.marks, (g.player.x, y), FIRE, 5, 1)
    assert g.born(5) == 5
    g.wait()
    assert g.player.hp < life


def test_charge_finds_you_under_the_umbrella_and_so_does_the_ground_when_you_strike(play):
    g, a, (x, y) = ring(play, "drift")
    add(g.marks, (x + 1, y), CHARGE, 5, 1)
    assert not any(o[2][1] == "drift" for o in B.strike(g))
    life = g.player.hp
    B.do(g, "drift")
    assert g.player.hp == life - 5
    g, a, (x, y) = ring(play, "drift")
    g.heading, a.x = None, x + 2
    B.do(g, "drift")
    add(g.marks, (x + 1, y), WATER, 5, 1)
    life = g.player.hp
    g.try_move(1, 0)
    assert a.hp < 200 and g.player.hp <= life - 5 and B.me(g)["rest"] == REST


def test_long_ears_hold_one_in_place_while_the_ground_goes_off(play):
    g, a, (x, y) = ring(play, "hush")
    a.open = 0
    was = a.x, a.y
    lie(g, (x + 4, y), ACID)                       # a body of acid beside it, gone off: it goes on for two more turns
    g._burst((x + 4, y), ride=False)
    B.do(g, "hush")
    hurt = []
    for _ in range(2):
        life = a.hp
        g.wait()
        hurt.append(life - a.hp)
        assert (a.x, a.y) == was and hurt[-1] and not a.wind
    g.wait()
    g.wait()
    assert (a.x, a.y) != was or a.wind             # and it is itself again


def test_a_blow_wakes_the_one_you_held(play):
    g, a, (x, y) = ring(play, "hush")
    g.player.x, a.open = x + 2, 0
    B.do(g, "hush")
    assert a._staggered == 1
    g.try_move(1, 0)
    assert a.hp < 200 and a._staggered == 0 and a.wind and B.me(g)["rest"] == REST


def test_small_they_strike_where_you_were(play):
    g, a, (x, y) = ring(play, "small")
    a.open, spot = 0, (g.player.x, g.player.y)
    B.do(g, "small")
    assert a.wind and a.goal == spot
    g._sweep(set(g.marks))
    a.wind, a.commit, a.open = None, 0, 0
    g.try_move(0, 1)
    g.try_move(0, 1) if g.level.walkable(g.player.x, g.player.y + 1) else g.wait()
    assert g.prey(a) == spot != (g.player.x, g.player.y)
    assert B.show(g, set())["fooled"] == [B._tag(a)]
    a.kind = "hound"
    assert not B.show(g, set())["fooled"]
    assert g.prey(a) == (g.player.x, g.player.y)


def test_small_and_walking_about_nothing_wakes_until_you_are_beside_it(play):
    g, a, (x, y) = ring(play, "small")
    a.awake, a.open = False, 0
    assert not B.press(g) and g.system("effects").worn == "small" and g.hostile(a, g.player)
    g.wait()
    assert not a.awake and B.me(g)["left"] == 0
    g.try_move(1, 0)
    assert a.awake
    g.wait()
    assert B.me(g)["left"] == LASTS["small"] - 1    # and from then on it runs out


def test_the_horn_walks_them_onto_the_marks(play):
    g, a, (x, y) = ring(play, "echo")
    a.open = 9
    B.do(g, "echo")
    assert a.x == x + 3
    add(g.marks, (x + 2, y), FIRE, 5, 2)
    g.try_move(-1, 0)
    assert (a.x, g.player.x) == (x + 2, x)
    g.wait()
    assert a.hp == 195 and a.x == x + 2


def test_an_echo_has_no_step_to_copy_under_the_umbrella(echo):  # noqa: F811
    g, a, (x, y) = echo()
    g.system("effects").collected["drift"] = ""
    g.try_move(0, 1)
    assert TRADES["echo"].slips(g, a)
    B.do(g, "drift")                               # this turn it still does what you did before
    assert g.player.y == y + 2 and (a.x, a.y) == (x + 3, y + 1) and not TRADES["echo"].slips(g, a)
    add(g.marks, (a.x, a.y), FIRE, 3, 1)
    life = a.hp
    g.wait()
    assert a.hp == life - 3 and (a.x, a.y) == (x + 3, y + 1)


def test_long_ears_stop_the_count_over_a_revenant(meet):  # noqa: F811
    g, a, x, y = meet()
    g.system("effects").collected["hush"] = ""
    fell(g, a)
    B.do(g, "hush")
    for _ in range(LASTS["hush"] - 1):
        g.wait()
    assert a.down == LIES and not B.me(g)["left"]
    g.wait()
    assert a.down == LIES - 1


def test_small_one_strikes_the_friend_that_stands_where_you_were(play):
    g, a, (x, y) = ring(play, "small")
    b = copy(a)
    b.__dict__.pop("_tag", None)
    b.x, b.y, b.open, b.source, b.name = x + 1, y + 1, 9, None, "a friend"
    g.actors.append(b)
    a.open, a.score = 0, [("leap", FIRE)] * 2
    B.do(g, "small")
    assert a.wind == [(x + 1, y)]
    g.try_move(0, -1)
    b.x, b.y, life = x + 1, y, b.hp
    g.wait()
    assert b.hp < life and g.player.hp == 999


@pytest.mark.parametrize("junk", [None, 7, -1, "", "nobody", [], {}, ["drift"], True, "lantern", "hush"])
def test_junk_does_nothing(play, junk):
    g, a, _ = ring(play, "drift")
    s = B.me(g)
    turn = g.turn
    B.do(g, junk)
    assert g.turn == turn and not s["left"]
    B.press(g, junk) if junk is not None else None


def test_the_key_asks_when_there_is_more_than_one(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world.json", tmp_path)), None, "exploiter", False)
    g = s.game
    s.act("effect")
    assert g.messages[-1].startswith("You are only yourself")
    g.system("effects").collected.update(hush="", lantern="")
    m = s.act("effect")["menu"]
    assert m["do"] == "effect" and len(m["options"]) == 2
    s.act("effect", 1)
    assert g.system("effects").worn == "lantern"
    assert s.act("effect")["menu"]["options"][0] == "Yourself again"
    s.act("effect", 0)
    assert g.system("effects").worn is None


@pytest.mark.parametrize("seed", range(3))
def test_whatever_you_are_you_can_always_walk_out(tmp_path, monkeypatch, seed):
    """Real fights, a way of being put on whenever there is one, and otherwise only steps the page calls safe."""
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world.json", tmp_path)), None, "exploiter", False)
    g, rng, used, said = s.game, random.Random(seed), 0, 0
    g.system("effects").collected.update(dict.fromkeys(NAMES, ""))
    g._go(LAND + g.m["first"][seed % 2])
    while g.alive and not g.won and g.turn < 260 and used < 6:
        g.player.hp = g.player.max_hp
        st = s.state()
        beings = [c for c in st["can"] if c[1] == "use" and c[2][0] == "beings"]
        said += bool(beings)
        life, turn, clear = g.player.hp, g.turn, g.fair()
        if beings and rng.random() < .7:
            c = rng.choice(beings)
            s.act("use", c[2])
            assert g.turn == turn + 1 and g.player.hp == life, c
            used += 1
        elif st["safe"]:
            x, y = rng.choice(st["safe"])
            g.try_move(x - g.player.x, y - g.player.y)
            assert g.player.hp == life
        elif st["can"] and not st["me"]["feels"]:
            c = rng.choice(st["can"])
            s.act(c[1], c[2])
            s.talk = s.parley = None
        else:
            g.wait()
        assert not clear or g.fair() or g.knotted() or not g.alive or st["can"], g.turn
    assert used > 1 and said > 1


def test_strike_from_another_square_and_it_is_wide_open(play):
    for moved in (False, True):
        g, a, (x, y) = ring(play, "small")
        g.player.x, a.open = x + 2, 0
        B.do(g, "small")
        if moved:
            g.player.x, g.player.y = x + 3, y + 1
            g.marks, g.signed = {}, {}             # else it stands open until those have gone off, too
        g.fx = []
        g.try_move(a.x - g.player.x, a.y - g.player.y)
        assert a.open == OPENS * moved and not (moved and a.wind)
        assert any(f["t"] == "caught" for f in g.fx) is moved and B.me(g)["rest"] == REST
        for left in range(OPENS - 1, -1, -1) if moved else ():      # as many blows more, and it is itself again
            g.wait()
            assert a.open == left and not a.wind


def test_a_blow_that_goes_past_an_echo_catches_nobody(echo):  # noqa: F811
    g, a, (x, y) = echo()
    g.system("effects").collected["small"] = ""
    B.do(g, "small")
    g._sweep(set(g.marks))
    a.wind, a.commit = None, 0
    g.try_move(0, 1)
    a.x, a.y = g.player.x + 1, g.player.y
    assert TRADES["echo"].slips(g, a)
    g.fx, life = [], a.hp
    g.try_move(1, 0)
    assert a.hp == life and a.open < 1 and not any(f["t"] == "caught" for f in g.fx) and B.me(g)["rest"] == REST
