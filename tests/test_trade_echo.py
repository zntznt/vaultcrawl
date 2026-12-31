"""The Echo: the way you went last turn it goes this turn, and nothing touches it while it has somewhere to go."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.marks import add
from web.relight import CHARGE, CLOCK
from web.trades import TRADES


@pytest.fixture
def echo(play, monkeypatch):  # noqa: F811
    """You, and one Echo two tiles east of you in the open: (game, it, the corner of a free strip of 7 by 3). It does nothing of its own."""
    def start(danger=2, attacks=False):
        g, a, at = arena(play)
        kind = {id(a): "echo"}
        monkeypatch.setattr(type(g), "creature_look", lambda self, b: (kind.get(id(b), "hound"), ""))
        g._arm(a, danger)
        a.awake, a.guarded = True, True
        if not attacks:
            for does in ("_lay", "_walk", "_retire", "_call"):
                monkeypatch.setattr(type(g), does, lambda *_: False)
        TRADES["echo"].at(g).update(me=(g.player.x, g.player.y), turn=g.turn, did=[])
        return g, a, at
    return start


def test_it_goes_the_way_you_went_a_turn_later(echo):
    g, a, (x, y) = echo()
    g.try_move(0, 1)
    assert (a.x, a.y) == (x + 3, y) and TRADES["echo"].show(g, a)["next"] == [["step", 0, 1, x + 3, y + 1, True]]
    g.try_move(0, -1)
    assert (a.x, a.y) == (x + 3, y + 1)
    g.wait()
    assert (a.x, a.y) == (x + 3, y)
    g.wait()
    assert (a.x, a.y) == (x + 3, y) and TRADES["echo"].show(g, a) is None      # it hears nothing of you any more


def test_from_danger_three_it_is_two_turns_late_and_says_both(echo):
    g, a, (x, y) = echo(3)
    g.try_move(0, 1)
    g.try_move(0, -1)
    assert (a.x, a.y) == (x + 3, y)
    assert [n[:5] for n in TRADES["echo"].show(g, a)["next"]] == [["step", 0, 1, x + 3, y + 1], ["step", 0, -1, x + 3, y]]
    g.wait()
    assert (a.x, a.y) == (x + 3, y + 1)


def test_nothing_touches_it_while_it_has_somewhere_to_go(echo):
    g, a, (x, y) = echo()
    g.try_move(1, 0)                               # beside it now, and it is about to go east
    assert g.takes(a, 4, "blow") == g.takes(a, 4) == 0 and "nothing touches" in TRADES["echo"].says(g, a)
    hp = a.hp
    g.try_move(1, 0)
    assert a.hp == hp and (a.x, a.y) == (x + 4, y)


def test_stand_still_and_it_stands(echo):
    g, a, (x, y) = echo()
    g.try_move(1, 0)
    a.x, a.y = x + 3, y
    g.wait()
    g.player.x = a.x - 1
    assert g.takes(a, 4, "blow") == 4
    hp = a.hp
    g.try_move(1, 0)
    assert a.hp == hp - 4


def test_with_its_back_to_something_it_is_caught(echo):
    g, a, (x, y) = echo()
    solid = g.level.walkable
    g.level.walkable = lambda i, j: (i, j) != (x + 4, y) and solid(i, j)
    g.try_move(1, 0)
    assert g.takes(a, 4, "blow") == 4 and "Caught" in TRADES["echo"].says(g, a)
    for _ in range(3):
        hp = a.hp
        g.try_move(1, 0)
        assert a.hp == hp - 4 and (a.x, a.y) == (x + 3, y)


def test_standing_in_its_way_catches_it_in_the_marks(echo):
    g, a, (x, y) = echo()
    g.player.x, g.player.y, a.x, a.y = x + 2, y, x + 3, y + 1
    TRADES["echo"].at(g)["me"] = (x + 2, y)
    g.try_move(1, 0)                               # it will go east too
    add(g.marks, (a.x, a.y), 0, 8, 2)
    assert g.takes(a, 8) == 0
    g.player.x, g.player.y = x + 4, y + 1          # and there you are
    assert g.takes(a, 8) == 8


def test_what_is_in_its_way_it_strikes_and_that_is_on_the_ground_first(echo):
    g, a, (x, y) = echo()
    b = next(iter(play_other(g, a, (x + 4, y))))
    g.try_move(1, 0)
    assert (x + 4, y) in g.threat() and g.ahead()[0][x + 4, y][0] == g.might()
    hp = b.hp
    g.wait()
    assert b.hp == hp - g.might() and (a.x, a.y) == (x + 3, y)


def play_other(g, a, at):
    """A second creature, that does nothing of its own."""
    from runtime.entities import Actor
    b = Actor(x=at[0], y=at[1], glyph="w", name="a friend of it", hp=40, max_hp=40, atk=1, source=a.source, faction=a.faction)
    g._arm(b, 2)
    b.awake, b.small, b._home = True, True, a._home
    g.actors.append(b)
    return [b]


def test_it_sets_off_the_crystal_you_walk_it_into(echo):
    g, a, (x, y) = echo()
    g.system("structures").crystals[x + 4, y] = 0
    g.level.bodies = {(x + 4, y): CHARGE}
    g.try_move(1, 0)
    g.wait()
    assert (x + 4, y) not in g.loads and g.ahead()[0][a.x, a.y][0] >= g.force()


def test_at_danger_five_whoever_is_near_strikes_with_it(echo):
    g, a, (x, y) = echo(5)
    b = play_other(g, a, (x + 5, y))[0]
    g.system("structures").crystals[x + 6, y] = 0
    g.level.bodies = {(x + 6, y): CHARGE}
    g.try_move(1, 0)
    g.wait()
    assert (x + 6, y) in g.threat() and (b.x, b.y) == (x + 5, y)


def test_it_is_blind_so_steam_does_not_keep_a_step_from_it_and_distance_does(echo):
    for far, goes in ((0, 1), (4, 0)):
        g, a, (x, y) = echo()
        g.steam = {(x + 1 + i, y + j): 9 for i, j in [(0, 0), *CLOCK]}
        g.player.x = x
        TRADES["echo"].at(g)["me"] = (x, y)
        a.x = home = a.x + far
        g.run = 0
        g.try_move(0, 1)
        g.wait()
        assert (a.x, a.y) == (home, y + goes)


def test_it_never_steps_into_your_only_way_out(echo):
    g, a, (x, y) = echo()
    g.player.x, g.player.y = x + 1, y
    g.wait()
    g.try_move(1, 0)
    solid = g.level.walkable
    a.x, a.y = x + 2, y - 1                        # it is about to go east, to the one tile from which you get clear
    g.level.walkable = lambda i, j: (i, j) in {(x + 2, y), (x + 3, y - 1), (x + 2, y - 1), (x + 3, y)} and solid(i, j)
    for c in ((x + 2, y), (x + 2, y - 1), (x + 3, y)):
        add(g.marks, c, 0, 5, 3)
    assert g.fair()
    g.fx = []
    g.wait()
    assert g.fair() and (a.x, a.y) == (x + 2, y - 1) and [f["ok"] for f in g.fx if f["t"] == "echoed"] == [False]


def test_its_attack_is_not_held_up_by_copying(echo):
    g, a, (x, y) = echo(attacks=True)
    g.try_move(0, 1)
    a.wind, g.marks = None, {}
    g.try_move(0, -1)
    assert (a.x, a.y) == (x + 3, y + 1) and a.wind and g.marks


def test_its_own_attack_does_not_leave_it_open(echo):
    g, a, (x, y) = echo(attacks=True)
    went = 0
    for n in range(24):
        wound = a.wind
        g.try_move(0, 1 if n % 2 else -1)
        went += bool(wound and not a.wind)
        assert a.open == 0
    assert went > 1


def test_two_turns_late_it_comes_into_you_if_you_step_out_and_in_again(echo):
    g, a, (x, y) = echo(3)
    g.player.x = x + 2
    TRADES["echo"].at(g)["me"] = (x + 2, y)
    g.try_move(-1, 0)
    a.x = x + 1                                    # west of where you will be
    g.player.x = x + 3
    TRADES["echo"].at(g)["me"] = (x + 3, y)
    TRADES["echo"].at(g)["did"] = [["go", 1, 0]]
    g.try_move(-1, 0)
    assert g.ahead()[0][x + 2, y][0] == g.might()
    hp = g.player.hp
    g.wait()
    assert g.player.hp == hp - g.might() and (a.x, a.y) == (x + 1, y)


@pytest.mark.parametrize("element", range(6))
def test_what_a_blast_would_do_to_it_is_what_it_does(echo, element):
    """Cold takes its turn as well, but only after it has slipped away, or the page would have said 0 and it would take 5."""
    g, a, (x, y) = echo()
    g.try_move(0, 1)                               # it is about to go the same way
    add(g.marks, (a.x, a.y), element, 5, 1)
    said, hp = g.feels(a, 5), a.hp
    assert said == 0
    g.wait()
    assert a.hp == hp - said
