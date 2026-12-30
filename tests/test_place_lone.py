"""The discovery: a note that hardly hangs on anything, behind a sheet of paper in the wall of the one that comes nearest to it."""
import json
import random

import pytest

from tests.test_relight import play  # noqa: F401
from web.ground import lay
from web.marks import FIRE
from web.patterns.lone import SIDES, lonely
from web.relight import LAND
from web.toys import TOYS
from web.worlds import plan

LONE = next(t for t in TOYS if t.name == "lone")
FOLDS = next(t for t in TOYS if t.name == "folds")


def vault(n, seed):
    """Notes of which some are linked often and some hardly: like a real one."""
    rng = random.Random(seed)
    names = [f"note {i}" for i in range(n)]
    links = {a: set() for a in names}
    for i, a in enumerate(names):
        for _ in range(rng.choice((0, 1, 1, 2, 4, 6))):
            b = names[max(0, min(n - 1, i + int(rng.gauss(0, 6))))]
            if a != b:
                links[a].add(b)
                links[b].add(a)
    nodes = {a: dict(title=a, pagerank=(1 + len(links[a])) / n, degree=len(links[a]), community=i // 11, members=[i // 11], role="leaf" if len(links[a]) < 2 else "cluster",
                     activity=rng.random(), tags=[], neighbors=sorted(links[a])) for i, a in enumerate(names)}
    bible = json.loads((__import__("pathlib").Path(__file__).parent.parent / "examples" / "world.json").read_text())["bible"]
    return dict(seed=seed, graph=dict(nodes=nodes), regions=[dict(id="r", name="", biome="archive", element="inert", factionId="faction_0")], bosses=[], enemies=[], bible=bible)


def about(c):
    return [(c[0] + i, c[1] + j) for i, j in SIDES]


def test_it_is_shut_all_round_but_for_one_leaf_into_one_room():
    some, forms, near = 0, set(), 0
    for seed in range(14):
        m = plan(vault(20 + 13 * seed, seed))
        for w in m["regions"]:
            level, rooms, _ = lay(w, m["graph"]["nodes"], m["seed"])
            assert {r.id for r in rooms} == {*w["notes"], *w.get("court", ())}
            where = {c: r.id for r in rooms for c in r.footprint}
            for note, by in w["lone"].items():
                room = next(set(r.footprint) for r in rooms if r.id == note)
                leaves = {c for x in room for c in about(x) if c not in room and level.tiles[c[1]][c[0]] != "#"}
                assert len(room) == 9 and len(leaves) == 1 and all(level.tiles[y][x] != "#" for x, y in room), (seed, w["id"], w["form"], note)
                front = [where.get(c) for c in about(*leaves) if c not in room and level.tiles[c[1]][c[0]] != "#"]
                assert len(front) == 1 and front[0] is not None
                some, near = some + 1, near + (front[0] == by[0])
                forms.add(w["form"])
    assert some > 20 and {"road", "town", "maze"} <= forms and near > .8 * some, (some, near, forms)


def test_only_an_honestly_lonely_note_and_none_where_all_are_alike():
    ring = {n: {(n - 1) % 9, (n + 1) % 9} for n in range(9)}
    nodes = {n: dict(pagerank=1) for n in range(10)}
    assert lonely(range(9), ring, nodes, 0) == {}
    knot = {n: set(range(6)) - {n} for n in range(6)}
    assert lonely(range(6), knot, nodes, 0) == {}
    knot = {**knot, 2: knot[2] | {6}, 6: {2}}
    assert list(lonely(range(7), knot, nodes, 0)) == [6] and lonely(range(7), knot, nodes, 0)[6][0] == 2
    assert lonely(range(4), {n: set() for n in range(4)}, nodes, 0) == {}


@pytest.fixture
def found(play):  # noqa: F811
    """You stand before the leaf, two squares off, and nobody is about."""
    s = play("world", hall=True)
    g = s.game
    g._go(LAND + next(i for i in sorted(g.lands) if g.lands[i]["lone"]))
    note, o = next(iter(LONE.those(g).items()))
    i, j = next((o["leaf"][0] - x, o["leaf"][1] - y) for x, y in g._room(note) if abs(o["leaf"][0] - x) + abs(o["leaf"][1] - y) == 1)
    s.note, s.leaf, s.out = note, o["leaf"], (i, j)
    s.front = o["leaf"][0] + i, o["leaf"][1] + j
    g.actors[:] = []
    g.player.x, g.player.y = s.front[0] + i, s.front[1] + j
    g._look()
    return s


def test_nothing_gives_it_away_but_the_leaf(found):
    s, g = found, found.game
    room = set(g._room(s.note))
    assert s.note not in g.holders and s.note in g.lit and s.note not in s.dark() and room <= g._town_tiles
    assert all(s.note not in l for l in s.realm()["links"]) and s.note not in {n for e in FOLDS.at(g).values() if e for n in e}
    on = s.onward()
    assert on is None or on[0] not in room
    assert not room & s.visible() and s.leaf in s.visible() and s.note not in s.state()["lit"]
    shown = s.state()["toys"]["lone"][0]
    assert shown["at"] == [*s.leaf] and not shown["torn"]
    assert all(f["t"] != "tear" for f in g.fx)


def test_you_walk_at_it_and_take_what_is_there_once(found):
    s, g = found, found.game
    i, j = s.out
    for _ in range(2):
        g.try_move(-i, -j)
    assert (g.player.x, g.player.y) == s.leaf and LONE.those(g)[s.note]["torn"]
    assert set(g._room(s.note)) & s.visible() and s.note in s.state()["lit"]
    g.try_move(-i, -j)
    was = sum(g.boons.values())
    offer = next(o for o in LONE.can(g))
    s.act(offer[1], offer[2])
    assert sum(g.boons.values()) == was + 1 and not LONE.can(g)
    s.act(offer[1], offer[2])
    assert sum(g.boons.values()) == was + 1


def test_a_blast_and_a_thrown_crystal_go_through(found):
    s, g = found, found.game
    torn = lambda: LONE.those(g)[s.note]["torn"]
    LONE.blown(g, {s.front: (3, 1 << FIRE, 0, False)})
    assert not torn()
    LONE.blown(g, {s.leaf: (3, 1 << FIRE, 0, False)})
    assert torn()
    LONE.those(g)[s.note]["torn"] = False
    i, j = s.out
    g.system("structures").crystals.clear()
    g.system("structures").crystals[s.front] = 0
    g.level.bodies[s.front] = FIRE
    g.shove(-i, -j)
    assert torn() and s.front not in g.loads


@pytest.fixture
def held(play):  # noqa: F811
    """A keeper of this world before the leaf, alone with you; the leaf is torn and you stand in it."""
    s = play("world", hall=True)
    g = s.game
    g._go(LAND + next(i for i in sorted(g.lands) if g.lands[i]["lone"]))
    s.note, o = next(iter(LONE.those(g).items()))
    s.room, s.leaf, s.mid = set(g._room(s.note)), o["leaf"], o["at"]
    s.out = next((s.leaf[0] - x, s.leaf[1] - y) for x, y in s.room if abs(s.leaf[0] - x) + abs(s.leaf[1] - y) == 1)
    s.keeper = sorted(g.holders.items())[0][1]
    g.actors[:] = [s.keeper]
    LONE.tear(g, s.note)
    g.player.x, g.player.y = g.at = s.leaf
    s.keeper.x, s.keeper.y = s.leaf[0] + 3 * s.out[0], s.leaf[1] + 3 * s.out[1]
    g._arrive()
    g._look()
    return s


@pytest.mark.parametrize("kind", ["warden", "chorus"])
def test_it_stays_outside_and_one_that_goes_by_its_ears_loses_you(held, kind):
    s, g, a = held, held.game, held.keeper
    a.kind = kind                                  # by its eyes: it comes to the mouth, looks in, and may well find you
    g._rouse(a)
    i, j = s.out
    g.try_move(-i, -j)
    g.try_move(j, i)                               # one step in, one step aside
    assert (g.player.x, g.player.y) in s.room
    for _ in range(12):
        g.player.hp = g.player.max_hp
        g.wait()
        assert (a.x, a.y) not in s.room | {s.leaf}
    assert kind == "warden" or not g.sense.knows(g, a)


def test_big_figures_find_no_room_in_there(held):
    """Marks that would leave you no way out are not laid at all."""
    from web.figures import SMALL
    s, g, a = held, held.game, held.keeper
    i, j = s.out
    a.awake, a.beat = True, 0

    def laid(me, foe):
        g.player.x, g.player.y = me
        a.x, a.y = foe
        g.marks = {}
        g._look()
        return {k for k in SMALL if (m := g._inked(a, (k, FIRE), 2)) and g.fair(m)}
    spots = [((s.leaf[0] + (n + 3) * i, s.leaf[1] + (n + 3) * j), (s.leaf[0] + n * i, s.leaf[1] + n * j)) for n in range(1, 4)]
    assert len(laid(s.mid, (s.leaf[0] + i, s.leaf[1] + j))) < min(len(laid(*c)) for c in spots if all(g.level.walkable(*q) for q in c))


def test_tearing_it_is_heard(held):
    s, g = held, held.game
    LONE.those(g)[s.note]["torn"] = False
    LONE.tear(g, s.note)
    g.sense.at(g).update(n=0, fx=g.fx)
    assert (s.leaf, 5, None) in g.sense.noises(g)


def test_same_notes_same_ground():
    a, b = (plan(vault(60, 5)) for _ in range(2))
    assert a == b
    for v, w in zip(a["regions"], b["regions"]):
        assert lay(v, a["graph"]["nodes"], 5)[0].tiles == lay(w, b["graph"]["nodes"], 5)[0].tiles
