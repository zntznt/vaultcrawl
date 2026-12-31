"""All in one go: it can be done as it lies, not with fewer shoves, and what it teaches is what the game does everywhere."""
import random

import pytest

from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.marks import ELEMENTS
from web.puzzles import PUZZLES
from web.puzzles.shove import Board
from web.serve import DIRS
from web.toys import TOYS


@pytest.fixture
def laid(play, monkeypatch):  # noqa: F811
    """Some of them, with nobody about."""
    monkeypatch.setenv("PUZZLE", "shove")
    out = []
    for n in range(4):
        g, o = ground(play, "shove", n)
        if o:
            alone(g)
            out.append((g, o))
    assert out, "it is never laid"
    return out


def alone(g):
    g.actors[:] = [a for a in g.actors if a in g.holders.values()]      # they sleep in their rooms, and if they were gone it would be lit
    g.level.toys["life"].update(folk=[], drops=[])
    g.wait(False)                                              # nobody has a hand on a crystal the moment they come in


def shove(g, move):
    (c, way, to, pulled), g.fx = move, []
    g.player.x, g.player.y = to if pulled else (c[0] - way[0], c[1] - way[1])
    w = g.heft(*way)
    assert w and w["at"] == c and w["to"] == to and (w["kind"] == "pull") == pulled
    g.shove(*way)


def rest(g, n=9):
    for _ in range(n):
        g.fx = []
        g.wait(False)


def test_it_can_be_done_as_it_lies_and_it_hurts_nobody(laid):
    for g, o in laid:
        hp = g.player.hp
        for k, move in enumerate(o["way"]):
            assert not o["went"], "it went off too soon"
            shove(g, move)
            assert o["used"] == k + 1
        rest(g)
        assert o["done"] and g.level.walkable(*o["box"]) and g.player.hp == hp


def test_there_is_something_to_work_out(laid):
    for g, o in laid:
        b = Board(g)
        assert not list(b.ways(o["lie"], o["most"] - 1)) and o["best"] <= o["n"] - 2
        first = next(m for m in b.shoves(o["lie"], True) if b.after(o["lie"], m)[1])      # the two of a colour, brought together at once
        shove(g, first)
        rest(g)
        assert 2 <= o["went"] < o["n"] and not o["done"] and f"{o['went']} went" in PUZZLES["shove"].says(g, o)


def test_no_two_alike(laid):
    seen = {g.land: str(o["way"]) for g, o in laid}
    assert len({*seen.values()}) == len(seen) > 1


def test_the_cord_puts_all_of_it_back(laid):
    for g, o in laid:
        start, lie = [*o["start"]], dict(o["lie"])
        at = min(lie)
        g.player.x, g.player.y = at                            # one goes into your pocket
        assert g.take() and g.held == lie[at] and o["hand"] == lie[at]
        g.player.x, g.player.y = o["cord"]
        assert P.act(g) and g.held is None and o["lie"] == lie and all(g.loads[i, j] == e for i, j, e in start)
        assert not P.act(g)                                    # there is nothing to put back
        shove(g, next(m for m in Board(g).shoves(lie, True) if Board(g).after(lie, m)[1]))
        rest(g)
        g.system("reactions").add_prop(*at, "wet")             # as water leaves it
        g.held = 0                                             # and this one is yours
        g.player.x, g.player.y = o["cord"]
        assert P.act(g) and g.held == 0 and o["lie"] == lie and not o["used"] and not o["went"] and not g.wet() & {*o["tiles"]}
        for move in o["way"]:
            shove(g, move)
        rest(g)
        assert o["done"]


def test_more_shoves_than_it_allows_do_not_open_it(laid):
    g, o = laid[0]
    o["used"] = 1
    for move in o["way"]:
        shove(g, move)
    rest(g)
    assert o["went"] == o["n"] and not o["done"]


def test_what_is_offered_is_what_happens(laid):
    for g, o in laid:
        offers = []
        for c in sorted(o["lie"]):
            for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                at = c[0] + i, c[1] + j
                if g.level.walkable(*at):
                    g.player.x, g.player.y = at
                    offers += [(at, *q) for q in PUZZLES["shove"].can(g, o)]
        assert offers and all(q[2] == "shove" and any(e in q[4] for e in ELEMENTS) for q in offers)
        (g.player.x, g.player.y), _, _, way, words, _ = offers[-1]
        w, was = g.heft(*DIRS[way]), dict(o["lie"])
        g.fx = []
        g.shove(*DIRS[way])
        assert o["used"] == 1 and (w["to"] in o["lie"] or "both go off" in words) and o["lie"] != was


def test_it_holds_on_any_other_ground(play):  # noqa: F811
    """The same crystals strewn about elsewhere, in the open: what the puzzle reckons is what goes off."""
    many = 0
    for seed in range(6):
        g = play().game
        lands = [r for r in sorted(g.lands) if not g.lands[r]["still"]]
        g._go("land:" + lands[seed % len(lands)])
        alone(g)
        g.rigs.clear()                                         # a blast sets a machine off as well: not what is asked here
        for c in list(g.loads):
            g.system("structures").crystals.pop(c, None), g.level.bodies.pop(c, None)
        rng, b = random.Random(seed), Board(g)
        far = g._reach((g.player.x, g.player.y))
        mid = rng.choice(sorted(c for c in far if sum(d in far for d in [(c[0] + i, c[1] + j) for i in range(-3, 4) for j in range(-3, 4)]) > 30))
        near = [c for c in sorted(far) if max(abs(c[0] - mid[0]), abs(c[1] - mid[1])) < 5 and b.free(c) and c not in g.wet()]
        lie = dict(zip(rng.sample(near, 6), rng.sample(range(6), 6)))
        for c, e in lie.items():
            g.system("structures").crystals[c], g.level.bodies[c] = 0, e
        g.player.x, g.player.y = max(far, key=lambda c: (max(abs(c[0] - mid[0]), abs(c[1] - mid[1])), c))
        g.wait(False)
        first = min(lie)
        said = {c for link in b.goes(lie, [first]) for c in link}
        g._burst(first, ride=False)
        went = set()                                           # a blast may leave something new lying where one went off
        for _ in range(14):
            went |= {c for c in lie if c not in g.loads}
            rest(g, 1)
        assert went == said, (seed, first, lie, said, g.country())
        many += len(said) > 1
    assert many


def test_what_lies_there_comes_back_into_the_count(laid):
    """Somebody takes one away, and lays it down again on this ground."""
    g, o = laid[0]
    (c, e), shards = min(o["lie"].items()), g.system("structures").crystals
    del shards[c], g.level.bodies[c]
    rest(g, 1)
    assert o["lost"] == [e] and "carried it off" in PUZZLES["shove"].says(g, o)
    to = next(t for t in o["tiles"] if g.level.walkable(*t) and t not in g.loads and not Board(g).meets({**o["lie"], t: e}, t))
    shards[to], g.level.bodies[to] = 0, e
    rest(g, 1)
    assert not o["lost"] and o["lie"][to] == e


def test_it_is_a_toy_like_the_others():
    assert any(t is P for t in TOYS) and PUZZLES["shove"].word


def test_nobody_takes_one_from_under_your_hands(play, monkeypatch):  # noqa: F811
    """Everybody is about. While you stand there all of it stays, and once you are gone it is theirs like anything else."""
    monkeypatch.setenv("PUZZLE", "shove")
    g, o = ground(play, "shove")
    floor = g.level.toys["life"]["floor"]
    g.player.x, g.player.y = o["cord"]
    g.wait(False)
    assert not floor & {*o["lie"]} and floor & {*o["tiles"]}
    g.player.x, g.player.y = min(floor - {*o["tiles"]})
    g.wait(False)
    assert floor >= {*o["lie"]}
