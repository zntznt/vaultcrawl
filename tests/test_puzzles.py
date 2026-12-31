"""What every puzzle owes you, whichever it is: clear ground, a way round, a box that opens once, a cord that puts it back, and the same again for the same seed."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.puzzles import PUZZLES, Puzzle
from web.relight import LAND
from web.toys import TOYS

P = next(t for t in TOYS if t.name == "puzzles")
REAL = [k for k, p in PUZZLES.items() if type(p).lay is not Puzzle.lay]


class Plate(Puzzle):
    """The least there can be: stand on it."""
    name = word = "plate"

    def lay(self, g, rng, at, size, hard):
        return dict(box=(at[0] + 4, at[1]), cord=at, plate=(at[0] + 3, at[1] + 2))

    def turn(self, g, o):
        return (g.player.x, g.player.y) == o["plate"]


def ground(play, k, n=0):  # noqa: F811
    g = play().game
    lands = [r for r in sorted(g.lands) if not g.lands[r]["still"]]
    g._go(LAND + lands[n % len(lands)])
    return g, next((o for o in P.those(g) if o["k"] == k), None)


def test_the_box_opens_once_and_gives_once(play, monkeypatch):  # noqa: F811
    monkeypatch.setitem(PUZZLES, "plate", Plate())
    monkeypatch.setenv("PUZZLE", "plate")
    g, o = ground(play, "plate")
    assert o and not g.level.walkable(*o["box"])
    g.player.x, g.player.y = o["plate"]
    P.turn(g)
    assert o["done"] and g.level.walkable(*o["box"])
    for _ in range(2):
        P.entered(g, o["box"])
    assert o["taken"] and sum(f["t"] == "puzzle" and f["what"] == "find" for f in g.fx) == 1


@pytest.mark.parametrize("k", REAL)
def test_it_stands_on_clear_ground_and_shuts_nobody_in(play, monkeypatch, k):  # noqa: F811
    monkeypatch.setenv("PUZZLE", k)
    had = 0
    for n in range(4):
        g, o = ground(play, k, n)
        if not o:
            continue
        had += 1
        shut, far = P.solid(g), g._reach((g.player.x, g.player.y))
        assert o["box"] in o["tiles"] and set(shut) <= set(o["tiles"])
        assert not set(o["tiles"]) & (set(g.steps) | set(g._gates))
        rim = [c for c in o["tiles"] if c not in shut]
        assert rim and all(c in far for c in rim), "somewhere in it you cannot get to, or out of"
        json.dumps(P.show(g, set(o["tiles"])))
        assert PUZZLES[k].says(g, o)
    assert had, "it is never laid"


@pytest.mark.parametrize("k", REAL)
def test_the_same_seed_lays_the_same(play, monkeypatch, k):  # noqa: F811
    monkeypatch.setenv("PUZZLE", k)
    assert repr(ground(play, k)[1]) == repr(ground(play, k)[1])


@pytest.mark.parametrize("k", REAL)
def test_doing_nothing_does_not_open_it(play, monkeypatch, k):  # noqa: F811
    monkeypatch.setenv("PUZZLE", k)
    g, o = ground(play, k)
    for _ in range(40):
        P.turn(g)
    assert not o or not o["done"]
