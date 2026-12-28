"""A sigil set down on the ground: what it does to the marks, that nothing shown is ever untrue, and who minds it."""
import random

import pytest

from tests.test_relight import arena, play, reader, safe  # noqa: F401
from web.figures import CLOCK
from web.marks import CHARGE, FIRE, ICE, ORTH, PLAIN, add, forecast
from web.relight import LAND, gap
from web.toys.sigils import KINDS, WAYS, Sigils
from web.trades import TRADES

T = Sigils()


def give(g, *kinds, left=2):
    g.system("sigils").slots[:] = [dict(note="", role="", ability=k, base=k, durability=left, quality=0) for k in kinds]


def stand(g, at, kind, left=2):
    T.at(g)[at] = dict(note="", role="", ability=kind, base=kind, durability=left, quality=0)
    g._legislate()


def booms(g):
    return [{(t[0], t[1]): t[2] for t in f["tiles"]} for f in g.fx if f["t"] == "boom"]


def test_with_nothing_set_down_the_law_is_what_it_was(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    g._legislate()
    assert len(g.law) == len(PLAIN) and T.show(g, set()) is not None      # you begin with one in your hand
    stand(g, (x, y), "Ward")
    assert len(g.law) == len(PLAIN) + 1
    T.at(g).clear()
    g._legislate()
    assert len(g.law) == len(PLAIN)


def test_a_ward_between_you_sends_it_back(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    give(g, "Ward")
    add(g.marks, (x + 1, y), FIRE, 7, 1)
    key, verb, arg, words, hot = T.strike(g)[0]
    assert (verb, arg, words, hot) == ("use", ["sigils", ["Ward", "l"]], "Set the Ward down: does 7, and you are clear", True)
    life, turn = a.hp, g.turn
    T.do(g, arg[1])
    assert g.turn == turn + 1 and a.hp == life - 7 and g.player.hp == g.player.max_hp
    assert T.at(g)[x + 2, y]["durability"] == 1 and not g.system("sigils").slots      # it stood one blast


def test_a_mark_goes_across_only_when_it_is_due(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    stand(g, (x + 2, y), "Ward")
    add(g.marks, (x + 1, y), FIRE, 7, 3)
    ahead = g.ahead()
    assert [set(t for t in gone if t[1] == y) for gone in ahead] == [set(), set(), {(x + 3, y)}]
    g.wait()
    g.wait()
    assert a.hp == 200 and g.ahead()[0] == ahead[2]
    g.wait()
    assert a.hp == 193


def test_two_wards_hand_it_along_and_an_echo_throws_it_back(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    g.actors.clear()
    stand(g, (x + 1, y), "Ward")
    stand(g, (x + 4, y), "Ward")
    add(g.marks, (x, y), FIRE, 3, 1)               # across the first to x+2, and across the second from there to x+6
    assert set(g.ahead()[0]) == {(x + 6, y)}
    T.at(g).clear()
    stand(g, (x + 3, y), "Ward", 9)
    stand(g, (x + 3, y + 1), "Echo", 9)
    g.marks = {}
    add(g.marks, (x + 2, y), FIRE, 3, 1)
    assert [list(gone) for gone in g.ahead()] == [[(x + 4, y)], [(x + 2, y)]]


def test_a_recall_gathers_and_whoever_is_shoved_onto_it_has_all_of_it(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    stand(g, (x + 4, y), "Recall")
    a.x = x + 3
    g.player.x = x + 2
    add(g.marks, (x + 2, y), FIRE, 3, 2)
    add(g.marks, (x + 5, y), CHARGE, 3, 2)
    add(g.marks, (x + 5, y + 1), CHARGE, 3, 2)
    assert set(g.ahead()[1]) == {(x + 4, y)} and g.ahead()[1][x + 4, y][0] == 18
    a._staggered = 9
    g.wait()
    w = g.heft(1, 0)
    assert w["to"] == (x + 4, y) and w["gain"] == 18      # the page says so before you do it
    g.shove(1, 0)
    assert a.hp == 200 - 18


def test_an_echo_says_it_twice_and_only_twice(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    stand(g, (x + 3, y + 1), "Echo", 9)
    add(g.marks, (x + 3, y), FIRE, 5, 1)
    assert [gone.get((x + 3, y), (0,))[0] for gone in g.ahead()] == [5, 5]
    a._staggered = 9
    g.wait()
    g.wait()
    g.wait()
    assert a.hp == 190 and not g.marks


def test_a_rally_cuts_an_attack_short(play):  # noqa: F811
    def turns(rally):
        g, a, (x, y) = arena(play)
        a.kind, a.open, a.score, a.wind = "none", 0, [("wall", FIRE), ("wall", CHARGE)], None
        if rally:
            stand(g, (x + 1, y + 1), "Rally", 9)
        n = 0
        while not a.open:
            g.wait()
            n += 1
            assert n < 9
        return n
    assert turns(True) == turns(False) - 1


def test_a_phase_puts_it_where_you_stood(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    give(g, "Phase")
    a.open, a.score, a.commit = 0, [("wall", FIRE), ("wall", FIRE)], 0
    a.kind = "none"
    g.wait()
    assert a.wind and g.marks[x + 1, y][1] == 2
    offer = T.strike(g)[0]
    assert "takes your place, on the" in offer[3] and offer[4]
    T.do(g, offer[2][1])
    assert (a.x, a.y) == (x + 1, y) and (g.player.x, g.player.y) == (x + 3, y)
    life = a.hp
    g.try_move(0, 1) if g.ahead()[0].get((x + 3, y), (0,))[0] else g.wait()
    assert a.hp < life and g.player.hp == g.player.max_hp


def test_it_stands_as_many_blasts_as_it_says_and_the_ground_knows(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    g.actors.clear()
    stand(g, (x + 3, y), "Ward", 1)
    add(g.marks, (x + 2, y), FIRE, 5, 1)
    add(g.marks, (x + 2, y + 1), CHARGE, 5, 3)
    ahead = g.ahead()
    assert set(ahead[0]) == {(x + 4, y)} and set(ahead[2]) == {(x + 2, y + 1)}      # it is gone by then
    g.player.x = x
    g.wait()
    assert not T.at(g) and g.ahead()[1:] == ahead[2:]


def test_step_onto_it_and_you_have_it_back(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    a.awake = False
    give(g)
    stand(g, (x, y), "Echo", 2)
    g.try_move(-1, 0)
    assert not T.at(g) and g.system("sigils").slots[0]["base"] == "Echo" and len(g.law) == len(PLAIN)


def test_they_go_for_it_when_it_is_nearer(play):  # noqa: F811
    g, a, (x, y) = arena(play)
    a.kind, a.open, a.score = "none", 0, [("wall", FIRE), ("wall", FIRE)]
    g.player.x = x
    stand(g, (x + 2, y), "Echo", 2)
    assert g.prey(a) == (x + 2, y)
    g.wait()
    assert (x + 2, y) in g.marks and g.fair()
    g.player.x = x + 3                             # as near as it: then it is you
    a.x = x + 4
    T.at(g)[x + 5, y] = T.at(g).pop((x + 2, y))
    assert g.prey(a) == (g.player.x, g.player.y)


def test_with_echo_wisp_and_revenant(play):  # noqa: F811
    # beside an Echo sigil the wings of a Wisp are no help: it goes off on the shut turn, and again on the open one
    g, a, (x, y) = arena(play)
    a.kind, a.open = "wisp", 0
    TRADES["wisp"].arm(g, a)
    a.hp = a.max_hp = 200
    a.flap, a._staggered = 0, 9
    stand(g, (x + 3, y + 1), "Echo", 9)
    add(g.marks, (x + 3, y), FIRE, 5, 1)
    assert not TRADES["wisp"].wide(a)
    g.wait()
    assert a.hp == 200 and sum(a.inside) + sum(sum(m[0]) for m in g.marks.values()) >= 5
    g.wait()
    assert a.hp <= 190                             # what went in, and the second time round
    # what a Recall draws over a felled Revenant ends it
    g, a, (x, y) = arena(play)
    a.kind = "revenant"
    TRADES["revenant"].arm(g, a)
    a.max_hp, a.hp = 40, 0
    stand(g, (x + 3, y), "Recall", 9)
    TRADES["revenant"].falls(g, a)
    add(g.marks, (x + 5, y), FIRE, 5, 2)
    assert TRADES["revenant"]._due(g, a)
    for _ in range(3):
        g.wait()
    assert a not in g.actors


@pytest.mark.parametrize("seed", range(4))
def test_the_numbers_never_lie_whatever_is_set_down(play, seed):  # noqa: F811
    """Whole rooms played by the numbers alone, with sigils set down at random: nobody who believes them is ever hurt, there is always a
    way out, and what goes off is what was shown."""
    s = play("world_mega" if seed % 2 else "world")
    g, rng, seen, used = s.game, random.Random(seed), 0, set()
    while g.alive and not g.won and g.turn < 260:
        assert g.fair() or g.knotted()
        g.player.hp = g.player.max_hp
        if g.marks or any(getattr(a, "awake", False) for a in g.actors):
            if rng.random() < .3 and (g.fair() or not g.marks):
                give(g, rng.choice(KINDS), left=rng.choice((1, 2, 3)))
                hits = [(k, w, c) for k, w, c in T.spots(g) if not c["me"]]
                if hits:
                    kind, way, would = rng.choice(hits)
                    due, turn = (would["ahead"] or [{}])[0], g.turn
                    life = {id(a): a.hp for a in g.actors}
                    g.fx = []
                    T.do(g, [kind, way])
                    assert g.turn == turn + 1
                    used.add(kind)
                    for b in booms(g)[:1]:
                        assert b == {t: v[0] for t, v in due.items()}
                        seen += 1
                    assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
                    del life
                    continue
        due, turn, level, g.fx = (g.ahead() or [{}])[0], g.turn, g.level, []
        reader(s, rng)
        if g.turn == turn:
            g.wait()
        if g.turn == turn + 1 and g.level is level and not any(f["t"] in ("rig", "art") for f in g.fx):
            for b in booms(g):
                assert all(due[t][0] == n for t, n in b.items())
                seen += 1
        assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
    assert seen > 5 and len(used) > 2


def test_there_is_one_in_your_hand_and_more_on_the_floor_of_the_first_worlds(play):  # noqa: F811
    for name in ("world", "world_mega", "world_v2"):
        s = play(name, hall=True)
        g = s.game
        had = [x["base"] for x in g.system("sigils").slots]
        assert "Ward" in had, (name, had)
        for r in g.m["first"][:2]:
            g._go(LAND + r)
            assert not g.holders or g.system("sigils").ground
            if (LAND + "hall") in g._realms:
                g._go(LAND + "hall")
        assert [x["base"] for x in g.system("sigils").slots] == had      # and nothing uses it up on the way


def test_the_page_offers_it_in_a_fight_and_junk_does_nothing(play):  # noqa: F811
    s = play()
    g, a, (x, y) = arena(lambda: s)
    give(g, "Ward", "Echo")
    add(g.marks, (x + 1, y), ICE, 7, 1)
    st = s.state()
    assert any(c[1] == "use" and "Ward" in c[3] and c[4] for c in st["can"])
    assert {w[0] for w in st["toys"]["sigils"]["ways"]} == {"Ward", "Echo"}
    turn = g.turn
    for junk in (None, 7, [], ["Ward"], ["Ward", "?"], [["Ward"], "h"], {"Ward": 1}, ["Phase", "h"], ["Ward", 3]):
        s.reply({"do": "use", "arg": ["sigils", junk]})
    assert g.turn == turn and not T.at(g)
    assert set(WAYS.values()) == set(CLOCK) and len(ORTH) == 4 and safe and gap and forecast
