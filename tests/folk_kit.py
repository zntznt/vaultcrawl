"""A piece of open ground with whom you like on it, for the tests of the ten people. Runs with the small example, which every machine can read."""
import shutil
from pathlib import Path

import pytest

from web.folk import PEOPLE
from web.relight import LAND
from web.serve import Session
from web.toys import TOYS, life

ROOT = Path(__file__).resolve().parent.parent
LIFE = next(t for t in TOYS if t.name == "life")


@pytest.fixture
def scene(tmp_path, monkeypatch):
    """scene("post", ("cook", 3, 0)): (game, look, [folk]) with you on open ground, nobody else about, no marks; the first two steps east of you, others at an offset."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(next(t for t in TOYS if t.name == "hunters"), "turn", lambda g: None)

    def go(*who, room=4, only=None):
        for k, p in PEOPLE.items() if only else ():      # only this one has a will of their own: the others are stood there
            if k != only:
                for what in ("live", "danger", "caught"):
                    monkeypatch.setattr(p, what, lambda *a: False)
        with monkeypatch.context() as bare:        # no puzzle cuts its clearing into this ground
            puzzles = next(t for t in TOYS if t.name == "puzzles")
            bare.setattr(puzzles, "place", lambda g, rooms: puzzles.at(g).update(list=[]))
            g = Session(str(shutil.copy(ROOT / "examples" / "world.json", tmp_path)), None, "exploiter", False).game
            g._go(LAND + g.m["first"][0])
        s = LIFE.at(g)
        dark = {c for n in g.holders for c in g._room(n)}
        g.actors.clear()
        g.holders.clear()                          # or every room would light in the same turn
        for lying in (g.marks, g.system("structures").crystals, g.system("flora").plants, g.system("decay").corpses, g.level.bodies, g.level.rigs):
            lying.clear()
        floor = s["floor"] - dark - set(g._gates) - set(g.steps)
        near = lambda c, r: [(c[0] + i, c[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1)]
        c = next(c for r in range(room, 1, -1) for c in sorted(floor) if all(n in floor for n in near(c, r)))
        s.update(folk=[], drops=[], news=[], due=1 << 20, held=-1, me=c, was=c, still=0, run=0, hid=0, maps={})
        g.player.x, g.player.y = c
        g._eyes, g.fx, g.shown = set(near(c, 9)), [], None
        out = []
        for i, k in enumerate(who):
            k, x, y = k if isinstance(k, tuple) else (k, 2 + i, 0)
            out.append(life.add(s, k, (c[0] + x, c[1] + y), want=None))
        return g, life.Turn(g, s).begin(), out
    return go


def turn(g):
    """One turn of the life here, and nothing else."""
    g.turn += 1
    LIFE.turn(g)


def offers(g):
    return {o[4]: o for o in LIFE.deeds(g)}
