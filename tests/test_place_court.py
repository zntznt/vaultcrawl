"""The shared court: a note linked into two worlds is one room that lies in both."""
import copy
import json
import pathlib

import pytest

from tests.test_relight import play  # noqa: F401
from web.ground import lay
from web.marks import ACID, FIRE, ICE, LIGHT, WATER, Law, add, forecast, step
from web.places import PLACES
from web.relight import LAND
from web.toys import TOYS
from web.worlds import plan

COURT = next(t for t in TOYS if t.name == "court")
EXAMPLES = pathlib.Path(__file__).parent.parent / "examples"
BAKED = ["world", "world_v2", "world_mega"]


def flood(level, start):
    seen, q = {start}, [start]
    for x, y in q:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            to = level.steps.get(n, n)
            for c in (n, to):
                if c not in seen and 0 <= c[0] < level.w and 0 <= c[1] < level.h and level.tiles[c[1]][c[0]] != "#":
                    seen.add(c)
                    q.append(c)
    return seen


@pytest.fixture(params=BAKED)
def both(play, request):  # noqa: F811
    """(game, note, its world, the other) for every court of a small vault, seen from each side."""
    def each():
        m = play(request.param, hall=True).game
        for land in sorted(m.lands):
            for n, c in sorted(m.lands[land].get("court", {}).items()):
                yield play(request.param, hall=True).game, n, land, c["to"]
    return each


@pytest.mark.parametrize("name", BAKED)
def test_the_same_room_lies_in_both_worlds_and_all_of_it_can_be_reached(name):
    m = plan(json.loads((EXAMPLES / f"{name}.json").read_text()))
    nodes, worlds, seen = m["graph"]["nodes"], {r["id"]: r for r in m["regions"]}, {}
    for r in m["regions"]:
        level, rooms, exits = lay(r, nodes, m["seed"])
        assert [level.tiles, exits] == [(again := lay(copy.deepcopy(r), nodes, m["seed"]))[0].tiles, again[2]]
        at = flood(level, exits[0])
        assert {*exits} <= at and all(any(c in at for c in c_.footprint) for c_ in rooms)
        for n, c in r.get("court", {}).items():
            assert c["to"] in r["to"] and r["id"] in worlds[c["to"]]["to"] and n in (*r["notes"], *worlds[c["to"]]["notes"])
            cells, (x, y) = next(q for q in rooms if q.id == n).footprint, level.courts[n]
            door = exits[r["to"].index(c["to"]) + 1]
            assert door in cells and cells <= at
            seen.setdefault(n, []).append(({(a - x, b - y) for a, b in cells}, (door[0] - x, door[1] - y),
                                           {(a - x, b - y): level.halves.get((a, b), r["biome"]) for a, b in cells}))
    assert seen and all(len(v) == 2 and v[0] == v[1] and len(v[0][0]) >= 60 for v in seen.values())
    assert all(min(k := [*v[0][2].values()].count(b), 99) >= 25 for v in seen.values() for b in {*v[0][2].values()})


def test_a_habit_goes_by_the_half_it_starts_from():
    cold, hot = Law(cold=1), Law(fire=1)
    law = cold._replace(half={(x, y): hot for x in range(5, 10) for y in range(5)})
    marks = {}
    add(marks, (3, 1), FIRE, 3, 1)                 # on the cold half fire reaches one tile
    add(marks, (1, 1), ACID, 3, 3)
    add(marks, (6, 1), FIRE, 3, 1)                 # on the hot one two, and across the seam
    add(marks, (4, 1), ACID, 3, 3)
    gone = step(marks, set(), law)[2]
    assert gone[4, 1][0] and (1, 1) not in gone
    for at, late in (((2, 2), 3), ((7, 2), 2)):    # a mixed mark waits two turns on the cold half, and one on the other
        marks = {}
        add(marks, at, ICE, 3, 1)
        add(marks, at, WATER, 3, 1)
        assert next(i for i, g in enumerate(forecast(marks, set(), law), 1) if at in g) == late
    assert step({(7, 2): ((1, 0, 1, 1, 0, 0), 1, 9)}, set(), Law(half={(7, 2): Law(kinds=1)}))[2][7, 2][0] == 12
    assert LIGHT


def test_its_floor_its_machines_and_its_law_are_half_and_half(both):
    for g, n, land, other in both():
        g._go(LAND + land)
        here, there = g.lands[land]["biome"], g.lands[other]["biome"]
        cells = set(g._room(n))
        assert {g.country(c) for c in cells} == {here, there}
        for c, (kind, _) in g.rigs.items():
            if c in cells:
                assert kind in PLACES[g.country(c)][1:]
        g._go(LAND + "hall")


def door(g, land, n):
    """Stand beside the door of this court, and which way it is."""
    at = next(c for c, to in g._gates.items() if to == LAND + g.lands[land]["court"][n]["to"])
    side = next((i, 0) for i in (-1, 1) if g.level.walkable(at[0] + i, at[1]) and g.actor_at(at[0] + i, at[1]) is None)
    g.player.x, g.player.y = at[0] + side[0], at[1]
    return at, (-side[0], 0)


def rel(g, n, c):
    o = g.level.courts[n]
    return c[0] - o[0], c[1] - o[1]


def test_through_the_door_you_are_in_the_same_room(both):
    met = 0
    for g, n, land, other in both():
        g._go(LAND + land)
        a = g.holders.get(n)
        lies = lambda: ({rel(g, n, c): e for c, e in g.level.bodies.items() if c in set(g._room(n))}, {rel(g, n, c): r[0] for c, r in g.rigs.items() if c in set(g._room(n))})
        at, way = door(g, land, n)
        was, spot = lies(), rel(g, n, at)
        g.try_move(*way)
        assert g.land == other and rel(g, n, (g.player.x, g.player.y)) == spot
        if g.lands[other]["still"] or a is None:
            continue
        met += 1
        assert lies() == was
        assert g.holders[n] is a and a in g.actors and (a.x, a.y) in g._room(n) and n not in g.lit
        assert not any(o is a for o in g._realms[LAND + land]["actors"])
        # it falls here: the room is lit here, and there
        for _ in range(9):                         # some get up again
            if a in g.actors and n not in g.lit:
                g._ping(a, 999)
                g.wait()
        assert n in g.lit and set(g._room(n)) <= g._town_tiles and n not in g.holders
        at, way = door(g, other, n)
        g.try_move(*way)
        assert g.land == land and set(g._room(n)) <= g._town_tiles and n not in g.holders
    assert met


def test_who_is_in_the_room_stays_beside_you_and_its_marks_go_off_where_they_said(both):
    met = 0
    for g, n, land, other in both():
        g._go(LAND + land)
        a = g.holders.get(n)
        if a is None or g.lands[other]["still"]:
            continue
        at, way = door(g, land, n)
        a.x, a.y = next((at[0] - way[0] * -k, at[1]) for k in (2, 3) if g.level.walkable(at[0] + way[0] * k, at[1]))
        g._rouse(a)
        far = next(c for c in sorted(g._room(n)) if max(abs(c[0] - at[0]), abs(c[1] - at[1])) == 3 and g.level.walkable(*c) and g.actor_at(*c) is None)
        g.marks, g.signed = {}, {}
        add(g.marks, far, FIRE, 5, 6)
        g.player.x, g.player.y = at
        stood, said = rel(g, n, (a.x, a.y)), [{rel(g, n, c): v[0] for c, v in o.items()} for o in g.ahead()]
        g._go(LAND + other)
        met += 1
        assert a.awake and rel(g, n, (a.x, a.y)) == stood and not getattr(a, "abroad", False)
        assert [{rel(g, n, c): v[0] for c, v in o.items()} for o in g.ahead()] == said and g.fair()
    assert met


def test_who_is_not_in_the_room_is_shut_out_and_comes_by_the_door(both):
    met = 0
    for g, n, land, other in both():
        g._go(LAND + land)
        o = next((a for m, a in sorted(g.holders.items()) if m != n), None)
        if o is None or g.lands[other]["still"]:
            continue
        at, way = door(g, land, n)
        g.player.x, g.player.y = at
        o.x, o.y = next(c for c in sorted(flood(g.level, at), key=lambda c: (abs(c[0] - at[0]) + abs(c[1] - at[1]), c)) if c not in g._room(n) and g.level.walkable(*c))
        g._rouse(o, dict(pin=at, how="see"))
        g._go(LAND + other)
        assert not any(o is a for a in g.actors)
        met += 1
    assert met


def test_no_court_without_a_note_in_two_worlds():
    m = plan(json.loads((EXAMPLES / "world_hamlet.json").read_text()))
    assert not any(r.get("court") for r in m["regions"])
