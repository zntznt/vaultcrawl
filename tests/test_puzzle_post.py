"""The letterboxes: what lies on one goes to the next he has not been to, never back to where it lay, and that holds wherever he is."""
import random

import pytest

from tests.folk_kit import scene, turn  # noqa: F401
from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.folk import PEOPLE
from web.marks import ACID, FIRE, ICE
from web.puzzles import PUZZLES
from web.puzzles.post import gap, played

ROUND = PUZZLES["post"]


@pytest.fixture
def laid(play, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PUZZLE", "post")

    def go(n=0):
        for i in range(8):
            g, o = ground(play, "post", n + i)
            if o:
                g.player.x, g.player.y = o["cord"]
                return g, o
    return go


def boards(n=6):
    from types import SimpleNamespace as N
    for i in range(n):
        o = ROUND.lay(N(level=N(toys={})), random.Random(i), (1, 1), ((7, 5), (5, 5))[i % 2], 1 + i % 3)
        if o:
            yield {**o, "hard": 1 + i % 3}


def test_what_lies_on_the_box_that_wants_it_goes_to_another_and_raising_flags_alone_does_nothing():
    had = 0
    for o in boards():
        had += 1
        k = range(len(o["boxes"]))
        for f in k:
            r = played(o, o["wants"], f, o["cord"])
            assert not r["right"] and all(a != b for a, b in r["ran"][:len(k) - 1])
        assert not ROUND.falls(o, o["start"], o["cord"])
    assert had >= 5


def test_a_round_is_the_same_whichever_way_he_comes_in():
    for o in boards():
        for f in range(len(o["boxes"])):
            assert len({str(played(o, o["start"], f, c)["ran"]) for c in o["tiles"][::7] if c not in o["boxes"] and c != o["box"]}) == 1


def test_it_can_be_done_as_laid_by_changing_two_or_three_of_them():
    from itertools import permutations
    for o in boards(4):
        k = range(len(o["boxes"]))
        few = [sum(a != b for a, b in zip(p, o["start"])) for p in permutations(o["start"]) for f in k if played(o, p, f, o["cord"])["right"]]
        assert few and 2 <= min(few) <= 3


def test_one_failed_round_shows_where_everything_has_to_lie():
    """Which box it goes to is a matter of where they stand, not of what it is: lay on each what the one it went to wants, raise the same flag, and it comes out."""
    done = 0
    for o in boards():
        for f in range(len(o["boxes"])):
            came = (r := played(o, o["start"], f, o["cord"]))["came"]
            if None not in came:
                done += 1
                assert played(o, [o["wants"][came.index(e)] for e in o["start"]], f, o["cord"])["right"], r
    assert done > 5


def test_in_the_real_world_the_flag_brings_him_and_a_right_round_opens_the_box(laid):
    g, o = laid()
    life = g.level.toys["life"]
    life["folk"][:] = [f for f in life["folk"] if f["k"] == "post"]
    for lying in (g.system("structures").crystals, g.level.bodies, g.system("decay").corpses, life["drops"]):
        lying.clear()                              # what lies about beside it he picks up as well, and then it is another round
    from itertools import permutations
    tray, flag = next((p, f) for p in permutations(o["wants"]) for f in range(len(p)) if played(o, p, f, o["cord"])["right"])
    c = o["boxes"][flag]
    g.player.x, g.player.y = next(t for t in o["tiles"] if gap(t, c) == 1 and g.level.walkable(*t))
    o["tray"] = [*tray]
    assert any(q[2] == ["puzzles", flag] for q in P.can(g))
    P.do(g, flag)
    assert o["flag"] == flag
    g.player.x, g.player.y = o["cord"]
    for _ in range(80):
        life["folk"][:] = [f for f in life["folk"] if f["k"] == "post"]
        life["drops"].clear()                      # a star may fall or a crystal grow any night, and he would take that along
        g.system("structures").crystals.clear()
        g.wait(False)
        if o["done"]:
            break
    assert o["done"] and g.level.walkable(*o["box"])


def test_hands_take_and_lay_and_the_cord_puts_all_of_it_back_and_leaves_you_what_is_yours(laid):
    g, o = laid()
    was, c = [*o["start"]], o["boxes"][0]
    x, y = g.player.x, g.player.y = next(t for t in o["tiles"] if gap(t, c) == 1 and g.level.walkable(*t))
    way = c[0] - x, c[1] - y
    assert ROUND.bump(g, o, c, way) and g.held == was[0] and o["tray"][0] is None and ROUND.moved(g, o)
    assert ROUND.bump(g, o, c, way) and g.held is None and o["tray"] == was and not ROUND.moved(g, o)
    yours = next(e for e in range(6) if e not in was)
    g.held = yours
    ROUND.bump(g, o, c, way)
    ROUND.undo(g, o)
    assert o["tray"] == was and g.held == yours, "yours comes back to your hand"
    g.held, o["tray"][1] = None, None                     # somebody carried it off
    ROUND.undo(g, o)
    assert o["tray"] == was and g.held is None and not ROUND.moved(g, o)


def test_what_lies_loose_there_is_taken_back_once_and_the_rest_is_left(laid):
    g, o = laid()
    e, free = o["start"][0], [c for c in o["tiles"] if g.level.walkable(*c) and c not in g.loads and c != o["cord"]][:2]
    o["tray"][0] = None
    for c in free:
        g.system("structures").crystals[c], g.level.bodies[c] = 0, e
    ROUND.undo(g, o)
    assert o["tray"] == o["start"] and sum(c in g.loads for c in free) == 1


def test_a_parcel_from_a_letterbox_can_be_named_in_any_world(laid):
    g, o = laid()
    him, w = ROUND.him(g), ROUND.look(g)
    g.folk_post = dict(e=ICE, by=("box", 9), to=None, heard=[])
    assert "from a letterbox" in PEOPLE["post"].says(w, him)


def test_nonsense_from_a_page_does_nothing(laid):
    g, o = laid()
    for arg in (None, "0", 99, -1, [], {}, 1.0, True):
        P.do(g, arg)
    assert o["flag"] is None and o["tray"] == o["start"]


def test_if_there_is_no_postman_it_says_so_and_no_flag_is_offered(laid):
    g, o = laid()
    life = g.level.toys["life"]
    life["folk"][:] = [f for f in life["folk"] if f["k"] != "post"]
    c = o["boxes"][0]
    g.player.x, g.player.y = next(t for t in o["tiles"] if gap(t, c) == 1 and g.level.walkable(*t))
    assert "no letter carrier" in ROUND.says(g, o) and not any(q[1] == "use" for q in ROUND.can(g, o))


def test_away_from_any_letterbox_he_does_the_same(scene):  # noqa: F811
    """What is nearest to him first; and it goes to the nearest he has not been to, never to the one it lay by."""
    g, w, (post, cook, tailor, chart) = scene(("post", -3, 1), ("cook", -4, 0), ("tailor", 0, 4), ("chart", 4, -2), only="post")
    near, far = (w.me[0] - 4, w.me[1] + 1), (w.me[0] + 3, w.me[1] + 3)
    w.lay(near, ICE)
    w.lay(far, FIRE)
    PEOPLE["post"].bag(w, post)
    for _ in range(4):
        turn(g)
        if g.folk_post["e"] is not None:
            break
    assert g.folk_post["e"] == ICE and g.folk_post["by"] == "cook"
    assert PEOPLE["post"].next(w, post)[0] == "tailor"
    assert ACID not in g.loads.values()
