"""Even: it loses what the others near it lose, as the turn ends, and nothing else."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.heavy.scale import NEAR
from web.marks import CHARGE, add
from web.relight import BLOW, LIFE, MEND, gap
from web.toys import TOYS

HEAVY = next(t for t in TOYS if t.name == "heavy")


def even(g, kind=None, other=True):
    """One that is Even, with you beside it and, two squares from it, somebody else. Nobody and nothing else about."""
    a, b, *_ = [g.holders[k] for k in sorted(g.holders)]
    for o in g.holders.values():
        o.__dict__.pop("burden", None)
    if kind:
        g.creature_look = lambda o, was=g.creature_look: (kind, was(o)[1]) if o is a else was(o)
        a.kind = kind
    g.level.__dict__.pop("burdens", None)
    HEAVY.load(g, a, "scale", set(g._room(a.source)))
    g.level.bodies = {}
    g.system("structures").crystals.clear()
    g.system("structures").traps.clear()
    g.system("decay").corpses.clear()
    g.actors[:] = [a, b] if other else [a]
    far = {c: d for c, d in g._reach((a.x, a.y)).items() if c not in g.steps and c not in g._gates and c != (a.x, a.y)}
    near = [c for c in sorted(far) if gap(c, (a.x, a.y)) == 1]
    g.player.x, g.player.y = near[0]
    b.x, b.y = next(c for c in sorted(far, key=lambda c: (far[c], c)) if gap(c, (a.x, a.y)) == 2 and gap(c, near[0]) == 1)
    b.kind = "beast"
    g.creature_look = lambda o, was=g.creature_look: ("beast", was(o)[1]) if o is b else was(o)
    for o in (a, b):
        o.awake, o.guarded, o._staggered, o._home, o.called = True, True, 9, (o.x, o.y), o
    b.hp = b.max_hp = 40
    g._arrive()
    g.wait(False)
    g.fx = []
    return a, b


def strike(g, o):
    g.try_move(o.x - g.player.x, o.y - g.player.y)


@pytest.mark.parametrize("kind", ["beast", "echo", "wisp", "revenant", "scribe"])
def test_a_blow_on_it_does_nothing_and_one_beside_it_does_it_to_both(play, kind):  # noqa: F811
    g = play().game
    a, b = even(g, kind)
    was = a.hp, b.hp
    assert g.takes(a, g.might(), "blow") == 0
    strike(g, a)
    assert (a.hp, b.hp) == was
    strike(g, b)
    assert (a.hp, b.hp) == (was[0] - g.might(), was[1] - g.might())


def test_what_you_lose_it_loses_and_the_page_says_so_before(play):  # noqa: F811
    g = play().game
    a, b = even(g, "beast")
    b.x, b.y = next(c for c in sorted(g._reach((a.x, a.y))) if gap(c, (a.x, a.y)) > NEAR)
    g.wait(False)
    add(g.marks, (g.player.x, g.player.y), CHARGE, 7, 1)
    add(g.marks, (a.x, a.y), CHARGE, 9, 1)
    hp, me = a.hp, g.player.hp
    says, due = HEAVY_SCALE.says(g, a), HEAVY_SCALE.shows(g, a)["due"]
    assert "you 7" in says and "loses 7" in says and due == 7
    g.wait(False)
    assert (me - g.player.hp, hp - a.hp) == (7, 7)


def test_too_far_off_does_not_count(play):  # noqa: F811
    g = play().game
    a, b = even(g, "beast")
    b.x, b.y = next(c for c in sorted(g._reach((a.x, a.y))) if gap(c, (a.x, a.y)) == NEAR + 1)
    g.wait(False)
    hp = a.hp
    g._ping(b, 5)
    g.wait(False)
    assert a.hp == hp


def test_the_rule_is_known_once_seen(play):  # noqa: F811
    for whom in (0, 1):
        g = play().game
        who = even(g, "beast")
        assert "scale" not in g.__dict__.get("heavy_known", ())
        strike(g, who[whom])
        assert "scale" in g.heavy_known


def test_what_you_lost_elsewhere_is_not_counted(play):  # noqa: F811
    g = play().game
    a, _ = even(g, "beast", other=False)
    hp = a.hp
    g.turn += 5
    g.player.hp -= 9
    HEAVY_SCALE.world(g, a)
    assert a.hp == hp


def test_its_life_and_its_attack_are_its_own(play):  # noqa: F811
    g = play().game
    a, _ = even(g, "beast")
    assert a.max_hp == LIFE[a.danger] and a.atk == BLOW[a.danger]


def test_careful_play_alone_with_it_gets_nowhere_and_loses_nothing(play):  # noqa: F811
    g = play().game
    a, _ = even(g, "beast", other=False)
    a._staggered, a.temper = 0, "hungry"
    hp, me = a.hp, g.player.hp
    for _ in range(40):
        at = g.player.x, g.player.y
        safe = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if g.haven((at[0] + i, at[1] + j))]
        if gap(at, (a.x, a.y)) == 1 and g.haven(at):
            strike(g, a)
        elif g.haven(at) or not safe:
            g.wait(False)
        else:
            g.try_move(*min(safe, key=lambda d: (gap((at[0] + d[0], at[1] + d[1]), (a.x, a.y)), d)))
    assert g.alive and hp - a.hp == me - g.player.hp or a.hp == hp


def test_won_over_it_is_like_anybody(play):  # noqa: F811
    g = play().game
    a, b = even(g, "beast")
    a.allegiance = "companion"
    hp = a.hp
    assert g.takes(a, 3) == 3
    strike(g, b)
    assert a.hp == hp


def test_the_same_moves_come_to_the_same_end(play):  # noqa: F811
    ends = []
    for _ in range(2):
        s = play()
        g = s.game
        a, b = even(g, "beast")
        a._staggered = b._staggered = 0
        for i in range(25):
            strike(g, b) if gap((g.player.x, g.player.y), (b.x, b.y)) == 1 and b in g.actors else g.wait(False)
            json.dumps(HEAVY.show(g, set(g._eyes)))
            if not g.alive:
                break
        ends.append((g.player.hp, a.hp, b.hp, (a.x, a.y), g.turn))
    assert ends[0] == ends[1]


def test_one_way_fell_whoever_stands_beside_it(play):  # noqa: F811
    g = play().game
    a, b = even(g, "beast")
    b.hp = b.max_hp = a.max_hp = a.hp = 26
    g.wait(False)
    for _ in range(12):
        a._staggered = b._staggered = 9
        if b in g.actors:
            strike(g, b)
    assert b not in g.actors and a not in g.actors and a.source in g.lit


def test_another_way_pay_with_your_own(play):  # noqa: F811
    g = play().game
    a, _ = even(g, "beast", other=False)
    a.temper = ""
    for _ in range(4):                             # one wound takes seven of your thirty at most
        a._staggered = 9
        add(g.marks, (g.player.x, g.player.y), CHARGE, 9, 1)
        g.wait(False)
    assert g.alive and a not in g.actors and g.player.hp == 30 - 4 * 7 + MEND      # and a lit room gives a little back


def test_you_can_leave(play):  # noqa: F811
    g = play().game
    a, _ = even(g, "beast", other=False)
    a._staggered = 0
    for _ in range(80):
        me, far = (g.player.x, g.player.y), g._reach((a.x, a.y))
        ways = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (c := (me[0] + i, me[1] + j)) not in g.steps and c not in g._gates and g.haven(c)]
        if not a.awake:
            break
        g.try_move(*max(ways, key=lambda d: (far.get((me[0] + d[0], me[1] + d[1]), 0), d))) if ways else g.wait(False)
    assert g.alive and g.player.hp >= g.player.max_hp // 2


from web.heavy import BURDENS  # noqa: E402

HEAVY_SCALE = BURDENS["scale"]
