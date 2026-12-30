"""Any folder of notes has to make a world: these are the awkward ones, written here from nothing.

Each must bake, start, and let you walk to every room of every world, whatever its size, shape, language or lack of links."""
import random
from collections import Counter

import pytest

from runtime.game import load_manifest
from vaultcrawl.bake import bake
from web.about import written
from web.relight import BOONS, LAMPS, LEASH
from web.serve import Session
from web.worlds import HALL, plan

WORDS = "river stone garden letter winter engine mother salt window ledger market song bridge copper sleep harbour".split()
HANZI = "山 水 记忆 花园 夜 城市 桥 梦".split()


def vaults() -> dict:
    rng = random.Random(4)

    def text(n=40, words=WORDS):
        return " ".join(rng.choice(words) for _ in range(n))

    def link(*names):
        return "".join(f" [[{n}]]" for n in names)

    day = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(120)]
    zh = [f"{rng.choice(HANZI)}{i}" for i in range(40)]
    return dict(
        nothing={},
        one={"alone": "A single note."},
        no_links={f"note {i}": text() for i in range(60)},
        hub={"index": link(*(f"note {i}" for i in range(80))), **{f"note {i}": text() for i in range(80)}},
        daily={d: text() + (link(day[i - 1]) if i else "") for i, d in enumerate(day)},
        clique={f"note {i}": link(*(f"note {j}" for j in range(30) if j != i)) for i in range(30)},
        islands={f"{f}/{f} {i}": text() + link(f"{f} {(i + 1) % 8}", f"{f} {(i + 3) % 8}") for f in WORDS[:12] for i in range(8)},
        chinese={z: text(30, HANZI) + link(zh[i // 2], zh[i * 7 % 40]) for i, z in enumerate(zh)},
        dangling={z: text(30, HANZI) + link(str(i)) for i, z in enumerate(zh)},
        empty_notes={f"note {i}": "" for i in range(25)},
        big={f"{WORDS[i % 16]}/note {i}": text(60) + link(*(f"note {max(0, min(1499, i + int(rng.gauss(0, 12))))}" for _ in range(4)))
             for i in range(1500)})


VAULTS = vaults()


def made(tmp_path, name):
    d = tmp_path / name
    d.mkdir()
    for path, body in VAULTS[name].items():
        f = d / f"{path}.md"
        f.parent.mkdir(exist_ok=True)
        f.write_text(body, encoding="utf-8")
    out = tmp_path / f"{name}.json"
    bake(str(d), str(out))
    return out, d


@pytest.mark.parametrize("name", VAULTS)
def test_any_vault_makes_worlds_you_can_walk(name, tmp_path, monkeypatch):
    """Go through every door there is. Every note has a room somewhere, every room can be walked to from the door
    you came in by, every door leads back, and something somewhere can be won."""
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, name)
    s = Session(str(world), str(d), "exploiter", False)
    g, seen, homes = s.game, set(), []

    def visit():
        here, door = g.land, (g.player.x, g.player.y)
        seen.add(here)
        homes.extend(g.room_notes.values())
        far = g._reach(door)
        assert not [n for i, n in g.room_notes.items() if not any(c in far for c in g._places[i][0].cells)], f"rooms nobody can reach in {here}"
        assert all(g.route(c) for c in (g._places[i][0].center for i in g.room_notes) if c in far and c != door)
        assert all(g.route(c) for c in g.steps.values() if c != door)
        assert g.ways.keys() | set(g.doors.values()) <= far.keys()
        assert s.realm()["id"] == s.state()["realm"]
        for at, into in list(g.steps.items())[:4]:   # a house's door goes in, and lets you out again
            i, j = next(d for d in ((0, 1), (0, -1), (1, 0), (-1, 0)) if g.level.walkable(at[0] + d[0], at[1] + d[1]))
            if g.actor_at(*at) is None and g.actor_at(at[0] + i, at[1] + j) is None:
                g.player.x, g.player.y = at[0] + i, at[1] + j
                g.try_move(-i, -j)
                assert into in g._reach((g.player.x, g.player.y)) and g.land == here and g.indoors == (into[1] >= g.level.below)
        for at, to in list(g.ways.items()):
            if to not in seen and at not in g.system("portals").portals:
                g.player.x, g.player.y = at
                assert g.traverse() and g.land == to
                visit()
                assert g.traverse() and g.land == here, f"no way back from {to} to {here}"
        g.player.x, g.player.y = door
    visit()
    assert seen == g.lands.keys() | {"hall"}
    twice = [n for r in g.lands.values() for n in r.get("court", ())]         # a room two worlds share is in both
    assert sorted(homes) == sorted([*g.m["graph"]["nodes"], *{*twice}])
    assert g.last_region in g.lands and not g.lands[g.last_region]["still"]


def test_the_shape_of_the_links_is_the_shape_of_the_world(tmp_path):
    """Nothing but the links decides it: a diary is a road, an index a town, a knot a maze, loose notes a plain."""
    form = {}
    for name in ("daily", "hub", "clique", "no_links"):
        m = plan(load_manifest(str(made(tmp_path, name)[0])))
        form[name] = Counter(r["form"] for r in m["regions"])
        assert m == plan(load_manifest(str(tmp_path / f"{name}.json")))       # and the same way every time
    assert form["daily"].most_common(1)[0][0] == "road"
    assert form["hub"]["town"] == 1 and form["no_links"].keys() == {"plain"}
    assert form["clique"]["maze"]


def test_any_note_stands_for_something():
    """What stands in a room comes from how its note is written, in any language, and from what its neighbours do less of."""
    notes = {f"句{i}": (f"句{i}", "山雨海風。" * (4 + 3 * i)) for i in range(14)}
    notes |= {"清單": ("清單", "- [ ] 米\n- [x] 茶\n"), "表": ("表", "| 一 | 二 |\n| 三 | 四 |\n"), "問": ("問", "為什麼？誰？\n"), "日": ("2026-03-04", "山雨。")}
    kinds = written(notes)
    assert kinds.keys() == notes.keys() and set(kinds.values()) <= BOONS.keys()
    assert [kinds[n] for n in ("清單", "表", "問", "日")] == ["board", "drawers", "jar", "mirror"]
    assert len(set(kinds.values())) >= 10
    same = Counter(written({str(i): (f"n{i}", "- [ ] a\n" * (i + 1) + "b\n" * (40 - i)) for i in range(40)}).values())
    assert same["board"] <= 21                     # a vault of nothing but checklists is not a street of boards


def _worlds(tmp_path, monkeypatch, name="islands"):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, name)
    s = Session(str(world), str(d), "exploiter", False)
    return s, s.game, s.game.system("effects")


def _stand(g, at, forth):
    """Put them on a free tile next to `at`, and say which way it is."""
    x, y = next((at[0] + i, at[1] + j) for i, j in forth if g.level.walkable(at[0] + i, at[1] + j)
                and g.actor_at(at[0] + i, at[1] + j) is None and (at[0] + i, at[1] + j) not in g.steps)
    g.player.x, g.player.y = x, y
    return at[0] - x, at[1] - y


CROSS = ((0, 1), (1, 0), (-1, 0), (0, -1))


def test_an_empty_world_holds_something_to_be(tmp_path, monkeypatch):
    s, g, eff = _worlds(tmp_path, monkeypatch, "big")
    still = [r for r in g.lands.values() if r["still"]]
    assert still and all(r["gift"] for r in still)
    for r in still[:3]:
        g._go("land:" + r["id"])
        gift = g.gift
        if gift is None:
            continue
        assert gift in g._reach((g.player.x, g.player.y))
        g.try_move(*_stand(g, gift, CROSS))
        assert (g.player.x, g.player.y) == gift and eff.worn == r["gift"] and g.gift is None
        assert s.state()["worn"] == r["gift"]
    s.act("effect", 0)                              # the first thing it offers is to be yourself again
    assert eff.worn is None


def test_nothing_you_are_keeps_one_beside_you_asleep_and_eyeless_sees_everything(tmp_path, monkeypatch):
    s, g, eff = _worlds(tmp_path, monkeypatch, "hub")
    g._go("land:" + next(r["id"] for r in g.lands.values() if not r["still"]))
    foes = [a for n, a in sorted(g.holders.items()) if a.allegiance == "monster"]
    for worn, foe in zip(("small", "hush", None), foes):
        eff.worn = worn
        _stand(g, (foe.x, foe.y), CROSS)
        g.wait()
        assert foe.awake
    few = len(s.visible())
    eff.worn = "eyeless"
    assert len(s.visible()) > few * 3


def test_every_creature_can_attack_from_every_side(tmp_path, monkeypatch):
    """No attack is so wide that the game never lets it happen."""
    from web.heavy.gloam import HELD
    _, g, _ = _worlds(tmp_path, monkeypatch, "hub")
    g._go("land:" + next(r["id"] for r in g.lands.values() if not r["still"]))
    g.system("structures").crystals.clear()        # what each does with its own hands
    for foe in [a for a in g.holders.values() if a.allegiance == "monster"][:25]:
        for a in g.holders.values():
            a.awake, a.wind, a.open, a.commit = False, None, 0, 0
        g.marks, g.signed, g.player.hp = {}, {}, g.player.max_hp
        _stand(g, (foe.x, foe.y), CROSS)
        foe.awake = True
        g._act(foe)
        runs = {c: m for c, m in g.marks.items() if m[2] != HELD}      # an Unlit keeper's marks wait for you to step on them: no attack that is under way, and nothing that shuts you in
        assert runs and g.fair(runs) and (foe.wind or getattr(foe, "burden", "") == "gloam"), foe.score


def test_somebody_watches_and_is_never_there(tmp_path, monkeypatch):
    s, g, _ = _worlds(tmp_path, monkeypatch, "big")
    here = g.m["haunts"][0]
    g._go("land:" + here)
    at = g.level.watcher
    said = len(g.messages)
    assert at in g._reach((g.player.x, g.player.y))
    g.try_move(*_stand(g, at, CROSS))
    assert g.level.watcher is None and g.gone == 1
    assert not [m for m in g.messages[said:] if "watch" in m.lower()]
    g._go("land:" + g.m["haunts"][1])
    assert getattr(g.level, "watcher", None)


def _plain(g, held=True):
    g._go("land:" + next(r["id"] for r in g.lands.values() if r["form"] == "plain" and r["still"] != held))
    return g.level.w, g.level.h


def test_a_plain_has_no_edge(tmp_path, monkeypatch):
    """Walk off any side or corner and you are on the far side, facing the same way, with nothing shut behind you."""
    _, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    w, h = _plain(g)
    free = lambda c: g.level.walkable(*c) and g.actor_at(*c) is None and c not in g.ways
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if not (i or j):
                continue
            tried = 0
            for k in range(2, min(w, h) - 2, 9):
                c = tuple({-1: 1, 1: n - 2, 0: k}[d] for d, n in ((i, w), (j, h)))
                there = tuple({-1: n - 2, 1: 1, 0: k}[d] for d, n in ((i, w), (j, h)))
                if not free(c) or not free(there):
                    continue
                g.player.x, g.player.y, g.fx = *c, []
                g.try_move(i, j)
                assert (g.player.x, g.player.y) == there and g.heading == (i, j) and g.stepped
                assert not [f for f in g.fx if f["t"] == "door"]
                g.try_move(-i, -j)
                if g.actor_at(*c) is None or (g.player.x, g.player.y) == c:
                    assert (g.player.x, g.player.y) == c
                tried += 1
            assert tried, (i, j)
    y = next(y for y in range(2, h - 2) if free((1, y)) and free((w - 2, y)) and free((2, y)))
    g.player.x, g.player.y = w - 2, y
    assert g.route((2, y)) == (1, 0)               # and the way back is the short way round
    assert g.off((w - 2, y), (2, y)) == (2, 0)


def test_you_see_past_where_a_plain_repeats(tmp_path, monkeypatch):
    """The same ground is in sight whichever side of the seam you stand, and only ever in its one true place."""
    s, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    w, h = _plain(g)
    know = g.system("knowledge")
    for a, b in (((0, 9), (w - 2, 9)), ((w - 1, 9), (1, 9)), ((9, 0), (9, h - 2)), ((0, 0), (w - 2, h - 2))):
        assert know._visible(g, *a, 8) == know._visible(g, *b, 8)
    g.player.x, g.player.y = 1, next(y for y in range(5, h - 5) if g.level.walkable(1, y) and g.level.walkable(w - 2, y))
    seen = s.visible()
    assert any(x > w // 2 for x, _ in seen) and all(0 < x < w - 1 and 0 < y < h - 1 for x, y in seen)
    assert s.realm()["loop"] == (w - 2, h - 2)


def test_nothing_fights_across_the_seam_and_whoever_stands_there_is_met(tmp_path, monkeypatch):
    """Rooms keep so far from it that a chase has ended before you get there, on every side."""
    _, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    for r in g.lands.values():
        if r["form"] == "plain":
            g._go("land:" + r["id"])
            for a in g.holders.values():
                (x, y), w, h = a._home, g.level.w, g.level.h
                assert min(x - 1, y - 1, w - 2 - x, h - 2 - y) > LEASH, r["id"]
    w, h = _plain(g)
    foe = next(iter(g.holders.values()))
    y = next(y for y in range(5, h - 5) if g.level.walkable(1, y) and g.level.walkable(w - 2, y) and g.actor_at(1, y) is None and g.actor_at(w - 2, y) is None)
    foe.x, foe.y, hp = w - 2, y, foe.hp
    g.player.x, g.player.y = 1, y
    g.try_move(-1, 0)                              # it is right in front of you, so you strike it
    assert foe.hp < hp and (g.player.x, g.player.y) == (1, y)
    assert all((a.x, a.y) not in g.steps for a in g.actors)


def test_a_friend_follows_you_round(tmp_path, monkeypatch):
    _, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    w, h = _plain(g, held=False)
    y = next(y for y in range(5, h - 5) if all(g.level.walkable(x, y) and g.actor_at(x, y) is None for x in (1, 2, w - 2, w - 3, w - 4)))
    pal = next(a for a in g.actors)
    pal.allegiance = "companion"
    g.player.x, g.player.y, pal.x, pal.y = w - 4, y, 2, y
    before = max(map(abs, g.off((pal.x, pal.y), (w - 4, y))))
    g._act(pal)
    assert max(map(abs, g.off((pal.x, pal.y), (w - 4, y)))) == before - 1


def test_the_far_side_is_where_you_are_from_the_moment_you_step(tmp_path, monkeypatch):
    """Nobody ends up on your tile or out of sight, a trap over there goes off, and a neighbour over there can be talked to."""
    s, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    w, h = _plain(g, held=False)
    traps, rng = g.system("structures").traps, random.Random(1)
    y = next(y for y in range(5, h - 5) if all(g.level.walkable(x, y) for x in (1, 2, w - 2, w - 3)))
    pal = g.actors[0]
    del g.actors[1:]
    pal.x, pal.y, pal.source = w - 2, y, ""
    g.player.x, g.player.y = 1, y
    assert g.actor_at(0, y) is pal and s.do_talk(None)
    s.talk = None
    pal.allegiance = "companion"
    for _ in range(400):
        (g.try_move if rng.random() < .8 else lambda *_: g.wait())(*rng.choice(((-1, 0), (1, 0), (0, 1), (0, -1), (-1, -1), (1, 1))))
        if g.player.x > 4 and g.player.x < w - 5:
            g.player.x = rng.choice((1, w - 2))
        spots = [(a.x, a.y) for a in [g.player, *g.actors]]
        assert len(set(spots)) == len(spots) and not set(spots) & set(g.steps)
    del g.actors[:]
    g.player.x, g.player.y, g.player.hp = 1, y, g.player.max_hp
    traps[w - 2, y] = "spike"
    assert g.route((w - 3, y), {(w - 2, y)}) != (-1, 0)     # a click walks round it
    g.try_move(-1, 0)
    assert (g.player.x, g.player.y) == (w - 2, y) and (w - 2, y) not in traps


@pytest.mark.parametrize("form, name", (("plain", "no_links"), ("town", "islands"), (None, "islands")))
def test_a_gate_that_lands_on_a_threshold_is_gone_altogether(tmp_path, monkeypatch, form, name):
    """The engine's portal first claims to be this world's own way down. Dropping it must not leave that behind."""
    s, g, _ = _worlds(tmp_path, monkeypatch, name)
    r = next(r for r in g.lands.values() if (r["still"] if form is None else r["form"] == form and not r["still"]))
    portals = g.system("portals")

    def land(game):
        at = min(game.level.steps, default=game.gift)
        portals.portals = {at: dict(ttl=500, max_ttl=500, realm_id=r["id"], seen=False)}
        game._gates[at] = r["id"]
    monkeypatch.setattr(portals, "on_floor_enter", land)
    g._go("land:" + r["id"])
    assert not g._gates.keys() & g.steps.keys() and not portals.portals
    assert sum(to == r["id"] for to in g._gates.values()) == (form is not None)    # an empty world has no way down
    assert g.ways and s.reply({"do": "wait"})["state"]


def test_nobody_is_left_on_the_rim_however_the_turn_was_spent(tmp_path, monkeypatch):
    """Animals wander after everyone has acted. None is ever on the rim, where the page would not see it."""
    s, g, _ = _worlds(tmp_path, monkeypatch, "no_links")
    w, h = _plain(g, held=False)
    rng, y = random.Random(3), next(y for y in range(8, h - 8) if g.level.walkable(1, y))
    beasts = [a for a in g.actors if a.allegiance == "wild"][:8]
    assert beasts
    for k in range(240):
        if k % 20 == 0:
            g.player.x, g.player.y = 1, y
            for i, a in enumerate(beasts):
                a.x, a.y = next((c for c in ((w - 2 - i % 2, y - 4 + j) for j in range(i, 9)) if g.level.walkable(*c) and g.actor_at(*c) is None), (a.x, a.y))
        s.act(*(("wait", None) if k % 2 else ("move", rng.choice(("k", "j")))))
        spots = [(a.x, a.y) for a in [g.player, *g.actors]]
        assert not set(spots) & g.steps.keys() and len(set(spots)) == len(spots)
    g.player.x, g.player.y = 0, y                  # wherever a leap or a gust put you
    g.wait()
    assert (g.player.x, g.player.y) == (w - 2, y)


@pytest.mark.parametrize("name, early", (("big", False), ("big", True), ("islands", False), ("no_links", False), ("one", False), ("hub", False)))
def test_the_last_world_is_never_more_than_a_door_from_the_hall(tmp_path, monkeypatch, name, early):
    """However big the vault, once enough wardens have fallen its last door stands in the hall, and not before, and you are told."""
    s, g, _ = _worlds(tmp_path, monkeypatch, name)
    last, others = g.last_region, [r for r in g.hearts.values() if r != g.last_region]
    if early:                                      # found by wandering, before it could be won
        g._go("land:" + last)
    knew = last in g.known
    for i, r in enumerate(others[:LAMPS]):
        assert g.came is None and "last way down" not in str(s.goal()["text"])
        g._go("land:" + r)
        g._go(r)
        g.kill(next(a for a in g.actors if a.is_boss), "felled")
        s.act("move", "h")
        told = s.state()["log"]
    if not others:
        return
    assert last in g.known and g.came == (not knew)
    assert any("last way down is open" in m for m, _ in told)
    g._go("land:" + HALL)
    door = next(at for at, to in g.ways.items() if to == last)
    assert door in g._reach((g.player.x, g.player.y)) and s.goal()["at"] == list(door)
    assert s.door(door)[3] == (not knew) and (g.lands[last]["name"] in s.goal()["text"] if early else "door" in s.goal()["text"])
    g._go("land:" + last)
    assert s.new_door() is None and g.lamps()[last][0] == g.lamps()[last][1]


def test_notes_that_cannot_be_read_are_said_and_never_skipped(tmp_path, monkeypatch, capsys):
    """Parked in a cloud folder, say. Asked for by name: the game says which note. Only remembered by the world: it opens without the words."""
    import json

    import pytest

    from vaultcrawl import bake, ingest
    from web.serve import Session
    monkeypatch.setenv("HOME", str(tmp_path))
    notes = tmp_path / "notes"
    notes.mkdir()
    for i in range(6):
        (notes / f"n{i}.md").write_text(f"# Note {i}\n\nSee [[n{(i + 1) % 6}]] and [[n{(i + 2) % 6}]].\n")
    out = tmp_path / "world.json"
    assert bake.main([str(notes), "-o", str(out), "-q"]) == 0 and json.loads(out.read_text())

    def parked(path, *a, **k):
        if str(path).endswith("n3.md"):
            raise OSError(11, "Resource deadlock avoided")
        return open(path, *a, **k)
    monkeypatch.setattr(ingest, "open", parked, raising=False)
    assert bake.main([str(notes), "-o", str(tmp_path / "other.json"), "-q"]) == 2 and "n3.md" in capsys.readouterr().err
    with pytest.raises(SystemExit, match="n3.md"):
        Session(str(out), str(notes), "exploiter", False)
    m = json.loads(out.read_text())
    m.setdefault("generatedFrom", {})["vaultPath"] = str(notes)
    out.write_text(json.dumps(m))
    assert not Session(str(out), None, "exploiter", False).notes and "n3.md" in capsys.readouterr().out
