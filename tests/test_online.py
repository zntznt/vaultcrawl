"""The game as plain files: what goes into them, and nothing of yours among it."""
import json
import random
import zipfile
from pathlib import Path

from runtime.arch import carve
from runtime.reactions import ReactionSystem
from web import ground
from web.keep import Kept
from web.online import ASK, NOTES, ROOT, RUNS, build


def test_the_site_holds_the_game_and_only_the_invented_notes(tmp_path):
    (py := tmp_path / "py").mkdir()
    for name in RUNS:
        (py / name).write_text("x")
    for out in ("a", "b"):
        build(tmp_path / out, py)
    names = zipfile.ZipFile(tmp_path / "a" / "game.zip").namelist()
    assert (tmp_path / "a" / "game.zip").read_bytes() == (tmp_path / "b" / "game.zip").read_bytes()
    assert "web/serve.py" in names and "world.json" in names
    notes = {Path(n).name for n in names if n.endswith(".md")}
    assert notes == {p.name for p in NOTES.rglob("*.md")}
    assert all(n.startswith(("runtime/", "vaultcrawl/", "web/", "notes/")) or n == "world.json" for n in names)
    room = (tmp_path / "a" / "room" / "index.html").read_text()
    assert room.index(ASK) < room.index("game.js") and str(ROOT) not in room


def test_a_run_is_kept_as_its_moves_and_comes_back_whole(tmp_path, monkeypatch):
    def seen(k):
        s = json.loads(k.reply('{"hello": 1}'))["state"]
        return {x: s[x] for x in ("realm", "turn", "me", "lit", "marks", "boons", "vis", "alive")}
    world = str(ROOT / "examples" / "world.json"), str(ROOT / "sample_vault")
    monkeypatch.setenv("HOME", str(tmp_path / "a"))
    k, state = Kept(*world), None
    for i in range(220):
        do = "new" if state and not state["alive"] else "explore" if i % 3 else "wait"
        state = json.loads(k.reply(json.dumps({"do": do})))["state"]
    was, kept = seen(k), k.kept()
    monkeypatch.setenv("HOME", str(tmp_path / "b"))
    again = seen(Kept(*world, kept))
    for s in (was, again):
        s["me"].pop("id")
    assert was == again and was["turn"] > 20


class Backwards(set):
    def __iter__(self):
        return iter(sorted(set.__iter__(self), reverse=True))


def test_the_ground_does_not_depend_on_how_a_set_is_kept(monkeypatch):
    """Browsers run a 32-bit Python, which walks a set in another order. The same dice must land on the same tiles."""
    cells = {(x, y) for x in range(12) for y in range(7)}
    plan = ["#######", "#.....#", "#..#..#", "#######", "#######", "###.###", "#######"]

    def both():
        reached, tiles = carve._reachable, [list(r) for r in plan]
        monkeypatch.setattr(carve, "_reachable", lambda *a: walk(reached(*a)))
        carve._ensure_connected(tiles, (1, 1), [], 7, 7)
        monkeypatch.setattr(carve, "_reachable", reached)
        flame = ReactionSystem()
        flame.rng, flame._is_floor = random.Random(3), lambda *a: True
        flame.fire_life = dict.fromkeys(cells, 9)
        flame.props = {c: {"fire"} for c in cells}
        flame._evolve_fire(None, walk(cells), set())
        return set(ground.Ground(random.Random(3)).ragged(cells)), tiles, flame._tiles_with("fire")
    walk = set
    want = both()
    walk = Backwards
    monkeypatch.setattr(ground, "set", Backwards, raising=False)
    assert both() == want
