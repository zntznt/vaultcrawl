"""A keeper that has seen you comes after you, keeps what you did to it, and can be led."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.marks import FIRE, add
from web.relight import BEHIND, LAND, LEASH, gap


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


def after(g, far):
    """The first keeper awake as many steps from you, and nobody else about."""
    a = next(o for _, o in sorted(g.holders.items()))
    g.actors[:] = [a]
    for note in [n for n, o in g.holders.items() if o is not a]:
        del g.holders[note]
    g.marks.clear()
    me = spot(g.player)
    a.x, a.y = next(c for c in sorted(g._reach(me)) if gap(c, me) == far and c not in g.steps and c not in g._gates)
    a.awake = True
    return a


def off(g, at):
    g.player.x, g.player.y = next(c for c in sorted(g._reach(at), key=lambda c: (gap(c, at), c)) if gap(c, at) == 1 and g.actor_at(*c) is None and c not in g.steps and c not in g._gates)


@pytest.mark.parametrize("far", [1, 5, LEASH])
def test_whoever_is_after_you_comes_through_the_door_as_far_behind_as_it_was(play, far):
    g, to = next(doors(play))
    a = after(g, far)
    a.hp -= 1
    g._cross(to)
    at, n = spot(g.player), max(BEHIND, far + 1)
    assert [(o, k, c) for o, k, c, _ in g.behind] == [(a, n, at)] and not a.awake
    for _ in range(n + 2):
        g.wait()
    assert not a.awake and g.behind                # you are on the square: it waits
    off(g, at)
    g.fx = []
    g.marks.clear()
    g.wait()
    assert a.awake and spot(a) == at and a.open and not g.behind and any(f["t"] == "behind" and f["at"] == [*at] for f in g.fx)


def test_out_of_its_reach_it_stays_and_back_before_it_is_through_you_meet_it_where_it_was(play):
    g, to = next(doors(play))
    a = after(g, LEASH + 1)
    g._cross(to)
    assert not g.behind and not a.awake and spot(a) == a._home
    g, to = next(doors(play))
    a = after(g, 5)
    was, back = spot(a), next(c for c, d in g.steps.items() if (c[1] >= g.level.below) and gap(c, to) < 3) if any(c[1] >= g.level.below for c in g.steps) else None
    g._cross(to)
    g._cross(g.steps[back] if back else was)
    assert a.awake and spot(a) == was and not g.behind


def abroad(play):
    """You step into another world with a keeper after you, and it comes."""
    g = play().game
    here = g._realm
    to = next(d for d in sorted(g._gates.values()) if d.startswith(LAND) and not g.lands.get(d.removeprefix(LAND), {}).get("still", True))
    a = after(g, 4)
    a.hp = a.max_hp = 50
    g._go(to)
    at = spot(g.player)
    assert g.behind[0][0] is a and not any(o is a for o in g.actors)
    off(g, at)
    for _ in range(9):
        g.marks.clear()
        g.wait()
        if any(o is a for o in g.actors):
            break
    assert a.awake and a.abroad and not any(o is a for o in g._realms[here]["actors"])
    return g, a, here


def test_it_follows_you_into_another_world_and_goes_home_from_there(play):
    g, a, here = abroad(play)
    note = a.source
    g._rest(a)
    assert not any(o is a for o in g.actors) and any(o is a for o in g._realms[here]["actors"]) and not a.awake and spot(a) == a._home
    g._go(here)
    g.wait()
    assert g.holders[note] is a and note not in g.lit


def test_one_that_falls_in_another_world_lights_its_room_when_you_are_back(play):
    g, a, here = abroad(play)
    g.kill(a, "test")
    assert a.source not in g.lit
    g._go(here)
    g.wait()
    assert a.source in g.lit and a.source not in g.holders


def test_nobody_follows_you_into_the_hall(play):
    g = play().game
    a = after(g, 2)
    g._go(LAND + "hall")
    assert not g.behind and not any(o is a for o in g.actors)


def test_what_you_leave_in_the_doorway_is_what_it_walks_into(play):
    g, to = next(doors(play))
    a = next(o for _, o in sorted(g.holders.items()))
    g._cross(to)
    g.actors[:] = [a]
    at = spot(g.player)
    g.player.x, g.player.y = max(sorted(g._reach(at)), key=lambda c: gap(c, at))
    g.behind, g.marks, a.hp, a.of = [[a, 1, at, spot(a)]], {}, a.max_hp, g._realm
    add(g.marks, at, FIRE, 5, 1)
    g.shown = g.ahead()
    g.wait()
    assert spot(a) == at and a.hp < a.max_hp
