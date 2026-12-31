"""A keeper lets go of its room once every dark room its note links to was won, and a lit room tells who holds the ones it links to."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.heavy import BURDENS
from web.relight import HALL, LAND
from web.toys import TOYS, ways
from web.toys.heavy import burden

RING, SIGNS, HEAVY = (next(t for t in TOYS if t.name == n) for n in ("ring", "signs", "heavy"))


@pytest.fixture
def land(play, monkeypatch):  # noqa: F811
    """A real floor on which nobody comes by, and a web laid on it by hand: `mid` links to `a`, `b` and `c`, and `a` also to `b`."""
    for name in ("hunters", "life"):
        monkeypatch.setattr(next(t for t in TOYS if t.name == name), "turn", lambda g: None)
    s = play()
    g = s.game
    g.actors[:] = [a for a in g.actors if g.holders.get(a.source) is a]
    names = sorted((n for n in g.holders if n in SIGNS.at(g)["doors"]), key=lambda n: (not burden(g.holders[n]), n))
    mid, a, b, c = names[:4]
    RING.at(g)["web"] = {mid: [a, b, c], a: [b, mid], b: [a, mid], c: [mid]}
    for n in names:                            # one web and no other: what the notes themselves link to is not asked here
        g.holders[n].awake = False
    g.fx = []
    return s, g, mid, (a, b, c)


def tell(g, n):
    """Go to its door, and say it."""
    g.player.x, g.player.y = next(c for c in RING.doors(g, n) if g.actor_at(*c) is None)
    g._look()
    RING.do(g, n)


def win(g, *notes):
    for n in notes:
        g.kill(g.holders[n], "test")
    RING.settled(g)


def test_all_of_them_and_not_one_less(land):
    s, g, mid, (a, b, c) = land
    win(g, a, b)
    assert mid not in g.lit and RING.ring(g, mid) == ([a, b], [c], []) and RING.frees(g, c) == [mid]
    was, keeper, have = sum(g.boons.values()), g.holders[mid], g.lamps()[g.land][0]
    g.kill(g.holders[c], "test")
    paid, g.player.hp = sum(g.boons.values()), 7
    RING.settled(g)
    assert mid not in g.lit and [f["what"] for f in g.fx if f["t"] == "ring" and f.get("note") == mid] == ["ready"]      # nothing happens by itself: it is yours to say, or to leave
    tell(g, mid)
    assert mid in g.lit and g.opened_by[mid] == "ring" and keeper not in g.actors
    assert paid > was and sum(g.boons.values()) == paid and g.player.hp == 7      # what c gave, and nothing for the ring
    assert g.lamps()[g.land][0] >= min(have + 2, g.lamps()[g.land][1])
    json.dumps(s.state())


def test_the_page_says_where_and_what_for_and_it_can_be_left(land):
    s, g, mid, near = land
    win(g, *near)
    c = next(c for c in RING.doors(g, mid) if g.actor_at(*c) is None)
    far = g._reach(c)
    g.player.x, g.player.y = min((q for q in far if 3 < far[q] < 9 and g.actor_at(*q) is None), key=lambda q: (far[q], q))
    o, = RING.can(g)
    assert o[1] == "goto" and "Not its power" in o[3] and RING.here(g) is None
    g.player.x, g.player.y = c
    o, = RING.can(g)
    assert o[1:3] == ["use", ["ring", mid]] and "Not its power" in o[3] and mid in g.holders
    before = sum(g.boons.values())
    g._fell(g.holders[mid])                # or win it after all, for what is in it
    assert sum(g.boons.values()) > before and not RING.can(g)


def test_one_with_a_burden_takes_three(land):
    _, g, mid, (a, b, c) = land
    lord = g.holders[mid]
    HEAVY.load(g, lord, next(k for k, q in BURDENS.items() if q.fits(g, lord, set(g._room(mid)))), set(g._room(mid)))
    RING.at(g)["web"][mid] = [a, b]
    win(g, a, b)
    assert RING.ring(g, mid) == ([], [], []) and not RING.can(g)
    lord.burden = ""
    assert RING.alone(g, mid)


def test_one_road_is_not_a_ring(land):
    _, g, mid, (a, b, c) = land
    assert not RING.frees(g, mid)
    win(g, mid)                            # all that c links to
    assert c not in g.lit and RING.ring(g, c) == ([], [], [])


@pytest.mark.parametrize("how", ["ring", "word", "bed"])
def test_a_room_that_was_not_won_never_counts(land, how):
    _, g, mid, (a, b, c) = land
    ways.give_up(g, a, how)
    win(g, b, c)
    assert mid not in g.lit and RING.ring(g, mid)[2] == [a] and not RING.frees(g, b)


@pytest.mark.parametrize("why", ["awake", "robbed"])
def test_only_one_that_slept_through_all_of_it_lets_go(land, why):
    """Else it would come to everybody by itself, and to a thief on top of the power."""
    s, g, mid, (a, b, c) = land
    win(g, a, b)
    assert RING.frees(g, c) == [mid]
    if why == "awake":
        g.holders[mid].awake = True
        RING.settled(g)
        g.holders[mid].awake = False
    else:
        g._hand(mid, (0, 0), 1, g.holders[mid])
    assert RING.stirred(g, mid) == why and not RING.frees(g, c)
    win(g, c)
    tell(g, mid)
    assert mid not in g.lit
    assert next(o for o in RING.show(g, set()) if o["note"] == mid)["stir"] == why
    json.dumps(s.state())


def test_one_talked_round_counts_as_won(land):
    _, g, mid, (a, b, c) = land
    win(g, a, b)
    g.holders[c].allegiance = "companion"
    g._relight(c, (0, 0))
    RING.settled(g)
    tell(g, mid)
    assert mid in g.lit


def test_a_lit_room_tells_of_the_dark_ones_it_links_to(land):
    s, g, mid, (a, b, c) = land
    lord = g.holders[mid]
    HEAVY.load(g, lord, next(k for k, b in BURDENS.items() if b.fits(g, lord, set(g._room(mid)))), set(g._room(mid)))
    g.fx, g.heavy_known = [], []
    room = {tuple(at) for at, _ in SIGNS.at(g)["doors"][mid]}
    assert not SIGNS.at(g)["told"] and burden(lord) and mid not in {o["note"] for o in RING.show(g, set()) or ()}
    win(g, a)
    told = {o["note"]: o for o in RING.show(g, set())}
    assert set(told) == {mid, b} and set(SIGNS.at(g)["told"]) == {mid, b}      # those two, and nobody else
    o = told[mid]
    assert o["hard"] == SIGNS.hard(g, lord) and o["odd"] == burden(lord).rule and o["gives"] and o["frm"] == [a] and lord.burden in g.heavy_known
    news = [f for f in g.fx if f["t"] in ("ring", "signs", "heavy")]
    assert len(news) == 1 and news[0]["what"] == "news" and room & g.system("knowledge").seen[g.floor]      # one line for all of them, and the way in is on the map
    assert all(g._title(n) in news[0]["say"] for n in (mid, b))
    g.fx = []
    RING.settled(g)
    assert not g.fx


def test_no_house_holds_a_room_against_you_that_was_given_up(play):  # noqa: F811
    s = play()
    g = s.game
    hunters = next(t for t in TOYS if t.name == "hunters")
    n = next(n for n in sorted(g.holders) if ways.ajar(g, n) and hunters.house(g.holders[n]))
    hunters.turn(g)
    was = dict(hunters.mind(g)["hurts"])
    ways.give_up(g, n, "ring")
    hunters.turn(g)
    assert dict(hunters.mind(g)["hurts"]) == was and n not in hunters.at(g)["held"]


def test_it_speaks_of_other_lands_and_you_remember_it_there(land):
    _, g, mid, near = land
    g.last_region = None                       # this small world has only two, and the last has a rule of its own
    far = next(r for i, r in sorted(g.lands.items()) if i != g.land and not r["still"])
    note = next(m for m in far["notes"] if m not in g.hearts)
    for n in (mid, near[0]):
        g.m["graph"]["nodes"][n] = dict(g.m["graph"]["nodes"][n], neighbors=[*near, note])
    g.known.discard(far["id"])
    win(g, *near[:2])
    assert not g.__dict__.get("ring_heard")      # a room that was won says nothing of that
    win(g, near[2])
    tell(g, mid)
    RING.settled(g)
    assert g.ring_heard == {note: mid} and far["id"] in g.known
    g._go(LAND + HALL)
    assert far["id"] in g.ways.values()
    g._go(LAND + far["id"])
    assert note in g.holders
    RING.settled(g)
    assert note in RING.at(g)["heard"] and note not in g.ring_heard


def test_no_heart_is_in_any_ring_and_the_roads_run_both_ways(play):  # noqa: F811
    g = play().game
    web = RING.at(g)["web"]
    assert web and not set(web) & set(g.hearts) and set(web) == set(g.region_rooms[g.land])
    assert all(n in web[m] and m != n for n in web for m in web[n])


def test_any_notes_will_do(play):  # noqa: F811
    g = play().game
    for n in g.m["graph"]["nodes"].values():
        n["neighbors"] = []
    RING.place(g, {n: set(g._room(n)) for n in g.holders})
    n = sorted(g.holders)[0]
    win(g, n)
    assert g.relit == 1 and not [o for o in RING.show(g, set()) or () if o["frees"] or o["won"]]
