"""The plated one: one element stays on it, a second knocks its plate off, your hand does nothing, and it goes to fetch what fell."""
import random

import pytest

from tests.test_relight import arena, play, safe  # noqa: F401
from web.heavy import BURDENS
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, ORTH, WATER, add
from web.relight import LAND, Relit
from web.toys import TOYS

HEAVY, P = next(t for t in TOYS if t.name == "heavy"), BURDENS["plate"]


@pytest.fixture
def plated(play, monkeypatch):  # noqa: F811
    def start(kind="chorus", danger=3):
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, ""))
        g, a, at = arena(play)
        a.name, a.burden, a.guarded = "the thing of here", "plate", True
        g._arm(a, danger)
        a.awake, a._staggered = True, 0
        return g, a, at
    return start


def hit(g, a, *elements, n=5):
    """These go off under it this turn, and it does nothing itself. How much it felt."""
    was, a.open = a.hp, 9
    for e in elements:
        add(g.marks, (a.x, a.y), e, n, 1)
    g.wait()
    return was - a.hp


def test_one_element_only_stays_and_a_second_knocks_it_off(plated):
    g, a, _ = plated()
    assert hit(g, a, CHARGE) == 0 and a.worn == CHARGE and not a.bare
    assert hit(g, a, CHARGE, n=50) == 0 and a.worn == CHARGE and not a.bare
    assert hit(g, a, ICE) == 0 and a.worn is None and a.bare       # the plate takes that one as well
    assert hit(g, a, ICE) == 5                                      # and from then on it feels everything


def test_two_at_once_do_it_too(plated):
    g, a, _ = plated()
    assert hit(g, a, CHARGE, LIGHT) == 0 and a.bare


@pytest.mark.parametrize("one, two", [(FIRE, WATER), (WATER, FIRE), (ACID, LIGHT), (LIGHT, ACID)])
def test_what_undoes_the_first_only_cleans_it(plated, one, two):
    g, a, _ = plated()
    hit(g, a, one)
    g.system("reactions").clear_prop(a.x, a.y, "wet")      # in a puddle there is only steam, and that touches nothing
    assert a.worn == one and hit(g, a, two) == 0 and a.worn is None and not a.bare


def test_wet_ground_is_the_second(plated):
    g, a, _ = plated()
    g.system("reactions").add_prop(a.x, a.y, "wet")
    assert hit(g, a, CHARGE) == 0 and a.bare


def test_your_hand_does_nothing_until_it_is_off_and_then_what_was_promised(plated):
    g, a, _ = plated()
    d = next(d for d in ORTH if g.level.walkable(a.x - d[0], a.y - d[1]))
    g.player.x, g.player.y, a.open = a.x - d[0], a.y - d[1], 9
    g._eyes = {(a.x, a.y)}
    was = a.hp
    assert g.takes(a, g.might(), "blow") == 0
    g.try_move(*d)
    assert a.hp == was and "plate" in g.heavy_known                # and that is how you find out
    a.bare, a.open = True, 9
    said = g.takes(a, g.might(), "blow")
    g.try_move(*d)
    assert said == g.might() == was - a.hp


def test_what_is_said_of_next_turn_counts_with_this_one(plated):
    g, a, _ = plated()
    a.open = 9
    add(g.marks, (a.x, a.y), CHARGE, 5, 1)
    assert g.takes(a, 7, wait=1) == 0
    a.worn = ICE
    add(g.marks, (a.x, a.y), CHARGE, 5, 1)
    assert g.takes(a, 7) == 0 and g.takes(a, 7, wait=1) == 7 and P.shows(g, a)["off"] and "knocks it off" in P.says(g, a)
    g.wait()
    assert a.bare


def test_it_goes_to_fetch_it_and_you_can_stand_in_the_way(plated):
    g, a, _ = plated()
    hit(g, a, CHARGE, ACID)
    s, a.open = P.at(g, a), 0
    g.marks = {}
    assert s["lies"] != (a.x, a.y) and g.level.walkable(*s["lies"])
    way = [s["lies"]]
    for _ in range(12):
        if not a.bare:
            break
        far = g._reach((a.x, a.y))                 # you stand well out of its way, but it has not lost you
        g.player.x, g.player.y = max((c for c in far if 3 < max(map(abs, g.off((a.x, a.y), c))) < 7), key=lambda c: (min(max(map(abs, g.off(c, w))) for w in way), c))
        g._act(a)
    assert not a.bare and "lies" not in s
    a.bare, s["lies"] = True, (g.player.x, g.player.y)
    assert not P.leads(g, a)                       # under your feet it cannot have it: it goes for you


def test_it_strikes_in_one_element_and_nothing_of_its_own_knocks_it_off(plated):
    g, a, _ = plated()
    assert len({e for _, e in a.score}) == 1 and {e for _, e in a.score} == set(a.kinds)
    for _ in range(3):
        hit(g, a, a.score[0][1])
    assert not a.bare


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "scribe", "warden"])
def test_with_what_its_kind_is_known_for(plated, kind):
    """Blast after blast in two colours, and blows when they count: it can be done, every promise is kept, and nothing sticks where nothing touches it."""
    g, a, _ = plated(kind)
    offs = 0
    for n in range(90):
        if a not in g.actors:
            break
        g.player.hp, a.awake, g.marks, bare, worn = 30, True, {}, a.bare, a.worn
        add(g.marks, (a.x, a.y), (CHARGE, ICE)[n % 2], 3, 1)
        if kind == "scribe":
            g.signed[a.x, a.y] = a                 # its own words
        due = g.ahead()[0][a.x, a.y][0]
        said, felt = g.feels(a, due), g.trade(a) and not g.trade(a).takes(g, a, due, "blast", 0)
        was, down = a.hp, getattr(a, "down", 0)
        seen = len(g.fx)
        g.wait()
        got = [f["n"] for f in g.fx[seen:] if f["t"] == "hit" and f["b"] == getattr(a, "_tag", 0) and not f["a"]]
        assert not got or got[0] == said, (n, kind)
        assert bare or down or not said
        assert not felt or bare or a.worn == worn or not a.awake
        offs += a.bare and not bare
    assert offs and (a not in g.actors or a.hp < a.max_hp or was)


def test_you_can_always_leave_and_the_same_moves_end_the_same(play):  # noqa: F811
    def run(seed):
        g, rng = play().game, random.Random(seed)
        a = next(a for _, a in sorted(g.holders.items()) if P.fits(g, a, set(g._room(a.source))))
        a.__dict__.pop("burden", None)
        HEAVY.load(g, a, "plate", set(g._room(a.source)))
        near = [c for c, d in sorted(g._reach((a.x, a.y)).items()) if d == 3 and g.actor_at(*c) is None and c not in g.steps]
        g.player.x, g.player.y = near[0]
        g._rouse(a)
        for _ in range(60):
            if not g.alive:
                break
            assert g.fair() or g.outs(most=1)
            me = g.player.x, g.player.y
            ways = [d for d in ORTH if g.level.walkable(me[0] + d[0], me[1] + d[1]) and safe(g, (me[0] + d[0], me[1] + d[1])) and (me[0] + d[0], me[1] + d[1]) not in g.steps]
            g.try_move(*rng.choice(ways)) if ways else g.wait()
        return g.player.hp, (g.player.x, g.player.y), a.hp, (a.x, a.y), a.worn, a.bare, sorted(g.marks)
    assert run(1) == run(1) and run(2) == run(2)


def test_won_over_it_has_no_plate(plated):
    g, a, _ = plated()
    a.allegiance = "companion"
    assert g.takes(a, 3) == 3


def test_asleep_it_has_it_on_again_and_what_lies_in_its_room_is_its_own_colour(play):  # noqa: F811
    g = play().game
    seen = 0
    for r in g.m["regions"]:
        if r["still"]:
            continue
        g._go(LAND + r["id"])
        for _, a in sorted(g.holders.items()):
            room = set(g._room(a.source))
            if getattr(a, "burden", "") or not P.fits(g, a, room):
                continue
            HEAVY.load(g, a, "plate", room)
            seen += 1
            assert all(e == a.score[0][1] for c, e in g.loads.items() if c in room)
            a.bare, a.worn, a.awake = True, FIRE, False
            P.world(g, a)
            assert not a.bare and a.worn is None
    assert seen > 2
