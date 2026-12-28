"""A run behind a blow: whatever is struck flies as many squares, and what it meets decides the rest."""
import random

import pytest

from tests.test_relight import add, arena, play  # noqa: F401
from web.marks import CHARGE, FIRE
from web.relight import FLY, Relit
from web.serve import DIRS


@pytest.fixture
def ran(play, monkeypatch):  # noqa: F811
    """You at x + 1 after `n` straight steps east, a keeper beside you at x + 2 that stands open, and clear ground beyond it."""
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("beast", ""))

    def start(n=2):
        g, a, (x, y) = arena(play)
        a.x, a.kind, a.temper, g.run, g.heading = x + 2, "beast", "", n, (1, 0)
        g.system("structures").crystals.clear()
        g.rigs.clear()
        return g, a, (x, y)
    return start


def other(g, a, at, side="monster"):
    b = type(a)(x=at[0], y=at[1], glyph="w", name="Other of them", hp=100, max_hp=100, atk=1, source=a.source)
    g._arm(b, 1)
    b.kind, b.hp, b.max_hp, b.awake, b.open, b.guarded, b.allegiance = "beast", 100, 100, True, 99, True, side
    g.actors.append(b)
    return b


def test_it_flies_as_far_as_you_ran_and_not_without_a_run(ran):
    for n, far in ((0, 0), (1, 0), (2, 2), (3, 3), (9, FLY)):
        g, a, (x, y) = ran(n)
        for i in range(8):
            g.level.tiles[y][x + 2 + i] = "."
        w = g.flies(a)
        assert (w["far"] if w else 0) == far
        hp = a.hp
        g.try_move(1, 0)
        assert (a.x, a.y) == (x + 2 + far, y) and a.hp == hp - g.might() and g.run == 0


def test_steps_in_a_row_count_whichever_way_and_anything_else_loses_them(ran):
    g, a, (x, y) = ran(0)
    a.x = x + 5
    for way, n in (((1, 0), 1), ((0, 1), 2), ((1, 0), 3), ((0, -1), 4)):
        g.try_move(*way)
        assert g.run == n and len(g.trail) and g.trail[-1] == (g.player.x, g.player.y)
    g.pass_turn()
    assert g.run == 0


def test_what_stops_it_decides(ran):
    g, a, (x, y) = ran(3)
    g.level.tiles[y][x + 4] = "#"
    hp, half = a.hp, max(1, g.might() // 2)
    assert (g.flies(a)["stop"], g.flies(a)["hurt"]) == ("wall", half)
    g.try_move(1, 0)
    assert (a.x, a.hp) == (x + 3, hp - g.might() - half) and a.slammed

    for side in ("monster", "companion"):          # whoever is in the way is hurt as well, one of yours too
        g, a, (x, y) = ran(3)
        b, hp = other(g, a, (x + 4, y), side), a.hp
        if side == "companion":
            g.ally, b.sends, b.life, b.danger, b.temper = b, 3, 100, 2, ""
        g.try_move(1, 0)
        assert a.x == x + 3 and b.hp == 100 - g.might() and a.hp == hp - 2 * g.might()


def test_into_something_loaded_and_it_goes_off(ran):
    g, a, (x, y) = ran(3)
    g.system("structures").crystals[x + 4, y] = 1
    hp = a.hp
    assert g.flies(a)["stop"] == "load"
    g.try_move(1, 0)
    assert (x + 4, y) not in g.loads and g.ahead()[0][a.x, a.y][0]
    g.player.x -= 3
    g.wait()
    assert a.hp < hp - g.might()


def test_what_is_left_of_it_flies_too_and_goes_off_on_the_next(ran):
    g, a, (x, y) = ran(3)
    b, a.hp = other(g, a, (x + 4, y)), 1
    g.holders.clear()
    a.score = [("jab", FIRE)]
    assert g.flies(a)["body"]
    g.try_move(1, 0)
    assert a not in g.actors and g.ahead()[0][b.x, b.y][0] and not any(c[1] == y for c in g.loads)


def test_a_machine_it_meets_goes_off(ran):
    g, a, (x, y) = ran(2)
    g.rigs[x + 3, y] = ["ladle", 0]
    g.try_move(1, 0)
    assert g.rigs[x + 3, y][1] and g.ahead()


def test_it_lands_on_what_is_about_to_go_off(ran):
    g, a, (x, y) = ran(2)
    add(g.marks, (x + 4, y), CHARGE, 9, 1)
    hp = a.hp
    assert g.flies(a)["due"] == 9
    g.try_move(1, 0)
    assert a.hp == hp - g.might() - 9


def test_who_stands_its_ground_does_not_fly(ran):
    g, a, _ = ran(3)
    for k, v in (("braced", True), ("is_boss", True), ("kind", "warden")):
        was = getattr(a, k, False)
        setattr(a, k, v)
        assert g.flies(a) is None
        setattr(a, k, was)


@pytest.mark.parametrize("name", ["world", "world_v2"])
def test_whole_runs_keep_what_the_blow_was_said_to_do(play, name):  # noqa: F811
    """Walk straight whenever you can and strike: it lands where the page said, there is a way out, and the same moves end the same."""
    def run():
        s, rng, flown = play(name), random.Random(5), 0
        way = "l"
        for _ in range(400):
            g = s.game
            if not g.alive or g.won:
                break
            st = s.state()
            g.player.hp = g.player.max_hp
            if st["run"][2]:
                tag, _, to, _, _ = st["run"][2][0]
                k = next(k for k, d in DIRS.items() if (a := s.game.actor_at(g.player.x + d[0], g.player.y + d[1])) and a._tag == tag)
                s.act("move", k)
                f = next((f for f in g.fx if f["t"] == "fly"), None)
                if f:
                    assert f["to"] == to
                    flown += 1
            else:
                p = g.player
                ok = [k for k, (i, j) in DIRS.items() if [p.x + i, p.y + j] in st["safe"]] if st["marks"] else \
                    [o[2] for o in st["can"] if o[1] == "move"] or [k for k, (i, j) in DIRS.items() if g.level.walkable(p.x + i, p.y + j)]
                way = way if way in ok and rng.random() < .85 else rng.choice(ok) if ok else None
                s.act(*(("move", way) if way else ("wait",)))
            assert g.fair() or g.knotted()
        return flown, s.game.turn, s.game.relit, s.game.player.x
    first = run()
    assert first == run()


def test_who_laid_the_last_mark_does_not_stand_open_for_ever(ran):
    g, a, (x, y) = ran(0)
    a.x, a.open, g.signed = x + 5, 2, {(x, y): a}     # its mark is gone, and nobody took note
    a._home = (a.x, a.y)
    g.pass_turn()
    assert not g.signed and a.open < 2
