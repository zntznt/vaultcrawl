"""The power of a dark room can be lifted from under its sleeper: once, by whoever is quiet, and it lights nothing."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.relight import CLOCK, Relit, gap, tag
from web.toys import TOYS
from web.toys.hunters import STAND
from web.toys.senses import RUN, spot, wits
from web.toys.way_gift import LEAD

GIFT = next(t for t in TOYS if t.name == "way_gift")


@pytest.fixture
def room(play, monkeypatch):  # noqa: F811
    """The game, a room with something to lift, and who sleeps there. Everybody is of this kind."""
    def start(kind="golem", burden=""):
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, ""))
        s = play()
        g = s.game
        note = next(n for n, q in sorted(GIFT.stands(g).items()) if q["quiet"] and not getattr(g.holders[n], "burden", "") and g.subject(n) not in ("groceries", "bench"))
        a = g.holders[note]
        a.burden = burden
        a.guarded = True
        g.fx = []
        beside(g, note)
        return s, g, note, a
    return start


def beside(g, note):
    """Stand next to it, where nobody notices."""
    at = GIFT.stands(g)[note]["at"]
    calm = GIFT.zone(g, g.holders[note], (1,))[0]
    g.player.x, g.player.y = next(c for i, j in (*CLOCK, (0, 0)) for c in [(at[0] + i, at[1] + j)] if g.level.walkable(*c) and c not in calm and g._sees(c, at) and g.actor_at(*c) is None)
    g.run = 0
    g._look()


def lift(s, note):
    s.act("use", ["way_gift", note])


def test_every_dark_room_has_its_thing_on_its_own_floor(play):  # noqa: F811
    g = play().game
    rooms = [n for n, a in g.holders.items() if not a.is_boss]
    assert rooms and set(GIFT.stands(g)) == set(rooms)
    for n, q in GIFT.stands(g).items():
        assert q["at"] in g._room(n) and g.level.walkable(*q["at"]) and q["at"] not in g.steps and q["at"] not in {spot(a) for a in g.actors}


@pytest.mark.parametrize("kind", ["golem", "echo", "beast", "wisp"])
def test_the_thread_is_where_it_wakes(room, kind):
    """What the page draws beforehand is what happens, square for square, for a single step and for a run."""
    _, g, note, a = room(kind)
    bed, seen = spot(a), {True: 0, False: 0}
    for n in [n for n in g.holders if n != note]:  # or their rooms would light
        del g.holders[n]
    for run in (0, RUN - 1):
        z = GIFT.zone(g, a, (run + 1,))[0]
        for i in range(-5, 6):
            for j in range(-5, 6):
                c = (bed[0] + i, bed[1] + j)
                way = next((w for w in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(c[0] - w[0], c[1] - w[1]) and (c[0] - w[0], c[1] - w[1]) != bed), None)
                if c == bed or not way or not g.level.walkable(*c) or {c, (c[0] - way[0], c[1] - way[1])} & (g.steps.keys() | g._gates.keys()) or c in g.level.ice:
                    continue
                g.actors[:] = [a]
                a.x, a.y, a.awake, a.wind, a.open, a.hp = *bed, False, None, 0, a.max_hp
                a.__dict__.pop("wits", None)
                g.marks, g.player.hp, g.alive = {}, 30, True
                g.player.x, g.player.y, g.run = c[0] - way[0], c[1] - way[1], run
                g.trail.clear()
                g.fx = []
                g.try_move(*way)
                if (g.player.x, g.player.y) != c:
                    continue
                assert a.awake == (c in z), (kind, run, c, bed, a.__dict__.get('wits'), g.fx[-4:])
                seen[a.awake] += 1
    assert seen[True] > 8 and seen[False] > 8


def test_lifted_it_is_yours_and_the_room_stays_dark(room):
    s, g, note, a = room()
    g.player.hp = 7
    lamps = g.lamps()[g.land]
    assert any(o[1] == "use" and o[2] == ["way_gift", note] and "No light" in o[3] and str(LEAD) in o[3] for o in s.state()["can"])
    lift(s, note)
    assert sum(g.boons.values()) == 1 and note not in g.lit and g.lamps()[g.land] == lamps and g.relit == 0 and g.player.hp == 7
    assert not a.awake and not GIFT.full(g, note)
    lift(s, note)
    assert sum(g.boons.values()) == 1
    json.dumps(s.state())


def test_felled_later_it_gives_everything_but_that(room):
    s, g, note, a = room()
    g.player.hp = 7
    lift(s, note)
    had = g.lamps()[g.land][0]
    g._fell(a)
    assert note in g.lit and g.lamps()[g.land][0] == had + 1 and g.player.hp > 7 and sum(g.boons.values()) == 1


def test_of_two_one_is_left_for_whoever_beats_it(room):
    s, g, note, a = room(burden="mirror")
    lift(s, note)
    assert sum(g.boons.values()) == 1
    lift(s, note)
    assert sum(g.boons.values()) == 1
    g._fell(a)
    assert sum(g.boons.values()) == 2


def test_its_keeper_wakes_and_knows_only_where_it_stood(room, monkeypatch):
    s, g, note, a = room()
    at = GIFT.stands(g)[note]["at"]
    lift(s, note)
    monkeypatch.setattr(type(g.sense), "senses", lambda *_, **__: "")
    for n in range(LEAD, 0, -1):
        assert not a.awake and next(o for o in s.state()["toys"]["way_gift"]["list"] if o["note"] == note)["due"] == n
        g.wait()
    assert a.awake and wits(a)["pin"] == at and wits(a)["how"] == "gift" and g.prey(a) == at
    says = g.sense.says(g, a)
    assert says["mood"] == "looking" and "power is gone" in says["now"]


def test_not_while_it_has_you_but_while_it_looks_elsewhere(room, monkeypatch):
    s, g, note, a = room()
    a.awake = True
    a.wits = dict(wits(a), pin=None, lost=False)
    assert not GIFT.offers(g)
    lift(s, note)
    assert not g.boons
    a.wits = dict(wits(a), pin=(1, 1))
    assert GIFT.offers(g)
    lift(s, note)
    assert sum(g.boons.values()) == 1


def test_the_page_is_told_where_it_stands(room):
    s, g, note, a = room()
    p = next(p for p in s.realm()["places"] if p["id"] == note)
    assert tuple(p["stand"]) == GIFT.stands(g)[note]["at"]
    g.system("knowledge").seen[g.floor] = {(x, y) for x in range(g.level.w) for y in range(g.level.h)}
    d = s.state()["toys"]["way_gift"]
    assert d["near"]["note"] == note and next(o for o in d["list"] if o["note"] == note)["id"] == tag(a)
    assert all(gap(c, spot(a)) <= 4 for c in d["near"]["now"])


def test_no_friend_is_robbed_for_nothing(room):
    """Else you would have its power, and then its room for the asking."""
    s, g, note, a = room()
    hunters = next(t for t in TOYS if t.name == "hunters")
    house = hunters.house(a)
    assert house and "house" not in GIFT.words(g, note)
    hunters.mind(g)["hurts"][house] = -STAND
    assert hunters.spares(g, a) and "no longer stands with you" in GIFT.words(g, note)
    lift(s, note)
    assert hunters.mind(g)["hurts"][house] == 1 - STAND and not hunters.spares(g, a)
    for _ in range(LEAD + 1):
        a.awake or s.act("wait", None)
    assert a.awake


def test_whoever_owes_you_nothing_only_comes_after_you(room):
    s, g, note, a = room()
    hunters = next(t for t in TOYS if t.name == "hunters")
    hunters.mind(g)["hurts"][hunters.house(a)] = 0
    lift(s, note)
    assert hunters.mind(g)["hurts"][hunters.house(a)] == 0
