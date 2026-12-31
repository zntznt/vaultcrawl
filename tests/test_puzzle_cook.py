"""The shut mouth: one soup and no other. That it can be done whatever the cook takes, that the cord is honest, and that his pot counts here as it does anywhere."""
import random
from collections import Counter
from itertools import product

import pytest

from tests.folk_kit import LIFE, scene, turn  # noqa: F401
from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.folk import PEOPLE, mind
from web.folk.cook import COOKS, FULL
from web.toys import TOYS
from web.puzzles.cook import LATE, NEVER, Pot, alone, deal, less, needs, put, takes, worth

POT, COOK = Pot(), PEOPLE["cook"]
DEALS = [(hard, n, deal(random.Random(n), hard)) for hard in (1, 2, 3) for n in range(25)]


@pytest.fixture
def laid(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "cook")
    for n in range(6):
        g, o = ground(play, "cook", n)
        if o:
            g.actors.clear()
            return g, o, POT.cook(g)
    raise AssertionError("it is never laid")


def test_the_reckoning_is_the_cooks_own(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 1, 1))             # on open ground, where there is no puzzle
    f["pot"] = (f["at"][0] + 1, f["at"][1])
    for kinds in product(range(6), repeat=4):
        f["in"], mine = [], ()
        for e in kinds:
            COOK.put(w, f, e)
            mine = put(mine, e)
        assert tuple(sorted(f["in"])) == mine


@pytest.mark.parametrize("hard,n,dealt", DEALS)
def test_it_can_be_done_whatever_he_takes(hard, n, dealt):
    want, kinds = dealt
    begin = min(kinds, key=lambda e: needs((e,), less(kinds, e), 0, want))

    def done(pot, left, late, cooks):
        if not cooks:
            return all(done(put(pot, e), less(left, e), 0, len(put(pot, e)) >= COOKS) for e in takes(pot, left))
        assert len(pot) <= FULL
        if worth(pot) == want:
            return True
        e = min(left, key=lambda e: needs(put(pot, e), less(left, e), late + 1, want))
        return late < LATE and done(put(pot, e), less(left, e), late + 1, True)
    assert done((begin,), less(kinds, begin), 0, False)
    assert all(want not in alone((e,), less(kinds, e)) for e in kinds), "it falls to whoever only begins"


def test_no_two_ask_for_the_same_every_time():
    assert all(len({d[0] for h, _, d in DEALS if h == hard}) >= 3 for hard in (1, 2, 3))
    assert max(Counter(d for _, _, d in DEALS).values()) <= 3


def test_he_waits_for_you_and_begins_once_you_have(laid):
    g, o, f = laid
    LIFE.at(g)["folk"][:] = [f]                    # a rat would not wait
    g.player.x, g.player.y = o["cord"]
    lay = dict(o["stock"])
    for _ in range(12):
        turn(g)
    assert not f["in"] and all(g.loads.get(c) == e for c, e in lay.items()) and not POT.moved(g, o)
    f["in"] = [lay[min(lay)]]
    for _ in range(40):
        turn(g)
        if f.get("stage"):
            break
    assert f["stage"] == "cook"


def serve(g, o, f):
    """With his own hands and mine, by the offers of the game; only my walking is left out."""
    want, late = tuple(o["want"]), 0
    for _ in range(60):
        if P.turn(g) or o["done"] or f.get("stage") == "serve":
            return
        pot, lie = tuple(sorted(f["in"])), {c: e for c, e in g.loads.items() if c in o["tiles"]}
        left, cooks = tuple(sorted(lie.values())), f.get("stage") == "cook"
        if (not pot or cooks) and f.get("e") is None and worth(pot) != want:
            e = min(sorted({*left}), key=lambda e: needs(put(pot, e), less(left, e), late + cooks, want))
            assert needs(put(pot, e), less(left, e), late + cooks, want) < NEVER
            late += cooks
            del g.system("structures").crystals[(c := min(c for c in lie if lie[c] == e))]
            del g.level.bodies[c]
            g.held, (g.player.x, g.player.y) = e, f["at"]
            next(d for d in LIFE.deeds(g) if "into the cook's pot" in d[4])[5]()
        g.player.x, g.player.y = o["cord"]         # and out of his way again
        turn(g)


def test_it_opens_to_that_soup_in_the_game_itself(laid):
    g, o, f = laid
    serve(g, o, f)
    P.turn(g)
    assert o["done"] and o["last"] == tuple(o["want"]) == (len(f["in"]), f["n"])


def test_any_other_soup_and_any_other_place_leave_it_shut(laid):
    g, o, f = laid
    f.update(stage="serve", n=1)
    f["in"] = [3] * (o["want"][0] % FULL + 1)
    P.turn(g)
    assert not o["done"] and o["last"] and "The last one was" in POT.says(g, o)
    n, k = o["want"]
    f["in"], o["smelt"] = [0, 2, 3, 4][:k] + [2] * (n - k), 0
    f["pot"] = (o["pot"][0] + 1, o["pot"][1])
    P.turn(g)
    assert not o["done"]
    f["pot"] = o["pot"]
    P.turn(g)
    assert o["done"]


def test_the_cord_puts_all_of_it_back_and_what_is_yours_stays_yours(laid):
    g, o, f = laid
    shards, bodies, lay = g.system("structures").crystals, g.level.bodies, dict(o["stock"])
    (a, ea), (b, eb), *_ = o["stock"]
    mine = next(e for e in range(6) if e not in lay.values()) if len({*lay.values()}) < 6 else ea
    g.held = mine
    POT.settled(g, o)
    g.player.x, g.player.y = a
    g.take()                                       # yours lies there now, and theirs is in your hand
    POT.settled(g, o)
    assert g.held == ea and bodies[a] == mine
    del shards[b], bodies[b]                       # and one has been carried off
    f.update({"in": [eb], "stage": "cook", "t": 3})
    assert POT.moved(g, o)
    POT.undo(g, o)
    assert {c: e for c, e in g.loads.items() if c in o["tiles"]} == lay
    assert g.held == mine and not f["in"] and not f["stage"] and f["pot"] == o["pot"] and not POT.moved(g, o)
    at = next(t for t in TOYS if t.name == "lines")
    at.turn(g)
    assert not g.marks and not g.sown and {c: e for c, e in g.loads.items() if c in o["tiles"]} == lay      # nothing went off by it


def test_nothing_of_a_colour_lies_in_one_line(laid):
    _, o, _ = laid
    assert not any(e == k and c != d and (c[0] == d[0] or c[1] == d[1]) for c, e in o["stock"] for d, k in o["stock"])


def test_what_it_wants_is_in_sight_from_all_of_its_ground(laid):
    _, o, _ = laid
    assert all(abs(c[1] - o["box"][1]) <= 3 for c in o["tiles"]) and o["cord"] != o["box"]


def test_what_you_stand_beside_he_leaves_to_you_and_says_so(laid):
    g, o, f = laid
    LIFE.at(g)["folk"][:] = [f]
    g.player.x, g.player.y = o["pot"]
    f["in"], mind(g, "cook")["you"] = [o["stock"][0][1]], 1
    said = []
    for _ in range(9):
        g.fx = []
        turn(g)
        said += [e.get("cry") for e in g.fx or ()]
    assert "yours?" in said and "he leaves to you" in POT.says(g, o) and len(f["in"]) == 1
    g.player.x, g.player.y = max(o["tiles"], key=lambda c: abs(c[0] - o["pot"][0]) + abs(c[1] - o["pot"][1]))
    for _ in range(12):
        turn(g)
    assert len(f["in"]) > 1


def test_it_never_asks_for_what_he_wants_for_himself():
    for e in range(6):
        for hard in (1, 2, 3):
            want, kinds = deal(random.Random(e), hard, e)
            assert e not in kinds and want not in alone((kinds[0],), less(kinds, kinds[0]))


def test_without_a_cook_it_says_so(laid):
    g, o, f = laid
    mind(g, "cook")["you"] = -2
    assert "does not let you near" in POT.says(g, o)
    LIFE.at(g)["folk"].remove(f)
    assert "no cook here any more" in POT.says(g, o) and not POT.moved(g, o)
    POT.undo(g, o)
    assert not POT.turn(g, o)
