"""A note with parts is a room with parts: what is counted, what the ground becomes, and what that does to a fight."""
import json
import random
import shutil
from collections import deque
from pathlib import Path

import pytest

from tests.test_relight import play  # noqa: F401
from vaultcrawl.bake import bake
from vaultcrawl.ingest import parts_of
from web.ground import ORTH, lay
from web.patterns import within
from web.patterns.within import FAMILIES, MOST, Within, bays, behind, parts
from web.relight import LAND
from web.serve import Session
from web.worlds import plan

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def divided(name="world_mega", seed=3) -> dict:
    """An example world whose notes have headings."""
    m, rng = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8")), random.Random(seed)
    m["generatedFrom"]["vaultPath"] = ""
    for n, v in sorted(m["graph"]["nodes"].items()):
        h = rng.choice((0, 2, 3, 4, 7))
        v.update(headings=h, nested=h // 4, blocks=1 + h, length=100 + h * 90 + rng.randrange(80))
    return m


def reach(start, free) -> set:
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for i, j in ORTH:
            if (n := (x + i, y + j)) in free and n not in seen:
                seen.add(n)
                q.append(n)
    return seen


# ---------------------------------------------------------------- what is counted
def test_headings_are_counted_however_they_are_written():
    count = lambda t: tuple(parts_of(t)[k] for k in ("headings", "nested", "blocks"))
    assert count("# The title\n\none\n\n## A\nx\n\n## B\n### b\ny") == (2, 1, 3)
    assert count("## A\nx\n\n## B\ny") == (2, 0, 2)                      # the first is no title: it has a sister
    assert count("Title\n=====\nx\n\nPart\n----\ny\n\nOther\n---\nz") == (2, 0, 3)
    assert count("# T\n```sh\n# a remark\n## another\n```\nx") == (0, 0, 1)
    assert count("# \u65e5\u672c\n\n## \u4e00\n\u6587\n## \u4e8c\n\u6587") == (2, 0, 2)
    assert count("#tag\n\n- a\n---\nb") == (0, 0, 2) and count("") == (0, 0, 0)


def test_no_word_of_a_heading_is_kept_and_a_hidden_note_leaves_no_count(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "Kite.md").write_text("# Kite\n\n## Zqxbamboo\nThin.\n\n## Zqxstring\nLong.\n\n## Hidden Drawer\nSee [[Hidden Drawer]].\n", encoding="utf-8")
    (notes / "Hidden Drawer.md").write_text("#private\n\n## Zqxone\n\n## Zqxtwo\n", encoding="utf-8")
    bake(str(notes), str(tmp_path / "w.json"))
    raw = (tmp_path / "w.json").read_text(encoding="utf-8")
    node = json.loads(raw)["graph"]["nodes"]
    assert list(node) == ["kite"] and node["kite"]["headings"] == 2        # a heading that was only that name is not even counted
    assert "zqx" not in json.dumps(node).lower() and "Hidden Drawer" not in raw
    assert all(isinstance(node["kite"][k], int) for k in ("headings", "nested", "blocks", "length"))


def test_who_has_parts_goes_by_rank_and_an_older_world_has_none():
    old = json.loads((EXAMPLES / "world_mega.json").read_text(encoding="utf-8"))["graph"]["nodes"]
    assert parts(old) == {} == parts({})
    same = {str(i): dict(headings=0, nested=0, blocks=3, length=500) for i in range(9)}
    assert parts(same) == {}                                              # no note is longer than another: nobody has a reason
    for n in (1, 2, 10, 400):
        nodes = {f"{i}": dict(headings=i % 9, nested=0, blocks=1, length=100 + i) for i in range(n)}
        have = parts(nodes)
        assert len(have) <= (n + 1) // 2 and all(2 <= k <= min(MOST, nodes[i]["headings"]) for i, (k, _) in have.items())


# ---------------------------------------------------------------- the ground
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("many", (1, 2, 3, 4))
def test_nobody_can_be_held_in_a_bay(family, many):
    """Take any one tile away, as a creature does that stands on it: the rest is still one piece."""
    at = tuple(4 * i for i in range(many))
    floor = bays(family, at) | behind(bays(family, at), at) | {(u, v) for u in range(-1, 4 * many) for v in (0, -1)}
    for c in floor:
        left = floor - {c}
        assert reach((0, -1) if c != (0, -1) else (1, -1), left) == left, c


def _lands(m):
    m = plan(m)
    for land in m["regions"]:
        yield m, land, *lay(land, m["graph"]["nodes"], m["seed"])


@pytest.mark.parametrize("name", ["world", "world_v2", "world_mega"])
def test_every_part_can_be_reached_and_no_room_is_smaller(name, monkeypatch):
    some = 0
    for m, land, level, rooms, spots in _lands(divided(name)):
        have = {n for n in parts(m["graph"]["nodes"]) if n in land["notes"]}
        with monkeypatch.context() as no:
            no.setattr(Within, "lay", lambda *a: None)
            bare = {c.id: c.footprint for c in lay(land, m["graph"]["nodes"], m["seed"])[1]}
        for c in rooms:
            floor = {t for t in c.footprint if level.walkable(*t)}
            assert len(reach(min(floor), floor)) >= len(floor) - 2        # what crumbles may leave a tile by itself, as ever
            assert len(c.footprint) >= len(bare[c.id]) + 10 * (c.id in have) * (len(c.footprint) != len(bare[c.id]))
            some += c.id in have and len(c.footprint) > len(bare[c.id])
        free = {(x, y) for y in range(level.h) for x in range(level.w) if level.walkable(x, y)}
        seen = reach(level.player_start, free)
        for a in sorted(level.steps):
            if a in seen and level.steps[a] not in seen:
                seen |= reach(level.steps[a], free)
        assert all(s in seen for s in spots) and all(c.footprint & seen for c in rooms)
    assert some >= 2


def test_where_the_notes_have_no_parts_the_ground_is_what_it_was(monkeypatch):
    m = json.loads((EXAMPLES / "world_v2.json").read_text(encoding="utf-8"))
    now = [level.tiles for _, _, level, _, _ in _lands(m)]
    monkeypatch.setattr(Within, "lay", lambda *a: None)
    monkeypatch.setattr(Within, "asks", lambda *a: None)
    assert now == [level.tiles for _, _, level, _, _ in _lands(m)]


# ---------------------------------------------------------------- a fight
@pytest.fixture
def bay(tmp_path, monkeypatch):
    """A keeper's room with a bay on its far wall: the game, the keeper, and the left column of the bay in its first row."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(within, "FAMILIES", ("bays",))
    world, bare = tmp_path / "w.json", lambda g, c: (g.level.tiles[c[1]][c[0]] != "#")
    for seed in range(6):
        world.write_text(json.dumps(divided("world_v2", seed)), encoding="utf-8")
        g = Session(str(world), None, "exploiter", False).game
        for land in sorted(r for r in g.lands if not g.lands[r]["still"]):
            g._go(LAND + land)
            for note, a in sorted(g.holders.items()):
                room = set(g._room(note))
                for x, y in sorted(room):
                    bay, hall = {(x + i, y - j) for i in range(3) for j in (0, 1)}, {(x + i, y + j) for i in range(-1, 4) for j in (1, 2, 3)}
                    sides = {(x + i, y - j) for i in (-1, 3) for j in (0, 1)} | {(x + i, y - 2) for i in range(3)}
                    if bay | hall <= room and all(bare(g, c) for c in bay | hall) and not any(g.level.walkable(*c) for c in sides):
                        g.actors[:], g.marks, g.level.pools = [a], {}, set()
                        for lying in (g.rigs, g.system("structures").crystals, g.system("decay").corpses, g.level.bodies, g.system("structures").traps):
                            lying.clear()
                        a.awake, a.open, a.wind = True, 0, None
                        return g, a, x, y
    pytest.fail("no bay to stand in")


def test_a_pier_ends_its_line_and_its_sight(bay):
    g, a, x, y = bay
    a.x, a.y = x - 1, y + 1                         # in the hall, a step to the side of the bay
    stand = lambda c: (setattr(g.player, "x", c[0]), setattr(g.player, "y", c[1]), g._look())
    stand((x + 1, y + 1))
    assert g._sees((a.x, a.y), (g.player.x, g.player.y)) and g._drawn(a, "wall")
    stand((x, y - 1))                               # in its corner, behind the pier
    assert not g._sees((a.x, a.y), (x, y - 1)) and not g._drawn(a, "wall") and not g.sense.seen(g, a, (x, y - 1), 9)


def test_it_can_still_be_struck_at_in_a_bay_and_always_with_a_way_out(bay):
    g, a, x, y = bay
    a.x, a.y, a.awake = x + 1, y + 2, True
    g.player.x, g.player.y = x + 1, y - 1
    g._look()
    laid = 0
    for shape in ("wall", "lance", "swarm", "cage", "script", "saltire", "verse", "flicker"):
        g.marks, a.wind, a.score = {}, None, [(shape, 0)]
        if any(g._lay(a, 0, n) for n in range(1, 7)):
            laid += 1
            assert g.fair()
    assert laid >= 5


def test_what_you_shove_into_a_bay_meets_its_wall(bay):
    g, a, x, y = bay
    if a.kind == "warden" or a.is_boss:
        pytest.skip("nobody moves this one")
    a.x, a.y, a.hp = x, y, 99
    g.player.x, g.player.y = x, y + 1
    assert g.heft(0, -1)["kind"] == "along"
    g.shove(0, -1)
    a.x, a.y, g.player.x, g.player.y, g.marks = x, y - 1, x, y, {}
    assert g.heft(0, -1)["kind"] == "wall"


def test_a_crystal_fills_its_bay_and_nothing_goes_through_the_piers(bay):
    g, a, x, y = bay
    tiles = set(g.spread((x + 1, y - 1), 1))
    assert {(x + i, y - 1) for i in range(3)} <= tiles
    assert all(x <= c[0] <= x + 2 for c in tiles if c[1] <= y)


def test_the_same_notes_make_the_same_ground():
    a, b = ([(level.tiles, sorted(c.footprint)) for _, _, level, rooms, _ in _lands(divided()) for c in rooms] for _ in range(2))
    assert a == b
