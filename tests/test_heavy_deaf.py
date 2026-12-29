"""Listening: it goes for the nearest thing that moved or made a noise, and while that is you nothing hurts it."""
import importlib.util
import json
import random

import pytest

from tests.test_relight import play  # noqa: F401
from web.heavy import BURDENS
from web.heavy.deaf import HEARS, QUIET
from web.relight import LAND, Relit, gap
from web.toys import TOYS

DEAF, HEAVY, BREWS = BURDENS["deaf"], next(t for t in TOYS if t.name == "heavy"), next(t for t in TOYS if t.name == "brews")


def meet(play, far=1):  # noqa: F811
    """A Listening one, awake, alone with you in its world, and you so far from it."""
    g = play().game
    a = min(g.holders.items())[1]
    if getattr(a, "burden", ""):
        a.name = a.name.replace(BURDENS[a.burden].word + " ", "", 1)
    HEAVY.load(g, a, "deaf", set(g._room(a.source)))
    g.actors[:] = [o for o in g.actors if o.allegiance == "monster"]      # asleep in their rooms
    g.level.toys["life"]["folk"] = []
    spot = sorted(c for c, d in g._reach((a.x, a.y)).items() if d == far and gap(c, (a.x, a.y)) == far and c not in g.steps and c not in g._gates)[0]
    g.player.x, g.player.y = spot
    g._rouse(a)
    a._staggered = 1                                # one turn to look at it, before it marks anything
    g.wait(False)
    g.marks.clear()
    return g, a


def test_waking_it_is_a_noise_of_yours_and_nothing_hurts_it_then(play):  # noqa: F811
    g, a = meet(play)
    assert DEAF.on_you(a) and a.ear[0] == (g.player.x, g.player.y)
    assert g.takes(a, 9, "blow") == g.takes(a, 9, "blast") == 0
    way, hp = (a.x - g.player.x, a.y - g.player.y), a.hp
    assert g.heft(*way) is None
    g.try_move(*way)
    assert a.hp == hp and "deaf" in g.heavy_known


def test_just_woken_it_does_not_say_that_it_goes_home(play):  # noqa: F811
    g, a = meet(play)
    a.up, a.ear = False, None                       # as it is between waking and its first turn
    assert "just woken" in DEAF.says(g, a) and "goes home" not in DEAF.says(g, a)
    g.wait(False)
    assert "just woken" not in DEAF.says(g, a)


def test_what_burns_on_the_floor_is_no_way_round(play):  # noqa: F811
    g, a = meet(play)
    hp, a.hp, a._staggered = a.hp, a.hp - 4, 2
    g.wait(False)
    assert a.hp == hp and DEAF.on_you(a)
    a.ear, a.hp, a._staggered = [(a.x, a.y), "the hen", False], hp - 4, 2
    g.wait(False)
    assert a.hp == hp - 4


def test_something_nearer_and_your_hand_counts_until_you_use_it(play):  # noqa: F811
    g, a = meet(play)
    DEAF._stand, was = staticmethod(lambda g, a, n=[0]: n.__setitem__(0, n[0] + 1) or {"hen": ((a.x, a.y - 2 - n[0] % 2), "the hen")}), DEAF._stand
    try:
        a._staggered = 3
        g.wait(False)
        assert not DEAF.on_you(a) and a.ear[1] == "the hen" and g.prey(a) == a.ear[0]
        hp, feels, way = a.hp, g.feels(a, g.might(), "blow"), (a.x - g.player.x, a.y - g.player.y)
        assert (feels == g.might()) or g.trade(a)
        g.try_move(*way)
        assert a.hp == hp - feels and DEAF.on_you(a)      # you beside it are nearer than a hen
    finally:
        del DEAF._stand
        assert DEAF._stand is was


@pytest.mark.parametrize("d,you", [(1, True), (2, False), (HEARS, False), (HEARS + 1, True)])
def test_the_nearest_counts_you_before_anybody_as_near(play, d, you):  # noqa: F811
    g, a = meet(play)
    o = DEAF._nearest(g, a, [((a.x + d, a.y), "the dog", False), ((a.x + 2, a.y) if d != 1 else (g.player.x, g.player.y), "you", True)][: 2 if d == 1 else 1])
    assert (o is None or not o[1]) == you


def test_a_double_draws_it_and_what_the_page_says_is_so(play):  # noqa: F811
    g, a = meet(play)
    g.system("salvage").inventory(g).add({"scrap": 6})
    spots = [c for c in BREWS.tiles(g, "double") if gap(c, (g.player.x, g.player.y)) > 1 and BREWS.would(g, "double", c)]
    BREWS.do(g, ["double", *spots[0]])
    assert a.ear == [spots[0], "the paper double", False] and "the paper double" in DEAF.says(g, a)
    assert g.takes(a, 4, "blast") == (g.trade(a).takes(g, a, 4, "blast", 0) if g.trade(a) else 4)


def test_silence_sends_it_home_but_not_from_you(play):  # noqa: F811
    g, a = meet(play)
    a.ear = [(a.x, a.y), "the hen", False]
    for _ in range(QUIET):
        a._staggered = 2
        g.wait(False)
    assert a.ear is None and not DEAF.on_you(a) and "goes home" in DEAF.says(g, a)
    a.awake, a.up = True, False
    for _ in range(QUIET + 2):
        a._staggered = 2
        g.wait(False)
    assert DEAF.on_you(a)


def test_out_of_its_hearing_it_gives_up(play):  # noqa: F811
    g, a = meet(play)
    far = [c for c, d in g._reach((a.x, a.y)).items() if gap(c, (a.x, a.y)) == HEARS + 2 and c not in g.steps and c not in g._gates]
    g.player.x, g.player.y = sorted(far)[0]
    for _ in range(QUIET + 1):
        a._staggered = 2
        g.wait(False)
    assert a.ear is None and "goes home" in DEAF.says(g, a)


def test_asking_changes_nothing(play):  # noqa: F811
    g, a = meet(play)
    was = json.dumps([a.ear, a.quiet, a.turned, a.braced, a.hp, len(g.fx)], default=str)
    for wait in (0, 1):
        g.takes(a, 5, "blow", wait), DEAF.says(g, a), json.dumps(DEAF.shows(g, a)), DEAF.outside(g, a), DEAF.aims(g, a)
    assert was == json.dumps([a.ear, a.quiet, a.turned, a.braced, a.hp, len(g.fx)], default=str)


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "scribe"])
def test_it_sits_on_top_of_what_the_kind_is_known_for(play, monkeypatch, kind):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, ""))
    felt = []
    monkeypatch.setattr(type(DEAF), "hurt", lambda self, g, a, n, how: felt.append(self.on_you(a)))
    g, a = meet(play, far=2)
    rng = random.Random(3)
    for _ in range(40):
        if not g.alive or a not in g.actors:
            break
        safe = [d for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if d == (0, 0) or g.haven((g.player.x + d[0], g.player.y + d[1]))]
        d = rng.choice(safe)
        g.try_move(*d) if d != (0, 0) else g.wait(False)
        json.dumps(HEAVY.show(g, set(g._eyes)))
    assert DEAF.fits(g, a, set()) == (kind != "scribe")
    assert not any(felt) and g.trade(a).name == kind


def test_felled_and_not_done_it_can_be_ended(play, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("revenant", ""))
    g, a = meet(play)
    a.ear = [(a.x, a.y), "the hen", False]
    g._ping(a, 99)
    assert a.down and a in g.actors
    assert not DEAF.on_you(a) and g.takes(a, 3, "blast") >= a.hp
    g.wait(False)
    g.wait(False)
    assert a.ear is None and g.takes(a, 3, "blast") >= a.hp


def test_you_can_always_leave_and_the_same_moves_end_the_same(play):  # noqa: F811
    ends = []
    for _ in range(2):
        g, a = meet(play, far=2)
        log = []
        for _ in range(60):
            if not a.awake or not g.alive:
                break
            assert g.fair() or g.knotted()
            far, me = g._reach((a.x, a.y)), (g.player.x, g.player.y)
            ways = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (c := (me[0] + d[0], me[1] + d[1])) not in g.steps and c not in g._gates and g.haven(c)]
            g.try_move(*max(ways, key=lambda d: (far.get((me[0] + d[0], me[1] + d[1]), 0), d))) if ways else g.wait(False)
            log.append((g.player.x, g.player.y, g.player.hp, a.x, a.y, a.hp, str(a.ear)))
        assert g.alive and g.player.hp > 0
        ends.append(log)
    assert ends[0] == ends[1]


def test_plain_does_not_get_through_and_two_ways_do():
    """The bench itself, on a few of its rooms."""
    from pathlib import Path
    look = Path(__file__).resolve().parents[2] / "look/mech"
    if not (look / "heavy_deaf_ways.py").exists():
        pytest.skip("the studio folder is not here")
    spec = importlib.util.spec_from_file_location("heavy_bench", look / "heavy_bench.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    ways = bench.load("ways", look / "heavy_deaf_ways.py").WAYS
    won = {h: sum(bench.fight(n, "deaf", h, ways, 60)[0] for n in (0, 1, 4)) for h in ("plain", "double", "friend")}
    assert won["plain"] == 0 and won["double"] >= 2 and won["friend"] >= 2
