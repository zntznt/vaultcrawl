"""The arithmetic of marked ground: what it promises, checked on thousands of random boards."""
import random

from web.figures import CLOCK, KNOTS, OWN, REACH, SMALL, WIDE
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, ORTH, WATER, add, forecast, moved, step, survivable


def board(rng, n=14, size=6):
    tile = lambda: (rng.randrange(size), rng.randrange(size))
    return ([(tile(), rng.randrange(6), rng.randint(1, 9), rng.randint(1, 3)) for _ in range(rng.randint(1, n))],
            {tile() for _ in range(rng.randrange(10))})


def lay(strikes):
    marks = {}
    for s in strikes:
        add(marks, *s)
    return marks


def test_who_struck_first_never_matters():
    rng = random.Random(1)
    for _ in range(1500):
        strikes, wet = board(rng)
        one = forecast(lay(strikes), wet)
        rng.shuffle(strikes)
        assert forecast(lay(strikes), wet) == one


def test_everything_marked_goes_off_and_then_it_is_over():
    rng = random.Random(2)
    for _ in range(1500):
        strikes, wet = board(rng)
        marks, ahead = lay(strikes), forecast(lay(strikes), wet)
        assert len(ahead) <= 6 and marks.keys() <= {t for gone in ahead for t in gone}


def test_each_element_does_the_one_thing_it_does():
    def after(*strikes, wet=()):
        return step(lay(strikes), set(wet))
    at, east, far = (0, 0), (1, 0), (2, 0)
    # power adds, kinds multiply
    assert after((at, CHARGE, 3, 1), (at, ACID, 2, 1))[2][at][0] == (3 + 2) * 2
    # fire sets off the mark beside it, and that one the next
    assert set(after((at, FIRE, 1, 1), (east, FIRE, 1, 3), (far, ICE, 1, 3))[2]) == {at, east, far}
    assert set(after((at, CHARGE, 1, 1), (east, FIRE, 1, 3))[2]) == {at}
    # water stays; a charge fills every tile of it
    assert after((at, WATER, 1, 1))[1] == {at}
    out = after((at, CHARGE, 5, 1), wet=[east, far, (3, 0)])[2]
    assert out[at][0] == 5 and out[far][0] == out[(3, 0)][0] == 10
    # ice makes a mix wait, once
    marks, _, out = after((at, ICE, 2, 1), (at, FIRE, 2, 1))
    assert not out and step(marks, set())[2][at][0] == 8
    # acid reaches the corners and nothing else
    assert set(after((at, ACID, 4, 1))[2]) == {at, (1, 1), (-1, 1), (1, -1), (-1, -1)}
    # light brings the rest round once more, without the light
    ahead = forecast(lay([(at, LIGHT, 2, 1), (at, CHARGE, 3, 1)]), set())
    assert [g[at][0] for g in ahead] == [10, 3]
    # and the two pairs undo each other
    _, wet, out = after((at, FIRE, 9, 1), (at, CHARGE, 2, 1), wet=[at])
    assert out[at][0] == 2 and out[at][3] and not wet
    assert after((at, ACID, 9, 1), (at, LIGHT, 9, 1))[2][at][0] == 0


def test_moving_marks_loses_none_of_them():
    rng = random.Random(3)
    for _ in range(300):
        marks = lay(board(rng)[0])
        total = [sum(m[0][e] for m in marks.values()) for e in range(6)]
        there = moved(marks, lambda c: (-c[0], -c[1]))
        assert moved(there, lambda c: (-c[0], -c[1])) == marks          # turned about twice is where it was
        fold = moved(marks, lambda c: (min(c[0] + 1, 5), c[1]))
        assert [sum(m[0][e] for m in fold.values()) for e in range(6)] == total


def test_a_way_through_is_really_a_way_through():
    """`survivable` against walking every possible path by hand."""
    rng = random.Random(4)
    seen = set()
    for _ in range(600):
        strikes, wet = board(rng, 24, 4)
        ahead, free = forecast(lay(strikes), wet), lambda c: 0 <= c[0] < 4 and 0 <= c[1] < 4

        def lives(at, n=0):
            if n == len(ahead):
                return True
            return any(lives(c, n + 1) for c in [at] + [(at[0] + dx, at[1] + dy) for dx, dy in ORTH]
                       if (c == at or free(c)) and not ahead[n].get(c, (0,))[0])
        at = (rng.randrange(4), rng.randrange(4))
        seen.add(lives(at))
        assert survivable(at, ahead, free) == lives(at)
    assert seen == {True, False}


def test_every_creature_can_draw_what_is_its_own():
    """On open ground, each figure reaches you from somewhere, says the same thing twice, and can be walked out of."""
    foe, trail = (0, 0), [(9, 0), (9, 1), (8, 1), (8, 0)]
    spots = [(x, y) for x in range(-REACH, REACH + 1) for y in range(-REACH, REACH + 1) if x or y]
    for name, draw in SMALL.items():
        used = 0
        for you in spots:
            late = {c: n for c, n in draw(foe, you, trail).items() if c != foe}
            assert late == {c: n for c, n in draw(foe, you, trail).items() if c != foe} and min(late.values(), default=0) >= 0
            if you in late:
                marks = {}
                for c, n in late.items():
                    add(marks, c, CHARGE, 2, (3 if name in KNOTS else 1) + n)
                used += survivable(you, forecast(marks, set()), lambda c: c != foe, CLOCK if name in KNOTS else ORTH)
        assert used == 0 if name in KNOTS else used >= 8, name      # a knot is what you cannot walk out of, even with three turns
    assert set(OWN.values()) <= SMALL.keys()


def test_every_figure_that_fills_a_room_leaves_a_way_through_it():
    foe, room = (0, 0), {(x, y) for x in range(-5, 6) for y in range(-4, 5)} - {(0, 0)}
    for name, draw in WIDE.items():
        for turn in range(4):
            late = draw(foe, room, turn)
            assert late.keys() == room and min(late.values()) >= 0
            marks = {}
            for c, n in late.items():
                add(marks, c, WATER, 3, 3 + n)
            ways = [survivable(you, forecast(marks, set()), room.__contains__) for you in room]
            assert sum(ways) >= len(room) * .6, (name, turn, sum(ways))
