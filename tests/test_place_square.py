"""What stands in a street's square: a ring of posts and the country's machine, and what sight, shoves, blasts and the ten make of them."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import web.ground as ground
from tests.folk_kit import scene  # noqa: F401
from tests.test_relight import play  # noqa: F401
from web.marks import CORNERS, ORTH
from web.places import PLACES, reach, spare
from web.relight import LAND, Relit
from web.toys import TOYS
from web.toys.life import Turn
from web.toys.senses import wits
from web.toys.street import duck, lee, parts
from web.worlds import plan

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
NAMED = {t.name: t for t in TOYS}
ROUND = (*ORTH, *CORNERS)
gap = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
on = lambda c, d, k=1: (c[0] + d[0] * k, c[1] + d[1] * k)


@pytest.fixture(params=["world", "world_v2", "world_hamlet"])
def lands(play, request):  # noqa: F811
    def each():
        g = play(request.param, hall=True).game
        for land in sorted(g.lands):
            g._go(LAND + land)
            if parts(g, "squares"):
                yield g
    return each


@pytest.mark.parametrize("name", ["world", "world_v2", "world_hamlet", "world_mega"])
def test_every_square_has_posts_and_none_of_them_closes_a_way(name):
    m = json.loads((EXAMPLES / f"{name}.json").read_text())
    for r in plan(m)["regions"]:
        lv = ground.lay(r, m["graph"]["nodes"], m["seed"])[0]
        posts, bays = lv.kept.get("posts", []), {c for b in lv.kept.get("bays", ()) for c in b}
        for square in lv.kept.get("squares", ()):
            assert any(on(p, d) in square for p in posts for d in ROUND), r["id"]
        for p in posts:
            assert lv.tiles[p[1]][p[0]] == "#" and spare(p, lambda x, y: lv.tiles[y][x] != "#")
            assert p not in lv.low and all(gap(p, c) > 1 for c in (*lv.steps, *lv.fronts.values(), *bays))


def test_from_behind_the_posts_most_of_the_square_is_out_of_sight(lands):
    for g in lands():
        g.actors.clear()
        posts, spots = parts(g, "posts"), {c for s in parts(g, "squares") for c in s}
        behind = [t for t in lee(g) if t in spots]
        pairs = [(o, t) for t in behind for o in spots if 1 < gap(o, t) <= 8]
        seen = [g._sees(o, t) for o, t in pairs]
        was = g.level.walkable
        g.level.walkable = lambda x, y: (x, y) in posts or was(x, y)
        assert sum(seen) < .75 * sum(g._sees(o, t) for o, t in pairs)
        g.level.walkable = was


def test_a_post_stays_a_post_whatever_else_looks_for_a_wall(lands):
    for g in lands():
        assert not any(g.level.walkable(*p) or p in g.steps for p in parts(g, "posts"))


def test_the_machine_of_the_country_stands_in_the_middle_with_room_all_round(lands):
    for g in lands():
        for square in parts(g, "squares"):
            mid = tuple(sum(v) / len(square) for v in zip(*square))
            c = min(g.rigs, key=lambda c: gap(c, mid))
            assert gap(c, mid) <= 3 and g.rigs[c] == [PLACES[g.country(c)][1], 0]
            assert all(g.level.walkable(*on(c, d)) for d in ROUND)


# ---------------------------------------------------------------- the three positions of look/places_square.md
@pytest.fixture
def square(play):  # noqa: F811
    """A square of the small example with nobody in it but you and one creature: (game, creature, posts, machine)."""
    g = play("world", hall=True).game
    g._go(LAND + "w0")
    NAMED["life"].at(g)["folk"][:] = []
    a = next(g.holders[n] for n in sorted(g.holders))
    g._arm(a, 2)
    g.actors[:], g.marks = [a], {}
    g.system("structures").crystals.clear()
    g.player.hp = g.player.max_hp = a.hp = a.max_hp = 99
    s = parts(g, "squares")[0]
    rig = min(g.rigs, key=lambda c: sum(gap(c, t) for t in s))
    return g, a, [p for p in parts(g, "posts") if gap(p, rig) < 6], rig


def stand(g, you, a, it):
    g.player.x, g.player.y = you
    a.x, a.y = it
    g._arrive()
    g._look()


def test_two_steps_round_a_post_and_what_goes_by_its_eyes_has_lost_you(square, monkeypatch):
    """From three places in four in that square, by the best two steps there are. Without the posts it is one in five."""
    g, a, posts, rig = square
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("golem", ""))      # one that sees
    spots, was = parts(g, "squares")[0], g.level.walkable

    def lost(you, to, then, it) -> bool:
        g.marks, a.hp, g.player.hp = {}, 99, 99
        a.__dict__.pop("wits", None)
        g._arm(a, 2)
        stand(g, you, a, it)
        a._home, a.awake = it, True
        NAMED["senses"].woke(g, a, None, "sight")
        for c in (to, then):
            g.try_move(c[0] - g.player.x, c[1] - g.player.y)
        return (g.player.x, g.player.y) == then and wits(a)["pin"] not in (None, then)

    def share():
        free, n, won = lambda c: g.level.walkable(*c) and c not in g.steps, 0, 0
        for you in spots[::6]:
            for it in sorted(g.level.kept["street"])[::11]:
                if free(you) and free(it) and 4 < gap(it, you) < 8 and g._sees(it, you):
                    n += 1
                    won += any(lost(you, t, u, it) for d in ROUND for t in [on(you, d)] if free(t) for e in ROUND for u in [on(t, e)] if free(u) and u != you and not g._sees(it, u))
        return won / n
    now = share()
    g.level.walkable = lambda x, y: (x, y) in posts or (x, y) == rig or was(x, y)
    assert now > .6 and now > 2 * share()


def test_whoever_is_shoved_against_a_post_stands_winded(square):
    g, a, posts, _ = square
    p, d = next((p, d) for p in posts for d in ORTH if all(g.level.walkable(*on(p, d, k)) for k in (1, 2)))
    stand(g, on(p, d, 2), a, on(p, d))
    way = (-d[0], -d[1])
    assert g.heft(*way)["kind"] == "wall" and g.heft(*way)["winds"]
    had = a.hp
    g.shove(*way)
    assert (a.x, a.y) == on(p, d) and a.hp < had and a.slammed


def test_the_machine_between_you_strikes_what_follows_you_and_stops_at_a_post(square):
    g, a, posts, rig = square
    kind, free = g.rigs[rig][0], lambda c: g.level.walkable(*c)
    d = next(d for d in ORTH if all(free(on(rig, d, k)) for k in (-1, 1, 2)))
    stand(g, on(rig, d, -1), a, on(rig, d, 2))
    assert kind == "lens" and g.tipped(rig, d)["hurt"] and not g.tipped(rig, d)["me"]
    for p in posts:                                # in line with it, whatever is behind a post is safe
        for d in ORTH:
            assert on(p, d) not in reach(kind, on(p, d, -1), d, free)


def test_the_ten_go_behind_a_post_and_round_it(scene):  # noqa: F811
    g, _, (f,) = scene("cook")
    g.level.kept["bays"], spots = [], {c for s in parts(g, "squares") for c in s}      # with nowhere else to go
    hid = 0
    for t in sorted(set(lee(g)) & spots):
        w = Turn(g, NAMED["life"].at(g)).begin()
        foe = next((o for o in sorted(spots) if 4 <= gap(o, t) <= 6 and g._sees(o, t) and w.free(t)), None)
        if foe is None:
            continue
        f["at"] = t
        w = Turn(g, NAMED["life"].at(g)).begin()
        for _ in range(4):
            duck(w, f, [SimpleNamespace(x=foe[0], y=foe[1], awake=True)])
        hid += not g._sees(foe, f["at"])
    assert hid
