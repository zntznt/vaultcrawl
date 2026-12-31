"""The wound-up figure: it can be done as laid, the cord puts it back, nobody is shut in, and what it does is what the creatures do."""
import random
from collections import Counter

import pytest

from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.puzzles import PUZZLES
from web.puzzles.steps import CLOCK, WANT, Mat, add, gap
from web.toys import TOYS

D = PUZZLES["steps"]


def alone(ask):
    def go(g, o):
        was, g.actors = g.actors, []
        try:
            return ask(g, o)
        finally:
            g.actors = was
    return go


@pytest.fixture(params=[(n, hard) for hard in (1, 2, 3) for n in (0, 1, 2)], ids=str)
def laid(request, play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "steps")
    n, hard = request.param
    monkeypatch.setattr("web.toys.puzzles.min", lambda *a: hard - 1, raising=False)      # the only `min(2, ...)` of the laying
    g, o = ground(play, "steps", n)
    if not o:
        pytest.skip("no room in this world")
    assert o["hard"] == hard
    monkeypatch.setattr(type(next(t for t in TOYS if t.name == "hunters")), "turn", lambda self, g: None)      # nobody is sent after you
    monkeypatch.setattr(next(t for t in TOYS if t.name == "life"), "turn", lambda g: None)      # and nobody drops anything on the mat: it would go off under the figure
    for name in ("turn", "settled"):                  # and whoever walks in is not there for the figure, which goes for whoever is nearest
        monkeypatch.setattr(D, name, alone(getattr(D, name)))
    g.actors.clear()
    g.player.x, g.player.y = o["cord"]
    return g, o


def mat(g, o):
    return Mat(g, [c for c in o["tiles"] if c != o["box"] and c not in o["walls"]], o["first"])


def go(g, o, y):
    g.actors.clear()
    me = (g.player.x, g.player.y)
    g.wait(False) if y == me else g.try_move(y[0] - me[0], y[1] - me[1])
    assert (g.player.x, g.player.y) == y
    if o["commit"] == 1 and not o["paper"]:           # it has run into something and loses a turn: so may you
        g.wait(False)


def test_it_can_be_done_as_laid_and_not_at_the_first_try(laid):
    g, o = laid
    m = mat(g, o)
    turns, way = m.play((o["start"], o["cord"], "o", 0), 40, o["stand"])[o["stand"]]
    assert turns <= WANT[o["hard"]][3] and o["stand"] not in m.leads(o["start"])
    for i, y in enumerate(way):
        assert not o["done"], i
        paw = D.shows(g, o)["foot"]
        go(g, o, y)
        assert not paw or tuple(paw[0]) == o["at"]    # the paw said so, wherever you stood
    assert o["done"] and o["at"] == o["stand"]


def test_the_sum_is_the_game(laid):
    """Any walk at all: what `Mat` says would happen is what happens."""
    g, o = laid
    m, s, dice = mat(g, o), (o["start"], o["cord"], "o", 0), P.rng(g, "test")
    for _ in range(60):
        ways = m.after(s)
        if not ways or o["done"]:
            break
        was = s
        y, s = dice.choice(ways)
        go(g, o, y)
        assert o["at"] == s[0], (was, y, s, o)


def test_paper_does_no_harm_and_sends_it_back(laid):
    g, o = laid
    o["at"], hp, me = next(c for c in o["tiles"] if c not in D.solid(g, o) and c != o["cord"] and gap(c, o["cord"]) == 1), g.player.hp, o["cord"]
    seen = 0
    for _ in range(12):
        g.wait(False)
        seen = max(seen, len(o["paper"]))
        assert me == (g.player.x, g.player.y)
    assert seen and o["at"] in (o["start"], *m_near(o)) and g.player.hp >= hp and not g.marks


def m_near(o):
    return [add(o["start"], d, n) for d in CLOCK for n in (1, 2)]


def test_the_cord_puts_it_back_and_makes_a_new_one(laid):
    g, o = laid
    P.blown(g, {o["at"]: (5, 1, 0, False)})
    assert o["torn"] and "pieces" in D.says(g, o) and P.corded(g) is o and o["at"] not in D.solid(g, o)
    assert P.act(g) and not o["torn"] and o["at"] == o["start"] and not D.moved(g, o)
    g.player.x, g.player.y = o["start"]               # and if you stand in its place, it waits until you have gone
    o["at"] = o["stand"]
    D.undo(g, o)
    assert o["at"] == o["stand"] and o["late"]
    g.player.x, g.player.y = o["cord"]
    D.settled(g, o)
    assert o["at"] == o["start"] and not o["late"]


def test_it_cannot_shut_you_in(laid):
    g, o = laid
    for c in [c for c in o["tiles"] if c != o["box"] and c not in o["walls"] and c != o["cord"]]:
        o["at"] = c
        far = g._reach(o["cord"])
        assert all(t in far for t in o["tiles"] if t not in P.solid(g))


def test_a_creature_steps_the_same_way(laid):
    """What it teaches holds in a fight: the same blows by a real one, aimed at the same square, send it to the same place."""
    from web.toys.feet import Feet
    g, o = laid
    m, f, hits = mat(g, o), o["start"], Counter()
    from runtime.entities import Actor
    a = Actor(*f, "&", "somebody", 30, 30, 4)
    o["torn"] = True                                  # out of the way
    g.actors.append(a)
    for you in sorted(m.floor - {f}):
        for shape in ("lance", o["first"]):
            if m.blow(shape, f, you):
                a.blow, a.goal, a.foot = shape, you, Feet._way(g, a, shape, you)
                w = Feet._goes(g, a, a.foot, (-99, -99))
                to = m.goes(f, m.way(shape, f, you), o["cord"])      # where you stand
                if to != (w or {"to": f})["to"]:
                    assert w["to"] not in o["tiles"]  # a creature is not kept on the mat
                hits[shape] += 1
    assert len(hits) == 2


def test_two_are_not_the_same(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "steps")
    monkeypatch.setattr(P, "rng", lambda g, salt="": random.Random(f"{dice.random()}{salt}"))
    dice = random.Random(1)
    all_ = [o for n in range(8) if (o := ground(play, "steps", 0)[1])]
    assert len({(o["stand"][0] - o["start"][0], o["stand"][1] - o["start"][1]) for o in all_}) > len(all_) // 2
