"""Rooted: on its own ground its wounds close every turn, it does not walk off it, and out there it is like any other."""
import json
import random

import pytest

from tests.test_relight import play, reader  # noqa: F401
from web.figures import CLOCK
from web.heavy import BURDENS
from web.relight import LAND
from web.toys import TOYS
from web.toys.heavy import Heavy

ROOT, HEAVY, BEINGS = BURDENS["root"], next(t for t in TOYS if t.name == "heavy"), next(t for t in TOYS if t.name == "beings")


def rooted(s, kind=None, monkeypatch=None):
    """(game, a rooted keeper alone in a world where it fits, its ground)"""
    g = s.game
    if kind:
        monkeypatch.setattr(type(g), "creature_look", lambda self, b: (kind, ""))
    for r in [r["id"] for r in g.m["regions"] if not r["still"]]:
        g._go(LAND + r)
        for n in sorted(g.holders):
            a = g.holders[n]
            if a.is_boss or not ROOT.fits(g, a, set()):
                continue
            g.actors[:] = [a]
            a.__dict__.pop("burden", None)
            HEAVY.load(g, a, "root", set(g._room(n)))
            a.guarded = True
            return g, a, ROOT.ground(g, a)
    pytest.fail("it fits nowhere")


def edge(g, a, ground, deep=1):
    """(a square inside, the way out of it) with that many free squares beyond, two behind it, and nothing lying about."""
    clear = lambda c: g.level.walkable(*c) and c not in g.steps and c not in g._gates and c not in g.loads and c not in g.rigs
    for c in sorted(ground):
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            at = lambda k: (c[0] + i * k, c[1] + j * k)
            if all(at(k) not in ground and clear(at(k)) for k in range(1, deep + 1)) and all(at(-k) in ground and clear(at(-k)) for k in (1, 2)) and ground[at(-1)] < ground[c]:
                return c, (i, j)
    pytest.fail("no such edge")


def stand(g, a, at, me):
    (a.x, a.y), (g.player.x, g.player.y), a.awake, a.wind, a.open = at, me, True, None, 0
    g.level.pools, g.level.ice = set(), {}
    g._arrive()


def test_on_its_ground_nothing_stays_and_nothing_fells_it(play):  # noqa: F811
    g, a, ground = rooted(play())
    c, (i, j) = edge(g, a, ground)
    stand(g, a, (c[0] - i, c[1] - j), (c[0] - 2 * i, c[1] - 2 * j))
    a.open = 3
    told = g.feels(a, g.might(), "blow")
    g.fx = []
    g.try_move(i, j)
    assert told == g.might() and a.hp == a.max_hp and next(f for f in g.fx if f["t"] == "heavy" and f["what"] == "mend")["n"] >= told
    assert "root" in g.heavy_known                 # and now you have seen it
    assert g.takes(a, 999) == a.hp - 1
    g._ping(a, 999)
    assert a.hp == 1 and a in g.actors
    g.wait()
    assert a.hp == a.max_hp


def test_off_its_ground_a_wound_stays_until_it_is_back(play):  # noqa: F811
    g, a, ground = rooted(play())
    c, (i, j) = edge(g, a, ground, 2)
    out = c[0] + 2 * i, c[1] + 2 * j
    stand(g, a, out, (out[0] - 5 * i, out[1] - 5 * j))
    g._ping(a, 5)
    ROOT.world(g, a)
    assert a.hp == a.max_hp - 5 and g.takes(a, 999) == 999 and "off its ground, by" in ROOT.says(g, a)
    for _ in range(6):
        g.wait()
        if ROOT.held(g, a):
            break
        assert a.hp == a.max_hp - 5
    assert ROOT.held(g, a) and a.hp == a.max_hp     # it went straight back
    a.x, a.y = out
    g._ping(a, 999)
    assert a not in g.actors


def test_a_shove_over_the_edge_is_promised_as_what_it_does(play):  # noqa: F811
    g, a, ground = rooted(play())
    c, (i, j) = edge(g, a, ground)
    stand(g, a, c, (c[0] - i, c[1] - j))
    with g.as_if([(a, (c[0] + i, c[1] + j))]):
        assert g.takes(a, 999) == 999
    assert g.takes(a, 999) == a.hp - 1 and g.heft(i, j)["kind"] == "along"


def test_it_does_not_walk_off_its_ground(play, monkeypatch):  # noqa: F811
    g, a, ground = rooted(play())
    c, (i, j) = edge(g, a, ground, 3)
    monkeypatch.setattr(type(g), "_lay", lambda *_: False)          # else it stands there and strikes over the edge
    monkeypatch.setattr(type(g), "_inked", lambda *_: None)
    stand(g, a, a.bed, (c[0] + 3 * i, c[1] + 3 * j))
    for _ in range(25):
        a.awake, a.open = True, 0
        g.wait()
        assert ROOT.held(g, a)


def test_whoever_stands_in_its_way_back_has_to_be_got_past(play):  # noqa: F811
    g, a, ground = rooted(play())
    free = lambda c: g.level.walkable(*c) and c not in g.steps
    far = ROOT.foot(g, a.bed)
    for c in sorted(far):                          # a square outside with one way back only
        back = [n for k, m in ((1, 0), (-1, 0), (0, 1), (0, -1)) if free(n := (c[0] + k, c[1] + m))]
        if far[c] == max(ground.values()) + 1 and len(back) == 1:
            break
    else:
        pytest.skip("no such square in this world")
    stand(g, a, c, back[0])
    g.wait()
    assert (a.x, a.y) == c


def test_ways_to_get_it_out(play):  # noqa: F811
    g, a, ground = rooted(play())
    c, (i, j) = edge(g, a, ground, 3)
    at = lambda k: (c[0] + i * k, c[1] + j * k)
    stand(g, a, c, at(-1))                         # by hand
    a.open = 3
    g.shove(i, j)
    assert not ROOT.held(g, a)
    stand(g, a, c, at(-1))                         # with a run behind the blow
    a.open, g.run, g.stepped = 9, 3, True
    g.try_move(i, j)
    assert not ROOT.held(g, a) and a.hp < a.max_hp
    a.hp = a.max_hp
    stand(g, a, at(-1), at(3))                     # by changing places
    g.sparks = 1
    assert g.art("Phase", (-i, -j)) and (g.player.x, g.player.y) == at(-1)
    stand(g, a, c, at(1))                          # by stepping back and pulling
    a.open, a.dug = 5, 0
    if g.heft(i, j):
        g.shove(i, j)
        assert not ROOT.held(g, a)
    stand(g, a, c, at(-2))                         # by the horn, that has it go the way you go
    g.system("effects").collected["echo"] = "x"
    a.open = 9
    BEINGS.do(g, "echo")
    g.try_move(i, j)
    assert not ROOT.held(g, a)


def test_through_a_door_to_another_world_it_has_no_ground(play):  # noqa: F811
    g, a, ground = rooted(play())
    a.abroad = True
    assert not ROOT.ground(g, a) and g.takes(a, 999) == 999 and ROOT.shows(g, a) == {} and "another world" in ROOT.says(g, a)
    a.hp -= 5
    ROOT.world(g, a)
    assert a.hp == a.max_hp - 5 and not ROOT.leads(g, a)


def test_no_kindness_holds_there_and_a_friend_has_no_roots(play):  # noqa: F811
    g, a, ground = rooted(play())
    a.temper, a.won = "shy", 1
    ROOT.world(g, a)
    assert a.won == 0 and not a.temper             # and so the page does not offer it either
    a.x, a.y = next(c for c in sorted(ROOT.foot(g, a.bed)) if c not in ground)
    ROOT.world(g, a)
    assert a.temper == "shy"
    a.x, a.y = a.bed
    ROOT.world(g, a)
    ROOT.world(g, a)
    assert a.heart == "shy" and not a.temper
    a.allegiance = "companion"
    assert a not in Heavy().those(g) and not HEAVY.leads(g, a)


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "scribe"])
def test_on_top_of_what_the_kind_is_known_for(play, monkeypatch, kind):  # noqa: F811
    g, a, ground = rooted(play(), kind, monkeypatch)
    c, (i, j) = edge(g, a, ground, 3)
    stand(g, a, (c[0] - i, c[1] - j), (c[0] - 2 * i, c[1] - 2 * j))
    for _ in range(40):                            # whatever happens to it there, it does not fall
        a.x, a.y = min(ground, key=lambda n: (ground[n] != 3, n))
        g._ping(a, 999)
        assert a in g.actors and a.hp >= 1 and not getattr(a, "down", 0)
        g.wait()
        assert not ROOT.held(g, a) or a.hp == a.max_hp
        g.player.hp = g.player.max_hp
    a.x, a.y = c[0] + 3 * i, c[1] + 3 * j
    for _ in range(60):                            # and out there it does
        if a not in g.actors:
            break
        a.open = 3                                 # a Scribe is shut to all but its own words until they open it
        g._ping(a, 999)
        g.player.hp = g.player.max_hp
        if a in g.actors:
            (a.x, a.y), a._staggered = (c[0] + 3 * i, c[1] + 3 * j), 1
            g.wait()
    assert a not in g.actors


def test_you_can_always_leave_and_the_same_moves_end_the_same(play):  # noqa: F811
    ends = []
    for _ in range(2):
        s = play()
        g, a, ground = rooted(s)
        c, (i, j) = edge(g, a, ground, 3)
        stand(g, a, c, (c[0] - 2 * i, c[1] - 2 * j))
        rng, hp = random.Random(5), g.player.hp
        for _ in range(60):
            reader(s, rng)
            assert g.alive and (g.fair() or g.outs(most=1))
        assert g.player.hp >= hp - 1
        json.dumps(HEAVY.show(g, set(g._eyes)))
        ends.append([(g.player.x, g.player.y, g.player.hp), (a.x, a.y, a.hp), sorted(g.marks.items())])
    assert ends[0] == ends[1]


def test_dragging_it_further_than_ever_counts_as_getting_somewhere(play):  # noqa: F811
    from types import SimpleNamespace
    b = BURDENS["root"]
    a = SimpleNamespace(x=0, y=0, awake=True, post=None)
    b_ground, type(b).ground = type(b).ground, lambda self, g, a: {(n, 0): n for n in range(11)}
    try:
        got = []
        for x in (3, 2, 3, 6, 6, 10):
            a.x = x
            got.append(b.gains(None, a))
        assert got == [True, False, False, True, False, True]
    finally:
        type(b).ground = b_ground
