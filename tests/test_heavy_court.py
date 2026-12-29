"""Attended: nothing that hits it counts while one of its own stands beside it, one of them keeps the door, and none come once none are left."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.heavy import BURDENS
from web.heavy.court import MANY, TENDS, spot
from web.marks import FIRE, add
from web.relight import CLOCK, gap
from web.toys import TOYS

COURT, HEAVY = BURDENS["court"], next(t for t in TOYS if t.name == "heavy")
KINDS = ("echo", "wisp", "revenant", "scribe")


@pytest.fixture
def court(play, monkeypatch):  # noqa: F811
    """One of them in a real room of the world, awake, and you a few steps from it: (game, it)."""
    def start(kind="hound", still=False):
        g = play().game
        rooms = {n: set(g._room(n)) for n in sorted(g.holders)}
        a = next(a for n, a in sorted(g.holders.items()) if not a.is_boss and COURT.fits(g, a, rooms[n]) and len(rooms[n]) > 40)
        monkeypatch.setattr(type(g), "creature_look", lambda self, b: (kind if b is a else "hound", ""))
        g.level.__dict__.pop("burdens", None)
        for b in g.holders.values():
            b.__dict__.pop("burden", None)
        g.actors[:] = [a]
        HEAVY.load(g, a, "court", rooms[a.source])
        far = g._reach(spot(a))
        g.player.x, g.player.y = next(c for c in sorted(far) if far[c] == 4 and c not in g.steps and c not in g._gates and g.actor_at(*c) is None)
        g._arrive()
        if still:                                  # it does nothing of its own
            for does in ("_lay", "_walk", "_retire", "_call"):
                monkeypatch.setattr(type(g), does, lambda *_: False)
        g.player.hp = g.player.max_hp = 999
        g._rouse(a)
        return g, a
    return start


def beside_it(g, a, busy=()):
    """You, on a free square beside it."""
    g.player.x, g.player.y = next(c for i, j in CLOCK for c in [(a.x + i, a.y + j)] if g.level.walkable(*c) and g.actor_at(*c) is None and c not in busy)


def strike(g, a):
    hp = a.hp
    g.try_move(a.x - g.player.x, a.y - g.player.y)
    return hp - a.hp


@pytest.mark.parametrize("kind", KINDS)
def test_a_hit_does_what_is_promised_whoever_it_is(court, kind):
    g, a = court(kind)
    a.hp = a.max_hp = 400
    zero = 0
    for _ in range(25):
        if a not in g.actors:
            break
        if gap(spot(g.player), spot(a)) != 1:
            beside_it(g, a)
        said, hp = COURT.beside(g, a), a.hp
        g.fx = []
        n = g.feels(a, g.might(), "blow")
        strike(g, a)
        if said:
            zero += 1
            assert n == 0 and all(f["n"] == 0 for f in g.fx if f["t"] == "hit" and tuple(f["at"]) == spot(a) and f.get("a")) and a.hp >= min(hp, a.max_hp)
    assert zero


def test_you_know_the_rule_when_you_have_seen_it(court):
    g, a = court(still=True)
    g._eyes = {(i, j) for i in range(g.level.w) for j in range(g.level.h)}
    beside_it(g, a)
    assert COURT.says(g, a).startswith(("1 ", "2 ", "3 ")) and "court" not in g.__dict__.get("heavy_known", [])
    strike(g, a)
    assert "court" in g.heavy_known and any(f["t"] == "court" for f in g.fx)


def test_one_blast_takes_them_and_not_it_and_then_it_is_alone(court):
    g, a = court(still=True)
    g.wait()
    at, hp, with_it = spot(a), a.hp, [o for o in COURT.beside(g, a)]
    assert with_it
    g.marks = {}
    for i in range(-2, 3):
        for j in range(-2, 3):
            add(g.marks, (at[0] + i, at[1] + j), FIRE, 9, 1)
    g.wait()
    assert a.hp >= hp and all(o not in g.actors for o in with_it) and not COURT.beside(g, a)
    assert g.takes(a, 4, "blow") == 4 and COURT.says(g, a).startswith("Nobody beside it now")
    assert not any(c in getattr(g.level, "bodies", {}) for c in map(spot, with_it))


def test_another_comes_in_at_the_door_while_any_is_left_unless_you_stand_there(court):
    g, a = court(still=True)
    mat = COURT.at(g, a)["mat"]
    for _ in range(12):
        g.wait()
    assert len(a.court) == MANY and gap(spot(a.court[-1]), mat) <= 1 and COURT.beside(g, a)
    g._ping(next(o for o in a.court if o is not a.court[-1]), 9)
    keeper = a.court[-1]
    g.wait()
    assert len(a.court) == MANY - 1                # a turn in which you could step into the door
    g.wait()
    assert len(a.court) == MANY and a.court[-1] is not keeper
    for o in [o for o in a.court if gap(spot(o), mat) <= 1]:
        g._ping(o, 9)
    g.player.x, g.player.y = mat
    for _ in range(3):
        g.wait()
    n = len(a.court)
    assert 0 < n < MANY and "You stand in its door" in COURT.says(g, a) or COURT.beside(g, a)
    for o in list(a.court):
        g._ping(o, 9)
    for _ in range(9):
        g.wait()
    assert not a.court and g.takes(a, 4) == 4 and "none will come" in COURT.says(g, a)


def test_a_careful_hand_alone_does_not_get_through(court):
    """Beside it, strike, strike. (With its own attacks going off all about: see look/mech/heavy_bench.py, for that is a matter of how often.)"""
    for kind in KINDS:
        g, a = court(kind, still=True)
        for _ in range(12):
            if gap(spot(g.player), spot(a)) != 1:
                beside_it(g, a)
            strike(g, a)
        assert a.hp == a.max_hp, kind


def test_you_can_always_leave_and_they_do_no_harm(court):
    g, a = court(still=True)
    a.hp = a.max_hp = 99
    small = set()
    for _ in range(15):
        g.wait()
        small |= {id(o) for o in a.court}
        assert not any(id(by) in small for by in g.signed.values() if by is not None) and g.player.hp == 999
        me = spot(g.player)
        assert any(g.level.walkable(me[0] + i, me[1] + j) and g.actor_at(me[0] + i, me[1] + j) is None for i, j in CLOCK)
    far = g._reach(spot(a))
    g.player.x, g.player.y = max(far, key=lambda c: (far[c], c))
    assert g.loses(a) == (gap(spot(a), spot(g.player)) > 9)


def test_won_over_or_in_another_world_it_is_like_anybody(court):
    g, a = court(still=True)
    g.wait()
    assert COURT.beside(g, a)
    a.allegiance = "companion"
    assert COURT.takes(g, a, 4, "blast", 0) == 4
    a.allegiance = "monster"
    COURT.at(g, a).clear()
    a.court = []
    g.wait()
    assert not a.court and g.takes(a, 4) == 4 and "not with it here" in COURT.says(g, a)


def test_asking_changes_nothing_and_the_same_moves_end_the_same(court):
    ends = []
    for ask in (False, True):
        g, a = court("wisp")
        for i in range(25):
            if ask:
                was = [(spot(o), o.hp) for o in g.actors], dict(g.marks)
                for wait in (0, 1):
                    g.takes(a, 4, "blast", wait)
                COURT.says(g, a), COURT.shows(g, a)
                assert was == ([(spot(o), o.hp) for o in g.actors], dict(g.marks))
            g.try_move(*CLOCK[i * 3 % 8])
        ends.append(([(spot(o), o.hp, o.name) for o in g.actors], spot(g.player), a.hp))
    assert ends[0] == ends[1]


def test_as_the_dark_thickens_it_keeps_them(court):
    g, a = court(still=True)
    was = list(a.court)
    g._arm(a, 5)
    assert a.court == was and a.guarded and COURT.many(a) == MANY + 1
    for _ in range(4):
        g.wait()
    assert len(a.court) == MANY + 1
    assert TENDS < g.might()


def test_what_it_says_of_the_next_turn_comes_true_while_it_stands(court):
    g, a = court(still=True)
    for i in range(20):
        if i % 6 == 3:
            for o in COURT.beside(g, a):
                g._ping(o, 9)
        said, at = g.takes(a, 4, "blast", 1), spot(a)
        g.wait()
        assert spot(a) != at or said == g.takes(a, 4), i
