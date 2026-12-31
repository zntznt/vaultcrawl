"""The Tolling one: the stroke goes by every square of its room once in nine turns, and where it goes off under the keeper nothing hurts that until the next has gone by."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.figures import CLOCK
from web.heavy import BURDENS
from web.heavy.bell import EVERY, SEEN
from web.marks import ACID, LIGHT, add
from web.relight import LAND, Relit
from web.toys import TOYS

HEAVY = next(t for t in TOYS if t.name == "heavy")
BELL = BURDENS["bell"]


def tolling(play, kind=None, n=0):  # noqa: F811
    """A game with one keeper that carries it, the only creature there, awake, with you five steps off."""
    g = play().game
    for r in g.m["regions"]:
        if r["still"]:
            continue
        g._go(LAND + r["id"])
        for _, a in sorted(g.holders.items()):
            room = set(g._room(a.source))
            if getattr(a, "burden", "") or kind and a.kind != kind or not BELL.fits(g, a, room):
                g.level.__dict__.pop("burdens", None)
                continue
            if n:
                n -= 1
                continue
            g.actors[:] = [a]
            HEAVY.load(g, a, "bell", room)
            far = g._reach((a.x, a.y))
            g.player.x, g.player.y = min((c for c in far if far[c] == 5 and c not in g.steps and c not in g._gates), default=(g.player.x, g.player.y))
            g._arrive()
            g.fx = []
            g._eyes = set(room)
            g._rouse(a)
            g.actors[:] = [a]
            return g, a
    pytest.skip("nobody of that kind here")


def still(a):
    """It does nothing of its own accord this turn, but it is as it was."""
    a._staggered = 2


def until(g, a, n):
    """Wait, with nobody acting, until the stroke comes by its square in `n` turns."""
    far = BELL.rings(g, a)
    for _ in range(3 * EVERY):
        if (far[a.x, a.y] - BELL.ring(g, a) - 1) % EVERY + 1 == n and g.turn > 3:
            return
        still(a)
        g.player.hp = g.player.max_hp
        g.wait(False)
    raise AssertionError("it never came")


def test_one_ring_goes_off_every_turn_and_always_the_next(play):  # noqa: F811
    g, a = tolling(play)
    far = BELL.rings(g, a)
    assert far[tuple(BELL.at(g, a)["bell"])] == 0 and max(far.values()) < EVERY
    seen = set()
    for _ in range(3 * EVERY):
        still(a)
        g.player.hp, g.fx = g.player.max_hp, []
        due = {c for c in BELL.at(g, a)["tolls"] if g.marks[c][1] < 2}
        g.wait(False)
        gone = {(x, y) for f in g.fx if f["t"] == "boom" for x, y, n, *_ in f["tiles"] if n}
        if g.turn > SEEN + 2:
            assert due <= gone                             # each at its time, or a turn or two before if something else on its square was sooner
            assert {(far[c] - BELL.ring(g, a)) % EVERY for c in due} <= {0, 1, 2}
            seen |= {far[c] for c in due}
        assert g.fair() and g.alive
    assert seen == set(range(max(far.values()) + 1))


def test_nothing_hurts_it_and_the_page_says_so(play):  # noqa: F811
    g, a = tolling(play)
    assert a.held and g.takes(a, 9, "blow") == g.takes(a, 9, "blast") == g.feels(a, 9) == 0
    was = a.hp
    g.player.x, g.player.y = min(c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if g.haven(c))
    g.attack(g.player, a)
    g._ping(a, 9)
    assert a.hp == was and BELL.says(g, a).startswith("Nothing hurts it now.")
    still(a)
    g.wait(False)
    assert "bell" in g.heavy_known                         # you struck it, and it did nothing: now you know


def test_the_stroke_under_it_holds_and_a_step_towards_the_bell_misses_it(play):  # noqa: F811
    for step in (False, True):
        g, a = tolling(play)
        far = BELL.rings(g, a)
        out = min(c for c, d in far.items() if d == 3 and c != (g.player.x, g.player.y))
        a.x, a.y = out
        until(g, a, 1)
        assert out in BELL.at(g, a)["tolls"] and a.held
        inner = next(c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if far.get(c) == 2)
        assert g.takes(a, 5, "blast", 1) == 0
        with g.as_if([(a, inner)]):
            assert g.takes(a, 5, "blast", 1) == 5          # what is promised for the turn after, if it stood there
        if step:
            a.x, a.y = inner                               # a shove, a pull, water, a change of places: the ground does not ask whose hand it was
        still(a)
        g.fx = []
        g.wait(False)
        assert a.held is not step and g.takes(a, 5, "blow") == 5 * step
        assert [f["what"] for f in g.fx if f["t"] == "toll" and f["what"] != "strike"] == ["by" if step else "under"]


def test_bare_it_can_be_felled_and_the_next_stroke_ends_that(play):  # noqa: F811
    g, a = tolling(play)
    far = BELL.rings(g, a)
    a.x, a.y = min(c for c, d in far.items() if d == 3 and c != (g.player.x, g.player.y))
    until(g, a, 1)
    a.x, a.y = next(c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if far.get(c) == 2)
    still(a)
    g.wait(False)
    was, n = a.hp, 0
    g._ping(a, 5)
    assert a.hp == was - 5
    while not a.held:
        still(a)
        g.player.hp = g.player.max_hp
        g.wait(False)
        n += 1
    assert n == EVERY - 1 and a.hp < was                   # wounds stay


def test_acid_undoes_the_stroke(play):  # noqa: F811
    g, a = tolling(play)
    a.x, a.y = min(c for c, d in BELL.rings(g, a).items() if d == 3 and c != (g.player.x, g.player.y))
    until(g, a, 1)
    add(g.marks, (a.x, a.y), ACID, 5, 1)
    still(a)
    g.wait(False)
    assert not a.held


def test_out_of_its_room_one_goes_by(play):  # noqa: F811
    g, a = tolling(play)
    far = BELL.rings(g, a)
    out = [c for c in g._reach((a.x, a.y)) if c not in g._room(a.source) and c not in g.steps and c not in g._gates and c != (g.player.x, g.player.y)]
    if not out:
        pytest.skip("no way out on foot")
    a.x, a.y = min(out)
    for _ in range(2 * EVERY):
        if not a.held:
            break
        still(a)
        g.player.hp = g.player.max_hp
        g.wait(False)
    assert not a.held and far


def test_nobody_wins_it_over_while_it_hears_its_bell(play):  # noqa: F811
    g, a = tolling(play)
    a.temper, a.won, a.saw = "shy", 0, []
    BELL._hold(a, True)
    assert not a.temper
    BELL._hold(a, False)
    assert a.temper == "shy"
    a.allegiance = "companion"
    a.held = True
    assert g.takes(a, 3) == 3                              # and once it is yours, that is over


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "scribe"])
def test_it_sits_on_top_of_what_the_kind_is_known_for(play, kind, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, ""))
    g, a = tolling(play, kind)
    ends = []
    for _ in range(4 * EVERY):
        g.player.hp = g.player.max_hp
        g.wait(False)
        assert g.alive and g.fair() or g.knotted()
        json.dumps(HEAVY.show(g, set(g._eyes)))
        ends.append((a.x, a.y, a.hp, a.held))
    assert a.hp == a.max_hp and all(e[3] for e in ends)    # left to itself it never misses one


def test_what_it_said_beforehand_is_what_a_blow_did(play):  # noqa: F811
    g, a = tolling(play)
    for k in range(4 * EVERY):
        a.held = k % 3 > 0
        said, was = g.feels(a, g.might(), "blow"), a.hp
        g._blow(a)
        assert was - a.hp == said
        a.hp = a.max_hp


def test_same_moves_same_end(play):  # noqa: F811
    def run():
        g, a = tolling(play)
        for k in range(30):
            d = CLOCK[k * 5 % 8]
            to = (g.player.x + d[0], g.player.y + d[1])
            g.try_move(*d) if g.haven(to) else g.wait(False)
        return g.turn, g.player.x, g.player.y, g.player.hp, a.x, a.y, a.hp, a.held, sorted(g.marks.items())
    assert run() == run()


def test_it_strikes_while_the_keeper_sleeps_and_does_not_wake_it(play):  # noqa: F811
    g, a = tolling(play)
    a.awake = False
    g.level.burdens.clear()
    g.player.x, g.player.y = max(g._reach((a.x, a.y)).items(), key=lambda c: (c[1] < 9, c[1], c[0]))[0]
    lit = 0
    for _ in range(2 * EVERY):
        g.player.hp = g.player.max_hp
        g._eyes = set(BELL.rings(g, a))
        BELL.world(g, a)
        lit += any(m[0][LIGHT] for m in g.marks.values())
        g.wait(False)
        assert (a.x, a.y) not in BELL.at(g, a)["tolls"]
        if a.awake:
            break                                          # it has seen you: that is another matter
    assert lit
    assert 1 <= BELL.outside(g, a)["n"] <= EVERY


def beside(play, gap):  # noqa: F811
    """It stands three steps from its bell with the stroke one turn off, and you are `gap` squares from it, on the side away from the bell or on the side toward it."""
    for n in range(6):
        g, a = tolling(play, n=n)
        far = BELL.rings(g, a)
        for (x, y), d in sorted(far.items()):
            for i, j in CLOCK:
                on = (x + i, y + j)
                if d == 3 and far.get(on) == 2 and g.level.walkable(x - i * gap, y - j * gap) and (x - i * gap, y - j * gap) not in g._gates and (x - i * gap, y - j * gap) not in g.steps:
                    a.x, a.y = x, y
                    g.player.x, g.player.y = x - i * gap, y - j * gap
                    until(g, a, 1)
                    still(a)
                    return g, a, (i, j)
    pytest.skip("no such corner")


def test_way_one_a_shove_toward_the_bell_at_the_right_turn(play):  # noqa: F811
    g, a, way = beside(play, 1)
    was = (a.x, a.y)
    g.shove(*way)
    assert (a.x, a.y) == (was[0] + way[0], was[1] + way[1]) and not a.held and g.alive
    hp = a.hp
    g._ping(a, 4)
    assert a.hp == hp - 4


def test_way_two_changing_places_with_it(play):  # noqa: F811
    g, a = tolling(play)
    far = BELL.rings(g, a)
    for out, inner in [(c, d) for c in sorted(far) for d in sorted(far) if far[c] - far[d] in (2, 3) and (c[0] == d[0] or c[1] == d[1]) and max(map(abs, (c[0] - d[0], c[1] - d[1]))) in (2, 3) and d not in g.steps]:
        a.x, a.y = out
        g.player.x, g.player.y = inner
        way = ((out[0] > inner[0]) - (out[0] < inner[0]), (out[1] > inner[1]) - (out[1] < inner[1]))
        if next(iter(g.in_reach(way)), None) is not a:
            continue
        until(g, a, 1)
        still(a)
        g.sparks = 1
        assert g.art("Phase", way) and (a.x, a.y) == inner and not a.held and g.alive
        return
    pytest.skip("nothing in line")


def test_striking_and_nothing_else_gets_nowhere(play):  # noqa: F811
    g, a = tolling(play)
    for _ in range(3 * EVERY):
        g.player.hp = g.player.max_hp
        d = next(((i, j) for i, j in CLOCK if (g.player.x + i, g.player.y + j) == (a.x, a.y)), None)
        g.try_move(*d) if d else g.wait(False)
    assert a.hp == a.max_hp


def test_you_can_leave_at_any_time(play):  # noqa: F811
    g, a = tolling(play)
    for _ in range(40):
        me, far = (g.player.x, g.player.y), g._reach((a.x, a.y))
        ok = [d for d in CLOCK if (c := (me[0] + d[0], me[1] + d[1])) in far and g.haven(c) and not g.actor_at(*c) and c not in g.steps and c not in g._gates]
        d = max(ok, key=lambda d: (far[me[0] + d[0], me[1] + d[1]], d), default=None)
        g.try_move(*d) if d else g.wait(False)
        assert g.alive
    assert g.player.hp * 2 > g.player.max_hp
