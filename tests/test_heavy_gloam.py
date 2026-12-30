"""Unlit: in the dark nothing reaches it and its marks have no time; with light on it, it is like any other."""
import random

import pytest

from tests.test_relight import play  # noqa: F401
from web.figures import CLOCK
from web.heavy.gloam import BRIGHT, GLOW, Gloam
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER, add
from web.places import KIND
from web.relight import LAND
from web.toys import TOYS

HEAVY, B = next(t for t in TOYS if t.name == "heavy"), Gloam()
KINDS = ("echo", "wisp", "revenant", "scribe", "sentinel")


def room(play, kind=None, land=0, gap_=3, n=0):  # noqa: F811
    """One keeper with the burden and nobody else about, awake, and you a few steps from it."""
    g = play().game
    lands = [r for r in sorted(g.lands) if not g.lands[r]["still"]]
    g._go(LAND + lands[land % len(lands)])
    bare = [k for k in sorted(g.holders) if not getattr(g.holders[k], "burden", "")]      # not one that already carries another, and is made for it
    a = g.holders[bare[n % len(bare)]]
    g.actors[:] = [a]
    for o in g.holders.values():
        o.__dict__.pop("burden", None)
    g.level.__dict__.pop("burdens", None)
    if kind:
        look = g.creature_look
        g.creature_look = lambda o: (kind, *look(o)[1:]) if o is a else look(o)
    HEAVY.load(g, a, "gloam", set(g._room(a.source)))
    g._arm(a, 3)
    far = g._reach((a.x, a.y))
    c = min((c for c in far if far[c] and c not in g.steps and c not in g._gates and g._sees(c, (a.x, a.y))), key=lambda c: (abs(far[c] - gap_), c))
    g.player.x, g.player.y = c
    g._arrive()
    a.guarded = True
    a.awake = True
    g._eyes = {*far}
    return g, a


def dodge(g, a, rng):
    """Off whatever goes off, any way that is safe."""
    me = (g.player.x, g.player.y)
    ok = [d for d in CLOCK if g.haven((me[0] + d[0], me[1] + d[1])) and (me[0] + d[0], me[1] + d[1]) not in {**g.steps, **g._gates}]
    g.try_move(*rng.choice(ok)) if ok else g.wait()


def shine(g, a, e=FIRE):
    """Something of that colour goes off where it stands, as the turn ends."""
    add(g.marks, (a.x, a.y), e, 1, 1)
    g.wait()


def test_in_the_dark_nothing_reaches_it_and_you_soon_know(play):  # noqa: F811
    g, a = room(play)
    assert [g.takes(a, 9, how, wait) for how in ("blow", "blast") for wait in (0, 1)] == [0] * 4
    way = next(d for d in CLOCK if g.level.walkable(a.x + d[0], a.y + d[1]))
    g.player.x, g.player.y = a.x + way[0], a.y + way[1]
    assert "gloam" not in g.__dict__.get("heavy_known", [])
    g.try_move(-way[0], -way[1])
    assert a.hp == a.max_hp and "gloam" in g.heavy_known and "in the dark" in B.says(g, a)


def test_its_marks_wait_and_go_off_under_whoever_stands_there(play):  # noqa: F811
    g, a = room(play)
    rng = random.Random(1)
    for _ in range(6):
        dodge(g, a, rng)
        if len(B.held(g, a)) > 2:
            break
    held = B.held(g, a)
    assert len(held) > 2
    home, g.player.x = (g.player.x, g.player.y), -50          # nobody stands anywhere near it for ten turns
    a.awake, a._staggered = True, 99
    g.fair, g.loses = (lambda *_, **__: True), (lambda *_, **__: False)
    for _ in range(10):
        g._tick()
        B.world(g, a)
    assert set(held) <= {*B.held(g, a), (a.x, a.y)}
    c = held[0]
    (g.player.x, g.player.y), before = c, g.player.hp
    B.world(g, a)
    assert g.marks[c][1] == 1 and c not in B.held(g, a) and g.ahead()[0][c][0] > 0
    g._tick()
    assert c not in g.marks and g.player.hp < before and home


@pytest.mark.parametrize("e", range(6))
def test_what_burns_sparks_or_shines_lights_it(play, e):  # noqa: F811
    g, a = room(play)
    g.level.pools.clear()
    g.system("reactions").props.clear()
    g.marks.clear()
    add(g.marks, (a.x, a.y), e, 1, 1)
    g._tick()
    was = a.hp
    B.world(g, a)
    assert was == a.max_hp and B.lit(g, a) == (e in BRIGHT)
    if e in BRIGHT:
        assert g.takes(a, 4, "blow", GLOW - 1) == 4 and g.takes(a, 4, "blow", GLOW) == 0
        for _ in range(GLOW):
            assert g.takes(a, 4, "blow") == 4
            B.world(g, a)
        assert g.takes(a, 4, "blow") == 0


def test_light_sets_all_that_waits_running_and_leaves_it_open(play):  # noqa: F811
    g, a = room(play, "sentinel")
    rng = random.Random(3)
    for _ in range(12):
        dodge(g, a, rng)
        if len(B.held(g, a)) > 2:
            break
    held = B.held(g, a)
    assert held and a.open == 0
    a.shone = True
    B.world(g, a)
    assert not B.held(g, a) and set(held) <= set(a.wind) and g.fair()
    seen = 0
    for _ in range(9):
        g.player.hp = 30
        g.haven((g.player.x, g.player.y)) and g.wait() or dodge(g, a, rng)
        seen = max(seen, a.open)
    assert seen


def test_nothing_of_the_kind_in_its_room_nor_in_it(play):  # noqa: F811
    for land in range(3):
        g, a = room(play, land=land)
        inside = set(g._room(a.source))
        near = lambda c: any(max(map(abs, g.off(c, t))) <= 3 for t in inside)
        assert not [c for c, e in g.loads.items() if e in BRIGHT and near(c)]
        assert not [c for c, (kind, _) in g.rigs.items() if KIND.get(kind) in BRIGHT and near(c)]
        assert {e for _, e in a.score} <= {WATER, ICE, ACID} and {FIRE, CHARGE, LIGHT} == set(BRIGHT)
        out = B.at(g, a)["out"]
        assert all(g.loads[c] in BRIGHT and g.level.walkable(*c) for c in out)


@pytest.mark.parametrize("kind", KINDS)
def test_whoever_leaves_gets_out_and_the_kind_keeps_its_ways(play, kind):  # noqa: F811
    for n in range(3):
        g, a = room(play, kind, land=n, n=n)
        hps = []
        assert (g.trade(a).name if g.trade(a) else "sentinel") == kind
        for _ in range(2):                         # stands about for two turns, sees what that costs, and goes
            g.wait()
            B.says(g, a), B.shows(g, a)
        for _ in range(40):
            if not a.awake or not g.alive or max(abs(a.x - g.player.x), abs(a.y - g.player.y)) > 9:
                break
            far, me = g._reach((a.x, a.y)), (g.player.x, g.player.y)
            ok = [d for d in CLOCK if g.haven((me[0] + d[0], me[1] + d[1]))] or [(0, 0)]
            d = max(ok, key=lambda d: (far.get((me[0] + d[0], me[1] + d[1]), 0), d))
            g.try_move(*d) if d != (0, 0) else g.wait()
            hps.append(g.player.hp)
        assert g.alive, (n, a.kind, hps)


def test_it_crosses_its_own_marks_and_its_marks_go_when_it_sleeps(play):  # noqa: F811
    g, a = room(play, "sentinel")
    for _ in range(3):
        dodge(g, a, random.Random(2))
    a.awake = False
    B.world(g, a)
    assert not B.held(g, a)


def test_the_same_moves_come_to_the_same_end(play):  # noqa: F811
    def run():
        g, a = room(play, "echo")
        rng = random.Random(7)
        for _ in range(25):
            if g.alive:
                dodge(g, a, rng)
        return g.player.hp, (g.player.x, g.player.y), (a.x, a.y), a.hp, sorted(g.marks.items())
    assert run() == run()


def fight(g, a, turns=40):
    """Beside it, and strike for the price of a small wound. How much it lost, and how often it was struck."""
    struck = 0
    for _ in range(turns):
        me, foe = (g.player.x, g.player.y), (a.x, a.y)
        if a not in g.actors or a.hp < a.max_hp or not g.alive:
            break
        t = g.turn
        if max(map(abs, g.off(me, foe))) == 1 and g.player.hp > 12 and (g.ahead() or [{}])[0].get(me, (0,))[0] < 7:
            struck += 1
            g.try_move(foe[0] - me[0], foe[1] - me[1])
        else:
            far = g._reach(foe)
            ok = [d for d in CLOCK if g.haven(c := (me[0] + d[0], me[1] + d[1])) and c in far and c not in {**g.steps, **g._gates}]
            hot = (g.ahead() + [{}, {}])[1]            # and not onto what would cost too much to strike from
            g.try_move(*min(ok, key=lambda d: (hot.get(c := (me[0] + d[0], me[1] + d[1]), (0,))[0] >= 7, far[c], d))) if ok else g.wait()
        if g.turn == t:
            g.wait()
    return a.max_hp - a.hp, struck


@pytest.mark.parametrize("kind", ("wisp", "revenant", "sentinel"))
@pytest.mark.parametrize("power", (None, "jar", "orrery", "smoulder"))
def test_striking_it_does_nothing_but_a_spark_or_a_circling_light_does(play, kind, power, monkeypatch):  # noqa: F811
    """Three ways, and the third is an injury: hands that smoulder leave fire under what they hit. The crystals are in the bench: look/mech/heavy_gloam_ways.py"""
    g, a = room(play, kind, n=1)
    g.wait()                                       # this game gives you three powers as it begins, and one of them shines
    g.boons.clear()
    from web.relight import BODY
    monkeypatch.setattr(type(BODY), "_harm", lambda *_: None)        # what happens to you in the fight is not to open a way of its own
    if power == "smoulder":
        BODY.of(g)["ill"]["arms"] = dict(what=power, bad=3, lit=0, turn=-1)
    elif power:
        g.boons[power] = 1
    n, struck = fight(g, a)
    assert g.alive and (n > 0 if power else struck > 2 and not n)


def test_marks_that_wait_are_nothing_you_cannot_walk_out_of(play):  # noqa: F811
    """They go off under whoever stands on them, a turn later, and never by themselves: the page must not say that there is no way to walk."""
    from types import SimpleNamespace
    from web.heavy.gloam import HELD, HOLD
    from web.serve import Session
    g, a = room(play)
    me, g.marks = (g.player.x, g.player.y), {}
    for c in g._reach(me):
        if c != me:
            add(g.marks, c, WATER, 1, HOLD)
            g.marks[c] = (g.marks[c][0], HOLD, HELD)
    add(g.marks, me, WATER, 1, HOLD)
    assert not g.fair() and Session.knot(SimpleNamespace(game=g)) == []
