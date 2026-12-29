"""The game as plain files: what goes into them, and nothing of yours among it."""
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from runtime.arch import carve
from runtime.reactions import ReactionSystem
from vaultcrawl import bake
from web import ground, online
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


AGAIN = """
import json, sys
from web.keep import Kept
k = Kept(*sys.argv[1:3], sys.stdin.read())
s = json.loads(k.reply('{"hello": 1}'))["state"]
s["me"].pop("id")
g = k.session.game
g.system("knowledge").known.update(g.m["graph"]["nodes"])
g.system("craft")._craft_terminal(g, 0, 0)          # it makes you forget two notes: always the same two
print(json.dumps([[s[x] for x in ("realm", "turn", "me", "lit", "marks", "boons", "vis")], sorted(g.system("knowledge").known)]))
"""


def test_a_kept_run_comes_back_whole_in_another_python(tmp_path, monkeypatch):
    """A page that is opened again starts a new Python, and each one keeps its sets in an order of its own."""
    world = str(ROOT / "examples" / "world.json"), str(ROOT / "sample_vault")
    monkeypatch.setenv("HOME", str(tmp_path / "a"))
    k, state = Kept(*world), None
    for i in range(160):
        do = "new" if state and not state["alive"] else "explore" if i % 3 else "wait"
        state = json.loads(k.reply(json.dumps({"do": do})))["state"]
    k.session.close()
    seen = [subprocess.run([sys.executable, "-c", AGAIN, *world], input=k.kept(), text=True, capture_output=True, check=True, cwd=ROOT,
                           env={**os.environ, "HOME": str(tmp_path / seed), "PYTHONHASHSEED": seed}).stdout for seed in "1234"]
    assert len(set(seen)) == 1
    assert json.loads(seen[0])[0][:2] == [state["realm"], state["turn"]] and state["turn"] > 10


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


def chain(d, mark):
    """Twelve notes, each linking to the next, and one punctuation mark to change."""
    d.mkdir(exist_ok=True)
    for i in range(12):
        (d / f"N{i:02d}.md").write_text(f"An ordinary afternoon{'.' if i else mark}" + (f" [[N{i + 1:02d}]]" if i < 11 else ""), encoding="utf-8")
    return d


def test_moves_alone_do_not_make_a_run(tmp_path, monkeypatch):
    """The notes are read afresh at every start: the same moves on the same world file are another run once a note has changed.
    So whoever keeps moves has to know what they were played in."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    a, b, world = chain(tmp_path / "a", "."), chain(tmp_path / "b", "!"), str(tmp_path / "world.json")
    bake.main([str(a), "-q", "-o", world])

    def powers(notes):
        s = Kept(world, str(notes), json.dumps({"moves": [["wait", None]]})).session
        s.close()
        return {n: s.about(n, s.text(n)) for n in s.notes}
    was = powers(a)
    assert powers(a) == was != powers(b)


PAGE = """
import fs from "node:fs"; import { pathToFileURL } from "node:url"; import { webcrypto } from "node:crypto";
const [page, game, kept, breaks] = process.argv.slice(2), KEY = "vaultcrawl:run", held = new Map(kept ? [[KEY, kept]] : []), nodes = {}, seen = { played: null };
globalThis.crypto ??= webcrypto; console.warn = console.error = () => {};
const node = () => ({ style: { setProperty() {} }, classList: { add() {} }, hidden: true, textContent: "", append() {} });
Object.assign(globalThis, { onmessage: null, window: {}, localStorage: { getItem: k => held.get(k) ?? null, setItem: (k, v) => held.set(k, v), removeItem: k => held.delete(k) },
  location: { reload() { seen.reloaded = true; } }, document: { getElementById: i => nodes[i] ??= node(), createElement: node, querySelector: node, body: node() },
  fetch: async () => ({ ok: true, arrayBuffer: async () => new Uint8Array(fs.readFileSync(game + "/game.zip")).buffer }) });
globalThis.start = (run, told) => { if (breaks && run && JSON.parse(run).moves) throw Error("no"); seen.played = run ? JSON.parse(run) : {}; return { reply: () => "{}", kept: () => JSON.stringify({ left: seen.played.left ?? {}, moves: [...seen.played.moves ?? [], ["wait", null]] }) }; };
const box = {}; globalThis.Worker = function () { return Object.assign(box, { postMessage: d => ready.then(() => globalThis.onmessage({ data: d })) }); };
globalThis.postMessage = d => box.onmessage({ data: d });
const ready = import(pathToFileURL(page + "/worker.js"));
new Function(fs.readFileSync(page + "/index.html", "utf8").match(/<script type="module">([^]*)<[/]script>/)[1])();
const rest = () => new Promise(r => setTimeout(r, 150)); await ready; await rest();
if (seen.played) { await window.ask("{}"); }
seen.kept = held.has(KEY) ? JSON.parse(held.get(KEY)) : null; seen.says = nodes.what.textContent; seen.over = !nodes.over.hidden;
if (seen.over) { nodes.over.onclick(); seen.then = held.has(KEY) ? JSON.parse(JSON.parse(held.get(KEY)).run) : null; }
console.log(JSON.stringify(seen));
"""
NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="needs node")
def test_a_kept_run_is_only_played_back_in_the_game_it_was_played_in(tmp_path, monkeypatch):
    """The real page and the real worker, with the Python inside them stood in for. `old` and `new` differ by one punctuation mark in one note."""
    (py := tmp_path / "py").mkdir()
    for name in RUNS:
        (py / name).write_text("x")
    made = {}
    monkeypatch.setattr(online, "NOTES", tmp_path / "notes")
    for name, mark in (("old", "."), ("same", "."), ("new", "!")):
        chain(tmp_path / "notes", mark)
        build(tmp_path / name, py)
        (tmp_path / name / "package.json").write_text('{"type": "module"}')
        (tmp_path / name / "py" / "pyodide.mjs").write_text("export const loadPyodide = async () => ({ FS: { mkdirTree() {} }, unpackArchive() {}, runPython: () => globalThis.start });")
        made[name] = hashlib.sha256((tmp_path / name / "game.zip").read_bytes()).hexdigest()[:12]
    assert made["old"] == made["same"] != made["new"]
    (tmp_path / "page.mjs").write_text(PAGE)
    left, moves = {"graves.json": "[]"}, [["explore", None], ["wait", None]]

    def visit(page, game, kept, breaks=""):
        out = subprocess.run([NODE, str(tmp_path / "page.mjs"), str(tmp_path / page), str(tmp_path / game), kept and json.dumps(kept), breaks],
                             text=True, capture_output=True, timeout=60)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)
    run = dict(made=made["old"], run=json.dumps(dict(left=left, moves=moves)))
    assert visit("old", "old", run)["played"] == dict(left=left, moves=moves)
    assert visit("new", "new", dict(run=run["run"]))["played"]["moves"] == moves         # kept before there was a mark on it: opened, as ever
    # a new game was published; or it was while this page still lay in the browser's store, and only the game itself is new
    for page in ("new", "old"):
        s = visit(page, "new", run)
        assert s["played"] is None, f"the {page} page played the moves back in another game"
        assert s["kept"] == run and s["over"] and "changed" in s["says"]                 # nothing written over, and it says so
        assert s["then"] == dict(left=left) and s["reloaded"]                            # until you begin a new run; the graves stay
    assert visit("new", "new", dict(run, run=json.dumps(dict(left=left, moves=[]))))["played"] == dict(left=left, moves=[])     # no moves, nothing to ask
    s = visit("old", "old", run, "breaks")                                               # and one that cannot be played back is not thrown away either
    assert s["played"] is None and s["kept"] == run and s["then"] == dict(left=left)
    assert visit("old", "new", "")["kept"]["made"] == made["new"]                        # what is kept bears the mark of the game that really ran
