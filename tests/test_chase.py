"""A keeper that has seen you comes after you, keeps what you did to it, and can be led."""
from tests.test_relight import arena, play  # noqa: F401
from web.marks import FIRE, add
from web.relight import BEHIND, LEASH, gap


def spot(a):
    return a.x, a.y


def test_it_follows_you_far_from_home_and_lets_go_when_you_are_out_of_reach(play):
    g, a, _ = arena(play)
    a.open, a.score, home = 0, [], a._home
    far = [c for c in sorted(g._reach(home)) if gap(c, home) > 2 * LEASH]
    at = next(c for c in far if g.actor_at(*c) is None and min(c[0], c[1], g.level.w - 1 - c[0], g.level.h - 1 - c[1]) > LEASH)
    a.x, a.y = at
    g.player.x, g.player.y = next(c for c in sorted(g._reach(at)) if 2 < gap(c, at) <= LEASH)
    assert not g.loses(a)
    g.player.x, g.player.y = next(c for c in sorted(g._reach(at)) if gap(c, at) == LEASH + 1)
    assert g.loses(a)


def test_wounds_stay_and_mend_one_a_turn_asleep(play):
    g, a, _ = arena(play)
    a.hp = 150
    g._go_home(a)
    assert not a.awake and a.hp == 150 and spot(a) == a._home
    g.player.x, g.player.y = max(g._reach(a._home), key=lambda c: (gap(c, a._home), c))
    g.wait()
    g.wait()
    assert a.hp == 152 and not a.awake


def doors(play):
    """A keeper right at your heels and another awake one further off, and you go through the door of a house."""
    for name in ("world", "world_forest"):
        try:
            g = play(name).game
        except FileNotFoundError:
            continue
        for to in g.steps.values():
            out = [c for c in g._reach(to)]
            if len(out) > 6 and len(g.holders) > 1:
                yield g, to


def test_who_is_at_your_heels_comes_through_the_door_open_and_says_so(play):
    g, to = next(doors(play))
    a, b = [o for _, o in sorted(g.holders.items())][:2]
    free = [c for c in sorted(g._reach(spot(g.player)), key=lambda c: (gap(c, spot(g.player)), c)) if c != spot(g.player) and g.actor_at(*c) is None]
    (a.x, a.y), (b.x, b.y) = free[0], next(c for c in free if gap(c, spot(g.player)) > 3)
    a.awake = b.awake = True
    a.hp -= 1
    g._cross(to)
    at = spot(g.player)
    assert [(o, n, c) for o, n, c in g.behind] == [(a, BEHIND, at)] and not a.awake and not b.awake and spot(b) == b._home
    hp = a.hp
    g.wait()
    assert g.behind[0][1] == BEHIND - 1
    for _ in range(4):
        g.wait()
    assert not a.awake and g.behind                # you are on the square: it waits
    g.player.x, g.player.y = next(c for c in sorted(g._reach(at), key=lambda c: (gap(c, at), c)) if gap(c, at) == 1 and g.actor_at(*c) is None)
    g.fx = []
    g.marks.clear()
    g.wait()
    assert a.awake and spot(a) == at and a.open and not g.behind and a.hp >= hp and any(f["t"] == "behind" and f["at"] == [*at] for f in g.fx)


def test_another_world_shakes_it_off(play):
    g, to = next(doors(play))
    a = next(iter(g.holders.values()))
    g.behind = [[a, 2, spot(g.player)]]
    g._go(sorted(g._gates.values())[0])
    assert not g.behind


def test_what_you_leave_in_the_doorway_is_what_it_walks_into(play):
    g, to = next(doors(play))
    a = next(o for _, o in sorted(g.holders.items()))
    g._cross(to)
    g.actors[:] = [a]
    at = spot(g.player)
    g.player.x, g.player.y = max(sorted(g._reach(at)), key=lambda c: gap(c, at))
    g.behind, g.marks, a.hp = [[a, 1, at]], {}, a.max_hp
    add(g.marks, at, FIRE, 5, 1)
    g.shown = g.ahead()
    g.wait()
    assert spot(a) == at and a.hp < a.max_hp
