"""The street: where most ways lead through it is wide, has squares and bays, and what the senses, the blasts and the ten make of them."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import web.ground as ground
import web.worlds as worlds_
from tests.folk_kit import scene  # noqa: F401
from tests.test_relight import play  # noqa: F401
from web.patterns import all_of
from web.relight import LAND, Relit
from web.toys import TOYS
from web.toys.life import PEOPLE, Turn
from web.toys.senses import wits
from web.toys.street import duck, parts, stands
from web.worlds import plan

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
NAMES = ["world", "world_v2", "world_hamlet", "world_mega"]
NAMED = {t.name: t for t in TOYS}


def worlds(name):
    m = json.loads((EXAMPLES / f"{name}.json").read_text())
    for r in plan(m)["regions"]:
        yield r, ground.lay(r, m["graph"]["nodes"], m["seed"])[0]


def ends(g):
    return [tuple(c) for c in NAMED["street"].show(g, {(x, y) for y in range(g.level.h) for x in range(g.level.w)}) or ()]


@pytest.fixture(params=["world", "world_v2"])
def lands(play, request):  # noqa: F811
    """Every world of a small vault that has a street, one after the other."""
    def each():
        g = play(request.param, hall=True).game
        for land in sorted(g.lands):
            g._go(LAND + land)
            if parts(g, "bays"):
                yield g
    return each


@pytest.mark.parametrize("name", NAMES)
def test_every_world_but_a_plain_has_a_street_with_a_bay_and_all_of_it_hangs_together(name, monkeypatch):
    dug, real = [], ground.whole

    def whole(tiles, cells, start):
        before = [list(row) for row in tiles]
        real(tiles, cells, start)
        dug.append(sum(a != b for r, q in zip(before, tiles) for a, b in zip(r, q)))
    monkeypatch.setattr(ground, "whole", whole)
    for r, level in worlds(name):
        few = r["form"] == "town" and len(r["notes"]) < 5      # there may be nowhere to walk between so few houses
        assert few or bool(level.kept.get("street")) == bool(level.kept.get("bays")) == (r["form"] != "plain"), r["id"]
        assert all(level.tiles[y][x] != "#" for x, y in level.kept.get("street", ()))
    assert not any(dug)                            # nothing had to be dug to reach a part the street had shut off


def test_the_same_notes_give_the_same_street():
    a, b = ([(r["id"], lv.tiles, lv.kept) for r, lv in worlds("world_mega")] for _ in range(2))
    assert a == b


def test_the_end_of_a_bay_is_out_of_sight_from_most_of_the_street(lands):
    seen = all_ = 0
    for g in lands():
        g.actors.clear()
        for bay in parts(g, "bays"):
            for c in (c for c in ends(g) if c in bay):
                near = [t for t in g.level.kept["street"] - set(bay) if max(abs(t[0] - c[0]), abs(t[1] - c[1])) <= 8]
                seen += sum(g._sees(t, c) for t in near)
                all_ += len(near)
    assert seen < all_ / 3


def test_what_goes_off_in_the_street_does_not_reach_round_the_corner(lands):
    reached = kept = 0
    for g in lands():
        inside = {c for b in parts(g, "bays") for c in b}
        for t in g.level.kept["street"] - inside:
            near = [c for c in ends(g) if abs(c[0] - t[0]) + abs(c[1] - t[1]) <= 3]
            hit = set(g.spread(t))
            reached += sum(c in hit for c in near)
            kept += sum(c not in hit for c in near)
    assert kept > 3 * reached


def test_who_lives_here_begins_where_the_ways_meet(lands):
    begun = 0
    for g in lands():
        busy = {o["k"] for o in NAMED["puzzles"].those(g)}
        for f in NAMED["life"].at(g)["folk"]:
            if f["k"] in PEOPLE and f["k"] not in busy:
                begun += 1
                assert f["at"] in stands(g), f["k"]
    assert begun


def test_they_slip_into_a_bay_from_what_could_see_them_and_not_from_a_sleeper(scene):  # noqa: F811
    g, _, (f,) = scene("cook")
    street, inside, went = g.level.kept["street"], {c for b in parts(g, "bays") for c in b}, 0
    for c in ends(g):
        at = min((t for t in street - inside if g.level.walkable(*t)), key=lambda t: (max(abs(t[0] - c[0]), abs(t[1] - c[1])), t))
        foe = min((t for t in street - inside if max(abs(t[0] - at[0]), abs(t[1] - at[1])) == 5 and not g._sees(t, c)), default=None)
        if foe is None:
            continue
        for awake in (False, True):
            f["at"] = at
            w = Turn(g, NAMED["life"].at(g)).begin()
            foes = [SimpleNamespace(x=foe[0], y=foe[1], awake=True)] if awake else []
            for _ in range(6):
                if not duck(w, f, foes):
                    break
            assert (f["at"] == at) == (not awake)
            went += awake and f["at"] in inside and not g._sees(foe, f["at"])
    assert went


def alone(play, monkeypatch, at):
    """The road of the small example with nobody in it but you, and the first bay whose ends lie to both sides. With no other pattern about: the steps below are for this ground."""
    monkeypatch.setattr(worlds_, "courts", lambda *a: None)
    monkeypatch.setattr(worlds_, "lonely", lambda *a: {})
    monkeypatch.setattr(ground, "all_of", lambda: [p for p in all_of() if p.name == "street"])
    g = play("world", hall=True).game
    g._go(LAND + "w0")
    NAMED["life"].at(g)["folk"][:] = []
    g.player.hp = g.player.max_hp = 99
    g.player.x, g.player.y = at
    return g


def walk(g, steps):
    for s in steps:
        g.try_move(*s) if s != (0, 0) else g.wait()


W, S = (-1, 0), (0, 1)


def test_what_goes_by_its_eyes_loses_you_in_a_bay_and_strikes_where_it_had_you(play, monkeypatch):  # noqa: F811
    g = alone(play, monkeypatch, (41, 15))
    a = next(x for x in g.actors if "Chorus" in x.name)
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("golem", ""))      # one that sees
    g._arm(a, 2)
    g.actors[:] = [a]
    a.x, a.y = a._home = 41, 21
    g._arrive()
    g._look()
    a.awake = True
    NAMED["senses"].woke(g, a, None, "sight")
    walk(g, [(-1, -1), (-1, -1), W, W, W, W, (-1, 1), (-1, 1), (-1, 1), S, (1, 1), (1, 0)])
    me = g.player.x, g.player.y
    assert me in ends(g) and not g._sees((a.x, a.y), me)
    pin = tuple(wits(a)["pin"])
    assert pin != me and max(abs(pin[0] - me[0]), abs(pin[1] - me[1])) > 1
    for _ in range(6):
        assert me not in g.marks
        g.wait()
    assert g.player.hp == 99


def test_a_hunter_in_your_footsteps_comes_round_the_corner_into_your_blow(play, monkeypatch):  # noqa: F811
    g = alone(play, monkeypatch, (39, 13))
    g.actors[:] = []
    g._arrive()
    g._look()
    T = NAMED["hunters"]
    T._send(g, g.lands["w0"]["factionId"])
    a = g.hunt["out"]["who"]
    a.learned, g.actors[:] = [], [a]
    a.x, a.y = 45, 15
    g.hunt["out"].update(here=True, on=True, calm=a.hp)
    T.at(g).update(way={}, last=(39, 13))
    walk(g, [W, W, W, W, W, W, (-1, 1), S, S, (1, 1)])
    me = g.player.x, g.player.y
    assert me in ends(g)
    for _ in range(20):
        if max(abs(a.x - me[0]), abs(a.y - me[1])) == 1:
            break
        g.wait()
    assert max(abs(a.x - me[0]), abs(a.y - me[1])) == 1 and g.player.hp == 99
    had = a.hp
    g.try_move(a.x - me[0], a.y - me[1])
    assert a.hp < had and g.player.hp == 99


def test_there_is_still_room_for_things_to_work_out(play):  # noqa: F811
    for name, least in (("world", 3), ("world_v2", 1), ("world_mega", 3)):      # as many as before there was a street
        g, some = play(name, hall=True).game, 0
        for land in sorted(g.lands):
            g._go(LAND + land)
            some += len(NAMED["puzzles"].those(g))
        assert some >= least, name
