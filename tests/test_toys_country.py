"""What each country gives you to play with: it stands everywhere it can, does what it says, and never harms or shuts you in."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from web.marks import FIRE, add
from web.relight import LAND
from web.serve import DIRS, Session
from web.toys.country import CORNERS, KINDS, ORTH, far, on, wind

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def play(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    return Session(str(shutil.copy(ROOT / "examples" / "world_mega.json", tmp_path)), None, "exploiter", False)


def country(s, kind, n=0):
    """The n-th world of this vault, as if it were this kind of country."""
    g = s.game
    rid = sorted(g.lands)[n]
    g.lands[rid]["biome"] = kind
    g._go(LAND + rid)
    return g, g.level.toys["country"]


def stand(g, at):
    g.player.x, g.player.y = at
    g._arrive()


def works(g, toy, p):
    """Every place to use this piece from, and the way to walk from there."""
    for t in {on(c, d, -1): d for c in p["solid"] for d in (*ORTH, *CORNERS)}:
        if g.level.walkable(*t) and g.actor_at(*t) is None:
            stand(g, t)
            yield from toy.lines(g)


@pytest.mark.parametrize("kind", KINDS)
def test_every_country_has_its_own_in_every_form(play, kind):
    from web.toys import TOYS
    toy, found = next(t for t in TOYS if t.name == "country"), 0
    for n in range(len(play.game.lands)):
        g, at = country(play, kind, n)
        # with all of it standing there, you still get everywhere, and no walk needs to be carried
        level, reach = g.level, g._reach((g.player.x, g.player.y))
        soft = toy.skirt(g)
        for c in (*g._gates, *(c for room in at["rooms"].values() for c in room if level.walkable(*c))):
            assert c in reach
        for p in at["pieces"]:
            found += 1
            assert not set(p["tiles"]) & {*g._gates, *g.rigs, *g.steps}
            assert all(not level.walkable(*c) for c in p["solid"])
            says = {w["say"] for _, _, w in works(g, toy, p)}
            assert says or kind == "wastes" or soft, (kind, n)
    assert found


@pytest.mark.parametrize("kind", KINDS)
def test_it_does_what_it_says(play, kind):
    """Whatever it offers takes a turn, leaves you exactly where it said, and costs you nothing."""
    from web.toys import TOYS
    toy, moved = next(t for t in TOYS if t.name == "country"), 0
    for n in range(len(play.game.lands)):
        g, at = country(play, kind, n)
        g.actors[:] = []
        g.system("weather").on_player_act = lambda game: None     # the rain is not of its making
        g.system("structures").traps.clear()                    # nor is a plate one happens to be stood on
        for p in at["pieces"]:
            for turn in range(10 if kind == "wastes" else 4):
                spots = [t for t in {on(c, d, k): 0 for c in (*p["solid"], *KINDS[kind].soft(p)) for d in ORTH for k in (1, -1)} if g.level.walkable(*t) and t not in toy.skirt(g) and t not in g.system("caches").caches]
                if not spots:
                    break
                stand(g, spots[turn % len(spots)])
                offers = [o for o in play.can(g.ahead()) if o[1] == "move" and any(o[3] == w["say"] for _, _, w in toy.lines(g))]
                for o in offers[:1]:
                    w = next(w for _, _, w in toy.lines(g) if w["say"] == o[3])
                    g.system("reactions").props.clear()       # nor is a fire that was there already
                    was, hp = g.turn, g.player.hp
                    play.act("move", o[2])
                    assert g.turn == was + 1 and g.player.hp >= hp, o
                    if w.get("to"):
                        moved += 1
                        assert (g.player.x, g.player.y) == g.lap(w["to"])
                        assert g.level.walkable(*w["to"])
    assert moved or kind in ("marsh", "catacomb")


def test_a_cart_runs_down_whoever_is_on_the_line(play):
    g, at = country(play, "foundry", 2)
    p = at["pieces"][0]
    line, _ = KINDS["foundry"].line(p)
    foe = next(iter(g.holders.values()))
    g.actors[:] = [foe]
    foe.x, foe.y = line[len(line) // 2]
    foe.hp = foe.max_hp = 40
    stand(g, line[0])
    assert foe.awake is False
    [offer] = [o for o in play.can([]) if "over 1" in o[3]]
    play.act("move", offer[2])
    assert foe.hp == 40 - g.force() and (g.player.x, g.player.y) == line[-1]


def test_nothing_carries_you_into_a_blast(play):
    """While the ground is marked you go only where you come to no harm and can walk on."""
    g, at = country(play, "foundry", 2)
    line, _ = KINDS["foundry"].line(at["pieces"][0])
    g.actors[:] = []
    stand(g, line[0])
    add(g.marks, line[-1], FIRE, 9, 1)
    g._arrive()
    way = (line[1][0] - line[0][0], line[1][1] - line[0][1])
    turn = g.turn
    g.try_move(*way)
    assert (g.player.x, g.player.y) == line[0] and g.turn == turn


def test_a_shoved_creature_slides_on_ice(play):
    g, at = country(play, "spire", 2)
    p = next(p for p in at["pieces"] if len(p["ice"]) > 4)
    a, b = p["ice"][:2]
    way = (b[0] - a[0], b[1] - a[1])
    foe = next(iter(g.holders.values()))
    g.actors[:] = [foe]
    foe.x, foe.y = b
    stand(g, a)
    said = g.heft(*way)
    assert said["kind"] == "along" and far(said["to"], b) > 1
    play.act("shove", next(k for k, d in DIRS.items() if d == way))
    assert far(said["to"], (foe.x, foe.y)) <= 1          # it may take a step of its own after


def test_the_wind_keeps_its_hours(play):
    g, _ = country(play, "wastes", 2)
    said = []
    for g.turn in range(36):
        said.append(wind(g))
    assert len({w for w, _, _ in said}) == 4 and sum(b for _, b, _ in said) == 16
    assert all(b[2] == a[2] - 1 or a[2] == 1 for a, b in zip(said, said[1:]))


AGAIN = """
import json, os, random, sys
from web.relight import LAND
from web.serve import Session
s = Session(sys.argv[1], None, "exploiter", False)
rng, out = random.Random(5), []
for n, kind in enumerate(json.loads(sys.argv[2])):
    g = s.game
    rid = sorted(g.lands)[n % len(g.lands)]
    g._realms.pop(LAND + rid, None)
    g.lands[rid]["biome"] = kind
    g._go(LAND + rid)
    for _ in range(60):
        g.player.hp = g.player.max_hp
        st = s.state()
        o = rng.choice(st["can"] or [["", "wait", None]])
        s.act(o[1], o[2])
        s.talk = None
        out.append([g.turn, g.player.x, g.player.y, g.player.hp, json.dumps(st["toys"].get("country"))])
print(json.dumps(out))
"""


def test_the_same_moves_give_the_same_game(tmp_path):
    world, got = shutil.copy(ROOT / "examples" / "world_mega.json", tmp_path), []
    for seed in "12":
        env = {**os.environ, "HOME": str(tmp_path), "PYTHONHASHSEED": seed}
        got.append(subprocess.run([sys.executable, "-c", AGAIN, str(world), json.dumps([*KINDS])], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout)
    assert got[0] == got[1] and len(json.loads(got[0])) > 200
