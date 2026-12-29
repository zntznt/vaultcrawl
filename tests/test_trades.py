"""What every trade has to leave alone: the ground tells the truth, there is a way out, and a run can be played back."""
import json
import os
import random
import subprocess
import sys

import pytest

from tests.test_relight import EXAMPLES, play, reader  # noqa: F401
from web.heavy import BURDENS
from web.relight import Relit
from web.toys import TOYS
from web.trades import TRADES

ROOT = EXAMPLES.parent


def all_are(monkeypatch, s, kinds, danger):
    """Every creature about is one of these kinds, and this hard."""
    look = lambda g, a: (kinds[sum(map(ord, str(a.source))) % len(kinds)], "")
    monkeypatch.setattr(Relit, "creature_look", look)
    for a in s.game.actors:
        if hasattr(a, "awake") and not a.is_boss:
            s.game._arm(a, danger)


@pytest.mark.parametrize("name", sorted(TRADES))
@pytest.mark.parametrize("burden", sorted(BURDENS))
def test_a_trade_and_a_burden_keep_out_of_each_others_pockets(play, monkeypatch, name, burden):  # noqa: F811
    """Both write what they know on the creature. A Plated Scribe once ended the game: they had one word for two things."""
    rng, s = random.Random(1), play()
    g = s.game
    all_are(monkeypatch, s, [name], 3)
    heavy = next(t for t in TOYS if t.name == "heavy")
    for a in list(g.holders.values()):
        if not getattr(a, "burden", ""):
            heavy.load(g, a, burden, set(g._room(a.source)))
        a.awake = True
    for _ in range(25):
        if g.alive:
            reader(s, rng)
            json.dumps(s.state())


@pytest.mark.parametrize("danger", [2, 5])
@pytest.mark.parametrize("name", [*sorted(TRADES), "all"])
def test_whoever_reads_the_ground_is_never_hit(play, monkeypatch, name, danger):  # noqa: F811
    fought = 0
    for seed in range(2):
        rng, s = random.Random(seed), play()
        g = s.game
        all_are(monkeypatch, s, sorted(TRADES) if name == "all" else [name], danger)
        for _ in range(150):
            if not g.alive or g.won:
                break
            assert g.fair() or g.knotted(), (seed, g.turn)
            reader(s, rng)
            fx = json.loads(json.dumps(s.state()))["fx"]
            fought += sum(f["t"] == "boom" for f in fx)
            assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in fx), (seed, g.turn)
    assert fought > 5


def test_a_run_is_the_same_whatever_the_hash_seed(tmp_path):
    code = ("import json, random, sys; from tests.test_relight import reader; from web.serve import Session; from web.relight import LAND\n"
            "s = Session(sys.argv[1], None, 'exploiter', False); g = s.game; g._go(LAND + g.m['first'][0]); r = random.Random(3)\n"
            "for _ in range(250): reader(s, r)\n"
            "print(json.dumps([g.turn, g.player.hp, [[a.name, a.x, a.y, a.hp] for a in g.actors]]))")
    world = tmp_path / "world.json"
    world.write_bytes((EXAMPLES / "world.json").read_bytes())
    out = set()
    for seed in ("1", "2"):
        r = subprocess.run([sys.executable, "-c", code, str(world)], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "HOME": str(tmp_path), "PYTHONPATH": os.pathsep.join([str(ROOT), *filter(None, sys.path)]), "PYTHONHASHSEED": seed})
        assert r.returncode == 0, r.stderr[-900:]
        out.add(r.stdout)
    assert len(out) == 1
